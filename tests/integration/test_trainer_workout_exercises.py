import pytest
import pytest_asyncio
from sqlalchemy import event


pytestmark = pytest.mark.asyncio

WORKOUTS = "/api/workouts/"
RESULT = {"set_number": 1, "repetitions": 9, "weight_kg": "12.50"}
PLAN = [{"set_number": 2, "repetitions": 0}, {"set_number": 1}]


async def connect(client, trainer_headers, student, student_headers):
    invitation = await client.post(
        "/api/trainer/invitations", headers=trainer_headers, json={"student_id": student["id"]}
    )
    assert invitation.status_code == 201, invitation.text
    accepted = await client.post(
        f"/api/users/me/invitations/{invitation.json()['id']}/accept", headers=student_headers
    )
    assert accepted.status_code == 200, accepted.text


@pytest_asyncio.fixture
async def assignment(client, register_and_login):
    _, trainer = await register_and_login("trainer")
    student, owner = await register_and_login()
    await connect(client, trainer, student, owner)
    created = await client.post(
        WORKOUTS, headers=trainer,
        json={"user_id": student["id"], "name": "Assignment", "scheduled_at": "2027-01-15T18:00:00Z"},
    )
    assert created.status_code == 201, created.text
    return trainer, student, owner, f"{WORKOUTS}{created.json()['id']}"


async def get_detail(client, path, owner):
    response = await client.get(f"{path}/detail", headers=owner)
    assert response.status_code == 200, response.text
    return response.json()


async def add_item(client, path, headers, exercise, **fields):
    response = await client.post(
        f"{path}/exercises/", headers=headers, json={"exercise_id": exercise["id"]} | fields
    )
    assert response.status_code == 201, response.text
    return f"{path}/exercises/{response.json()['id']}"


async def test_trainer_edits_and_replaces_plan_preserving_recorded_sets(
    client, database, assignment, create_exercise
):
    trainer, _, owner, path = assignment
    exercise = await create_exercise(trainer)
    item = await add_item(client, path, trainer, exercise, planned_sets=PLAN)
    initial, = (await get_detail(client, path, owner))["exercises"]
    assert [row["set_number"] for row in initial["planned_sets"]] == [1, 2]
    assert [row["repetitions"] for row in initial["planned_sets"]] == [None, 0]
    assert initial["sets"] == []

    recorded = await client.post(f"{item}/sets/", headers=owner, json=RESULT)
    assert recorded.status_code == 201, recorded.text
    before, = (await get_detail(client, path, owner))["exercises"]
    renamed = await client.patch(item, headers=trainer, json={"position": 3, "notes": "Slow tempo"})
    assert renamed.status_code == 200, renamed.text
    assert "sets" not in renamed.json()
    unchanged, = (await get_detail(client, path, owner))["exercises"]
    assert unchanged == before | {"position": 3, "notes": "Slow tempo"}

    statements = []

    def capture(connection, cursor, statement, params, context, executemany):
        statements.append(statement.lower().strip())

    with_plan = [
        {"set_number": n, "duration_seconds": 30, "weight_kg": "4.50"}
        for n in reversed(range(1, 13))
    ]
    event.listen(database.sync_connection, "before_cursor_execute", capture)
    try:
        replaced = await client.patch(item, headers=trainer, json={"planned_sets": with_plan})
    finally:
        event.remove(database.sync_connection, "before_cursor_execute", capture)
    assert replaced.status_code == 200, replaced.text
    assert sum(sql.startswith("delete from planned_exercise_sets") for sql in statements) == 1
    assert not any(
        sql.startswith("select") and ("planned_exercise_sets" in sql or "exercise_sets" in sql)
        for sql in statements
    )
    updated, = (await get_detail(client, path, owner))["exercises"]
    assert updated["sets"] == before["sets"]
    assert [(row["set_number"], row["duration_seconds"], row["weight_kg"])
            for row in updated["planned_sets"]] == [(n, 30, "4.50") for n in range(1, 13)]

    cleared = await client.patch(item, headers=trainer, json={"planned_sets": []})
    assert cleared.status_code == 200, cleared.text
    assert (await get_detail(client, path, owner))["exercises"] == [updated | {"planned_sets": []}]


async def test_trainer_cannot_read_or_delete_fact_even_through_parent(
    client, assignment, create_exercise
):
    trainer, _, owner, path = assignment
    exercise = await create_exercise(trainer)
    empty = await add_item(client, path, trainer, exercise)
    removed = await client.delete(empty, headers=trainer)
    assert removed.status_code == 204, removed.text
    assert (await get_detail(client, path, owner))["exercises"] == []

    item = await add_item(client, path, trainer, exercise, planned_sets=PLAN)
    recorded = await client.post(f"{item}/sets/", headers=owner, json=RESULT)
    assert recorded.status_code == 201, recorded.text
    set_path = f"{item}/sets/{recorded.json()['id']}"
    before = await get_detail(client, path, owner)
    for method, url, payload, expected in [
        ("GET", f"{path}/exercises/", None, 404),
        ("GET", f"{path}/detail", None, 404),
        ("GET", f"{item}/sets/", None, 404),
        ("POST", f"{item}/sets/", RESULT | {"set_number": 2}, 404),
        ("PATCH", set_path, {"repetitions": 3}, 404),
        ("DELETE", set_path, None, 404),
        ("DELETE", item, None, 409),
        ("DELETE", path, None, 409),
    ]:
        response = await client.request(method, url, headers=trainer, json=payload)
        assert response.status_code == expected, response.text
    assert await get_detail(client, path, owner) == before

    removed = await client.delete(item, headers=owner)
    assert removed.status_code == 204, removed.text
    assert (await get_detail(client, path, owner))["exercises"] == []


@pytest.mark.parametrize("case", ["student-owned", "other-trainer", "disconnected", "completed", "cancelled"])
async def test_trainer_writes_require_own_open_assignment(
    client, assignment, register_and_login, create_exercise, create_workout, case
):
    trainer, student, owner, path = assignment
    exercise = await create_exercise(trainer)
    if case == "student-owned":
        workout = await create_workout(owner)
        path = f"{WORKOUTS}{workout['id']}"
    item = await add_item(client, path, owner, exercise, planned_sets=PLAN)
    expected = 404
    if case == "other-trainer":
        _, trainer = await register_and_login("trainer")
        await connect(client, trainer, student, owner)
    elif case == "disconnected":
        response = await client.delete(f"/api/trainer/students/{student['id']}", headers=trainer)
        assert response.status_code == 204, response.text
    elif case in {"completed", "cancelled"}:
        expected = 409
        if case == "completed":
            response = await client.post(f"{path}/complete", headers=owner)
        else:
            response = await client.patch(path, headers=owner, json={"status": "cancelled"})
        assert response.status_code == 200, response.text

    before = await get_detail(client, path, owner)
    for method, url, payload in [
        ("POST", f"{path}/exercises/", {"exercise_id": exercise["id"], "planned_sets": []}),
        ("PATCH", item, {"notes": "Forbidden", "planned_sets": []}),
        ("DELETE", item, None),
    ]:
        denied = await client.request(method, url, headers=trainer, json=payload)
        assert denied.status_code == expected, denied.text
    assert await get_detail(client, path, owner) == before


async def test_invalid_plan_and_position_conflict_do_not_mutate_exercise(
    client, assignment, create_exercise
):
    trainer, _, owner, path = assignment
    exercise = await create_exercise(trainer)
    item = await add_item(client, path, trainer, exercise, planned_sets=PLAN)
    await add_item(client, path, owner, exercise, position=1)
    before = await get_detail(client, path, owner)
    for fields, expected in [
        ({"planned_sets": [{"set_number": 1}, {"set_number": 1}]}, 422),
        ({"planned_sets": [{"set_number": 0}]}, 422),
        ({"planned_sets": [{"set_number": 1, "repetitions": -1}]}, 422),
        ({"planned_sets": [{"set_number": 1, "duration_seconds": 0}]}, 422),
        ({"planned_sets": [{"set_number": 1, "weight_kg": "-1.0"}]}, 422),
        ({"planned_sets": [{"set_number": 1, "unknown": 1}]}, 422),
        ({"sets": [RESULT]}, 422),
        ({"position": 1, "planned_sets": []}, 409),
    ]:
        response = await client.patch(item, headers=trainer, json={"notes": "Forbidden"} | fields)
        assert response.status_code == expected, response.text
    invalid_create = await client.post(
        f"{path}/exercises/", headers=trainer, json={"exercise_id": exercise["id"], "sets": [RESULT]}
    )
    assert invalid_create.status_code == 422, invalid_create.text
    assert await get_detail(client, path, owner) == before
