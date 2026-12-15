import asyncio
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
import asyncpg

BASE = "/api"
ROOT = Path(__file__).resolve().parents[2]
TEST_URL_VAR = "FORMA_TEST_DATABASE_URL"
TEST_DB = "forma_test"
TEST_JWT_KEY = "forma-integration-tests-only-not-a-production-key"


def validated_url(raw: str) -> URL:
    try:
        url = make_url(raw)
        allowed = (
            url.drivername == "postgresql+asyncpg"
            and url.database == TEST_DB
            and url.host in {"127.0.0.1", "::1"}
            and url.port is not None
            and 1 <= url.port <= 65535
            and bool(url.username)
            and not url.query
        )
    except (ArgumentError, ValueError):
        allowed = False
    if not allowed:
        raise ValueError(
            f"{TEST_URL_VAR} must point to postgresql+asyncpg on an explicit "
            f"loopback address and port, database {TEST_DB}, without query options"
        )
    return url


async def ensure_test_database(url: URL) -> None:
    connection = await asyncpg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        database="postgres",
        timeout=5,
    )

    try:
        version = int(await connection.fetchval("SHOW server_version_num"))

        if not 150000 <= version < 160000:
            raise RuntimeError("Integration tests require PostgreSQL 15")

        exists = await connection.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1",
            TEST_DB,
        )

        if exists:
            return

        try:
            await connection.execute(
                'CREATE DATABASE "forma_test"'
            )
        except asyncpg.DuplicateDatabaseError:
            pass
    finally:
        await connection.close()


async def check_database(url: URL) -> None:
    engine = create_async_engine(url, poolclass=NullPool, connect_args={"timeout": 5})
    try:
        async with engine.connect() as connection:
            name, version = (
                await connection.execute(
                    text(
                        "SELECT current_database(), current_setting('server_version_num')"
                    )
                )
            ).one()
            if name != TEST_DB or not 150000 <= int(version) < 160000:
                raise RuntimeError(f"Expected PostgreSQL 15 and database {TEST_DB}")
    finally:
        await engine.dispose()


def backend_environment(url: URL) -> dict[str, str]:
    return {
        "DB_HOST": str(url.host),
        "DB_PORT": str(url.port),
        "DB_USER": str(url.username),
        "DB_PASS": url.password or "",
        "DB_NAME": TEST_DB,
        "JWT_SECRET_KEY": TEST_JWT_KEY,
        "JWT_ALGORITHM": "HS256",
        "DEBUG": "false",
    }


def migrate_test_database(raw: str, *, create_if_missing: bool = True) -> URL:
    url = validated_url(raw)

    if create_if_missing:
        asyncio.run(ensure_test_database(url))
    asyncio.run(check_database(url))

    subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            "backend/alembic.ini",
            "upgrade",
            "head",
        ],
        cwd=ROOT,
        env=os.environ | backend_environment(url),
        check=True,
    )

    return url



@pytest.fixture(scope="session")
def postgres_url():
    raw = os.environ.get(TEST_URL_VAR)
    if not raw:
        pytest.skip(f"Set {TEST_URL_VAR} to run PostgreSQL 15 integration tests")
    return migrate_test_database(raw)


@pytest_asyncio.fixture
async def database(postgres_url):
    engine = create_async_engine(postgres_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                yield connection
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def client(database, postgres_url, monkeypatch):
    for name, value in backend_environment(postgres_url).items():
        monkeypatch.setenv(name, value)

    from backend.app.db.dependencies import get_session
    from backend.main import app

    sessions = async_sessionmaker(
        bind=database, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )

    async def get_test_session():
        async with sessions() as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_session, get_test_session)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as http,
    ):
        yield http


@pytest.fixture
def register_and_login(client):
    async def account(role="student"):
        suffix = uuid4().hex
        credentials = {
            "email": f"{suffix}@example.com",
            "password": "valid-integration-password",
        }
        registration = await client.post(
            f"{BASE}/auth/register",
            json={
                **credentials,
                "username": f"{role}-{suffix}",
                "role": role,
                "level": "beginner",
            },
        )
        assert registration.status_code == 201, registration.text
        login = await client.post(f"{BASE}/auth/login", json=credentials)
        assert login.status_code == 200, login.text
        return (
            registration.json(),
            {"Authorization": f"Bearer {login.json()['access_token']}"},
        )

    return account


@pytest.fixture
def create_workout(client):
    async def create(headers, **fields):
        response = await client.post(
            f"{BASE}/workouts/",
            headers=headers,
            json={"name": "Leg day", "scheduled_at": "2027-01-15T18:00:00Z"} | fields,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return create


@pytest.fixture
def create_exercise(client):
    async def create(headers, **fields):
        response = await client.post(
            f"{BASE}/exercises/",
            headers=headers,
            json={
                "name": f"Squat {uuid4().hex}",
                "muscle_group": "legs",
                "measurement_type": "reps",
            }
            | fields,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return create


@pytest.fixture
def add_exercise(client):
    async def create(headers, workout_id, exercise_id, position=0):
        response = await client.post(
            f"{BASE}/workouts/{workout_id}/exercises/",
            headers=headers,
            json={"exercise_id": exercise_id, "position": position},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return create


if __name__ == "__main__":
    migrate_test_database(os.environ.get(TEST_URL_VAR, ""))
