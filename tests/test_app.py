from runpy import run_path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("DB_PASS", "unused-test-password")
    monkeypatch.setenv("JWT_SECRET_KEY", "disposable-backend-test-key-32-bytes")
    monkeypatch.setenv("PUBLIC_URL", "http://127.0.0.1:8000")
    monkeypatch.delenv("APP_SECRET", raising=False)
    monkeypatch.delenv("APP_PASSWORD", raising=False)

    from backend.main import app

    return app


def test_lifespan_and_routes(app, monkeypatch):
    from backend import main
    from backend.app.db.database import engine, new_session

    dispose = AsyncMock(wraps=engine.dispose)
    monkeypatch.setattr(main, "engine", SimpleNamespace(dispose=dispose))

    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert app.state.sessions is new_session
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"

        paths = client.get("/openapi.json").json()["paths"]
        required_routes = {
            "/health": {"get"},
            "/api/v1/auth/register": {"post"},
            "/api/v1/auth/login": {"post"},
            "/api/v1/auth/refresh": {"post"},
            "/api/v1/users/me": {"get", "patch"},
            "/api/v1/users/{user_id}": {"get"},
            "/api/v1/exercises/": {"get", "post"},
            "/api/v1/exercises/{exercise_id}": {"get", "patch", "delete"},
            "/api/v1/workouts/": {"get", "post"},
            "/api/v1/workouts/{workout_id}": {"get", "patch", "delete"},
            "/api/v1/workouts/{workout_id}/complete": {"post"},
            "/api/v1/workouts/{workout_id}/exercises/": {"get", "post"},
            "/api/v1/workouts/{workout_id}/exercises/{item_id}": {"patch", "delete"},
            "/api/v1/workouts/{workout_id}/exercises/{item_id}/sets/": {"get", "post"},
            "/api/v1/workouts/{workout_id}/exercises/{item_id}/sets/{set_id}": {
                "patch", "delete"
            },
        }
        for path, methods in required_routes.items():
            assert path in paths
            assert methods <= paths[path].keys(), path

        for path in ("/", "/static/app.js", "/manifest.webmanifest", "/sw.js"):
            assert client.get(path).status_code == 404
        legacy_routes = {
            "/api/login": {"post"},
            "/api/logout": {"post"},
            "/api/me": {"get"},
            "/api/programs": {"get", "post"},
            "/api/programs/1": {"put", "delete"},
            "/api/sessions": {"get", "post"},
            "/api/sessions/1": {"put", "delete"},
            "/api/settings": {"get"},
            "/api/calendar/rotate": {"post"},
            "/api/calendar/old.ics": {"get"},
        }
        for path, methods in legacy_routes.items():
            for method in methods:
                assert client.request(method, path).status_code == 404, (
                    method,
                    path,
                )

    dispose.assert_awaited_once()


def test_cors_preflight_for_bearer_requests(app):
    from backend.app.core.config import settings

    origin = settings.CORS_ORIGINS[0]
    with TestClient(app) as client:
        response = client.options(
            "/api/v1/users/me",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        assert response.status_code == 200
        assert response.headers["Access-Control-Allow-Origin"] == origin
        response = client.get("/health", headers={"Origin": origin})
        assert response.headers["Access-Control-Allow-Origin"] == origin


@pytest.mark.parametrize(
    ("debug", "origin", "allowed"),
    [
        (True, "http://localhost:8084", True),
        (True, "http://127.0.0.1:49152", True),
        (True, "http://localhost.example.com:8084", False),
        (True, "http://192.168.1.10:8084", False),
        (False, "http://localhost:8084", False),
        (False, "http://127.0.0.1:49152", False),
        (False, "https://app.example.com", True),
        (False, "https://other.example.com", False),
    ],
)
def test_registration_cors_follows_debug_and_allowlist(
    app, monkeypatch, debug, origin, allowed
):
    from backend import main
    from backend.app.core.config import settings

    monkeypatch.setattr(settings, "DEBUG", debug)
    monkeypatch.setattr(settings, "CORS_ORIGINS", ["https://app.example.com", "*"])
    configured_app = run_path(main.__file__)["app"]

    path = "/api/v1/auth/register"
    with TestClient(configured_app, base_url="http://127.0.0.1:8000") as client:
        preflight = client.options(
            path,
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        response = client.post(path, headers={"Origin": origin}, json={})

    assert preflight.status_code == (200 if allowed else 400)
    # An allowed request reaches request validation without touching the database.
    assert response.status_code == (422 if allowed else 403)
    for result in (preflight, response):
        assert result.headers.get("Access-Control-Allow-Origin") == (
            origin if allowed else None
        )


def test_swagger_requires_debug_and_loopback(app, monkeypatch):
    from backend.app.core.config import settings

    local_client = TestClient(
        app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)
    )
    remote_client = TestClient(
        app, base_url="http://127.0.0.1:8000", client=("192.0.2.10", 50000)
    )
    with local_client as client:
        monkeypatch.setattr(settings, "DEBUG", False)
        assert client.get("/docs").status_code == 404
        monkeypatch.setattr(settings, "DEBUG", True)
        assert "Swagger UI" in client.get("/docs").text
        assert remote_client.get("/docs").status_code == 404
