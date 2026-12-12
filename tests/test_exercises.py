import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def _auth_headers():
    """Register a fresh user, log in, return the Bearer auth header."""
    suffix = uuid.uuid4().hex[:8]
    email = f"test_{suffix}@example.com"
    password = "testpass123"

    r = client.post("/auth/register", json={
        "username": f"tester_{suffix}",
        "email": email,
        "password": password,
    })
    assert r.status_code == 201, f"register failed: {r.status_code} {r.text}"

    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_exercise_requires_login():
    r = client.post("/exercises", json={
        "name": "Test Exercise",
        "primary_muscles": ["A test exercise"],
        "instructions": ["A test exercise"],
    })
    assert r.status_code == 401, f"expected 401 for unauthenticated request, got {r.status_code}"

def test_create_exercise_when_logged_in():
    headers = _auth_headers()
    r = client.post("/exercises", headers=headers, json={
        "name": "Test Exercise",
        "primary_muscles": ["A test exercise"],
        "instructions": ["A test exercise"],
    })
    assert r.status_code == 200, f"create failed: {r.status_code} {r.text}"
    exercise_name = r.json()["name"]
    assert exercise_name == "Test Exercise", f"expected name 'Test Exercise', got {exercise_name}"
