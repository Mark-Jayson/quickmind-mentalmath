"""Password hashing, JWT session tokens and Google ID-token verification."""
import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import HTTPException, Request

from .db import get_conn

JWT_ALGORITHM = "HS256"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"

_google_jwks_client: jwt.PyJWKClient | None = None


def _jwt_secret() -> str:
    secret = os.environ.get("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is not set. Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\"")
    return secret


def _token_ttl() -> timedelta:
    return timedelta(days=int(os.environ.get("JWT_EXPIRES_DAYS", "7")))


def check_config() -> None:
    """Fail fast at startup if auth is misconfigured."""
    _jwt_secret()


# ── Passwords ────────────────────────────────────────────────

def hash_password(password: str) -> str:
    # bcrypt only uses the first 72 bytes; truncate explicitly so bcrypt>=4.1 doesn't raise.
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("utf-8"))
    except ValueError:
        return False


# ── Session tokens ───────────────────────────────────────────

def create_access_token(user_id: str, email: str, token_version: int = 0) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "tv": token_version,  # bumped on password change/reset to sign out other devices
        "iat": now,
        "exp": now + _token_ttl(),
    }
    return jwt.encode(payload, _jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, _jwt_secret(), algorithms=[JWT_ALGORITHM], options={"require": ["sub", "exp"]})


def get_current_user(request: Request) -> dict:
    """FastAPI dependency: extract and verify the Bearer token."""
    auth_header = request.headers.get("authorization", "")
    scheme, _, token = auth_header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Missing or invalid token")

    try:
        payload = decode_access_token(token.strip())
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired, please sign in again")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Make sure the account still exists and this session wasn't signed out
    # by a password change.
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT email, token_version FROM users WHERE id = %s", (payload["sub"],))
        row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    if row["token_version"] != payload.get("tv", 0):
        raise HTTPException(status_code=401, detail="Session expired, please sign in again")

    return {"id": payload["sub"], "email": row["email"]}


# ── Google Sign-In ───────────────────────────────────────────

def google_client_id() -> str | None:
    return os.environ.get("GOOGLE_CLIENT_ID") or None


def verify_google_id_token(credential: str) -> dict:
    """Verify a Google Identity Services ID token and return its claims."""
    client_id = google_client_id()
    if not client_id:
        raise HTTPException(status_code=400, detail="Google sign-in is not configured")

    global _google_jwks_client
    if _google_jwks_client is None:
        _google_jwks_client = jwt.PyJWKClient(GOOGLE_JWKS_URL, cache_keys=True)

    try:
        signing_key = _google_jwks_client.get_signing_key_from_jwt(credential)
        claims = jwt.decode(
            credential,
            signing_key.key,
            algorithms=["RS256"],
            audience=client_id,
            options={"require": ["iss", "sub", "aud", "exp"]},
        )
    except (jwt.InvalidTokenError, jwt.PyJWKClientError) as exc:
        raise HTTPException(status_code=401, detail="Invalid Google credential") from exc

    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise HTTPException(status_code=401, detail="Invalid Google credential")
    if not claims.get("email") or not claims.get("email_verified"):
        raise HTTPException(status_code=401, detail="Google account email is not verified")

    return claims
