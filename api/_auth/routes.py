"""Accounts: sign-up, sign-in (email or Google), password reset, email
verification, password change and account deletion."""
import hashlib
import re
import secrets
import unicodedata
from datetime import date, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from psycopg import Connection, errors

from .._lib import mailer
from .._lib.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_google_id_token,
    verify_password,
)
from .._lib.db import get_conn
from .._lib.models import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    GoogleLoginRequest,
    LoginRequest,
    ResetPasswordRequest,
    SignupRequest,
    VerifyEmailRequest,
)
from .._lib.names import problem_with
from .._lib.ratelimit import client_ip, limit

router = APIRouter()

RESET_TTL = timedelta(hours=1)
VERIFY_TTL = timedelta(days=3)


# ── Helpers ──────────────────────────────────────────────────

def is_child(birth_year: int | None) -> bool:
    """Under 13 (or possibly 13 but not sure yet): counted as a child account.

    Only the birth year is stored, so anyone who might still be 12 is treated
    as a child. This errs on the side of protecting kids.
    """
    return birth_year is not None and date.today().year - birth_year <= 13


def _session_payload(conn: Connection, user_id) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, email, email_verified, birth_year, token_version, password_hash IS NOT NULL AS has_password FROM users WHERE id = %s",
            (user_id,),
        )
        user = cur.fetchone()
        cur.execute("SELECT * FROM profiles WHERE id = %s", (user_id,))
        profile = cur.fetchone()
    return {
        "token": create_access_token(user["id"], user["email"], user["token_version"]),
        "user": _public_user(user),
        "profile": profile,
    }


def _public_user(user: dict) -> dict:
    return {
        "id": str(user["id"]),
        "email": user["email"],
        "email_verified": user["email_verified"],
        "is_child": is_child(user["birth_year"]),
        "has_password": user["has_password"],
    }


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _issue_token(conn: Connection, user_id, purpose: str, ttl: timedelta) -> str:
    """Create a one-time token; any earlier unused token for the same purpose stops working."""
    raw = secrets.token_urlsafe(32)
    with conn.cursor() as cur:
        cur.execute("DELETE FROM auth_tokens WHERE user_id = %s AND purpose = %s", (user_id, purpose))
        cur.execute(
            "INSERT INTO auth_tokens (token_hash, user_id, purpose, expires_at) VALUES (%s, %s, %s, now() + %s)",
            (_hash_token(raw), user_id, purpose, ttl),
        )
    return raw


def _consume_token(conn: Connection, raw: str, purpose: str):
    """Use up a token. Returns the user id, or None if it's wrong, used or expired."""
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE auth_tokens SET used_at = now()
            WHERE token_hash = %s AND purpose = %s AND used_at IS NULL AND expires_at > now()
            RETURNING user_id
            """,
            (_hash_token(raw), purpose),
        )
        row = cur.fetchone()
    return row["user_id"] if row else None


def _send_verification(background: BackgroundTasks, conn: Connection, user_id, email: str, for_child: bool) -> None:
    if mailer.email_enabled():
        token = _issue_token(conn, user_id, "verify_email", VERIFY_TTL)
        background.add_task(mailer.send_verification, email, token, for_child)


def _username_base(name: str | None) -> str:
    """'José María' -> 'josemaria' (ASCII letters/digits only, max 20 chars)."""
    ascii_name = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]", "", ascii_name.lower())[:20]
    if len(base) < 3 or problem_with(base):
        return "player"
    return base


def _unique_username(conn: Connection, base: str) -> str:
    """Pick an unused `<base><4 digits>` username, e.g. 'mark4821'.

    Usernames are public (leaderboard), so they're built from the person's
    name rather than their email address.
    """
    with conn.cursor() as cur:
        for _ in range(20):
            candidate = f"{base}{secrets.randbelow(10000):04d}"
            cur.execute("SELECT 1 FROM profiles WHERE lower(username) = lower(%s)", (candidate,))
            if cur.fetchone() is None:
                return candidate
    return f"player_{secrets.token_hex(4)}"


# ── Sign up / sign in ────────────────────────────────────────

@router.post("/auth/signup", status_code=201)
def signup(body: SignupRequest, request: Request, background: BackgroundTasks):
    limit(f"signup:{client_ip(request)}", 10, 3600, "Too many accounts created from this network. Please try again later.")

    if body.birth_year is not None and body.birth_year > date.today().year:
        raise HTTPException(status_code=422, detail="Please enter a valid birth year.")
    child = is_child(body.birth_year)
    if child and not body.parent_consent:
        raise HTTPException(
            status_code=422,
            detail="A parent or guardian needs to create this account and agree to the Privacy Policy.",
        )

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
                    """
                    INSERT INTO users (email, password_hash, birth_year, parental_consent_at)
                    VALUES (%s, %s, %s, CASE WHEN %s THEN now() END)
                    RETURNING id
                    """,
                    (body.email, hash_password(body.password), body.birth_year, child),
                )
                user_id = cur.fetchone()["id"]
                cur.execute(
                    # Children are hidden from public leaderboards unless a parent turns it on.
                    "INSERT INTO profiles (id, username, display_name, leaderboard_visible) VALUES (%s, %s, %s, %s)",
                    (user_id, body.username, body.display_name or body.username, not child),
                )
            except errors.UniqueViolation:
                # Lost a race with a concurrent signup using the same email/username.
                raise HTTPException(status_code=409, detail="Email or username already in use")

        _send_verification(background, conn, user_id, body.email, child)
        return _session_payload(conn, user_id)


@router.post("/auth/login")
def login(body: LoginRequest, request: Request):
    limit(f"login-ip:{client_ip(request)}", 30, 600)
    limit(f"login-email:{body.email}", 10, 600)

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, password_hash FROM users WHERE lower(email) = %s", (body.email,))
            user = cur.fetchone()

        if not user or not verify_password(body.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        return _session_payload(conn, user["id"])


@router.post("/auth/google")
def google_login(body: GoogleLoginRequest, request: Request):
    limit(f"google:{client_ip(request)}", 30, 600)
    claims = verify_google_id_token(body.credential)
    google_sub = claims["sub"]
    email = claims["email"].strip().lower()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE google_sub = %s", (google_sub,))
            user = cur.fetchone()

            if user is None:
                # Link to an existing email/password account (Google verified the email).
                cur.execute("SELECT id, email_verified FROM users WHERE lower(email) = %s", (email,))
                user = cur.fetchone()
                if user is not None:
                    if user["email_verified"]:
                        cur.execute("UPDATE users SET google_sub = %s WHERE id = %s", (google_sub, user["id"]))
                    else:
                        # Nobody proved they own this address before, so whoever set the
                        # password may not be its owner. The Google owner takes over:
                        # drop that password and sign out its sessions.
                        cur.execute(
                            """
                            UPDATE users SET google_sub = %s, email_verified = true, password_hash = NULL,
                                             token_version = token_version + 1
                            WHERE id = %s
                            """,
                            (google_sub, user["id"]),
                        )

            if user is None:
                cur.execute(
                    "INSERT INTO users (email, google_sub, email_verified) VALUES (%s, %s, true) RETURNING id",
                    (email, google_sub),
                )
                user = cur.fetchone()
                username = _unique_username(conn, _username_base(claims.get("given_name") or claims.get("name")))
                display_name = " ".join((claims.get("name") or "").split())[:60]
                if not display_name or problem_with(display_name):
                    display_name = username
                # The Google profile photo isn't stored: the app doesn't show photos.
                cur.execute(
                    "INSERT INTO profiles (id, username, display_name) VALUES (%s, %s, %s)",
                    (user["id"], username, display_name),
                )

        return _session_payload(conn, user["id"])


@router.get("/auth/me")
def me(current: dict = Depends(get_current_user)):
    with get_conn() as conn:
        payload = _session_payload(conn, current["id"])
    return {"user": payload["user"], "profile": payload["profile"]}


# ── Email links: password reset and verification ─────────────

@router.post("/auth/forgot-password")
def forgot_password(body: ForgotPasswordRequest, request: Request, background: BackgroundTasks):
    if not mailer.email_enabled():
        raise HTTPException(status_code=503, detail="Password reset by email isn't available yet. Please contact the site owner.")
    limit(f"forgot-ip:{client_ip(request)}", 10, 3600)
    limit(f"forgot-email:{body.email}", 3, 3600)

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email FROM users WHERE lower(email) = %s", (body.email,))
            user = cur.fetchone()
        if user:
            token = _issue_token(conn, user["id"], "reset_password", RESET_TTL)
            background.add_task(mailer.send_password_reset, user["email"], token)

    # Same answer either way, so this can't be used to find out who has an account.
    return {"ok": True, "message": "If an account exists for that email, we've sent a link to reset the password."}


@router.post("/auth/reset-password")
def reset_password(body: ResetPasswordRequest, request: Request):
    limit(f"reset-ip:{client_ip(request)}", 20, 3600)
    with get_conn() as conn:
        user_id = _consume_token(conn, body.token, "reset_password")
        if user_id is None:
            raise HTTPException(status_code=400, detail="This reset link is invalid or has expired. Please request a new one.")
        with conn.cursor() as cur:
            # Using the emailed link proves they own the address. Signing out
            # everywhere else keeps out anyone who knew the old password.
            cur.execute(
                """
                UPDATE users SET password_hash = %s, email_verified = true, token_version = token_version + 1
                WHERE id = %s
                """,
                (hash_password(body.password), user_id),
            )
        return _session_payload(conn, user_id)


@router.post("/auth/verify-email")
def verify_email(body: VerifyEmailRequest, request: Request):
    limit(f"verify-ip:{client_ip(request)}", 30, 3600)
    with get_conn() as conn:
        user_id = _consume_token(conn, body.token, "verify_email")
        if user_id is None:
            raise HTTPException(status_code=400, detail="This link is invalid or has expired. Sign in and send a new one from Settings.")
        with conn.cursor() as cur:
            cur.execute("UPDATE users SET email_verified = true WHERE id = %s", (user_id,))
    return {"ok": True}


@router.post("/auth/resend-verification")
def resend_verification(background: BackgroundTasks, current: dict = Depends(get_current_user)):
    if not mailer.email_enabled():
        raise HTTPException(status_code=503, detail="Email isn't set up on this site yet.")
    limit(f"resend-verify:{current['id']}", 3, 3600, "We've sent a few emails already. Please check your inbox and spam folder.")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT email, email_verified, birth_year FROM users WHERE id = %s", (current["id"],))
            user = cur.fetchone()
        if not user["email_verified"]:
            _send_verification(background, conn, current["id"], user["email"], is_child(user["birth_year"]))
    return {"ok": True, "already_verified": user["email_verified"]}


# ── Account settings ─────────────────────────────────────────

@router.post("/auth/change-password")
def change_password(body: ChangePasswordRequest, current: dict = Depends(get_current_user)):
    limit(f"change-password:{current['id']}", 10, 3600)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT password_hash FROM users WHERE id = %s", (current["id"],))
            existing = cur.fetchone()["password_hash"]
            # Google-only accounts can add a password without a current one.
            if existing and not verify_password(body.current_password or "", existing):
                raise HTTPException(status_code=400, detail="Your current password is incorrect.")
            cur.execute(
                "UPDATE users SET password_hash = %s, token_version = token_version + 1 WHERE id = %s",
                (hash_password(body.new_password), current["id"]),
            )
        # A fresh token keeps this device signed in; other devices are signed out.
        return _session_payload(conn, current["id"])


@router.post("/auth/delete-account", status_code=204)
def delete_account(body: DeleteAccountRequest, current: dict = Depends(get_current_user)):
    limit(f"delete-account:{current['id']}", 10, 3600)
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT u.password_hash, p.username FROM users u JOIN profiles p ON p.id = u.id WHERE u.id = %s",
            (current["id"],),
        )
        row = cur.fetchone()
        if row["password_hash"]:
            if not verify_password(body.password or "", row["password_hash"]):
                raise HTTPException(status_code=400, detail="That password is incorrect.")
        elif (body.confirm_username or "").strip().lower() != row["username"].lower():
            raise HTTPException(status_code=400, detail="Type your username exactly to confirm.")

        # Profiles, game history, badges, lesson progress and email links are
        # removed with it (ON DELETE CASCADE).
        cur.execute("DELETE FROM users WHERE id = %s", (current["id"],))
    return Response(status_code=204)
