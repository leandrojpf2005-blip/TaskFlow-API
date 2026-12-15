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


def test_delete_missing_recipe_404():
    headers = _auth_headers()
    r = client.delete("/recipes/999999", headers=headers)
    assert r.status_code == 404, f"expected 404, got {r.status_code}"

def test_get_missing_recipe_404():
    headers = _auth_headers()
    r = client.get("/recipes/999999", headers=headers)
    assert r.status_code == 404, f"expected 404, got {r.status_code}"