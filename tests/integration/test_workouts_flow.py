import pytest

WORKOUTS = "/api/v1/workouts/"


@pytest.mark.asyncio
async def test_student_workouts_crud_and_filters(
    client, register_and_login, create_workout
):
    student, headers = await register_and_login()
    workout = await create_workout(headers, scheduled_at="2027-01-15T21:00:00+03:00")
    earlier = await create_workout(headers, scheduled_at="2027-01-14T18:00:00Z")
    assert workout["user_id"] == student["id"]
    assert workout["status"] == "planned"
    assert workout["scheduled_at"] == "2027-01-15T18:00:00Z"
    path = WORKOUTS + workout["id"]

    response = await client.get(path, headers=headers)
    assert response.status_code == 200
    assert response.json() == workout
    response = await client.get(WORKOUTS, headers=headers)
    assert response.status_code == 200
    assert response.json() == [earlier, workout]

    date_range = {
        "date_from": "2027-01-15T00:00:00Z",
        "date_to": "2027-01-16T00:00:00Z",
    }
    response = await client.get(
        WORKOUTS, headers=headers, params=date_range | {"status": "planned"}
    )
    assert response.status_code == 200
    assert response.json() == [workout]
    response = await client.get(
        WORKOUTS, headers=headers, params=date_range | {"status": "completed"}
    )
    assert response.status_code == 200
    assert response.json() == []

    changes = {"name": "Upper body", "scheduled_at": "2027-01-17T10:00:00Z"}
    response = await client.patch(path, headers=headers, json=changes)
    assert response.status_code == 200
    assert response.json() == workout | changes
    response = await client.delete(path, headers=headers)
    assert response.status_code == 204
    assert (await client.get(path, headers=headers)).status_code == 404
