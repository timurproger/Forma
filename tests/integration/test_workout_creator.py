from uuid import UUID

import pytest
from sqlalchemy import text


pytestmark = pytest.mark.asyncio

WORKOUTS = "/api/workouts/"
SCHEDULED_AT = "2027-01-15T18:00:00Z"


async def read_creator(database, workout_id):
    return (
        await database.execute(
            text("SELECT created_by_id FROM workouts WHERE id = :id"),
            {"id": UUID(workout_id)},
        )
    ).scalar_one()


async def clear_creator(database, workout_id):
    await database.execute(
        text("UPDATE workouts SET created_by_id = NULL WHERE id = :id"),
        {"id": UUID(workout_id)},
    )


async def template_id(client, headers, create_exercise):
    exercise = await create_exercise(headers)
    response = await client.post(
        "/api/workout-templates/",
        headers=headers,
        json={
            "name": "Creator test template",
            "exercises": [
                {"exercise_id": exercise["id"], "sets": [{"repetitions": 10}]},
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def test_create_workout_persists_authenticated_creator(
    client, database, register_and_login, create_workout
):
    user, headers = await register_and_login()
    workout = await create_workout(headers)

    assert await read_creator(database, workout["id"]) == UUID(user["id"])
    response = await client.get(f"{WORKOUTS}{workout['id']}", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["id"] == workout["id"]
    assert await read_creator(database, workout["id"]) == UUID(user["id"])


async def test_create_from_template_persists_authenticated_creator(
    client, database, register_and_login, create_exercise
):
    user, headers = await register_and_login("trainer")
    source_id = await template_id(client, headers, create_exercise)

    response = await client.post(
        f"{WORKOUTS}from-template",
        headers=headers,
        json={"template_id": source_id, "scheduled_at": SCHEDULED_AT},
    )

    assert response.status_code == 201, response.text
    assert await read_creator(database, response.json()["id"]) == UUID(user["id"])


async def test_legacy_workout_with_null_creator_can_be_read(
    client, database, register_and_login, create_workout
):
    _, headers = await register_and_login()
    workout = await create_workout(headers)
    await clear_creator(database, workout["id"])

    response = await client.get(f"{WORKOUTS}{workout['id']}", headers=headers)

    assert response.status_code == 200, response.text
    assert response.json() == workout
    assert await read_creator(database, workout["id"]) is None


@pytest.mark.parametrize("legacy", [False, True], ids=["known-creator", "null-creator"])
async def test_workout_detail_returns_creator(
    client, database, register_and_login, create_workout, legacy
):
    user, headers = await register_and_login()
    workout = await create_workout(headers)
    if legacy:
        await clear_creator(database, workout["id"])

    response = await client.get(f"{WORKOUTS}{workout['id']}/detail", headers=headers)

    assert response.status_code == 200, response.text
    assert response.json()["created_by_id"] == (None if legacy else user["id"])


async def test_client_cannot_override_workout_creator(
    client, database, register_and_login, create_workout, create_exercise
):
    user, headers = await register_and_login("trainer")
    other, _ = await register_and_login()
    workout = await create_workout(headers)
    source_id = await template_id(client, headers, create_exercise)

    for method, url, fields in [
        ("POST", WORKOUTS, {"name": "Spoofed creator", "scheduled_at": SCHEDULED_AT}),
        (
            "POST",
            f"{WORKOUTS}from-template",
            {"template_id": source_id, "scheduled_at": SCHEDULED_AT},
        ),
        ("PATCH", f"{WORKOUTS}{workout['id']}", {"name": "Spoofed creator"}),
    ]:
        response = await client.request(
            method, url, headers=headers, json=fields | {"created_by_id": other["id"]}
        )
        assert response.status_code == 422, response.text
        assert any(
            error["loc"] == ["body", "created_by_id"] and error["type"] == "extra_forbidden"
            for error in response.json()["detail"]
        )

    assert await read_creator(database, workout["id"]) == UUID(user["id"])
