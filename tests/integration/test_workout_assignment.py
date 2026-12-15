import pytest


pytestmark = pytest.mark.asyncio

WORKOUTS = "/api/workouts/"
SCHEDULED_AT = "2027-01-15T18:00:00Z"


async def connect_student(client, trainer_headers, student, student_headers):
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


@pytest.fixture
def workout_request(client, create_exercise, request):
    async def prepare(headers):
        if request.param == "direct":
            return WORKOUTS, {"name": "Leg day", "scheduled_at": SCHEDULED_AT}

        exercise = await create_exercise(headers)
        response = await client.post(
            "/api/workout-templates/",
            headers=headers,
            json={
                "name": "Leg day template",
                "exercises": [
                    {
                        "exercise_id": exercise["id"],
                        "sets": [{"repetitions": 8, "weight_kg": 20}],
                    },
                ],
            },
        )
        assert response.status_code == 201, response.text
        return f"{WORKOUTS}from-template", {
            "template_id": response.json()["id"],
            "scheduled_at": SCHEDULED_AT,
        }

    return prepare


async def assert_empty_workouts(client, *accounts):
    for headers in accounts:
        response = await client.get(WORKOUTS, headers=headers)
        assert response.status_code == 200, response.text
        assert response.json() == []


@pytest.mark.parametrize("workout_request", ["direct", "template"], indirect=True)
@pytest.mark.parametrize("target", ["omitted", "null", "self"])
async def test_self_creation_sets_owner_and_creator(
    client, register_and_login, workout_request, target
):
    user, headers = await register_and_login()
    endpoint, payload = await workout_request(headers)
    if target != "omitted":
        payload["user_id"] = user["id"] if target == "self" else None

    created = await client.post(endpoint, headers=headers, json=payload)

    assert created.status_code == 201, created.text
    assert created.json()["user_id"] == user["id"]
    detail = await client.get(f"{WORKOUTS}{created.json()['id']}/detail", headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["created_by_id"] == user["id"]


@pytest.mark.parametrize("workout_request", ["direct", "template"], indirect=True)
async def test_trainer_assigns_and_only_student_can_read_and_complete_workout(
    client, register_and_login, workout_request
):
    trainer, trainer_headers = await register_and_login("trainer")
    student, student_headers = await register_and_login()
    await connect_student(client, trainer_headers, student, student_headers)
    endpoint, payload = await workout_request(trainer_headers)

    created = await client.post(
        endpoint, headers=trainer_headers, json=payload | {"user_id": student["id"]}
    )

    assert created.status_code == 201, created.text
    workout = created.json()
    assert workout["user_id"] == student["id"]
    assert workout["status"] == "planned"
    assert "created_by_id" not in workout
    path = f"{WORKOUTS}{workout['id']}"

    listing = await client.get(WORKOUTS, headers=student_headers)
    assert listing.status_code == 200, listing.text
    assert listing.json() == [workout]
    detail = await client.get(f"{path}/detail", headers=student_headers)
    assert detail.status_code == 200, detail.text
    data = detail.json()
    assert data["user_id"] == student["id"]
    assert data["created_by_id"] == trainer["id"]
    assert data["template_id"] == payload.get("template_id")
    if "template_id" in payload:
        exercise, = data["exercises"]
        planned_set, = exercise["planned_sets"]
        assert planned_set["repetitions"] == 8
        assert planned_set["weight_kg"] == "20.00"
        assert exercise["sets"] == []
    else:
        assert data["exercises"] == []

    for method, url, body in [
        ("GET", path, None),
        ("GET", f"{path}/detail", None),
        ("POST", f"{path}/complete", None),
    ]:
        denied = await client.request(method, url, headers=trainer_headers, json=body)
        assert denied.status_code == 404, denied.text
    await assert_empty_workouts(client, trainer_headers)

    completed = await client.post(f"{path}/complete", headers=student_headers)
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"


@pytest.mark.parametrize("workout_request", ["direct", "template"], indirect=True)
@pytest.mark.parametrize("case", ["student-actor", "unconnected", "removed", "trainer-target"])
async def test_assignment_denied_without_authorized_student_relationship(
    client, register_and_login, workout_request, case
):
    _, actor_headers = await register_and_login("student" if case == "student-actor" else "trainer")
    target, target_headers = await register_and_login("trainer" if case == "trainer-target" else "student")
    if case == "removed":
        await connect_student(client, actor_headers, target, target_headers)
        removed = await client.delete(f"/api/trainer/students/{target['id']}", headers=actor_headers)
        assert removed.status_code == 204, removed.text
    endpoint, payload = await workout_request(actor_headers)

    denied = await client.post(
        endpoint, headers=actor_headers, json=payload | {"user_id": target["id"]}
    )

    assert denied.status_code == 422, denied.text
    await assert_empty_workouts(client, actor_headers, target_headers)


@pytest.mark.parametrize("workout_request", ["template"], indirect=True)
async def test_trainer_cannot_assign_from_students_template(
    client, register_and_login, workout_request
):
    _, trainer_headers = await register_and_login("trainer")
    student, student_headers = await register_and_login()
    await connect_student(client, trainer_headers, student, student_headers)
    endpoint, payload = await workout_request(student_headers)

    denied = await client.post(
        endpoint, headers=trainer_headers, json=payload | {"user_id": student["id"]}
    )

    assert denied.status_code == 404, denied.text
    await assert_empty_workouts(client, trainer_headers, student_headers)


@pytest.mark.parametrize("workout_request", ["direct", "template"], indirect=True)
async def test_creation_rejects_spoofed_creator(
    client, register_and_login, workout_request
):
    _, headers = await register_and_login("trainer")
    student, student_headers = await register_and_login()
    await connect_student(client, headers, student, student_headers)
    endpoint, payload = await workout_request(headers)

    denied = await client.post(
        endpoint, headers=headers,
        json=payload | {"user_id": student["id"], "created_by_id": student["id"]},
    )

    assert denied.status_code == 422, denied.text
    await assert_empty_workouts(client, headers, student_headers)


@pytest.mark.parametrize("field", ["user_id", "created_by_id"])
async def test_patch_rejects_changing_owner_or_creator(
    client, register_and_login, create_workout, field
):
    owner, headers = await register_and_login()
    other, other_headers = await register_and_login()
    workout = await create_workout(headers)
    path = f"{WORKOUTS}{workout['id']}"

    denied = await client.patch(path, headers=headers, json={field: other["id"]})

    assert denied.status_code == 422, denied.text
    detail = await client.get(f"{path}/detail", headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["user_id"] == owner["id"]
    assert detail.json()["created_by_id"] == owner["id"]
    await assert_empty_workouts(client, other_headers)


@pytest.mark.parametrize("assigned", [False, True], ids=["self", "trainer-assignment"])
@pytest.mark.parametrize(
    "values",
    [
        {"repetitions": 0, "weight_kg": "12.50", "duration_seconds": None},
        {"repetitions": None, "weight_kg": None, "duration_seconds": None},
    ],
    ids=["zero-repetitions", "empty-measurement"],
)
async def test_scheduling_preserves_incomplete_template_sets(
    client, register_and_login, create_exercise, assigned, values
):
    student, student_headers = await register_and_login()
    if assigned:
        creator, creator_headers = await register_and_login("trainer")
        await connect_student(client, creator_headers, student, student_headers)
    else:
        creator, creator_headers = student, student_headers

    exercise = await create_exercise(creator_headers)
    template = await client.post(
        "/api/workout-templates/",
        headers=creator_headers,
        json={
            "name": "Incomplete plan",
            "exercises": [{"exercise_id": exercise["id"], "sets": [values]}],
        },
    )
    assert template.status_code == 201, template.text
    template_id = template.json()["id"]
    payload = {"template_id": template_id, "scheduled_at": SCHEDULED_AT}
    if assigned:
        payload["user_id"] = student["id"]
    created = await client.post(f"{WORKOUTS}from-template", headers=creator_headers, json=payload)
    assert created.status_code == 201, created.text

    detail = await client.get(f"{WORKOUTS}{created.json()['id']}/detail", headers=student_headers)
    assert detail.status_code == 200, detail.text
    workout = detail.json()
    assert workout["user_id"] == student["id"]
    assert workout["created_by_id"] == creator["id"]
    assert workout["template_id"] == template_id
    item, = workout["exercises"]
    plan, = item["planned_sets"]
    assert {field: plan[field] for field in values} == values
    assert item["sets"] == []
