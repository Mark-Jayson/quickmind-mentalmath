def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api").status_code == 200


def test_config_hides_google_when_unset(client):
    assert client.get("/api/config").json() == {"google_client_id": None}
    res = client.post("/api/auth/google", json={"credential": "x" * 20})
    assert res.status_code == 400


def test_signup_returns_session_and_profile(client, make_user):
    user = make_user(username="alice", email="Alice@Example.com", display_name="Alice A")
    assert user["user"]["email"] == "alice@example.com"
    assert user["profile"]["username"] == "alice"
    assert user["profile"]["display_name"] == "Alice A"
    assert user["profile"]["xp"] == 0

    me = client.get("/api/auth/me", headers=user["headers"])
    assert me.status_code == 200
    assert me.json()["user"]["id"] == user["user"]["id"]


def test_signup_rejects_duplicates(client, make_user):
    make_user(username="bob", email="bob@example.com")

    dup_email = client.post(
        "/api/auth/signup",
        json={"email": "BOB@example.com", "password": "password123", "username": "bobby"},
    )
    assert dup_email.status_code == 409

    dup_username = client.post(
        "/api/auth/signup",
        json={"email": "other@example.com", "password": "password123", "username": "BOB"},
    )
    assert dup_username.status_code == 409


def test_signup_validation(client):
    short_pw = client.post(
        "/api/auth/signup",
        json={"email": "c@example.com", "password": "short", "username": "carol"},
    )
    assert short_pw.status_code == 422

    bad_username = client.post(
        "/api/auth/signup",
        json={"email": "c@example.com", "password": "password123", "username": "has space"},
    )
    assert bad_username.status_code == 422


def test_login(client, make_user):
    make_user(username="dave", email="dave@example.com", password="s3cret-pass")

    ok = client.post("/api/auth/login", json={"email": " DAVE@example.com ", "password": "s3cret-pass"})
    assert ok.status_code == 200
    assert ok.json()["profile"]["username"] == "dave"

    wrong = client.post("/api/auth/login", json={"email": "dave@example.com", "password": "nope-nope"})
    assert wrong.status_code == 401

    unknown = client.post("/api/auth/login", json={"email": "who@example.com", "password": "whatever1"})
    assert unknown.status_code == 401


def test_protected_routes_require_valid_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/badges").status_code == 401
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/api/auth/profile", headers=bad).status_code == 401
    assert client.post("/api/mathlympics/submit", headers=bad, json={}).status_code == 401


def test_update_profile(client, make_user):
    user = make_user(username="erin")

    res = client.put("/api/auth/profile", headers=user["headers"], json={"display_name": "  Erin E  "})
    assert res.status_code == 200
    assert res.json()["display_name"] == "Erin E"

    empty = client.put("/api/auth/profile", headers=user["headers"], json={"display_name": "   "})
    assert empty.status_code == 422


def test_unknown_api_route_is_json_404(client):
    res = client.get("/api/does-not-exist")
    assert res.status_code == 404
    assert res.json()["detail"] == "Not found"


def test_google_signup_username_does_not_expose_email(client, monkeypatch):
    from api._auth import routes

    claims = {
        "sub": "google-sub-123",
        "email": "secret.address99@gmail.com",
        "email_verified": True,
        "name": "José María",
        "given_name": "José",
    }
    monkeypatch.setattr(routes, "verify_google_id_token", lambda credential: claims)

    res = client.post("/api/auth/google", json={"credential": "x" * 20})
    assert res.status_code == 200, res.text
    profile = res.json()["profile"]
    assert profile["display_name"] == "José María"
    assert profile["username"].startswith("jose") and len(profile["username"]) == 8
    assert "secret" not in profile["username"]

    # Signing in again finds the same account.
    again = client.post("/api/auth/google", json={"credential": "x" * 20}).json()
    assert again["profile"]["username"] == profile["username"]
