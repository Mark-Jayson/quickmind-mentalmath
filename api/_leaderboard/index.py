from fastapi import APIRouter, Query

from .._lib.db import get_conn
from .._lib.models import Category

router = APIRouter()

# Each player's single best run in a category/set size: highest accuracy,
# then fastest total time, then earliest. Shared with the medal check.
BEST_RUN_PER_PLAYER_SQL = """
    SELECT DISTINCT ON (ms.user_id)
      ms.user_id, ms.score, ms.accuracy, ms.total_time_ms, ms.played_at
    FROM mathlympics_sessions ms
    WHERE ms.category = %s AND ms.set_size = %s
    ORDER BY ms.user_id, ms.accuracy DESC, ms.total_time_ms ASC, ms.played_at ASC
"""
RANK_ORDER_SQL = "best.accuracy DESC, best.total_time_ms ASC, best.played_at ASC"


@router.get("/leaderboard")
def get_leaderboard(
    category: Category = Query("2x2"),
    set_size: int = Query(10),
):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            WITH best AS ({BEST_RUN_PER_PLAYER_SQL})
            SELECT
              ROW_NUMBER() OVER (ORDER BY {RANK_ORDER_SQL}) AS rank,
              p.username,
              p.display_name,
              p.avatar_url,
              best.score,
              best.accuracy,
              best.total_time_ms,
              best.played_at
            FROM best
            JOIN profiles p ON p.id = best.user_id
            ORDER BY {RANK_ORDER_SQL}
            LIMIT 100
            """,
            (category, set_size),
        )
        return cur.fetchall()
