
import pytest


pytestmark = pytest.mark.asyncio

BASE = "/api"


async def create_accounts(register_and_login):
    trainer, trainer_headers = await register_and_login("trainer")
    student, student_headers = await register_and_login("student")
    return trainer, trainer_headers, student, student_headers


async def send_invitation(client, trainer_headers, student_id):
    return await client.post(
        f"{BASE}/trainer/invitations",
        headers=trainer_headers,
        json={"student_id": student_id},
    )


async def test_find_user_by_username(client, register_and_login):
    student, headers = await register_and_login("student")

    response = await client.get(
        f"{BASE}/users/by-username/{student['username']}",
        headers=headers,
    )

    assert response.status_code == 200, response.text
    assert response.json()["id"] == student["id"]
    assert response.json()["username"] == student["username"]
    assert "email" not in response.json()
    assert "password_hash" not in response.json()

    missing = await client.get(
        f"{BASE}/users/by-username/unknown-{student['id']}",
        headers=headers,
    )
    assert missing.status_code == 404


async def test_full_invitation_flow(client, register_and_login):
    trainer, th, student, sh = await create_accounts(
        register_and_login
    )

    # Тренер отправляет приглашение
    response = await send_invitation(client, th, student["id"])
    assert response.status_code == 201, response.text

    invitation = response.json()
    invitation_id = invitation["id"]

    assert invitation["trainer_id"] == trainer["id"]
    assert invitation["student_id"] == student["id"]
    assert invitation["status"].upper() == "PENDING"

    # Тренер видит исходящее приглашение
    response = await client.get(
        f"{BASE}/trainer/invitations",
        headers=th,
    )
    assert response.status_code == 200, response.text
    assert any(
        item["id"] == invitation_id
        for item in response.json()
    )

    # Ученик видит входящее приглашение
    response = await client.get(
        f"{BASE}/users/me/invitations",
        headers=sh,
    )
    assert response.status_code == 200, response.text
    assert any(
        item["id"] == invitation_id
        for item in response.json()
    )

    # Ученик принимает приглашение
    response = await client.post(
        f"{BASE}/users/me/invitations/{invitation_id}/accept",
        headers=sh,
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"].upper() == "ACCEPTED"

    # Ученик видит своего тренера
    response = await client.get(
        f"{BASE}/users/me/trainers",
        headers=sh,
    )
    assert response.status_code == 200, response.text
    assert any(
        item["user"]["id"] == trainer["id"]
        for item in response.json()
    )

    # Тренер видит ученика
    response = await client.get(
        f"{BASE}/trainer/students",
        headers=th,
    )
    assert response.status_code == 200, response.text
    assert any(
        item["user"]["id"] == student["id"]
        for item in response.json()
    )

    # Нельзя принять дважды
    response = await client.post(
        f"{BASE}/users/me/invitations/{invitation_id}/accept",
        headers=sh,
    )
    assert response.status_code == 409


async def test_decline_invitation(client, register_and_login):
    trainer, th, student, sh = await create_accounts(
        register_and_login
    )

    response = await send_invitation(client, th, student["id"])
    assert response.status_code == 201, response.text
    invitation_id = response.json()["id"]

    response = await client.post(
        f"{BASE}/users/me/invitations/{invitation_id}/decline",
        headers=sh,
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"].upper() == "DECLINED"

    trainers = await client.get(
        f"{BASE}/users/me/trainers",
        headers=sh,
    )
    assert trainers.status_code == 200
    assert not any(
        item["user"]["id"] == trainer["id"]
        for item in trainers.json()
    )


async def test_cancel_invitation(client, register_and_login):
    _, th, student, sh = await create_accounts(
        register_and_login
    )

    response = await send_invitation(client, th, student["id"])
    assert response.status_code == 201, response.text
    invitation_id = response.json()["id"]

    response = await client.delete(
        f"{BASE}/trainer/invitations/{invitation_id}",
        headers=th,
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"].upper() == "CANCELLED"

    # Отменённое приглашение нельзя принять
    response = await client.post(
        f"{BASE}/users/me/invitations/{invitation_id}/accept",
        headers=sh,
    )
    assert response.status_code == 409


async def test_student_cannot_send_invitation(
    client, register_and_login
):
    student_1, headers = await register_and_login("student")
    student_2, _ = await register_and_login("student")

    response = await send_invitation(
        client, headers, student_2["id"]
    )

    assert response.status_code == 403, response.text


async def test_duplicate_invitation(client, register_and_login):
    _, th, student, _ = await create_accounts(
        register_and_login
    )

    first = await send_invitation(client, th, student["id"])
    assert first.status_code == 201, first.text

    second = await send_invitation(client, th, student["id"])
    assert second.status_code == 409, second.text


async def test_foreign_student_cannot_accept(
    client, register_and_login
):
    _, th, student, _ = await create_accounts(
        register_and_login
    )
    _, other_headers = await register_and_login("student")

    response = await send_invitation(client, th, student["id"])
    assert response.status_code == 201, response.text
    invitation_id = response.json()["id"]

    response = await client.post(
        f"{BASE}/users/me/invitations/{invitation_id}/accept",
        headers=other_headers,
    )

    assert response.status_code == 404, response.text


async def test_foreign_trainer_cannot_cancel(
    client, register_and_login
):
    _, th, student, _ = await create_accounts(
        register_and_login
    )
    _, other_trainer_headers = await register_and_login("trainer")

    response = await send_invitation(client, th, student["id"])
    assert response.status_code == 201, response.text
    invitation_id = response.json()["id"]

    response = await client.delete(
        f"{BASE}/trainer/invitations/{invitation_id}",
        headers=other_trainer_headers,
    )

    assert response.status_code == 404, response.text


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("GET", "/users/by-username/someone", None),
        ("GET", "/trainer/invitations", None),
        ("POST", "/trainer/invitations", {"student_id": "invalid"}),
        ("GET", "/users/me/invitations", None),
        ("GET", "/users/me/trainers", None),
        ("GET", "/trainer/students", None),
        ("DELETE", "/trainer/invitations/00000000-0000-0000-0000-000000000001", None),
        ("POST", "/users/me/invitations/00000000-0000-0000-0000-000000000001/accept", None),
        ("POST", "/users/me/invitations/00000000-0000-0000-0000-000000000001/decline", None),
    ],
)
async def test_trainer_endpoints_require_jwt(
    client, method, path, payload
):
    response = await client.request(
        method,
        BASE + path,
        json=payload,
    )

    assert response.status_code == 401, response.text


async def test_trainer_removes_student(client, register_and_login):
    trainer, th, student, sh = await create_accounts(register_and_login)

    invitation = await send_invitation(client, th, student["id"])
    assert invitation.status_code == 201

    accepted = await client.post(
        f"{BASE}/users/me/invitations/{invitation.json()['id']}/accept",
        headers=sh,
    )
    assert accepted.status_code == 200

    response = await client.delete(
        f"{BASE}/trainer/students/{student['id']}",
        headers=th,
    )
    assert response.status_code == 204
    assert response.content == b""

    students = await client.get(f"{BASE}/trainer/students", headers=th)
    assert students.status_code == 200
    assert students.json() == []

    trainers = await client.get(f"{BASE}/users/me/trainers", headers=sh)
    assert trainers.status_code == 200
    assert trainers.json() == []

    response = await client.delete(
        f"{BASE}/trainer/students/{student['id']}",
        headers=th,
    )
    assert response.status_code == 404


async def test_student_leaves_trainer(client, register_and_login):
    trainer, th, student, sh = await create_accounts(register_and_login)

    invitation = await send_invitation(client, th, student["id"])
    assert invitation.status_code == 201

    accepted = await client.post(
        f"{BASE}/users/me/invitations/{invitation.json()['id']}/accept",
        headers=sh,
    )
    assert accepted.status_code == 200

    response = await client.delete(
        f"{BASE}/users/me/trainers/{trainer['id']}",
        headers=sh,
    )
    assert response.status_code == 204
    assert response.content == b""

    trainers = await client.get(f"{BASE}/users/me/trainers", headers=sh)
    assert trainers.status_code == 200
    assert trainers.json() == []

    students = await client.get(f"{BASE}/trainer/students", headers=th)
    assert students.status_code == 200
    assert students.json() == []


async def test_cannot_remove_another_trainers_student(
    client, register_and_login
):
    trainer, th, student, sh = await create_accounts(register_and_login)
    _, other_trainer_headers = await register_and_login("trainer")

    invitation = await send_invitation(client, th, student["id"])
    assert invitation.status_code == 201

    accepted = await client.post(
        f"{BASE}/users/me/invitations/{invitation.json()['id']}/accept",
        headers=sh,
    )
    assert accepted.status_code == 200

    response = await client.delete(
        f"{BASE}/trainer/students/{student['id']}",
        headers=other_trainer_headers,
    )
    assert response.status_code == 404

    # Связь настоящего тренера сохранилась.
    students = await client.get(f"{BASE}/trainer/students", headers=th)
    assert students.status_code == 200
    assert any(
        item["user"]["id"] == student["id"]
        for item in students.json()
    )


async def test_student_cannot_remove_student(
    client, register_and_login
):
    _, _, student, sh = await create_accounts(register_and_login)

    response = await client.delete(
        f"{BASE}/trainer/students/{student['id']}",
        headers=sh,
    )
    assert response.status_code == 403