from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

BASE = "/api"
INSERT_ITEM = text(
    "INSERT INTO workout_exercises (id, workout_id, exercise_id, position) "
    "VALUES (:id, :workout_id, :exercise_id, :position)"
)
INSERT_SET = text(
    "INSERT INTO exercise_sets "
    "(id, workout_exercise_id, set_number, repetitions, duration_seconds, weight_kg) "
    "VALUES (:id, :item_id, :set_number, :repetitions, :duration_seconds, :weight_kg)"
)


async def assert_constraint(connection, statement, params, sqlstate):
    with pytest.raises(IntegrityError) as captured:
        async with connection.begin_nested():
            await connection.execute(statement, params)
    assert captured.value.orig.sqlstate == sqlstate


@pytest.mark.asyncio
async def test_unique_email_is_enforced_by_postgres(database, register_and_login):
    profile, _ = await register_and_login()
    await assert_constraint(
        database,
        text(
            "INSERT INTO users (id, username, email, password_hash, role, level) "
            "VALUES (:id, 'duplicate', :email, 'test', 'STUDENT', 'BEGINNER')"
        ),
        {"id": uuid4(), "email": profile["email"]},
        "23505",
    )


@pytest.mark.asyncio
async def test_unique_positions_and_set_numbers_are_enforced_by_postgres(
    client, database, register_and_login, create_workout, create_exercise, add_exercise
):
    _, headers = await register_and_login("trainer")
    workout = await create_workout(headers)
    exercise = await create_exercise(headers)
    item = await add_exercise(headers, workout["id"], exercise["id"], position=3)
    path = f"{BASE}/workouts/{workout['id']}/exercises/{item['id']}/sets/"
    assert (
        await client.post(
            path, headers=headers, json={"set_number": 2, "repetitions": 10}
        )
    ).status_code == 201

    await assert_constraint(
        database,
        INSERT_ITEM,
        {
            "id": uuid4(),
            "workout_id": UUID(workout["id"]),
            "exercise_id": UUID(exercise["id"]),
            "position": 3,
        },
        "23505",
    )
    await assert_constraint(
        database,
        INSERT_SET,
        {
            "id": uuid4(),
            "item_id": UUID(item["id"]),
            "set_number": 2,
            "repetitions": 10,
            "duration_seconds": None,
            "weight_kg": None,
        },
        "23505",
    )


@pytest.mark.asyncio
async def test_foreign_keys_are_enforced_by_postgres(
    database, register_and_login, create_workout, create_exercise
):
    _, headers = await register_and_login("trainer")
    workout = await create_workout(headers)
    exercise = await create_exercise(headers)
    await assert_constraint(
        database,
        text(
            "INSERT INTO workouts (id, user_id, name, scheduled_at, status) "
            "VALUES (:id, :user_id, 'orphan', now(), 'PLANNED')"
        ),
        {"id": uuid4(), "user_id": uuid4()},
        "23503",
    )
    item = {
        "id": uuid4(),
        "workout_id": UUID(workout["id"]),
        "exercise_id": UUID(exercise["id"]),
        "position": 0,
    }
    for field in ("workout_id", "exercise_id"):
        await assert_constraint(database, INSERT_ITEM, item | {field: uuid4()}, "23503")
    await assert_constraint(
        database,
        INSERT_SET,
        {
            "id": uuid4(),
            "item_id": uuid4(),
            "set_number": 1,
            "repetitions": 10,
            "duration_seconds": None,
            "weight_kg": None,
        },
        "23503",
    )


@pytest.mark.asyncio
async def test_set_checks_are_enforced_by_postgres(
    database, register_and_login, create_workout, create_exercise, add_exercise
):
    from decimal import Decimal

    _, headers = await register_and_login("trainer")
    workout = await create_workout(headers)
    exercise = await create_exercise(headers)
    item = await add_exercise(headers, workout["id"], exercise["id"])
    payload = {
        "id": uuid4(),
        "item_id": UUID(item["id"]),
        "set_number": 1,
        "repetitions": 10,
        "duration_seconds": None,
        "weight_kg": None,
    }

    for invalid in (
        {"repetitions": 0},
        {"duration_seconds": 0},
        {"weight_kg": Decimal("-0.01")},
        {"repetitions": None},
        {"set_number": 0},
    ):
        await assert_constraint(database, INSERT_SET, payload | invalid, "23514")


@pytest.mark.asyncio
async def test_deleting_workout_exercise_removes_its_sets_from_postgres(
    client, database, register_and_login, create_workout, create_exercise, add_exercise
):
    _, headers = await register_and_login("trainer")
    workout = await create_workout(headers)
    exercise = await create_exercise(headers)
    item = await add_exercise(headers, workout["id"], exercise["id"])
    path = f"{BASE}/workouts/{workout['id']}/exercises/{item['id']}"
    response = await client.post(
        f"{path}/sets/", headers=headers, json={"set_number": 1, "repetitions": 10}
    )
    assert response.status_code == 201
    set_id = UUID(response.json()["id"])
    query = text("SELECT id FROM exercise_sets WHERE id = :id")
    assert await database.scalar(query, {"id": set_id}) == set_id

    response = await client.delete(path, headers=headers)
    assert response.status_code == 204
    assert (await client.get(f"{path}/sets/", headers=headers)).status_code == 404
    assert await database.scalar(query, {"id": set_id}) is None
    catalog = text("SELECT id FROM exercises WHERE id = :id")
    exercise_id = UUID(exercise["id"])
    assert await database.scalar(catalog, {"id": exercise_id}) == exercise_id
