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

def test_save_about_without_profile_404():
    headers = _auth_headers()
    r = client.put("/profile/about", headers=headers, json={"bio": "Test about"})
    assert r.status_code == 404, f"Expected 404, got {r.status_code} {r.text}"

def test_save_about_saves_it():
    headers = _auth_headers()

    r = client.put("/profile", headers=headers, json={
       "weight_kg": 70.5, "height_cm": 175.0, "age": 30,
       "sex": "male", "activity": "moderate",
       "weekly_change_kg": 0,
    })
    assert r.status_code == 200, f"profile setup failed: {r.status_code} {r.text}"

    r = client.put("/profile/about", headers=headers, json={
        "bio": "Test bio", "phase": "cut",
        "phase_start_date": "2026-12-01",
    })
    assert r.status_code == 200, f"Expected 200, got {r.status_code} {r.text}"

    r = client.get("/profile", headers=headers)
    body = r.json()
    assert body["bio"] == "Test bio"
    assert body["phase"] == "cut"
    assert body["phase_start_date"] == "2026-12-01"
    assert body["weight_kg"] == 70.5, "saving the about fields must not touch the body stats"

def test_save_about_bad_phase_422():
    headers = _auth_headers()
    r = client.put("/profile/about", headers=headers, json={"phase": "Test phase"})
    assert r.status_code == 422, f"Expected 422, got {r.status_code} {r.text}"