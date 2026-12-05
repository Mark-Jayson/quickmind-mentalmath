from fastapi import APIRouter, Depends, Query

from .._lib.auth import get_current_user
from .._lib.db import get_conn

router = APIRouter()


@router.get("/mathlympics/history")
def get_history(
    limit: int = Query(50, ge=1, le=100),
    user: dict = Depends(get_current_user),
):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT * FROM mathlympics_sessions
            WHERE user_id = %s
            ORDER BY played_at DESC
            LIMIT %s
            """,
            (user["id"], limit),
        )
        return cur.fetchall()
