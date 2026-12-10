
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient


BASE = "/api"


@pytest.fixture
def app():
    from backend.main import app

    return app


def test_lifespan_and_routes(app, monkeypatch):
    from backend import main
    from backend.app.db.database import new_session

    dispose = AsyncMock()
    monkeypatch.setattr(
        main,
        "engine",
        SimpleNamespace(dispose=dispose),
    )

    with TestClient(app) as client:
        assert app.state.sessions is new_session

        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"

        response = client.get("/openapi.json")
        assert response.status_code == 200

        paths = response.json()["paths"]

        required_routes = {
            "/health": {"get"},

            # Auth
            f"{BASE}/auth/register": {"post"},
            f"{BASE}/auth/login": {"post"},
            f"{BASE}/auth/refresh": {"post"},

            # Users
            f"{BASE}/users/me": {"get", "patch"},
            f"{BASE}/users/{{user_id}}": {"get"},
            f"{BASE}/users/by-username/{{username}}": {"get"},

            # Exercises
            f"{BASE}/exercises/": {"get", "post"},
            f"{BASE}/exercises/{{exercise_id}}": {
                "get", "patch", "delete"
            },

            # Workouts
            f"{BASE}/workouts/": {"get", "post"},
            f"{BASE}/workouts/{{workout_id}}": {
                "get", "patch", "delete"
            },
            f"{BASE}/workouts/{{workout_id}}/complete": {"post"},

            # Workout exercises
            f"{BASE}/workouts/{{workout_id}}/exercises/": {
                "get", "post"
            },
            f"{BASE}/workouts/{{workout_id}}/exercises/{{item_id}}": {
                "patch", "delete"
            },

            # Sets
            f"{BASE}/workouts/{{workout_id}}/exercises/{{item_id}}/sets/": {
                "get", "post"
            },
            f"{BASE}/workouts/{{workout_id}}/exercises/{{item_id}}/sets/{{set_id}}": {
                "patch", "delete"
            },

            # Trainer
            f"{BASE}/trainer/invitations": {"get", "post"},
            f"{BASE}/trainer/invitations/{{invitation_id}}": {
                "delete"
            },
            f"{BASE}/trainer/students": {"get"},

            # Student invitations
            f"{BASE}/users/me/invitations": {"get"},
            f"{BASE}/users/me/invitations/{{invitation_id}}/accept": {
                "post"
            },
            f"{BASE}/users/me/invitations/{{invitation_id}}/decline": {
                "post"
            },
            f"{BASE}/users/me/trainers": {"get"},
        }

        for path, methods in required_routes.items():
            assert path in paths, f"Missing route: {path}"
            assert methods <= paths[path].keys(), (
                f"Missing methods for {path}"
            )

    dispose.assert_awaited_once()


def test_health_and_security_headers(app):
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_cors_preflight_for_bearer_requests(app):
    from backend.app.core.config import settings

    origin = "http://localhost:3000"

    with TestClient(app) as client:
        response = client.options(
            f"{BASE}/users/me",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": (
                    "authorization,content-type"
                ),
            },
        )

    assert response.status_code == 200

    allowed_origin = response.headers.get(
        "Access-Control-Allow-Origin"
    )

    if "*" in settings.CORS_ORIGINS:
        assert allowed_origin == "*"
    else:
        assert origin in settings.CORS_ORIGINS
        assert allowed_origin == origin

    allowed_headers = response.headers.get(
        "Access-Control-Allow-Headers", ""
    ).lower()

    assert "authorization" in allowed_headers
    assert "content-type" in allowed_headers


def test_cors_for_regular_requests(app):
    origin = "http://localhost:3000"

    with TestClient(app) as client:
        response = client.get(
            "/health",
            headers={"Origin": origin},
        )

    assert response.status_code == 200
    assert response.headers.get(
        "Access-Control-Allow-Origin"
    ) in {"*", origin}


def test_swagger_is_available(app):
    with TestClient(app) as client:
        docs = client.get("/docs")
        openapi = client.get("/openapi.json")

    assert docs.status_code == 200
    assert "Swagger UI" in docs.text

    assert openapi.status_code == 200
    assert openapi.json()["openapi"]


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/static/app.js",
        "/manifest.webmanifest",
        "/sw.js",
    ],
)
def test_frontend_is_not_served_by_backend(app, path):
    with TestClient(app) as client:
        response = client.get(path)

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/login"),
        ("POST", "/api/logout"),
        ("GET", "/api/me"),
        ("GET", "/api/programs"),
        ("POST", "/api/programs"),
        ("PUT", "/api/programs/1"),
        ("DELETE", "/api/programs/1"),
        ("GET", "/api/sessions"),
        ("POST", "/api/sessions"),
        ("PUT", "/api/sessions/1"),
        ("DELETE", "/api/sessions/1"),
        ("GET", "/api/settings"),
        ("POST", "/api/calendar/rotate"),
        ("GET", "/api/calendar/old.ics"),
    ],
)
def test_legacy_routes_are_removed(app, method, path):
    with TestClient(app) as client:
        response = client.request(method, path)

    assert response.status_code == 404
