import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest
import pytest_asyncio
from fastapi import Depends
from httpx import ASGITransport, AsyncClient
from pwdlib import PasswordHash
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateIndex, CreateTable

PREFIX = "/api"
TEST_SECRET = "disposable-auth-api-test-key-32-bytes"
PASSWORD = "correct horse battery staple"
STUDENT = {
    "username": "student",
    "email": "Student@Example.com",
    "password": PASSWORD,
    "role": "student",
    "level": "beginner",
}


@pytest_asyncio.fixture
async def auth_context(monkeypatch, tmp_path):
    monkeypatch.setenv("DB_PASS", "unused-test-password")
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_SECRET)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    monkeypatch.setenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7")
    monkeypatch.setenv("PUBLIC_URL", "http://testserver")

    from backend.app.core.auth import jwt_auth
    from backend.app.core.dependencies import require_student, require_trainer
    from backend.app.db.dependencies import get_session
    from backend.app.models.user import User
    from backend.main import app

    monkeypatch.setattr(jwt_auth.config, "JWT_SECRET_KEY", TEST_SECRET)
    monkeypatch.setattr(jwt_auth.config, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(
        jwt_auth.config, "JWT_ACCESS_TOKEN_EXPIRES", timedelta(minutes=30)
    )
    monkeypatch.setattr(
        jwt_auth.config, "JWT_REFRESH_TOKEN_EXPIRES", timedelta(days=7)
    )

    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'auth.sqlite3'}"
    )
    try:
        table = User.__table__
        async with engine.begin() as connection:
            await connection.execute(CreateTable(table))
            for index in table.indexes:
                await connection.execute(CreateIndex(index))

        sessions = async_sessionmaker(engine, expire_on_commit=False)

        async def test_session():
            async with sessions() as session:
                yield session

        route_count = len(app.router.routes)
        app.dependency_overrides[get_session] = test_session

        @app.get("/test/trainer", dependencies=[Depends(require_trainer)])
        @app.get("/test/student", dependencies=[Depends(require_student)])
        async def protected_endpoint():
            return {"authorized": True}

        try:
            async with app.router.lifespan_context(app):
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://testserver"
                ) as client:
                    yield client, sessions, User
        finally:
            app.dependency_overrides.pop(get_session)
            del app.router.routes[route_count:]
    finally:
        await engine.dispose()


async def register(client, **fields):
    return await client.post(f"{PREFIX}/auth/register", json=STUDENT | fields)


async def login(client, email=STUDENT["email"], password=PASSWORD):
    return await client.post(
        f"{PREFIX}/auth/login", json={"email": email, "password": password}
    )


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def signed_token(user_id, omit_claim=None, **claims):
    payload = {
        "sub": str(user_id),
        "role": "student",
        "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    payload.update(claims)
    if omit_claim is not None:
        del payload[omit_claim]
    return jwt.encode(payload, TEST_SECRET, algorithm="HS256")


@pytest_asyncio.fixture
async def account(auth_context):
    client, _, _ = auth_context
    registered = await register(client)
    assert registered.status_code == 201
    logged_in = await login(client)
    assert logged_in.status_code == 200
    return registered.json(), logged_in.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ["student", "trainer"])
async def test_register_and_store_argon2id_hash(auth_context, role):
    client, sessions, User = auth_context
    response = await register(client, role=role, email=" Student@Example.com ")
    assert response.status_code == 201
    data = response.json()
    assert data == {
        "id": data["id"],
        "username": STUDENT["username"],
        "email": "student@example.com",
        "role": role,
        "level": "beginner",
    }
    async with sessions() as session:
        user = await session.scalar(
            select(User).where(User.email == data["email"])
        )
        assert user.password_hash.startswith("$argon2id$")
        assert PasswordHash.recommended().verify(PASSWORD, user.password_hash)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid",
    [
        {"email": "not-an-email"},
        {"password": "short"},
        {"role": "admin"},
        {"level": "expert"},
        {"username": "ab"},
    ],
)
async def test_register_rejects_invalid_input(auth_context, invalid):
    client, _, _ = auth_context
    assert (await register(client, **invalid)).status_code == 422


@pytest.mark.asyncio
async def test_duplicate_email_is_case_insensitive(auth_context):
    client, _, _ = auth_context
    assert (await register(client)).status_code == 201
    response = await register(client, email="STUDENT@example.com")
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_concurrent_registration_rolls_back_duplicate(
    auth_context, monkeypatch
):
    from backend.app.repositories.user import UserRepository

    client, sessions, User = auth_context
    original = UserRepository.get_by_email
    both_checked = asyncio.Event()
    checks = 0

    async def synchronized_lookup(session, email):
        nonlocal checks
        user = await original(session, email)
        checks += 1
        if checks <= 2:
            if checks == 2:
                both_checked.set()
            await asyncio.wait_for(both_checked.wait(), timeout=5)
        return user

    monkeypatch.setattr(
        UserRepository, "get_by_email", staticmethod(synchronized_lookup)
    )

    responses = await asyncio.gather(
        register(client), register(client, email="STUDENT@example.com")
    )
    assert sorted(response.status_code for response in responses) == [201, 409]
    assert checks == 3
    async with sessions() as session:
        assert len((await session.scalars(select(User))).all()) == 1


@pytest.mark.asyncio
async def test_login_issues_configured_access_and_refresh_tokens(account):
    profile, tokens = account
    assert tokens["token_type"] == "bearer"
    for token_type, lifetime in [("access", 30 * 60), ("refresh", 7 * 86400)]:
        claims = jwt.decode(
            tokens[f"{token_type}_token"], TEST_SECRET, algorithms=["HS256"]
        )
        assert claims["sub"] == profile["id"]
        assert claims["role"] == "student"
        assert claims["type"] == token_type
        assert claims["exp"] - claims["iat"] == pytest.approx(lifetime, abs=1)


@pytest.mark.asyncio
async def test_failed_login_has_same_error_for_unknown_email_and_bad_password(
    auth_context, account
):
    client, _, _ = auth_context
    unknown = await login(client, email="unknown@example.com")
    wrong = await login(client, password="wrong-password")
    assert unknown.status_code == wrong.status_code == 401
    error = {"detail": "Invalid email or password"}
    assert unknown.json() == wrong.json() == error


@pytest.mark.asyncio
async def test_missing_token(auth_context):
    client, _, _ = auth_context
    response = await client.get(f"{PREFIX}/users/me")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "claims",
    [
        {"exp": 1},
        {"exp": None},
        {"omit_claim": "type"},
        {"omit_claim": "exp"},
        {"sub": "not-a-uuid"},
        {"role": "admin"},
        {"type": "refresh"},
    ],
)
async def test_rejects_invalid_access_claims(auth_context, account, claims):
    client, _, _ = auth_context
    profile, _ = account
    payload = {"sub": profile["id"]} | claims
    token = signed_token(payload.pop("sub"), **payload)
    response = await client.get(f"{PREFIX}/users/me", headers=bearer(token))
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_rejects_malformed_and_wrong_signature_tokens(
    auth_context, account
):
    client, _, _ = auth_context
    profile, _ = account
    forged = jwt.encode(
        {
            "sub": profile["id"],
            "type": "access",
            "exp": 2000000000,
            "role": "student",
        },
        "different-key-with-at-least-thirty-two-bytes",
        algorithm="HS256",
    )
    for token in ("not-a-jwt", forged):
        response = await client.get(
            f"{PREFIX}/users/me", headers=bearer(token)
        )
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_requires_refresh_token(auth_context, account):
    client, _, _ = auth_context
    profile, tokens = account
    response = await client.post(
        f"{PREFIX}/auth/refresh",
        json={"refresh_token": tokens["access_token"]},
    )
    assert response.status_code == 401
    response = await client.get(
        f"{PREFIX}/users/me", headers=bearer(tokens["refresh_token"])
    )
    assert response.status_code == 401
    response = await client.post(
        f"{PREFIX}/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert response.status_code == 200
    renewed = response.json()
    assert renewed["access_token"] != tokens["access_token"]
    assert renewed["refresh_token"] != tokens["refresh_token"]
    me = await client.get(
        f"{PREFIX}/users/me", headers=bearer(renewed["access_token"])
    )
    assert me.json() == profile


@pytest.mark.asyncio
async def test_tokens_for_deleted_user_are_rejected(auth_context, account):
    client, sessions, User = auth_context
    _, tokens = account
    async with sessions.begin() as session:
        await session.execute(
            delete(User).where(User.email == "student@example.com")
        )
    response = await client.get(
        f"{PREFIX}/users/me", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 401
    response = await client.post(
        f"{PREFIX}/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_role_dependencies_use_current_role(auth_context, account):
    from backend.app.models.user import UserRole

    client, sessions, User = auth_context
    _, tokens = account
    headers = bearer(tokens["access_token"])
    trainer = await client.get("/test/trainer", headers=headers)
    student = await client.get("/test/student", headers=headers)
    assert trainer.status_code == 403
    assert student.status_code == 200

    async with sessions.begin() as session:
        await session.execute(update(User).values(role=UserRole.TRAINER))

    trainer = await client.get("/test/trainer", headers=headers)
    student = await client.get("/test/student", headers=headers)
    me = await client.get(f"{PREFIX}/users/me", headers=headers)
    assert trainer.status_code == 200
    assert student.status_code == 403
    assert me.status_code == 200
    refreshed = await client.post(
        f"{PREFIX}/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    claims = jwt.decode(
        refreshed.json()["access_token"], TEST_SECRET, algorithms=["HS256"]
    )
    assert claims["role"] == "trainer"


@pytest.mark.asyncio
async def test_read_and_update_own_profile(auth_context, account):
    client, _, _ = auth_context
    profile, tokens = account
    headers = bearer(tokens["access_token"])
    response = await client.get(f"{PREFIX}/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json() == profile
    response = await client.patch(
        f"{PREFIX}/users/me", json={"username": "new name"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json() == profile | {"username": "new name"}
    response = await client.patch(
        f"{PREFIX}/users/me", json={"level": "advanced"}, headers=headers
    )
    assert response.status_code == 200
    expected = profile | {"username": "new name", "level": "advanced"}
    assert response.json() == expected
    persisted = await client.get(f"{PREFIX}/users/me", headers=headers)
    assert persisted.json() == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fields",
    [
        {"role": "trainer"},
        {"email": "new@example.com"},
        {"password": "new-password"},
        {"level": None},
        {"username": None},
    ],
)
async def test_update_rejects_disallowed_fields(auth_context, account, fields):
    client, _, _ = auth_context
    profile, tokens = account
    headers = bearer(tokens["access_token"])
    response = await client.patch(
        f"{PREFIX}/users/me", json=fields, headers=headers
    )
    assert response.status_code == 422
    persisted = await client.get(f"{PREFIX}/users/me", headers=headers)
    assert persisted.json() == profile


@pytest.mark.asyncio
async def test_public_profile_has_only_public_fields(auth_context, account):
    client, _, _ = auth_context
    profile, _ = account
    response = await client.get(f"{PREFIX}/users/{profile['id']}")
    assert response.status_code == 200
    assert response.json() == {
        key: profile[key] for key in ("id", "username", "role", "level")
    }
    assert (await client.get(f"{PREFIX}/users/{uuid4()}")).status_code == 404


@pytest.mark.asyncio
async def test_registration_from_allowed_origin(auth_context):
    from backend.app.core.config import settings

    client, _, _ = auth_context
    # CORS is configured by the application, not by the JWT/auth service.
    # With a wildcard allowlist, any HTTP origin is permitted.
    allowed_origin = settings.CORS_ORIGINS[0]
    origin = "https://other.example" if allowed_origin == "*" else allowed_origin
    response = await client.post(
        f"{PREFIX}/auth/register",
        json=STUDENT,
        headers={"Origin": origin},
    )
    assert response.status_code == 201, response.text
