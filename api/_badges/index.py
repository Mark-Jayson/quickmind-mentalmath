from fastapi import APIRouter, Depends

from .._lib.auth import get_current_user
from .._lib.db import get_conn

router = APIRouter()


@router.get("/badges")
def get_badges(user: dict = Depends(get_current_user)):
    """Badges earned by the current user (most recent first)."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT b.*, ub.earned_at, ub.metadata
            FROM user_badges ub
            JOIN badges b ON b.id = ub.badge_id
            WHERE ub.user_id = %s
            ORDER BY ub.earned_at DESC
            """,
            (user["id"],),
        )
        return cur.fetchall()


@router.get("/badges/all")
def get_all_badges():
    """The full badge catalog (public)."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM badges ORDER BY category, xp_reward, id")
        return cur.fetchall()
