"""Email/password and Google sign-in endpoints."""
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection, errors

from .._lib.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_google_id_token,
    verify_password,
)
from .._lib.db import get_conn
from .._lib.models import GoogleLoginRequest, LoginRequest, SignupRequest

router = APIRouter()


def _session_payload(conn: Connection, user_id: str, email: str) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM profiles WHERE id = %s", (user_id,))
        profile = cur.fetchone()
    return {
        "token": create_access_token(user_id, email),
        "user": {"id": str(user_id), "email": email},
        "profile": profile,
    }


def _unique_username(conn: Connection, base: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_.]", "", base)[:24] or "user"
    if len(base) < 3:
        base = f"{base}user"
    candidate = base
    with conn.cursor() as cur:
        for _ in range(10):
            cur.execute("SELECT 1 FROM profiles WHERE lower(username) = lower(%s)", (candidate,))
            if cur.fetchone() is None:
                return candidate
            candidate = f"{base}{secrets.randbelow(10000):04d}"
    return f"user_{secrets.token_hex(4)}"


@router.post("/auth/signup", status_code=201)
def signup(body: SignupRequest):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE lower(email) = %s", (body.email,))
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="An account with this email already exists")
            cur.execute("SELECT 1 FROM profiles WHERE lower(username) = lower(%s)", (body.username,))
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="That username is already taken")

            try:
                cur.execute(
                    "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id",
                    (body.email, hash_password(body.password)),
                )
                user_id = cur.fetchone()["id"]
                cur.execute(
                    "INSERT INTO profiles (id, username, display_name) VALUES (%s, %s, %s)",
                    (user_id, body.username, body.display_name or body.username),
                )
            except errors.UniqueViolation:
                # Lost a race with a concurrent signup using the same email/username.
                raise HTTPException(status_code=409, detail="Email or username already in use")

        return _session_payload(conn, user_id, body.email)


@router.post("/auth/login")
def login(body: LoginRequest):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email, password_hash FROM users WHERE lower(email) = %s", (body.email,))
            user = cur.fetchone()

        if not user or not verify_password(body.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        return _session_payload(conn, user["id"], user["email"])


@router.post("/auth/google")
def google_login(body: GoogleLoginRequest):
    claims = verify_google_id_token(body.credential)
    google_sub = claims["sub"]
    email = claims["email"].strip().lower()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email FROM users WHERE google_sub = %s", (google_sub,))
            user = cur.fetchone()

            if user is None:
                # Link to an existing email/password account (Google verified the email).
                cur.execute("SELECT id, email FROM users WHERE lower(email) = %s", (email,))
                user = cur.fetchone()
                if user is not None:
                    cur.execute("UPDATE users SET google_sub = %s WHERE id = %s", (google_sub, user["id"]))

            if user is None:
                cur.execute(
                    "INSERT INTO users (email, google_sub) VALUES (%s, %s) RETURNING id, email",
                    (email, google_sub),
                )
                user = cur.fetchone()
                username = _unique_username(conn, email.split("@")[0])
                display_name = (claims.get("name") or username)[:60]
                cur.execute(
                    "INSERT INTO profiles (id, username, display_name, avatar_url) VALUES (%s, %s, %s, %s)",
                    (user["id"], username, display_name, claims.get("picture")),
                )

        return _session_payload(conn, user["id"], user["email"])


@router.get("/auth/me")
def me(current: dict = Depends(get_current_user)):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email FROM users WHERE id = %s", (current["id"],))
            user = cur.fetchone()
            if user is None:
                raise HTTPException(status_code=401, detail="Account no longer exists")
            cur.execute("SELECT * FROM profiles WHERE id = %s", (current["id"],))
            profile = cur.fetchone()

    return {"user": {"id": str(user["id"]), "email": user["email"]}, "profile": profile}
