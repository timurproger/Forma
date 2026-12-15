
from uuid import uuid4

import pytest


pytestmark = pytest.mark.asyncio

BASE = "/api/workout-templates/"
EXERCISES = "/api/exercises/"


async def create_account(register_and_login, role="trainer"):
    return await register_and_login(role)


async def create_exercise(client, headers):
    response = await client.post(
        EXERCISES,
        headers=headers,
        json={
            "name": f"Bench press {uuid4().hex[:8]}",
            "muscle_group": "chest",
            "measurement_type": "reps",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def template_payload(exercise_id):
    return {
        "name": "Грудь и трицепс",
        "exercises": [
            {
                "exercise_id": exercise_id,
                "sets": [
                    {
                        "repetitions": 10,
                        "weight_kg": 60,
                    },
                    {
                        "repetitions": 8,
                        "weight_kg": 65,
                    },
                ],
            }
        ],
    }


async def create_template(client, headers, payload):
    response = await client.post(
        BASE,
        headers=headers,
        json=payload,
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_create_template(client, register_and_login):
    user, headers = await create_account(register_and_login)
    exercise = await create_exercise(client, headers)

    payload = template_payload(exercise["id"])

    response = await client.post(
        BASE,
        headers=headers,
        json=payload,
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["user_id"] == user["id"]
    assert data["name"] == "Грудь и трицепс"
    assert len(data["exercises"]) == 1

    item = data["exercises"][0]

    assert item["exercise_id"] == exercise["id"]
    assert item["position"] == 0
    assert len(item["sets"]) == 2

    assert item["sets"][0]["set_number"] == 1
    assert item["sets"][0]["repetitions"] == 10
    assert float(item["sets"][0]["weight_kg"]) == 60

    assert item["sets"][1]["set_number"] == 2
    assert item["sets"][1]["repetitions"] == 8
    assert float(item["sets"][1]["weight_kg"]) == 65

    assert data["id"]
    assert data["created_at"]
    assert data["updated_at"]


async def test_create_template_rejects_repetitions_outside_postgresql_range(
    client, register_and_login
):
    _, headers = await create_account(register_and_login)
    exercise = await create_exercise(client, headers)
    payload = template_payload(exercise["id"])
    planned_set = payload["exercises"][0]["sets"][0]
    planned_set["repetitions"] = 2_147_483_648

    response = await client.post(BASE, headers=headers, json=payload)

    assert response.status_code == 422, response.text
    assert any(
        error["loc"] == ["body", "exercises", 0, "sets", 0, "repetitions"]
        and error["type"] == "less_than_equal"
        for error in response.json()["detail"]
    )
    stored = await client.get(BASE, headers=headers)
    assert stored.status_code == 200
    assert stored.json() == []

    planned_set["repetitions"] = 2_147_483_647
    created = await create_template(client, headers, payload)
    assert created["exercises"][0]["sets"][0]["repetitions"] == 2_147_483_647


async def test_template_persisted_in_database(
    client, register_and_login
):
    _, headers = await create_account(register_and_login)
    exercise = await create_exercise(client, headers)

    created = await create_template(
        client,
        headers,
        template_payload(exercise["id"]),
    )

    response = await client.get(
        f"{BASE}{created['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    actual = response.json()

    for index, (expected_ex, actual_ex) in enumerate(
            zip(created["exercises"], actual["exercises"])
    ):
        print(f"\nExercise {index}")

        for key in expected_ex:
            if expected_ex[key] != actual_ex[key]:
                print(f"DIFF in {key}")
                print("Created:", expected_ex[key])
                print("Loaded: ", actual_ex[key])

    assert actual == created


async def test_list_templates(client, register_and_login):
    _, headers = await create_account(register_and_login)
    exercise = await create_exercise(client, headers)

    for name in ("Грудь", "Спина", "Ноги"):
        payload = template_payload(exercise["id"])
        payload["name"] = name
        await create_template(client, headers, payload)

    response = await client.get(BASE, headers=headers)

    assert response.status_code == 200

    names = {item["name"] for item in response.json()}
    assert names == {"Грудь", "Спина", "Ноги"}


async def test_users_see_only_own_templates(
    client, register_and_login
):
    _, first_headers = await create_account(register_and_login)
    _, second_headers = await create_account(register_and_login)

    exercise = await create_exercise(client, first_headers)

    created = await create_template(
        client,
        first_headers,
        template_payload(exercise["id"]),
    )

    response = await client.get(
        BASE,
        headers=second_headers,
    )

    assert response.status_code == 200
    assert response.json() == []

    response = await client.get(
        f"{BASE}{created['id']}",
        headers=second_headers,
    )

    assert response.status_code == 404


async def test_update_name_only(client, register_and_login):
    _, headers = await create_account(register_and_login)
    exercise = await create_exercise(client, headers)

    created = await create_template(
        client,
        headers,
        template_payload(exercise["id"]),
    )

    response = await client.patch(
        f"{BASE}{created['id']}",
        headers=headers,
        json={"name": "Новая программа"},
    )

    assert response.status_code == 200, response.text

    updated = response.json()

    assert updated["name"] == "Новая программа"
    assert updated["exercises"] == created["exercises"]


async def test_replace_exercises(client, register_and_login):
    _, headers = await create_account(register_and_login)

    first_exercise = await create_exercise(client, headers)
    second_exercise = await create_exercise(client, headers)

    created = await create_template(
        client,
        headers,
        template_payload(first_exercise["id"]),
    )

    old_exercise_id = created["exercises"][0]["id"]

    response = await client.patch(
        f"{BASE}{created['id']}",
        headers=headers,
        json={
            "exercises": [
                {
                    "exercise_id": second_exercise["id"],
                    "sets": [
                        {
                            "repetitions": 12,
                            "weight_kg": 40,
                        }
                    ],
                }
            ]
        },
    )

    assert response.status_code == 200, response.text

    updated = response.json()

    assert len(updated["exercises"]) == 1

    item = updated["exercises"][0]

    assert item["exercise_id"] == second_exercise["id"]
    assert item["id"] != old_exercise_id
    assert len(item["sets"]) == 1
    assert item["sets"][0]["repetitions"] == 12

    # Повторно читаем из базы.
    response = await client.get(
        f"{BASE}{created['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json() == updated


async def test_multiple_exercises_order(
    client, register_and_login
):
    _, headers = await create_account(register_and_login)

    first = await create_exercise(client, headers)
    second = await create_exercise(client, headers)

    created = await create_template(
        client,
        headers,
        {
            "name": "Full Body",
            "exercises": [
                {
                    "exercise_id": first["id"],
                    "sets": [{"repetitions": 10}],
                },
                {
                    "exercise_id": second["id"],
                    "sets": [{"repetitions": 15}],
                },
            ],
        },
    )

    exercises = created["exercises"]

    assert len(exercises) == 2
    assert [item["position"] for item in exercises] == [0, 1]
    assert [item["exercise_id"] for item in exercises] == [
        first["id"],
        second["id"],
    ]


async def test_delete_template(client, register_and_login):
    _, headers = await create_account(register_and_login)
    exercise = await create_exercise(client, headers)

    created = await create_template(
        client,
        headers,
        template_payload(exercise["id"]),
    )

    path = f"{BASE}{created['id']}"

    response = await client.delete(path, headers=headers)

    assert response.status_code == 204
    assert response.content == b""

    response = await client.get(path, headers=headers)
    assert response.status_code == 404

    response = await client.delete(path, headers=headers)
    assert response.status_code == 404


async def test_cannot_modify_foreign_template(
    client, register_and_login
):
    _, owner_headers = await create_account(register_and_login)
    _, other_headers = await create_account(register_and_login)

    exercise = await create_exercise(client, owner_headers)

    created = await create_template(
        client,
        owner_headers,
        template_payload(exercise["id"]),
    )

    path = f"{BASE}{created['id']}"

    response = await client.patch(
        path,
        headers=other_headers,
        json={"name": "Hacked"},
    )
    assert response.status_code == 404

    response = await client.delete(
        path,
        headers=other_headers,
    )
    assert response.status_code == 404

    response = await client.get(
        path,
        headers=owner_headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Грудь и трицепс"


async def test_nonexistent_exercise(
    client, register_and_login
):
    _, headers = await create_account(register_and_login)

    response = await client.post(
        BASE,
        headers=headers,
        json=template_payload(str(uuid4())),
    )

    assert response.status_code == 422

    response = await client.get(BASE, headers=headers)
    assert response.json() == []


async def test_failed_update_keeps_old_data(
    client, register_and_login
):
    _, headers = await create_account(register_and_login)
    exercise = await create_exercise(client, headers)

    created = await create_template(
        client,
        headers,
        template_payload(exercise["id"]),
    )

    path = f"{BASE}{created['id']}"

    response = await client.patch(
        path,
        headers=headers,
        json={
            "name": "Новая программа",
            "exercises": [
                {
                    "exercise_id": str(uuid4()),
                    "sets": [{"repetitions": 10}],
                }
            ],
        },
    )

    assert response.status_code == 422

    response = await client.get(path, headers=headers)

    assert response.status_code == 200
    assert response.json() == created


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "exercises": []},
        {"name": "Test", "exercises": []},
        {"name": " " * 10, "exercises": []},
        {"name": "X" * 151, "exercises": []},
        {
            "name": "Test",
            "exercises": [
                {
                    "exercise_id": str(uuid4()),
                    "sets": [{"repetitions": -1}],
                }
            ],
        },
        {
            "name": "Test",
            "exercises": [
                {
                    "exercise_id": str(uuid4()),
                    "sets": [{"weight_kg": -10}],
                }
            ],
        },
    ],
)
async def test_invalid_payload(
    client, register_and_login, payload
):
    _, headers = await create_account(register_and_login)

    response = await client.post(
        BASE,
        headers=headers,
        json=payload,
    )

    assert response.status_code == 422


async def test_auth_required(client):
    response = await client.get(BASE)
    assert response.status_code == 401

    response = await client.post(
        BASE,
        json={
            "name": "Test",
            "exercises": [],
        },
    )
    assert response.status_code == 401

    template_id = uuid4()

    response = await client.get(f"{BASE}{template_id}")
    assert response.status_code == 401

    response = await client.patch(
        f"{BASE}{template_id}",
        json={"name": "Updated"},
    )
    assert response.status_code == 401

    response = await client.delete(f"{BASE}{template_id}")
    assert response.status_code == 401


async def test_invalid_template_id(
    client, register_and_login
):
    _, headers = await create_account(register_and_login)

    response = await client.get(
        f"{BASE}invalid-uuid",
        headers=headers,
    )

    assert response.status_code == 422

    response = await client.get(
        f"{BASE}{uuid4()}",
        headers=headers,
    )

    assert response.status_code == 404
