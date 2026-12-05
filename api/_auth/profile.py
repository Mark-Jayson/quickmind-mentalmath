from fastapi import APIRouter, Depends, HTTPException

from .._lib.auth import get_current_user
from .._lib.db import get_conn
from .._lib.models import ProfileUpdate

router = APIRouter()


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
    fields = updates.model_dump(exclude_unset=True)
    # Only whitelisted columns from the model can reach the SQL below.
    fields = {k: v for k, v in fields.items() if k in ("display_name", "avatar_url")}

    with get_conn() as conn, conn.cursor() as cur:
        if fields:
            assignments = ", ".join(f"{col} = %s" for col in fields)
            cur.execute(
                f"UPDATE profiles SET {assignments}, updated_at = now() WHERE id = %s RETURNING *",
                (*fields.values(), user["id"]),
            )
        else:
            cur.execute("SELECT * FROM profiles WHERE id = %s", (user["id"],))
        profile = cur.fetchone()

    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile
