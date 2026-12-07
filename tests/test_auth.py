from .conftest import make_user


def test_signup_login_and_me(client):
    headers = make_user(client, "alice")
    me = client.get("/api/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "alice"
    assert "password" not in me.text


def test_signup_rejects_duplicates(client):
    make_user(client, "alice")
    same_email = client.post(
        "/api/signup",
        json={"email": "ALICE@example.com", "username": "other", "password": "password123"},
    )
    assert same_email.status_code == 409
    same_name = client.post(
        "/api/signup",
        json={"email": "x@example.com", "username": "Alice", "password": "password123"},
    )
    assert same_name.status_code == 409


def test_signup_validation(client):
    bad_password = client.post(
        "/api/signup", json={"email": "a@example.com", "username": "alice", "password": "short"}
    )
    assert bad_password.status_code == 422
    bad_email = client.post(
        "/api/signup", json={"email": "nope", "username": "alice", "password": "password123"}
    )
    assert bad_email.status_code == 422
    bad_name = client.post(
        "/api/signup", json={"email": "a@example.com", "username": "a b", "password": "password123"}
    )
    assert bad_name.status_code == 422


def test_login_wrong_password(client):
    make_user(client, "alice")
    response = client.post("/api/login", json={"email": "alice@example.com", "password": "wrong-pass"})
    assert response.status_code == 401


def test_login_is_rate_limited(client):
    make_user(client, "alice")
    for _ in range(5):
        client.post("/api/login", json={"email": "alice@example.com", "password": "bad-password"})
    blocked = client.post("/api/login", json={"email": "alice@example.com", "password": "password123"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_protected_routes_need_a_valid_token(client):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert client.post("/api/recipes", json={}).status_code == 401


def test_oauth2_form_login_for_swagger(client):
    make_user(client, "alice")
    response = client.post(
        "/api/token", data={"username": "alice@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
