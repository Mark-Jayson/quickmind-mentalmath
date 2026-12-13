from fastapi import APIRouter, Depends
from psycopg import Connection
from psycopg.types.json import Jsonb

from .._leaderboard.index import BEST_RUN_PER_PLAYER_SQL, RANK_ORDER_SQL
from .._lib.auth import get_current_user
from .._lib.badges import BadgeEntry, award_badges
from .._lib.db import get_conn
from .._lib.models import SessionSubmit

router = APIRouter()

PERFECT_BADGES = {
    "2x1": "mathlympics_2x1_perfect",
    "3x1": "mathlympics_3x1_perfect",
    "2x2": "mathlympics_2x2_perfect",
    "squaring": "mathlympics_squaring_perfect",
}
MEDALS = ("medal_gold", "medal_silver", "medal_bronze")


@router.post("/mathlympics/submit", status_code=201)
def submit_session(session: SessionSubmit, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO mathlympics_sessions
                  (user_id, category, set_size, score, accuracy, total_time_ms, avg_time_ms, detail)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    user["id"],
                    session.category,
                    session.set_size,
                    session.score,
                    session.accuracy,
                    session.total_time_ms,
                    session.avg_time_ms,
                    Jsonb(session.detail) if session.detail is not None else None,
                ),
            )
            saved = cur.fetchone()

        new_badges = award_badges(conn, user["id"], milestone_badges(conn, user["id"], session))

    return {**saved, "new_badges": new_badges}


def milestone_badges(conn: Connection, user_id: str, session: SessionSubmit) -> list[BadgeEntry]:
    """Work out which badges this session qualifies for (already-earned ones are skipped later)."""
    badges: list[BadgeEntry] = ["mathlympics_first_session"]

    with conn.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM mathlympics_sessions WHERE user_id = %s", (user_id,))
        if cur.fetchone()["n"] >= 100:
            badges.append("milestone_100_sessions")

        if session.score == session.set_size and session.category in PERFECT_BADGES:
            badges.append(PERFECT_BADGES[session.category])

        if session.avg_time_ms < 5000:
            badges.append("mathlympics_speed_demon")

        if session.set_size == 40:
            badges.append("mathlympics_40_set")

        # Leaderboard top-3 medal for this category & set size (ranked by each
        # player's best run, exactly like the leaderboard page).
        cur.execute(
            f"""
            WITH best AS ({BEST_RUN_PER_PLAYER_SQL})
            SELECT best.user_id FROM best
            ORDER BY {RANK_ORDER_SQL}
            LIMIT 3
            """,
            (session.category, session.set_size),
        )
        for rank, row in enumerate(cur.fetchall()):
            if str(row["user_id"]) == str(user_id):
                badges.append((MEDALS[rank], {"category": session.category}))
                break

    return badges
