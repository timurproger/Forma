from uuid import uuid4

import pytest


pytestmark = pytest.mark.asyncio

WORKOUTS = "/api/workouts/"
STUDENTS = "/api/trainer/students"
DATE = "2027-01-15T18:00:00Z"


async def connected_accounts(client, register_and_login):
    trainer, trainer_headers = await register_and_login("trainer")
    student, student_headers = await register_and_login()
    invitation = await client.post(
        "/api/trainer/invitations",
        headers=trainer_headers,
        json={"student_id": student["id"]},
    )
    assert invitation.status_code == 201, invitation.text
    accepted = await client.post(
        f"/api/users/me/invitations/{invitation.json()['id']}/accept",
        headers=student_headers,
    )
    assert accepted.status_code == 200, accepted.text
    return trainer, trainer_headers, student, student_headers


async def test_connected_trainer_sees_only_plans_from_all_creators(
    client, register_and_login, create_workout, create_exercise
):
    trainer, th, student, sh = await connected_accounts(client, register_and_login)
    own = await create_workout(sh, name="Own plan", scheduled_at=DATE)
    completed = await create_workout(sh, name="Completed", scheduled_at=DATE)
    cancelled = await create_workout(sh, name="Cancelled", scheduled_at=DATE)
    response = await client.post(f"{WORKOUTS}{completed['id']}/complete", headers=sh)
    assert response.status_code == 200, response.text
    response = await client.patch(
        f"{WORKOUTS}{cancelled['id']}", headers=sh, json={"status": "cancelled"}
    )
    assert response.status_code == 200, response.text

    first = await create_exercise(th)
    second = await create_exercise(th)
    template = await client.post(
        "/api/workout-templates/",
        headers=th,
        json={
            "name": "Assigned plan",
            "exercises": [
                {"exercise_id": first["id"], "sets": [{"repetitions": 12}, {"repetitions": 8, "weight_kg": 20}]},
                {"exercise_id": second["id"], "sets": [{"duration_seconds": 30}]},
            ],
        },
    )
    assert template.status_code == 201, template.text
    assigned = await client.post(
        f"{WORKOUTS}from-template",
        headers=th,
        json={"template_id": template.json()["id"], "scheduled_at": DATE, "user_id": student["id"]},
    )
    assert assigned.status_code == 201, assigned.text
    path = f"{WORKOUTS}{assigned.json()['id']}"
    detail = await client.get(f"{path}/detail", headers=sh)
    assert detail.status_code == 200, detail.text
    exercise_id = detail.json()["exercises"][0]["id"]
    actual = await client.post(
        f"{path}/exercises/{exercise_id}/sets/",
        headers=sh,
        json={"set_number": 1, "repetitions": 99, "weight_kg": "45.50"},
    )
    assert actual.status_code == 201, actual.text

    response = await client.get(f"{STUDENTS}/{student['id']}/workouts", headers=th)

    assert response.status_code == 200, response.text
    rows = response.json()
    assert [row["id"] for row in rows] == sorted([own["id"], assigned.json()["id"]])
    by_id = {row["id"]: row for row in rows}
    assert by_id[own["id"]]["created_by_id"] == student["id"]
    plan = by_id[assigned.json()["id"]]
    assert set(plan) == {
        "id", "user_id", "created_by_id", "template_id", "name",
        "scheduled_at", "status", "exercises",
    }
    assert plan["created_by_id"] == trainer["id"]
    assert plan["user_id"] == student["id"]
    assert plan["template_id"] == template.json()["id"]
    assert plan["status"] == "planned"
    exercises = plan["exercises"]
    assert [(item["position"], item["exercise_id"]) for item in exercises] == [
        (0, first["id"]), (1, second["id"]),
    ]
    for item in exercises:
        assert set(item) == {"id", "exercise_id", "position", "notes", "planned_sets"}
    assert [(row["set_number"], row["repetitions"], row["weight_kg"])
            for row in exercises[0]["planned_sets"]] == [(1, 12, None), (2, 8, "20.00")]
    assert exercises[1]["planned_sets"][0]["duration_seconds"] == 30


async def test_workout_plan_date_filters_are_inclusive(
    client, register_and_login, create_workout
):
    _, th, student, sh = await connected_accounts(client, register_and_login)
    dates = ["2027-01-14T18:00:00Z", DATE, "2027-01-16T18:00:00Z"]
    late, middle, early = [
        await create_workout(sh, scheduled_at=date) for date in reversed(dates)
    ]
    path = f"{STUDENTS}/{student['id']}/workouts"
    for params, expected in [
        ({}, [early, middle, late]),
        ({"date_from": DATE}, [middle, late]),
        ({"date_to": DATE}, [early, middle]),
        ({"date_from": "2027-01-15T21:00:00+03:00", "date_to": DATE}, [middle]),
    ]:
        response = await client.get(path, headers=th, params=params)
        assert response.status_code == 200, response.text
        assert [row["id"] for row in response.json()] == [row["id"] for row in expected]

    for params in [
        {"date_from": dates[-1], "date_to": dates[0]},
        {"date_from": "2027-01-15T18:00:00"},
    ]:
        response = await client.get(path, headers=th, params=params)
        assert response.status_code == 422, response.text


async def test_workout_plan_access_requires_role_and_current_connection(
    client, register_and_login
):
    trainer, th, student, sh = await connected_accounts(client, register_and_login)
    _, outsider = await register_and_login("trainer")
    path = f"{STUDENTS}/{student['id']}/workouts"

    for headers, expected in [({}, 401), (sh, 403), (outsider, 404)]:
        response = await client.get(path, headers=headers)
        assert response.status_code == expected, response.text
    for target in [trainer["id"], str(uuid4())]:
        response = await client.get(f"{STUDENTS}/{target}/workouts", headers=th)
        assert response.status_code == 404, response.text

    response = await client.get(path, headers=th)
    assert response.status_code == 200, response.text
    assert response.json() == []
    removed = await client.delete(f"{STUDENTS}/{student['id']}", headers=th)
    assert removed.status_code == 204, removed.text
    response = await client.get(path, headers=th)
    assert response.status_code == 404, response.text
