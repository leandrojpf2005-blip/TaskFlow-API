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

def test_cardio_exercises():
    headers = _auth_headers()
    r = client.get("/exercises?type=cardio", headers=headers)
    assert r.status_code == 200, f"get cardio exercises failed: {r.status_code} {r.text}"
    exercises = r.json()
    assert isinstance(exercises, list), "Expected a list of exercises"
    assert len(exercises) > 0, "Expected at least one cardio exercise"
    for exercise in exercises:
        assert exercise["type"] == "cardio", f"Expected exercise type 'cardio', got {exercise['type']}"


def test_save_cardio_shows_in_history():
    headers = _auth_headers()

    # Act: log a 25 min / 3.4 km run (613 = Running)
    r = client.post("/workouts/cardio", headers=headers, json={
        "exercise_id": 613, "duration_seconds": 1500, "distance_meters": 3400,
    })
    assert r.status_code == 200, f"Expected 200, got {r.status_code} {r.text}"
    workout_id = r.json()["id"]

    # Assert: a separate request sees it in the workout history
    r = client.get("/workouts", headers=headers)
    saved = [w for w in r.json() if w["id"] == workout_id]
    assert len(saved) == 1, "cardio session missing from GET /workouts"
    assert saved[0]["duration"] == 1500
    assert saved[0]["set_count"] == 1


def test_cardio_not_cardio_exercise_422():
    headers = _auth_headers()
    # 71 is a bench exercise, not cardio
    r = client.post("/workouts/cardio", headers=headers, json={
        "exercise_id": 71, "duration_seconds": 1500,
    })
    assert r.status_code == 422, f"Expected 422, got {r.status_code} {r.text}"


def test_cardio_missing_exercise_404():
    headers = _auth_headers()
    r = client.post("/workouts/cardio", headers=headers, json={
        "exercise_id": 999999, "duration_seconds": 1500,
    })
    assert r.status_code == 404, f"Expected 404, got {r.status_code} {r.text}"


def test_cardio_zero_seconds_422():
    headers = _auth_headers()
    r = client.post("/workouts/cardio", headers=headers, json={
        "exercise_id": 613, "duration_seconds": 0,
    })
    assert r.status_code == 422, f"Expected 422, got {r.status_code} {r.text}"
