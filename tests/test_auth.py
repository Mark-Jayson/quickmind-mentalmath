import pytest

def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api").status_code == 200


def test_config_hides_google_when_unset(client):
    assert client.get("/api/config").json() == {"google_client_id": None, "email_enabled": False, "contact_email": None}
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


# ── Launch hardening ─────────────────────────────────────────

from datetime import date  # noqa: E402

from tests.helpers import db_execute  # noqa: E402


@pytest.fixture
def outbox(monkeypatch):
    """Pretend email is configured and capture what would be sent."""
    from api._lib import mailer

    sent = []
    monkeypatch.setenv("RESEND_API_KEY", "test-key")
    monkeypatch.setenv("MAIL_FROM", "QuickMind <hello@example.com>")
    monkeypatch.setenv("APP_URL", "https://quickmind.example")
    monkeypatch.setattr(mailer, "send_email", lambda to, subject, text, html: sent.append(
        {"to": to, "subject": subject, "text": text}) or True)
    return sent


def link_token(email):
    return email["text"].rsplit("token=", 1)[1].strip()


def test_children_need_a_parent_and_are_hidden_by_default(client):
    kid_year = date.today().year - 9
    body = {"email": "parent@example.com", "password": "password123", "username": "kiddo", "birth_year": kid_year}

    res = client.post("/api/auth/signup", json=body)
    assert res.status_code == 422
    assert "parent" in res.json()["detail"].lower()

    res = client.post("/api/auth/signup", json={**body, "parent_consent": True})
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["user"]["is_child"] is True
    assert data["profile"]["leaderboard_visible"] is False
    assert db_execute("SELECT parental_consent_at FROM users WHERE email = 'parent@example.com'")[0]["parental_consent_at"]

    adult = client.post("/api/auth/signup", json={
        "email": "adult@example.com", "password": "password123", "username": "grownup", "birth_year": 1990})
    assert adult.json()["user"]["is_child"] is False
    assert adult.json()["profile"]["leaderboard_visible"] is True

    future = client.post("/api/auth/signup", json={**body, "email": "x@example.com", "username": "x_future",
                                                   "birth_year": date.today().year + 1, "parent_consent": True})
    assert future.status_code == 422


def test_offensive_and_reserved_names_are_rejected(client, make_user):
    for name in ("big_ass", "sh1thead", "admin", "QuickMind_Official"):
        res = client.post("/api/auth/signup", json={"email": f"{name.lower()}@example.com", "password": "password123", "username": name})
        assert res.status_code == 422, name
    for name in ("classy_cat", "Sussex_fan", "grape99"):
        make_user(username=name)

    h = make_user(username="frank")["headers"]
    assert client.put("/api/auth/profile", headers=h, json={"display_name": "Big Ass"}).status_code == 422


def test_change_username(client, make_user):
    make_user(username="taken")
    h = make_user(username="george")["headers"]

    assert client.put("/api/auth/profile", headers=h, json={"username": "TAKEN"}).status_code == 409
    assert client.put("/api/auth/profile", headers=h, json={"username": "bad name"}).status_code == 422
    res = client.put("/api/auth/profile", headers=h, json={"username": "george_2"})
    assert res.status_code == 200 and res.json()["username"] == "george_2"
    # Changing only the letter case of your own name is fine.
    assert client.put("/api/auth/profile", headers=h, json={"username": "George_2"}).status_code == 200


def test_change_password_signs_out_other_devices(client, make_user):
    user = make_user(username="hana", password="old-password-1")
    other_device = user["headers"]

    wrong = client.post("/api/auth/change-password", headers=other_device,
                        json={"current_password": "nope-nope-1", "new_password": "new-password-1"})
    assert wrong.status_code == 400

    res = client.post("/api/auth/change-password", headers=other_device,
                      json={"current_password": "old-password-1", "new_password": "new-password-1"})
    assert res.status_code == 200
    this_device = {"Authorization": f"Bearer {res.json()['token']}"}

    assert client.get("/api/auth/me", headers=other_device).status_code == 401
    assert client.get("/api/auth/me", headers=this_device).status_code == 200
    login = client.post("/api/auth/login", json={"email": "hana@example.com", "password": "new-password-1"})
    assert login.status_code == 200


def test_delete_account_removes_everything(client, make_user):
    user = make_user(username="ivan", password="password-123")
    h = user["headers"]
    client.post("/api/lessons/progress", headers=h, json={"lesson_id": "left_to_right_addition", "quiz_score": 10})

    assert client.post("/api/auth/delete-account", headers=h, json={"password": "wrong-pass"}).status_code == 400
    assert client.post("/api/auth/delete-account", headers=h, json={"password": "password-123"}).status_code == 204

    assert client.get("/api/auth/me", headers=h).status_code == 401
    assert db_execute("SELECT count(*) AS n FROM users")[0]["n"] == 0
    assert db_execute("SELECT count(*) AS n FROM user_lesson_progress")[0]["n"] == 0
    # The username is free again.
    make_user(username="ivan", email="new-ivan@example.com")


def test_forgot_password_is_hidden_without_email_setup(client, make_user):
    make_user(username="jill")
    res = client.post("/api/auth/forgot-password", json={"email": "jill@example.com"})
    assert res.status_code == 503


def test_password_reset_flow(client, make_user, outbox):
    old = make_user(username="kate", password="forgotten-1")["headers"]
    outbox.clear()  # drop the welcome/verification email

    # Same answer for unknown emails, and nothing is sent.
    unknown = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert unknown.status_code == 200 and outbox == []

    assert client.post("/api/auth/forgot-password", json={"email": "KATE@example.com"}).status_code == 200
    assert len(outbox) == 1 and outbox[0]["to"] == "kate@example.com"
    assert "https://quickmind.example/reset-password?token=" in outbox[0]["text"]
    token = link_token(outbox[0])

    assert client.post("/api/auth/reset-password", json={"token": "x" * 40, "password": "brand-new-1"}).status_code == 400
    res = client.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-1"})
    assert res.status_code == 200
    assert res.json()["user"]["email_verified"] is True

    # The link works once, old sessions are signed out, the new password works.
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "again-new-1"}).status_code == 400
    assert client.get("/api/auth/me", headers=old).status_code == 401
    assert client.post("/api/auth/login", json={"email": "kate@example.com", "password": "brand-new-1"}).status_code == 200

    # Expired links don't work.
    client.post("/api/auth/forgot-password", json={"email": "kate@example.com"})
    db_execute("UPDATE auth_tokens SET expires_at = now() - interval '1 minute'")
    assert client.post("/api/auth/reset-password", json={"token": link_token(outbox[-1]), "password": "x-new-pass-1"}).status_code == 400


def test_email_verification(client, outbox):
    res = client.post("/api/auth/signup", json={"email": "liz@example.com", "password": "password123", "username": "liz"})
    assert res.json()["user"]["email_verified"] is False
    assert len(outbox) == 1 and "verify-email?token=" in outbox[0]["text"]

    assert client.post("/api/auth/verify-email", json={"token": link_token(outbox[0])}).json() == {"ok": True}
    h = {"Authorization": f"Bearer {res.json()['token']}"}
    assert client.get("/api/auth/me", headers=h).json()["user"]["email_verified"] is True

    # A parent gets a different email for a child's account.
    kid = client.post("/api/auth/signup", json={"email": "mum@example.com", "password": "password123", "username": "smallfry",
                                                "birth_year": date.today().year - 8, "parent_consent": True})
    assert kid.status_code == 201
    assert "your child" in outbox[-1]["text"]


def test_login_attempts_are_rate_limited(client, make_user):
    make_user(username="mallory", password="right-password")
    for _ in range(10):
        assert client.post("/api/auth/login", json={"email": "mallory@example.com", "password": "wrong-pass"}).status_code == 401
    blocked = client.post("/api/auth/login", json={"email": "mallory@example.com", "password": "right-password"})
    assert blocked.status_code == 429


def test_google_takes_over_unverified_lookalike_account(client, make_user, monkeypatch):
    """Someone signed up with another person's email; the real owner signs in with Google."""
    from api._auth import routes

    squatter = make_user(username="squatter", email="victim@example.com", password="squatter-pw")
    monkeypatch.setattr(routes, "verify_google_id_token", lambda credential: {
        "sub": "google-victim", "email": "victim@example.com", "email_verified": True, "name": "Victim"})

    res = client.post("/api/auth/google", json={"credential": "x" * 20})
    assert res.status_code == 200
    assert res.json()["user"]["has_password"] is False
    # The squatter's password and session no longer work.
    assert client.get("/api/auth/me", headers=squatter["headers"]).status_code == 401
    assert client.post("/api/auth/login", json={"email": "victim@example.com", "password": "squatter-pw"}).status_code == 401
