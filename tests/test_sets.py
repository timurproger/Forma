from decimal import Decimal
from uuid import UUID, uuid4

import pytest
import test_workout_exercises
import test_workouts

item_context = test_workout_exercises.item_context
workout_context = test_workouts.workout_context

SET = {"set_number": 1, "repetitions": 12}


def sets_url(workout_id, item_id):
    return f"{test_workout_exercises.exercises_url(workout_id)}{item_id}/sets/"


async def add_set(client, url, **fields):
    response = await client.post(url, json=SET | fields)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_set_crud_decimal_and_partial_updates(item_context):
    from backend.app.models.exercise_set import ExerciseSet

    client, sessions, _, workout_id, exercise_id = item_context
    item = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    url = sets_url(workout_id, item["id"])
    second = await add_set(client, url, set_number=2, weight_kg="12.35")
    first = await add_set(client, url)
    assert (await client.get(url)).json() == [first, second]
    assert second == {
        "id": second["id"],
        "workout_exercise_id": item["id"],
        "set_number": 2,
        "repetitions": 12,
        "duration_seconds": None,
        "weight_kg": "12.35",
    }
    async with sessions() as session:
        row = await session.get(ExerciseSet, UUID(second["id"]))
        assert row.weight_kg == Decimal("12.35")

    path = url + second["id"]
    updated = await client.patch(path, json={"duration_seconds": 30})
    assert updated.status_code == 200
    assert updated.json() == second | {"duration_seconds": 30}
    updated = await client.patch(
        path, json={"repetitions": None, "weight_kg": None, "set_number": 3}
    )
    assert updated.status_code == 200
    expected = second | {
        "repetitions": None,
        "duration_seconds": 30,
        "weight_kg": None,
        "set_number": 3,
    }
    assert updated.json() == expected
    assert (await client.get(url)).json() == [first, expected]
    assert (
        await client.patch(path, json={"duration_seconds": None})
    ).status_code == 422
    assert (await client.get(url)).json() == [first, expected]
    assert (await client.delete(path)).status_code == 204
    assert (await client.delete(path)).status_code == 404
    assert (await client.get(url)).json() == [first]


@pytest.mark.asyncio
async def test_set_number_unique_per_item(item_context):
    client, _, _, workout_id, exercise_id = item_context
    first = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    second = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    url = sets_url(workout_id, first["id"])
    await add_set(client, url)
    another = await add_set(client, url, set_number=2)
    duplicate = await client.post(url, json=SET)
    assert duplicate.status_code == 409
    assert (
        duplicate.json()["detail"]
        == "Set number already exists for this workout exercise"
    )
    assert (
        await client.patch(url + another["id"], json={"set_number": 1})
    ).status_code == 409
    assert await add_set(client, sets_url(workout_id, second["id"]))


@pytest.mark.asyncio
async def test_set_input_validation(item_context):
    client, _, _, workout_id, exercise_id = item_context
    item = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    url = sets_url(workout_id, item["id"])
    for fields in (
        {"set_number": 0},
        {"set_number": 2_147_483_648},
        {"repetitions": -1},
        {"repetitions": "10"},
        {"duration_seconds": 0},
        {"weight_kg": "-0.01"},
        {"weight_kg": "0.001"},
        {"weight_kg": "100000.00"},
        {"weight_kg": "NaN"},
        {"repetitions": None, "duration_seconds": None},
        {"user_id": str(uuid4())},
    ):
        assert (await client.post(url, json=SET | fields)).status_code == 422
    time_set = await add_set(client, url, repetitions=None, duration_seconds=40)
    path = url + time_set["id"]
    assert (await client.patch(path, json={"set_number": None})).status_code == 422
    assert (await client.patch(path, json={"duration_seconds": -1})).status_code == 422
    assert (
        await client.patch(path, json={"workout_exercise_id": item["id"]})
    ).status_code == 422
    assert (await client.delete(url + "bad-uuid")).status_code == 422


@pytest.mark.asyncio
async def test_sets_enforce_entire_parent_chain(item_context):
    client, _, other, workout_id, exercise_id = item_context
    item = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    sibling = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    url = sets_url(workout_id, item["id"])
    exercise_set = await add_set(client, url)
    path = url + exercise_set["id"]

    for method, target, payload in (
        ("GET", url, None),
        ("POST", url, SET),
        ("PATCH", path, {"repetitions": 10}),
        ("DELETE", path, None),
    ):
        response = await client.request(method, target, headers=other, json=payload)
        assert response.status_code == 404

    another = await test_workouts.create_workout(client)
    wrong_workout = sets_url(another["id"], item["id"])
    assert (await client.get(wrong_workout)).status_code == 404
    assert (await client.post(wrong_workout, json=SET)).status_code == 404
    wrong_item = sets_url(workout_id, sibling["id"]) + exercise_set["id"]
    assert (await client.patch(wrong_item, json={})).status_code == 404
    assert (await client.delete(wrong_item)).status_code == 404

    other_workout = await test_workouts.create_workout(client, headers=other)
    other_item = await test_workout_exercises.add_exercise(
        client, other_workout["id"], exercise_id, headers=other
    )
    mixed = sets_url(workout_id, other_item["id"])
    assert (await client.get(mixed)).status_code == 404
    assert (await client.delete(mixed + exercise_set["id"])).status_code == 404
    assert (await client.get(url)).json() == [exercise_set]


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["completed", "cancelled"])
async def test_sets_cannot_change_when_workout_is_closed(item_context, status):
    client, _, _, workout_id, exercise_id = item_context
    item = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    url = sets_url(workout_id, item["id"])
    exercise_set = await add_set(client, url)
    path = url + exercise_set["id"]
    workout_path = test_workouts.COLLECTION + workout_id
    if status == "completed":
        response = await client.post(f"{workout_path}/complete")
    else:
        response = await client.patch(workout_path, json={"status": "cancelled"})
    assert response.status_code == 200

    assert (await client.get(url)).json() == [exercise_set]
    assert (await client.post(url, json=SET | {"set_number": 2})).status_code == 409
    assert (await client.patch(path, json={"repetitions": 10})).status_code == 409
    assert (await client.delete(path)).status_code == 409


@pytest.mark.asyncio
async def test_sets_require_jwt(item_context):
    client, _, _, workout_id, exercise_id = item_context
    item = await test_workout_exercises.add_exercise(client, workout_id, exercise_id)
    url = sets_url(workout_id, item["id"])
    exercise_set = await add_set(client, url)
    path = url + exercise_set["id"]
    client.headers.clear()
    assert (await client.get(url)).status_code == 401
    assert (await client.post(url, json=SET)).status_code == 401
    assert (await client.patch(path, json={})).status_code == 401
    assert (await client.delete(path)).status_code == 401
