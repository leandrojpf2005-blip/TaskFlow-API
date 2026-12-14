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
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _new_meal(headers, name="Lunch"):
    r = client.post("/meals", headers=headers, json={
        "name": name,
        "position": 1,
        "target_calories": 500,
    })
    assert r.status_code == 200, f"create meal failed: {r.status_code} {r.text}"
    return r.json()["id"]


def _log_food(headers, meal_id):
    return client.post("/macros", headers=headers, json={
        "meal_id": meal_id,
        "food_name": "Eggs",
        "calories": 100,
    })


def test_log_food_into_own_meal():
    user = _auth_headers()
    meal_id = _new_meal(user)

    r = _log_food(user, meal_id)

    assert r.status_code == 200, r.text
    assert r.json()["meal_id"] == meal_id
    assert r.json()["food_name"] == "Eggs"


def test_cannot_log_food_into_another_users_meal():
    user_a = _auth_headers()
    user_b = _auth_headers()
    meal_of_a = _new_meal(user_a)

    r = _log_food(user_b, meal_of_a)

    assert r.status_code == 404, r.text


def test_move_food_to_another_own_meal():
    user = _auth_headers()
    lunch = _new_meal(user, "Lunch")
    dinner = _new_meal(user, "Dinner")
    entry_id = _log_food(user, lunch).json()["id"]

    r = client.patch(f"/macros/{entry_id}", headers=user, json={"meal_id": dinner})

    assert r.status_code == 200, r.text
    assert r.json()["meal_id"] == dinner


def test_cannot_move_food_into_another_users_meal():
    user_a = _auth_headers()
    user_b = _auth_headers()
    meal_of_a = _new_meal(user_a)
    entry_id = _log_food(user_b, _new_meal(user_b)).json()["id"]

    r = client.patch(f"/macros/{entry_id}", headers=user_b, json={"meal_id": meal_of_a})

    assert r.status_code == 404, r.text
