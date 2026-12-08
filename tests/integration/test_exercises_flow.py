from uuid import uuid4

import pytest
BASE = "/api"
EXERCISES = f"{BASE}/exercises/"


@pytest.mark.asyncio
async def test_exercises_catalog_and_roles(client, register_and_login, create_exercise):
    _, trainer = await register_and_login("trainer")
    _, student = await register_and_login()
    exercise = await create_exercise(trainer)
    path = EXERCISES + exercise["id"]
    payload = {
        key: exercise[key] for key in ("name", "muscle_group", "measurement_type")
    }

    assert (await client.get(path)).status_code == 401
    response = await client.get(path, headers=student)
    assert response.status_code == 200
    assert response.json() == exercise
    response = await client.get(
        EXERCISES,
        headers=trainer,
        params={
            "search": exercise["name"].upper(),
            "muscle_group": "legs",
            "measurement_type": "reps",
        },
    )
    assert response.status_code == 200
    assert response.json() == [exercise]

    response = await client.post(EXERCISES, headers=trainer, json=payload)
    assert response.status_code == 409
    response = await client.post(EXERCISES, headers=student, json=payload)
    assert response.status_code == 409
    custom = await client.post(
        EXERCISES, headers=student, json={**payload, "name": f"Custom {uuid4().hex}"}
    )
    assert custom.status_code == 201
    assert (await client.delete(path, headers=student)).status_code == 403
    response = await client.patch(path, headers=student, json={"muscle_group": "back"})
    assert response.status_code == 403
    response = await client.patch(path, headers=trainer, json={"name": " "})
    assert response.status_code == 422

    changes = {"name": f"Lunge {uuid4().hex}", "muscle_group": "full body"}
    response = await client.patch(path, headers=trainer, json=changes)
    assert response.status_code == 200
    assert response.json() == exercise | changes
    response = await client.delete(path, headers=trainer)
    assert response.status_code == 204
    assert response.content == b""
    assert (await client.get(path, headers=trainer)).status_code == 404
