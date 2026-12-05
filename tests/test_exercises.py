from datetime import datetime, timezone
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateIndex, CreateTable

COLLECTION = "/api/v1/exercises/"
EXERCISE = {
    "name": "Squat",
    "muscle_group": "legs",
    "measurement_type": "reps",
}


@pytest_asyncio.fixture
async def exercise_context(monkeypatch, tmp_path):
    monkeypatch.setenv("DB_PASS", "unused-test-password")
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "disposable-exercises-test-key-32-bytes"
    )

    from backend.app.core.auth import issue_tokens
    from backend.app.db.base import Base
    from backend.app.db.dependencies import get_session
    from backend.app.models.user import User, UserRole
    from backend.main import app

    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'exercises.sqlite3'}"
    )

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    try:
        async with engine.begin() as connection:
            for table in Base.metadata.sorted_tables:
                await connection.execute(CreateTable(table))
                for index in table.indexes:
                    await connection.execute(CreateIndex(index))

        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with sessions.begin() as session:
            trainer = User(
                username="trainer",
                email="trainer@example.com",
                password_hash="unused",
                role=UserRole.TRAINER,
            )
            student = User(
                username="student",
                email="student@example.com",
                password_hash="unused",
                role=UserRole.STUDENT,
            )
            session.add_all((trainer, student))

        async def test_session():
            async with sessions() as session:
                yield session

        app.dependency_overrides[get_session] = test_session
        try:
            async with app.router.lifespan_context(app):
                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://testserver",
                    headers=authorization(issue_tokens(trainer).access_token),
                ) as client:
                    yield (
                        client,
                        sessions,
                        authorization(issue_tokens(student).access_token),
                        trainer.id,
                    )
        finally:
            app.dependency_overrides.pop(get_session)
    finally:
        await engine.dispose()


def authorization(token):
    return {"Authorization": f"Bearer {token}"}


async def create_exercise(client, **fields):
    response = await client.post(COLLECTION, json=EXERCISE | fields)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_crud(exercise_context):
    client, _, student, _ = exercise_context
    exercise = await create_exercise(client, name="  Squat ")
    path = f"{COLLECTION}{exercise['id']}"
    assert exercise == EXERCISE | {"id": exercise["id"]}

    response = await client.get(path, headers=student)
    assert response.status_code == 200
    assert response.json() == exercise
    response = await client.get(COLLECTION, headers=student)
    assert response.json() == [exercise]

    response = await client.patch(path, json={})
    assert response.status_code == 200
    assert response.json() == exercise
    response = await client.patch(
        path, json={"name": "Front squat", "measurement_type": "time"}
    )
    assert response.status_code == 200
    expected = exercise | {"name": "Front squat", "measurement_type": "time"}
    assert response.json() == expected
    assert (await client.get(path)).json() == expected
    response = await client.patch(path, json={"muscle_group": "full body"})
    assert response.status_code == 200
    assert response.json() == expected | {"muscle_group": "full body"}

    response = await client.delete(path)
    assert response.status_code == 204
    assert response.content == b""
    assert (await client.get(path)).status_code == 404


@pytest.mark.asyncio
async def test_search_filters_and_pagination(exercise_context):
    client, _, _, _ = exercise_context
    await create_exercise(client)
    await create_exercise(client, name="Front squat", measurement_type="time")
    await create_exercise(client, name="Bench press", muscle_group="chest")
    await create_exercise(client, name="Squat 100%")
    await create_exercise(client, name="Squat 100 unexpectedly")

    response = await client.get(
        COLLECTION,
        params={
            "search": "SQUAT",
            "muscle_group": "legs",
            "measurement_type": "time",
        },
    )
    assert [row["name"] for row in response.json()] == ["Front squat"]

    response = await client.get(COLLECTION, params={"search": "100%"})
    assert [row["name"] for row in response.json()] == ["Squat 100%"]

    response = await client.get(COLLECTION, params={"limit": 2, "offset": 1})
    assert [row["name"] for row in response.json()] == ["Front squat", "Squat"]
    assert (await client.get(COLLECTION, params={"offset": 10})).json() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("concurrent_insert", [False, True])
async def test_duplicate_name_on_create_and_rename(
    exercise_context, monkeypatch, concurrent_insert
):
    from backend.app.repositories.exercise import ExerciseRepository

    client, _, _, _ = exercise_context
    await create_exercise(client)
    other = await create_exercise(client, name="Lunge")
    path = f"{COLLECTION}{other['id']}"

    if concurrent_insert:
        original = ExerciseRepository.get_by_name
        checks = 0

        async def lookup(session, name):
            nonlocal checks
            checks += 1
            if checks in (1, 3):
                # Simulate a stale uniqueness pre-check.
                return None
            return await original(session, name)

        monkeypatch.setattr(
            ExerciseRepository, "get_by_name", staticmethod(lookup)
        )

    assert (await client.post(COLLECTION, json=EXERCISE)).status_code == 409
    assert (
        await client.patch(path, json={"name": "Squat"})
    ).status_code == 409
    response = await client.patch(path, json={"name": "Lunge"})
    assert response.status_code == 200
    assert response.json() == other


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fields",
    [
        {"name": "  "},
        {"name": "a" * 151},
        {"muscle_group": "x"},
        {"muscle_group": "x" * 51},
        {"measurement_type": "weight"},
    ],
)
async def test_invalid_create(exercise_context, fields):
    client, _, _, _ = exercise_context
    response = await client.post(COLLECTION, json=EXERCISE | fields)
    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fields",
    [{"name": None}, {"name": "x"}, {"id": str(uuid4())}],
)
async def test_invalid_patch(exercise_context, fields):
    client, _, _, _ = exercise_context
    exercise = await create_exercise(client)
    response = await client.patch(f"{COLLECTION}{exercise['id']}", json=fields)
    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"offset": 2_147_483_648},
        {"measurement_type": "x"},
    ],
)
async def test_invalid_filters(exercise_context, params):
    client, _, _, _ = exercise_context
    assert (await client.get(COLLECTION, params=params)).status_code == 422


@pytest.mark.asyncio
async def test_missing_and_invalid_ids(exercise_context):
    client, _, _, _ = exercise_context
    for exercise_id, status in [(uuid4(), 404), ("invalid-uuid", 422)]:
        path = f"{COLLECTION}{exercise_id}"
        assert (await client.get(path)).status_code == status
        assert (await client.patch(path, json=EXERCISE)).status_code == status
        assert (await client.delete(path)).status_code == status


@pytest.mark.asyncio
async def test_authenticated_students_can_create_but_cannot_update_or_delete(
    exercise_context,
):
    client, _, student, _ = exercise_context
    exercise = await create_exercise(client)
    path = f"{COLLECTION}{exercise['id']}"
    client.headers.clear()

    assert (await client.get(COLLECTION)).status_code == 401
    assert (await client.get(path)).status_code == 401
    payload = {**EXERCISE, "name": "Student exercise", "measurement_type": "time"}
    assert (await client.post(COLLECTION, json=payload)).status_code == 401
    created = await client.post(COLLECTION, headers=student, json=payload)
    assert created.status_code == 201
    assert created.json()["measurement_type"] == "time"
    assert (await client.post(COLLECTION, headers=student, json=payload)).status_code == 409
    for method, url, kwargs in [
        ("PATCH", path, {"json": EXERCISE}),
        ("DELETE", path, {}),
    ]:
        assert (await client.request(method, url, **kwargs)).status_code == 401
        response = await client.request(method, url, headers=student, **kwargs)
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_used_exercise_cannot_be_deleted(exercise_context):
    from uuid import UUID

    from backend.app.models.workout import Workout
    from backend.app.models.workout_exercise import WorkoutExercise

    client, sessions, _, trainer_id = exercise_context
    exercise = await create_exercise(client)
    async with sessions.begin() as session:
        workout = Workout(
            user_id=trainer_id,
            name="Leg day",
            scheduled_at=datetime.now(timezone.utc),
        )
        workout.exercises.append(
            WorkoutExercise(exercise_id=UUID(exercise["id"]), position=0)
        )
        session.add(workout)

    path = f"{COLLECTION}{exercise['id']}"
    response = await client.delete(path)
    assert response.status_code == 409
    assert response.json() == {"detail": "Exercise is used in workouts"}
    assert (await client.get(path)).json() == exercise
