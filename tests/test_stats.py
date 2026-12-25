import uuid
from datetime import date
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

RUNNING = 613
THIS_YEAR = date.today().year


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


def _log_run(headers, seconds, meters, day=None):
    body = {"exercise_id": RUNNING, "duration_seconds": seconds, "distance_meters": meters}
    if day:
        body["date"] = day
    r = client.post("/workouts/cardio", headers=headers, json=body)
    assert r.status_code == 200, f"logging a run failed: {r.status_code} {r.text}"


def _stats(headers, year=THIS_YEAR):
    r = client.get(f"/stats/year/{year}", headers=headers)
    assert r.status_code == 200, f"Expected 200, got {r.status_code} {r.text}"
    return r.json()


def test_new_user_gets_zeros():
    stats = _stats(_auth_headers())
    assert stats == {
        "year": THIS_YEAR, "workouts": 0, "training_seconds": 0,
        "volume_kg": 0, "cardio_seconds": 0, "cardio_km": 0,
    }


def test_totals_add_up():
    headers = _auth_headers()
    _log_run(headers, seconds=1500, meters=3400)   # 25 min, 3.4 km
    _log_run(headers, seconds=900, meters=2100)    # 15 min, 2.1 km

    stats = _stats(headers)
    assert stats["workouts"] == 2
    assert stats["training_seconds"] == 2400
    assert stats["cardio_seconds"] == 2400
    assert stats["cardio_km"] == 5.5
    assert stats["volume_kg"] == 0, "cardio sets must not add lifting volume"


def test_other_years_are_not_counted():
    headers = _auth_headers()
    _log_run(headers, seconds=1500, meters=3400, day=f"{THIS_YEAR - 1}-06-15T10:00:00")

    assert _stats(headers)["workouts"] == 0
    assert _stats(headers, THIS_YEAR - 1)["workouts"] == 1


def test_users_do_not_see_each_others_stats():
    user_a = _auth_headers()
    user_b = _auth_headers()
    _log_run(user_a, seconds=1500, meters=3400)

    stats_b = _stats(user_b)
    assert stats_b["workouts"] == 0
    assert stats_b["cardio_seconds"] == 0


def test_stats_without_login_401():
    r = client.get(f"/stats/year/{THIS_YEAR}")
    assert r.status_code == 401, f"Expected 401, got {r.status_code}"
