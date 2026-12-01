from uuid import UUID, uuid4

import pytest
import pytest_asyncio
import test_workouts

workout_context = test_workouts.workout_context


@pytest_asyncio.fixture
async def item_context(workout_context):
    from backend.app.models.exercise import Exercise, MeasurementType

    client, sessions, _, other = workout_context
    async with sessions.begin() as session:
        exercise = Exercise(
            name="Squat",
            muscle_group="legs",
            measurement_type=MeasurementType.REPS,
        )
        session.add(exercise)
    workout = await test_workouts.create_workout(client)
    return client, sessions, other, workout["id"], str(exercise.id)


def exercises_url(workout_id):
    return f"{test_workouts.COLLECTION}{workout_id}/exercises/"


async def add_exercise(client, workout_id, exercise_id, *, headers=None, **fields):
    response = await client.post(
        exercises_url(workout_id),
        headers=headers,
        json={"exercise_id": exercise_id, **fields},
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_exercise_order_positions_and_notes(item_context):
    client, _, _, workout_id, exercise_id = item_context
    url = exercises_url(workout_id)
    first = await add_exercise(client, workout_id, exercise_id, notes="Warm up")
    last = await add_exercise(client, workout_id, exercise_id, position=5)
    appended = await add_exercise(client, workout_id, exercise_id)
    assert first == {
        "id": first["id"],
        "workout_id": workout_id,
        "exercise_id": exercise_id,
        "position": 0,
        "notes": "Warm up",
    }
    assert appended["position"] == 6
    assert (await client.get(url)).json() == [first, last, appended]

    duplicate = await client.post(url, json={"exercise_id": exercise_id, "position": 5})
    assert duplicate.status_code == 409
    assert (
        duplicate.json()["detail"] == "Exercise position already exists in this workout"
    )

    path = url + first["id"]
    assert (await client.patch(path, json={"position": 5})).status_code == 409
    updated = await client.patch(path, json={"position": 7, "notes": None})
    assert updated.status_code == 200
    assert updated.json() == first | {"position": 7, "notes": None}
    assert (await client.get(url)).json() == [last, appended, updated.json()]


@pytest.mark.asyncio
async def test_append_at_maximum_position(item_context):
    client, _, _, workout_id, exercise_id = item_context
    await add_exercise(client, workout_id, exercise_id, position=2_147_483_647)
    response = await client.post(
        exercises_url(workout_id), json={"exercise_id": exercise_id}
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_deleting_item_cascades_to_its_sets(item_context):
    from backend.app.models.exercise import Exercise
    from backend.app.models.exercise_set import ExerciseSet

    client, sessions, _, workout_id, exercise_id = item_context
    item = await add_exercise(client, workout_id, exercise_id)
    path = exercises_url(workout_id) + item["id"]
    response = await client.post(
        f"{path}/sets/", json={"set_number": 1, "repetitions": 10}
    )
    assert response.status_code == 201
    set_id = UUID(response.json()["id"])
    deleted = await client.delete(path)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert (await client.get(exercises_url(workout_id))).json() == []
    assert (await client.get(f"{path}/sets/")).status_code == 404

    async with sessions() as session:
        assert await session.get(ExerciseSet, set_id) is None
        assert await session.get(Exercise, UUID(exercise_id)) is not None


@pytest.mark.asyncio
async def test_exercise_ids_and_ownership(item_context):
    client, _, other, workout_id, exercise_id = item_context
    url = exercises_url(workout_id)
    assert (
        await client.post(url, json={"exercise_id": str(uuid4())})
    ).status_code == 404
    item = await add_exercise(client, workout_id, exercise_id)
    path = url + item["id"]

    for method, target, payload in (
        ("GET", url, None),
        ("POST", url, {"exercise_id": exercise_id}),
        ("PATCH", path, {"notes": "changed"}),
        ("DELETE", path, None),
    ):
        response = await client.request(method, target, headers=other, json=payload)
        assert response.status_code == 404

    another = await test_workouts.create_workout(client)
    another_url = exercises_url(another["id"])
    assert (await client.get(another_url)).json() == []
    assert (await client.patch(another_url + item["id"], json={})).status_code == 404
    assert (await client.delete(another_url + item["id"])).status_code == 404
    assert (await client.get(exercises_url(uuid4()))).status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["completed", "cancelled"])
async def test_closed_workouts_disallow_item_writes(item_context, status):
    client, _, _, workout_id, exercise_id = item_context
    url = exercises_url(workout_id)
    item = await add_exercise(client, workout_id, exercise_id)
    workout_path = test_workouts.COLLECTION + workout_id
    if status == "completed":
        closed = await client.post(f"{workout_path}/complete")
    else:
        closed = await client.patch(workout_path, json={"status": "cancelled"})
    assert closed.status_code == 200
    assert (await client.get(url)).json() == [item]
    path = url + item["id"]
    assert (
        await client.post(url, json={"exercise_id": exercise_id})
    ).status_code == 409
    assert (await client.patch(path, json={"notes": None})).status_code == 409
    assert (await client.delete(path)).status_code == 409


@pytest.mark.asyncio
async def test_exercises_request_validation(item_context):
    client, _, _, workout_id, exercise_id = item_context
    url = exercises_url(workout_id)
    for payload in (
        {"exercise_id": "invalid"},
        {"exercise_id": exercise_id, "position": -1},
        {"exercise_id": exercise_id, "user_id": str(uuid4())},
    ):
        assert (await client.post(url, json=payload)).status_code == 422
    item = await add_exercise(client, workout_id, exercise_id)
    path = url + item["id"]
    assert (await client.patch(path, json={"position": None})).status_code == 422
    assert (
        await client.patch(path, json={"exercise_id": exercise_id})
    ).status_code == 422
    assert (await client.delete(url + "bad-uuid")).status_code == 422


@pytest.mark.asyncio
async def test_exercises_require_jwt(item_context):
    client, _, _, workout_id, exercise_id = item_context
    url = exercises_url(workout_id)
    item = await add_exercise(client, workout_id, exercise_id)
    path = url + item["id"]
    client.headers.clear()
    assert (await client.get(url)).status_code == 401
    assert (
        await client.post(url, json={"exercise_id": exercise_id})
    ).status_code == 401
    assert (await client.patch(path, json={})).status_code == 401
    assert (await client.delete(path)).status_code == 401
