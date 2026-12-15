from uuid import UUID

import pytest
from sqlalchemy import text


pytestmark = pytest.mark.asyncio

WORKOUTS = "/api/workouts/"
DATE = "2027-01-15T18:00:00Z"


async def connect(client, trainer_headers, student, student_headers):
    invitation = await client.post(
        "/api/trainer/invitations", headers=trainer_headers, json={"student_id": student["id"]}
    )
    assert invitation.status_code == 201, invitation.text
    accepted = await client.post(
        f"/api/users/me/invitations/{invitation.json()['id']}/accept", headers=student_headers
    )
    assert accepted.status_code == 200, accepted.text


async def connected_accounts(client, register_and_login):
    _, trainer_headers = await register_and_login("trainer")
    student, student_headers = await register_and_login()
    await connect(client, trainer_headers, student, student_headers)
    return trainer_headers, student, student_headers


async def assign(client, trainer_headers, student, template_id=None):
    if template_id is None:
        endpoint = WORKOUTS
        body = {"name": "Assignment"}
    else:
        endpoint = f"{WORKOUTS}from-template"
        body = {"template_id": template_id}
    response = await client.post(
        endpoint, headers=trainer_headers,
        json=body | {"scheduled_at": DATE, "user_id": student["id"]},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def persisted_workout(database, workout_id):
    return (
        await database.execute(
            text(
                "SELECT user_id, created_by_id, template_id, name, scheduled_at, "
                "completed_at, status FROM workouts WHERE id = :id"
            ),
            {"id": UUID(workout_id)},
        )
    ).one()


async def test_trainer_reschedules_renames_and_deletes_own_assignment(
    client, register_and_login, create_exercise
):
    th, student, sh = await connected_accounts(client, register_and_login)
    exercise = await create_exercise(th)
    template = await client.post(
        "/api/workout-templates/",
        headers=th,
        json={
            "name": "Template",
            "exercises": [{"exercise_id": exercise["id"], "sets": [{"repetitions": 8}]}],
        },
    )
    assert template.status_code == 201, template.text
    template_id = template.json()["id"]
    workout = await assign(client, th, student, template_id)
    path = f"{WORKOUTS}{workout['id']}"
    next_date = "2027-01-16T18:00:00Z"

    moved = await client.patch(path, headers=th, json={"scheduled_at": next_date})
    assert moved.status_code == 200, moved.text
    assert moved.json()["scheduled_at"] == next_date
    renamed = await client.patch(path, headers=th, json={"name": "Renamed"})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["name"] == "Renamed"
    detail = await client.get(f"{path}/detail", headers=sh)
    assert detail.status_code == 200, detail.text
    assert detail.json()["name"] == "Renamed"
    assert detail.json()["scheduled_at"] == next_date

    assert (await client.get(path, headers=th)).status_code == 404
    assert (await client.post(f"{path}/complete", headers=th)).status_code == 404
    deleted = await client.delete(path, headers=th)
    assert deleted.status_code == 204, deleted.text
    assert deleted.content == b""
    assert (await client.get(path, headers=sh)).status_code == 404
    listing = await client.get(WORKOUTS, headers=sh)
    assert listing.status_code == 200, listing.text
    assert listing.json() == []
    source = await client.get(f"/api/workout-templates/{template_id}", headers=th)
    assert source.status_code == 200, source.text
    assert source.json()["name"] == "Template"


@pytest.mark.parametrize("case", ["student-owned", "other-trainer", "disconnected", "outsider"])
async def test_non_creator_or_disconnected_trainer_cannot_change_workout(
    client, database, register_and_login, create_workout, case
):
    th, student, sh = await connected_accounts(client, register_and_login)
    if case == "student-owned":
        workout = await create_workout(sh)
    else:
        workout = await assign(client, th, student)
        if case in {"other-trainer", "outsider"}:
            _, th = await register_and_login("trainer")
            if case == "other-trainer":
                await connect(client, th, student, sh)
        else:
            removed = await client.delete(f"/api/trainer/students/{student['id']}", headers=th)
            assert removed.status_code == 204, removed.text
    path = f"{WORKOUTS}{workout['id']}"
    before = await persisted_workout(database, workout["id"])

    patch = await client.patch(path, headers=th, json={"name": "Forbidden"})
    deleted = await client.delete(path, headers=th)

    assert patch.status_code == deleted.status_code == 404
    assert patch.json() == deleted.json() == {"detail": "Workout not found"}
    assert await persisted_workout(database, workout["id"]) == before


@pytest.mark.parametrize("status", ["completed", "cancelled"])
async def test_trainer_cannot_manage_closed_assignment(client, database, register_and_login, status):
    th, student, sh = await connected_accounts(client, register_and_login)
    workout = await assign(client, th, student)
    path = f"{WORKOUTS}{workout['id']}"
    if status == "completed":
        closed = await client.post(f"{path}/complete", headers=sh)
    else:
        closed = await client.patch(path, headers=sh, json={"status": "cancelled"})
    assert closed.status_code == 200, closed.text
    before = await persisted_workout(database, workout["id"])

    patch = await client.patch(path, headers=th, json={"scheduled_at": "2027-01-16T18:00:00Z"})
    deleted = await client.delete(path, headers=th)

    assert patch.status_code == deleted.status_code == 409
    assert await persisted_workout(database, workout["id"]) == before


async def test_trainer_patch_rejects_protected_fields(client, database, register_and_login):
    th, student, _ = await connected_accounts(client, register_and_login)
    workout = await assign(client, th, student)
    path = f"{WORKOUTS}{workout['id']}"
    before = await persisted_workout(database, workout["id"])
    for fields in [
        {"status": "planned"},
        {"status": "cancelled"},
        {"status": "completed"},
        {"user_id": student["id"]},
        {"created_by_id": student["id"]},
        {"template_id": None},
        {"completed_at": DATE},
    ]:
        response = await client.patch(path, headers=th, json={"name": "Forbidden"} | fields)
        assert response.status_code == 422, response.text
        assert await persisted_workout(database, workout["id"]) == before


async def test_owner_retains_update_cancel_and_delete_permissions(
    client, register_and_login, create_workout
):
    _, headers = await register_and_login()
    workout = await create_workout(headers)
    path = f"{WORKOUTS}{workout['id']}"

    cancelled = await client.patch(path, headers=headers, json={"status": "cancelled"})
    assert cancelled.status_code == 200, cancelled.text
    renamed = await client.patch(path, headers=headers, json={"name": "Owner edit"})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["name"] == "Owner edit"
    deleted = await client.delete(path, headers=headers)
    assert deleted.status_code == 204, deleted.text
