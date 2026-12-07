from uuid import uuid4

import pytest

BASE = "/api"

@pytest.mark.asyncio
async def test_user_cannot_access_another_users_workout_tree(
    client, register_and_login, create_workout, create_exercise, add_exercise
):
    _, owner = await register_and_login("trainer")
    _, stranger = await register_and_login()
    exercise = await create_exercise(owner)
    workout = await create_workout(owner)
    item = await add_exercise(owner, workout["id"], exercise["id"])
    workout_path = f"{BASE}/workouts/{workout['id']}"
    exercises = f"{workout_path}/exercises/"
    sets = f"{exercises}{item['id']}/sets/"
    response = await client.post(
        sets, headers=owner, json={"set_number": 1, "repetitions": 10}
    )
    assert response.status_code == 201
    set_id = response.json()["id"]

    attempts = (
        ("GET", workout_path, None),
        ("PATCH", workout_path, {"name": "Intrusion"}),
        ("DELETE", workout_path, None),
        ("GET", exercises, None),
        ("GET", sets, None),
        ("PATCH", sets + set_id, {"repetitions": 99}),
        ("DELETE", sets + set_id, None),
    )
    for method, path, body in attempts:
        response = await client.request(method, path, headers=stranger, json=body)
        assert response.status_code == 404, (method, path, response.text)

    sibling = await add_exercise(owner, workout["id"], exercise["id"], position=1)
    other_workout = await create_workout(owner)
    wrong_workout = (
        f"{BASE}/workouts/{other_workout['id']}/exercises/{item['id']}/sets/"
    )
    wrong_item = f"{exercises}{sibling['id']}/sets/{set_id}"
    assert (await client.get(wrong_workout, headers=owner)).status_code == 404
    assert (await client.delete(wrong_item, headers=owner)).status_code == 404
    response = await client.patch(
        sets + str(uuid4()), headers=owner, json={"repetitions": 99}
    )
    assert response.status_code == 404
    response = await client.get(sets, headers=owner)
    assert response.status_code == 200
    assert [(row["id"], row["repetitions"]) for row in response.json()] == [
        (set_id, 10)
    ]
