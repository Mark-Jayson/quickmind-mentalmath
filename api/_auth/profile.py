from fastapi import APIRouter, Depends, HTTPException
from psycopg import errors

from .._lib.auth import get_current_user
from .._lib.db import get_conn
from .._lib.models import ProfileUpdate

router = APIRouter()

# Only these columns can be changed through the API.
EDITABLE = ("display_name", "username", "leaderboard_visible")


@router.get("/auth/profile")
def get_profile(user: dict = Depends(get_current_user)):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM profiles WHERE id = %s", (user["id"],))
        profile = cur.fetchone()
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.put("/auth/profile")
def update_profile(updates: ProfileUpdate, user: dict = Depends(get_current_user)):
    fields = {k: v for k, v in updates.model_dump(exclude_unset=True).items() if k in EDITABLE and v is not None}

    with get_conn() as conn, conn.cursor() as cur:
        if "username" in fields:
            cur.execute(
                "SELECT 1 FROM profiles WHERE lower(username) = lower(%s) AND id <> %s",
                (fields["username"], user["id"]),
            )
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="That username is already taken")

        if fields:
            assignments = ", ".join(f"{col} = %s" for col in fields)
            try:
                cur.execute(
                    f"UPDATE profiles SET {assignments}, updated_at = now() WHERE id = %s RETURNING *",
                    (*fields.values(), user["id"]),
                )
            except errors.UniqueViolation:
                raise HTTPException(status_code=409, detail="That username is already taken")
        else:
            cur.execute("SELECT * FROM profiles WHERE id = %s", (user["id"],))
        profile = cur.fetchone()

    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile
