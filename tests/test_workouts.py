# Integration tests for the workouts module — create → get → delete flow.
# Same pattern as test_routines.py (TestClient, register→login→CRUD), against the dev DB.
#
# Run from the project root:
#     ./venv/Scripts/python -m pytest tests/test_workouts.py -q

import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers():
    suffix = uuid.uuid4().hex[:8]
    email = f"test_{suffix}@example.com"
    password = "testpass123"
    r = client.post("/auth/register", json={
        "username": f"tester_{suffix}", "email": email, "password": password,
    })
    assert r.status_code == 201, f"register failed: {r.status_code} {r.text}"
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _an_exercise_id(headers):
    r = client.get("/exercises", headers=headers)
    assert r.status_code == 200, f"get exercises failed: {r.status_code} {r.text}"
    exercises = r.json()
    assert len(exercises) > 0, "no exercises — did the import run?"
    return exercises[0]["id"]


def test_create_get_delete_workout():
    headers = _auth_headers()
    exercise_id = _an_exercise_id(headers)

    # --- CREATE (freestyle: no routine) ---
    r = client.post("/workouts", headers=headers, json={
        "routine_id": None,
        "duration": 3000,
        "sets": [
            {"exercise_id": exercise_id, "reps": 8, "weight": 80, "set_number": 1},
            {"exercise_id": exercise_id, "reps": 6, "weight": 85, "set_number": 2},
        ],
    })
    assert r.status_code == 200, f"create failed: {r.status_code} {r.text}"
    workout_id = r.json()["id"]

    # --- LIST ---
    r = client.get("/workouts", headers=headers)
    assert r.status_code == 200, f"list failed: {r.status_code} {r.text}"
    assert any(w["id"] == workout_id for w in r.json()), "created workout missing from list"

    # --- GET ONE (session + sets + volume) ---
    r = client.get(f"/workouts/{workout_id}", headers=headers)
    assert r.status_code == 200, f"get one failed: {r.status_code} {r.text}"
    body = r.json()
    assert len(body["sets"]) == 2, f"expected 2 sets, got {body.get('sets')}"
    assert body["volume"] == 8 * 80 + 6 * 85, f"volume wrong: expected 1150, got {body.get('volume')}"

    # --- DELETE ---
    r = client.delete(f"/workouts/{workout_id}", headers=headers)
    assert r.status_code == 200, f"delete failed: {r.status_code} {r.text}"

    # --- GET ONE again → 404 ---
    r = client.get(f"/workouts/{workout_id}", headers=headers)
    assert r.status_code == 404, f"expected 404 after delete, got {r.status_code}"


def test_get_missing_workout_404():
    headers = _auth_headers()
    r = client.get("/workouts/99999999", headers=headers)
    assert r.status_code == 404, f"expected 404 for missing workout, got {r.status_code}"

def test_delete_missing_workout_404():
    headers = _auth_headers()
    r = client.delete("/workouts/99999999", headers=headers)
    assert r.status_code == 404, f"expected 404 for missing workout, got {r.status_code}"

def _new_routine(headers, items):
    r = client.post("/routines", headers=headers, json={"name": "Push", "items": items})
    assert r.status_code == 200, f"create routine failed: {r.status_code} {r.text}"
    return r.json()["id"]


def _save_workout(headers, routine_id):
    return client.post("/workouts", headers=headers, json={
        "routine_id": routine_id,
        "duration": 3000,
        "sets": [],
    })


def test_save_workout_with_own_routine():
    user = _auth_headers()
    routine_id = _new_routine(user, [{"exercise_id": _an_exercise_id(user), "sets": 3}])

    r = _save_workout(user, routine_id)

    assert r.status_code == 200, r.text
    assert client.get("/workouts", headers=user).json()[0]["routine_id"] == routine_id


def test_save_workout_with_own_empty_routine():
    user = _auth_headers()

    r = _save_workout(user, _new_routine(user, []))

    assert r.status_code == 200, r.text


def test_cannot_save_workout_with_another_users_routine():
    user_a = _auth_headers()
    user_b = _auth_headers()
    routine_of_a = _new_routine(user_a, [])

    r = _save_workout(user_b, routine_of_a)

    assert r.status_code == 404, r.text
    assert client.get("/workouts", headers=user_b).json() == []


def test_cannot_save_workout_with_missing_routine():
    r = _save_workout(_auth_headers(), 99999999)

    assert r.status_code == 404, r.text
