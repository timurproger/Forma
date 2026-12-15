from uuid import UUID, uuid4

import pytest
from pwdlib import PasswordHash
from sqlalchemy import text

BASE = "/api"

@pytest.mark.asyncio
async def test_register_login_profile_and_refresh(client, database):
    credentials = {
        "email": f"trainer-{uuid4().hex}@example.com",
        "password": "valid-integration-password",
    }
    registration = credentials | {
        "username": "trainer",
        "role": "trainer",
        "level": "beginner",
    }
    response = await client.post(f"{BASE}/auth/register", json=registration)
    assert response.status_code == 201, response.text
    profile = response.json()
    assert profile["email"] == credentials["email"]
    assert profile["role"] == "trainer"
    assert "password_hash" not in profile

    stored_hash = await database.scalar(
        text("SELECT password_hash FROM users WHERE id = :id"),
        {"id": UUID(profile["id"])},
    )
    assert stored_hash.startswith("$argon2id$")
    assert PasswordHash.recommended().verify(credentials["password"], stored_hash)

    duplicate = await client.post(
        f"{BASE}/auth/register",
        json=registration | {"email": credentials["email"].upper()},
    )
    assert duplicate.status_code == 409
    wrong = await client.post(
        f"{BASE}/auth/login", json=credentials | {"password": "invalid-password"}
    )
    assert wrong.status_code == 401

    response = await client.post(f"{BASE}/auth/login", json=credentials)
    assert response.status_code == 200
    tokens = response.json()
    assert tokens["token_type"] == "bearer"
    access = {"Authorization": f"Bearer {tokens['access_token']}"}
    refresh = {"Authorization": f"Bearer {tokens['refresh_token']}"}

    assert (await client.get(f"{BASE}/users/me")).status_code == 401
    assert (await client.get(f"{BASE}/users/me", headers=refresh)).status_code == 401
    response = await client.get(f"{BASE}/users/me", headers=access)
    assert response.status_code == 200
    assert response.json() == profile

    changes = {"username": "new-trainer", "level": "advanced"}
    response = await client.patch(f"{BASE}/users/me", headers=access, json=changes)
    assert response.status_code == 200
    assert response.json() == profile | changes

    response = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert response.status_code == 200
    renewed = response.json()
    assert renewed["access_token"] != tokens["access_token"]
    assert renewed["refresh_token"] != tokens["refresh_token"]
    response = await client.get(
        f"{BASE}/users/me",
        headers={"Authorization": f"Bearer {renewed['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json() == profile | changes


@pytest.mark.asyncio
async def test_register_rejects_duplicate_username_with_different_email(
    client, register_and_login
):
    existing, _ = await register_and_login()
    payload = {
        "username": existing["username"],
        "email": f"{uuid4().hex}@example.com",
        "password": "valid-integration-password",
        "role": "student",
        "level": "beginner",
    }

    response = await client.post(f"{BASE}/auth/register", json=payload)

    assert response.status_code == 409, response.text
    assert response.json() == {"detail": "Username already registered"}
    assert (
        await client.post(
            f"{BASE}/auth/register",
            json=payload | {"username": f"student-{uuid4().hex}"},
        )
    ).status_code == 201


@pytest.mark.asyncio
async def test_update_profile_rejects_duplicate_username(client, register_and_login):
    existing, _ = await register_and_login()
    profile, headers = await register_and_login()

    response = await client.patch(
        f"{BASE}/users/me",
        headers=headers,
        json={"username": existing["username"], "level": "advanced"},
    )

    assert response.status_code == 409, response.text
    assert response.json() == {"detail": "Username already registered"}
    read = await client.get(f"{BASE}/users/me", headers=headers)
    assert read.status_code == 200
    assert read.json() == profile
