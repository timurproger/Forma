from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateIndex, CreateTable

COLLECTION = "/api/v1/workouts/"
SCHEDULED = "2026-12-01T19:00:00+03:00"
PAYLOAD = {"name": "Leg day", "scheduled_at": SCHEDULED}


@pytest_asyncio.fixture
async def workout_context(monkeypatch, tmp_path):
    monkeypatch.setenv("DB_PASS", "unused-test-password")
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "disposable-workouts-test-key-32-bytes"
    )

    from backend.app.core.auth import issue_tokens
    from backend.app.db.base import Base
    from backend.app.db.dependencies import get_session
    from backend.app.models.user import User, UserRole
    from backend.main import app

    db_path = tmp_path / "workouts.sqlite3"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")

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
            owner = User(
                username="owner",
                email="owner@example.com",
                password_hash="unused",
                role=UserRole.STUDENT,
            )
            other = User(
                username="other",
                email="other@example.com",
                password_hash="unused",
                role=UserRole.TRAINER,
            )
            session.add_all((owner, other))

        async def test_session():
            async with sessions() as session:
                yield session

        app.dependency_overrides[get_session] = test_session
        try:
            async with (
                app.router.lifespan_context(app),
                AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://testserver",
                    headers=bearer(issue_tokens(owner).access_token),
                ) as client,
            ):
                yield (
                    client,
                    sessions,
                    owner.id,
                    bearer(issue_tokens(other).access_token),
                )
        finally:
            app.dependency_overrides.pop(get_session)
    finally:
        await engine.dispose()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


async def create_workout(client, headers=None, **fields):
    response = await client.post(
        COLLECTION, headers=headers, json=PAYLOAD | fields
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_crud_persists_dates_in_utc(workout_context):
    from backend.app.models.workout import Workout

    client, sessions, owner_id, _ = workout_context
    workout = await create_workout(client, name="  Leg day  ")
    path = f"{COLLECTION}{workout['id']}"
    workout_id = UUID(workout["id"])

    assert workout == {
        "id": str(workout_id),
        "user_id": str(owner_id),
        "name": "Leg day",
        "scheduled_at": "2026-12-01T16:00:00Z",
        "created_at": workout["created_at"],
        "completed_at": None,
        "status": "planned",
    }
    assert datetime.fromisoformat(
        workout["created_at"]
    ).utcoffset() == timedelta(0)
    assert (await client.get(path)).json() == workout
    assert (await client.get(COLLECTION)).json() == [workout]
    assert (await client.patch(path, json={})).json() == workout
    assert (
        await client.patch(path, json={"status": "planned"})
    ).status_code == 200

    updated = await client.patch(
        path,
        json={
            "name": "Upper body",
            "scheduled_at": "2026-12-04T08:30:00-05:00",
        },
    )
    expected = workout | {
        "name": "Upper body",
        "scheduled_at": "2026-12-04T13:30:00Z",
    }
    assert updated.status_code == 200
    assert updated.json() == expected
    assert (await client.get(path)).json() == expected
    async with sessions() as session:
        persisted = await session.get(Workout, workout_id)
        assert persisted.user_id == owner_id
        assert persisted.scheduled_at.replace(tzinfo=UTC) == datetime(
            2026, 12, 4, 13, 30, tzinfo=UTC
        )

    deleted = await client.delete(path)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert (await client.get(path)).status_code == 404
    assert (await client.get(COLLECTION)).json() == []


@pytest.mark.asyncio
async def test_filters_and_stable_pagination(workout_context):
    client, _, _, other = workout_context
    first = await create_workout(client, scheduled_at="2026-12-01T14:00:00Z")
    tied_a = await create_workout(client, name="A")
    tied_b = await create_workout(client, name="B")
    last = await create_workout(client, scheduled_at="2026-12-01T18:00:00Z")
    await create_workout(client, headers=other)
    tied = sorted((tied_a["id"], tied_b["id"]))

    response = await client.get(COLLECTION, params={"limit": 1, "offset": 1})
    assert [row["id"] for row in response.json()] == tied[:1]
    response = await client.get(COLLECTION, params={"limit": 2, "offset": 2})
    assert [row["id"] for row in response.json()] == [tied[1], last["id"]]

    response = await client.get(
        COLLECTION,
        params={"date_from": SCHEDULED, "date_to": "2026-12-01T16:00:00Z"},
    )
    assert [row["id"] for row in response.json()] == tied
    response = await client.get(
        COLLECTION, params={"date_to": "2026-12-01T15:00:00Z"}
    )
    assert [row["id"] for row in response.json()] == [first["id"]]

    path = f"{COLLECTION}{tied_a['id']}/complete"
    assert (await client.post(path)).status_code == 200
    response = await client.get(
        COLLECTION, params={"date_from": SCHEDULED, "status": "completed"}
    )
    assert [row["id"] for row in response.json()] == [tied_a["id"]]


@pytest.mark.asyncio
async def test_complete_is_idempotent(workout_context):
    client, _, _, _ = workout_context
    workout = await create_workout(client)
    path = f"{COLLECTION}{workout['id']}"
    response = await client.patch(path, json={"status": "completed"})
    assert response.status_code == 409
    assert (await client.get(path)).json() == workout

    before = datetime.now(UTC)
    response = await client.post(f"{path}/complete")
    assert response.status_code == 200
    finished = response.json()
    assert finished["status"] == "completed"
    assert (
        before
        <= datetime.fromisoformat(finished["completed_at"])
        <= datetime.now(UTC)
    )
    assert (await client.post(f"{path}/complete")).json() == finished
    assert (await client.get(path)).json() == finished
    response = await client.patch(path, json={"status": "cancelled"})
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_cancelled_workout_cannot_complete_or_reopen(workout_context):
    client, _, _, _ = workout_context
    workout = await create_workout(client)
    path = f"{COLLECTION}{workout['id']}"
    response = await client.patch(path, json={"status": "cancelled"})
    assert response.status_code == 200
    expected = workout | {"status": "cancelled"}
    assert response.json() == expected
    assert (await client.post(f"{path}/complete")).status_code == 409
    assert (
        await client.patch(path, json={"status": "planned"})
    ).status_code == 409
    assert (await client.get(path)).json() == expected


@pytest.mark.asyncio
async def test_ownership(workout_context):
    client, _, _, other = workout_context
    workout = await create_workout(client)
    own = await create_workout(client, headers=other)
    assert (await client.get(COLLECTION, headers=other)).json() == [own]

    for workout_id in (workout["id"], str(uuid4())):
        path = f"{COLLECTION}{workout_id}"
        responses = [
            await client.get(path, headers=other),
            await client.patch(path, headers=other, json={"name": "Other"}),
            await client.delete(path, headers=other),
            await client.post(f"{path}/complete", headers=other),
        ]
        for response in responses:
            assert response.status_code == 404
            assert response.json() == {"detail": "Workout not found"}

    assert (await client.get(f"{COLLECTION}{workout['id']}")).json() == workout


@pytest.mark.asyncio
async def test_requires_authentication_on_every_endpoint(workout_context):
    client, _, _, _ = workout_context
    path = f"{COLLECTION}{uuid4()}"
    client.headers.clear()
    responses = [
        await client.get(COLLECTION),
        await client.post(COLLECTION, json=PAYLOAD),
        await client.get(path),
        await client.patch(path, json={"name": "Other"}),
        await client.delete(path),
        await client.post(f"{path}/complete"),
    ]
    assert [response.status_code for response in responses] == [401] * 6


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fields",
    [
        {"name": " "},
        {"name": "x" * 151},
        {"scheduled_at": "2026-12-01T16:00:00"},
        {"scheduled_at": "2026-02-30T16:00:00Z"},
        {"scheduled_at": "0001-01-01T00:00:00+01:00"},
        {"scheduled_at": 1796140800},
        {"user_id": str(uuid4())},
        {"completed_at": SCHEDULED},
        {"created_at": SCHEDULED},
        {"status": "completed"},
    ],
)
async def test_invalid_create(workout_context, fields):
    client, _, _, _ = workout_context
    response = await client.post(COLLECTION, json=PAYLOAD | fields)
    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fields",
    [
        {"scheduled_at": "2026-12-01T16:00:00"},
        {"scheduled_at": None},
        {"status": "unknown"},
        {"user_id": str(uuid4())},
        {"completed_at": SCHEDULED},
        {"created_at": SCHEDULED},
    ],
)
async def test_invalid_update(workout_context, fields):
    client, _, _, _ = workout_context
    workout = await create_workout(client)
    response = await client.patch(f"{COLLECTION}{workout['id']}", json=fields)
    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "params",
    [
        {"date_from": "2026-12-03T16:00:00Z", "date_to": SCHEDULED},
        {"date_from": "2026-12-01T16:00:00"},
        {"date_to": "invalid"},
        {"status": "unknown"},
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"offset": 2_147_483_648},
    ],
)
async def test_invalid_filters(workout_context, params):
    client, _, _, _ = workout_context
    assert (await client.get(COLLECTION, params=params)).status_code == 422


@pytest.mark.asyncio
async def test_delete_uses_existing_cascades(workout_context):
    from backend.app.models.exercise import Exercise, MeasurementType
    from backend.app.models.exercise_set import ExerciseSet
    from backend.app.models.workout_exercise import WorkoutExercise

    client, sessions, _, _ = workout_context
    workout = await create_workout(client)
    async with sessions.begin() as session:
        exercise = Exercise(
            name="Squat",
            muscle_group="legs",
            measurement_type=MeasurementType.REPS,
        )
        connected = WorkoutExercise(
            workout_id=UUID(workout["id"]), exercise=exercise, position=0
        )
        exercise_set = ExerciseSet(set_number=1, repetitions=10)
        connected.sets.append(exercise_set)
        session.add(connected)

    response = await client.delete(f"{COLLECTION}{workout['id']}")
    assert response.status_code == 204
    async with sessions() as session:
        assert await session.get(WorkoutExercise, connected.id) is None
        assert await session.get(ExerciseSet, exercise_set.id) is None
        assert await session.get(Exercise, exercise.id) is not None
