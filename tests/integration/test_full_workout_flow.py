from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import text

BASE = "/api"

@pytest.mark.asyncio
async def test_full_workout_flow(
    client, database, register_and_login, create_workout, create_exercise, add_exercise
):
    _, trainer = await register_and_login("trainer")
    exercise = await create_exercise(trainer)
    _, student = await register_and_login()
    workout = await create_workout(student)
    workout_path = f"{BASE}/workouts/{workout['id']}"
    item = await add_exercise(student, workout["id"], exercise["id"])
    sets_path = f"{workout_path}/exercises/{item['id']}/sets/"

    created = []
    for number, reps, weight in [(1, 10, "12.35"), (2, 8, "19.99")]:
        response = await client.post(
            sets_path,
            headers=student,
            json={"set_number": number, "repetitions": reps, "weight_kg": weight},
        )
        assert response.status_code == 201, response.text
        row = response.json()
        assert row["set_number"] == number
        assert row["repetitions"] == reps
        assert row["weight_kg"] == weight
        created.append(row)

    response = await client.get(sets_path, headers=student)
    assert response.status_code == 200
    assert response.json() == created

    set_path = sets_path + created[0]["id"]
    response = await client.patch(
        set_path, headers=student, json={"weight_kg": "12.37"}
    )
    assert response.status_code == 200
    created[0] = created[0] | {"weight_kg": "12.37"}
    assert response.json() == created[0]

    response = await client.get(f"{workout_path}/exercises/", headers=student)
    assert response.status_code == 200
    assert response.json() == [item]

    response = await client.post(f"{workout_path}/complete", headers=student)
    assert response.status_code == 200
    completed = response.json()
    assert completed["status"] == "completed"
    assert completed["completed_at"]
    repeated = await client.post(f"{workout_path}/complete", headers=student)
    assert repeated.status_code == 200
    assert repeated.json() == completed
    blocked = await client.patch(set_path, headers=student, json={"weight_kg": "99.99"})
    assert blocked.status_code == 409

    stored = (
        await database.execute(
            text(
                "SELECT set_number, repetitions, weight_kg FROM exercise_sets "
                "WHERE workout_exercise_id = :id ORDER BY set_number"
            ),
            {"id": UUID(item["id"])},
        )
    ).all()
    assert all(isinstance(row.weight_kg, Decimal) for row in stored)
    assert stored == [(1, 10, Decimal("12.37")), (2, 8, Decimal("19.99"))]
    completed_at = await database.scalar(
        text("SELECT completed_at FROM workouts WHERE id = :id"),
        {"id": UUID(workout["id"])},
    )
    from datetime import datetime

    assert completed_at == datetime.fromisoformat(completed["completed_at"])
