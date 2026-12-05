from fastapi import APIRouter, Query

from .._lib.db import get_conn
from .._lib.models import Category

router = APIRouter()


@router.get("/leaderboard")
def get_leaderboard(
    category: Category = Query("2x2"),
    set_size: int = Query(10),
):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
              ROW_NUMBER() OVER (ORDER BY ms.accuracy DESC, ms.total_time_ms ASC, ms.played_at ASC) AS rank,
              p.username,
              p.display_name,
              p.avatar_url,
              ms.score,
              ms.accuracy,
              ms.total_time_ms,
              ms.played_at
            FROM mathlympics_sessions ms
            JOIN profiles p ON p.id = ms.user_id
            WHERE ms.category = %s AND ms.set_size = %s
            ORDER BY ms.accuracy DESC, ms.total_time_ms ASC, ms.played_at ASC
            LIMIT 100
            """,
            (category, set_size),
        )
        return cur.fetchall()
