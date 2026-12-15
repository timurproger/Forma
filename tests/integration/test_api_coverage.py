from uuid import uuid4

import pytest

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize(
    ("path", "payload", "field"),
    [
        (
            "/api/auth/login",
            {"email": "invalid", "password": "valid-password"},
            "email",
        ),
        ("/api/auth/refresh", {}, "refresh_token"),
        ("/api/trainer/invitations", {"student_id": "invalid"}, "student_id"),
    ],
)
async def test_invalid_request_body(client, register_and_login, path, payload, field):
    headers = None
    if path.startswith("/api/trainer/"):
        _, headers = await register_and_login("trainer")
    response = await client.post(path, headers=headers, json=payload)
    assert response.status_code == 422
    assert any(error["loc"] == ["body", field] for error in response.json()["detail"])


@pytest.mark.parametrize(
    ("path", "role"),
    [
        ("/api/trainer/invitations", "student"),
        ("/api/trainer/students", "student"),
        ("/api/users/me/invitations", "trainer"),
        ("/api/users/me/trainers", "trainer"),
    ],
)
async def test_relationship_lists_reject_wrong_role(
    client, register_and_login, path, role
):
    _, headers = await register_and_login(role)
    response = await client.get(path, headers=headers)
    assert response.status_code == 403


async def test_decline_checks_recipient_and_pending_status(client, register_and_login):
    _, trainer = await register_and_login("trainer")
    student, recipient = await register_and_login()
    _, outsider = await register_and_login()
    created = await client.post(
        "/api/trainer/invitations", headers=trainer, json={"student_id": student["id"]}
    )
    assert created.status_code == 201
    invitation_id = created.json()["id"]
    path = f"/api/users/me/invitations/{invitation_id}/decline"

    assert (await client.post(path, headers=outsider)).status_code == 404
    pending = await client.get("/api/users/me/invitations", headers=recipient)
    assert pending.status_code == 200
    assert pending.json()[0]["status"] == "PENDING"

    assert (await client.post(path, headers=recipient)).status_code == 200
    assert (await client.post(path, headers=recipient)).status_code == 409
    declined = await client.get("/api/trainer/invitations", headers=trainer)
    assert declined.status_code == 200
    assert declined.json()[0]["status"] == "DECLINED"


async def test_leave_trainer_checks_auth_role_and_existing_connection(
    client, register_and_login
):
    trainer, trainer_headers = await register_and_login("trainer")
    _, student_headers = await register_and_login()
    path = f"/api/users/me/trainers/{trainer['id']}"
    assert (await client.delete(path)).status_code == 401
    assert (await client.delete(path, headers=trainer_headers)).status_code == 403
    assert (await client.delete(path, headers=student_headers)).status_code == 404
    assert (
        await client.delete("/api/users/me/trainers/invalid", headers=student_headers)
    ).status_code == 422


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        (
            "POST",
            "/api/workouts/from-template",
            {
                "template_id": "00000000-0000-0000-0000-000000000001",
                "scheduled_at": "2027-01-15T18:00:00Z",
            },
        ),
        ("GET", "/api/workouts/00000000-0000-0000-0000-000000000001/detail", None),
        ("PATCH", "/api/users/me", {"username": "valid-username"}),
        ("DELETE", "/api/trainer/students/00000000-0000-0000-0000-000000000001", None),
    ],
)
async def test_additional_protected_routes_require_login(client, method, path, body):
    response = await client.request(method, path, json=body)
    assert response.status_code == 401


async def test_workout_detail_rejects_invalid_id(client, register_and_login):
    _, headers = await register_and_login()
    response = await client.get("/api/workouts/invalid/detail", headers=headers)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "workout_id"]


async def test_cancel_invitation_rejects_repeated_request(client, register_and_login):
    _, trainer = await register_and_login("trainer")
    student, _ = await register_and_login()
    created = await client.post(
        "/api/trainer/invitations", headers=trainer, json={"student_id": student["id"]}
    )
    assert created.status_code == 201
    path = f"/api/trainer/invitations/{created.json()['id']}"
    assert (await client.delete(path, headers=trainer)).status_code == 200
    assert (await client.delete(path, headers=trainer)).status_code == 409


async def test_missing_invitation_recipient_is_not_found(client, register_and_login):
    _, trainer = await register_and_login("trainer")
    response = await client.post(
        "/api/trainer/invitations", headers=trainer, json={"student_id": str(uuid4())}
    )
    assert response.status_code == 404


async def test_public_profile_exposes_only_public_fields_from_postgresql(
    client, register_and_login
):
    profile, _ = await register_and_login()
    response = await client.get(f"/api/users/{profile['id']}")
    assert response.status_code == 200
    assert response.json() == {
        key: profile[key] for key in ("id", "username", "role", "level")
    }
    assert (await client.get(f"/api/users/{uuid4()}")).status_code == 404
    assert (await client.get("/api/users/invalid")).status_code == 422


async def test_delete_actual_set_removes_it_from_postgresql(
    client, register_and_login, create_workout, create_exercise, add_exercise
):
    _, headers = await register_and_login()
    workout = await create_workout(headers)
    exercise = await create_exercise(headers)
    item = await add_exercise(headers, workout["id"], exercise["id"])
    path = f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets/"
    created = await client.post(
        path, headers=headers, json={"set_number": 1, "repetitions": 12}
    )
    assert created.status_code == 201

    deleted = await client.delete(path + created.json()["id"], headers=headers)
    assert deleted.status_code == 204
    remaining = await client.get(path, headers=headers)
    assert remaining.status_code == 200
    assert remaining.json() == []
