"""Mathlympics games: the server deals the questions and marks the answers.

1. POST /mathlympics/start  -> the server creates the questions, stores them
   (with answers) and returns them without answers.
2. POST /mathlympics/submit -> the player sends their answers and per-question
   times; the server marks them, saves the session and awards badges.

The recorded time can't be much shorter than the real time between start
and submit, so a made-up "1 second" run isn't possible.
"""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection
from psycopg.types.json import Jsonb

from .._leaderboard.index import BEST_RUN_PER_PLAYER_SQL, RANK_ORDER_SQL
from .._lib.auth import get_current_user
from .._lib.badges import BadgeEntry, award_badges
from .._lib.db import get_conn
from .._lib.models import GameStart, GameSubmit
from .._lib.ratelimit import limit
from . import questions as qgen

router = APIRouter()

PERFECT_BADGES = {
    "2x1": "mathlympics_2x1_perfect",
    "3x1": "mathlympics_3x1_perfect",
    "2x2": "mathlympics_2x2_perfect",
    "squaring": "mathlympics_squaring_perfect",
}
MEDALS = ("medal_gold", "medal_silver", "medal_bronze")

# Network round trips are counted in the server's clock but not the player's.
LATENCY_GRACE_MS = 2000
# Nobody reads, solves and types an answer faster than this.
MIN_MS_PER_QUESTION = 400
GAME_EXPIRY = timedelta(hours=2)


@router.post("/mathlympics/start", status_code=201)
def start_game(body: GameStart, user: dict = Depends(get_current_user)):
    limit(f"game-start:{user['id']}", 30, 60, "You're starting games too quickly. Please wait a moment.")
    questions = qgen.generate(body.category, body.set_size)

    with get_conn() as conn, conn.cursor() as cur:
        # Housekeeping: games that were started but never finished.
        cur.execute("DELETE FROM mathlympics_games WHERE started_at < now() - interval '1 day'")
        cur.execute(
            """
            INSERT INTO mathlympics_games (user_id, category, set_size, questions)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (user["id"], body.category, body.set_size, Jsonb(questions)),
        )
        game_id = cur.fetchone()["id"]

    return {"game_id": str(game_id), "questions": qgen.public_view(questions)}


@router.post("/mathlympics/submit", status_code=201)
def submit_game(body: GameSubmit, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        with conn.cursor() as cur:
            # Deleting the game makes each one submittable exactly once.
            cur.execute(
                """
                DELETE FROM mathlympics_games
                WHERE id = %s AND user_id = %s
                RETURNING category, set_size, questions,
                          (EXTRACT(EPOCH FROM (now() - started_at)) * 1000)::bigint AS elapsed_ms
                """,
                (body.game_id, user["id"]),
            )
            game = cur.fetchone()
            if game is None:
                raise HTTPException(status_code=404, detail="This game has already been submitted or doesn't exist.")
            if game["elapsed_ms"] > GAME_EXPIRY.total_seconds() * 1000:
                raise HTTPException(status_code=410, detail="This game expired. Please start a new one.")

            questions = game["questions"]
            if len(body.answers) != len(questions):
                raise HTTPException(status_code=422, detail="Every question needs an answer.")

            detail = []
            for q, answer, time_ms in zip(questions, body.answers, body.times_ms):
                detail.append({
                    "question": q["display"],
                    "correctAnswer": q["answer"],
                    "userAnswer": answer,
                    "isCorrect": qgen.is_correct(q, answer),
                    "timeMs": time_ms,
                })

            score = sum(d["isCorrect"] for d in detail)
            n = len(questions)
            total_ms = recorded_time_ms(sum(body.times_ms), game["elapsed_ms"], n)

            cur.execute(
                """
                INSERT INTO mathlympics_sessions
                  (user_id, category, set_size, score, accuracy, total_time_ms, avg_time_ms, detail)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (user["id"], game["category"], game["set_size"], score, score / n, total_ms, round(total_ms / n), Jsonb(detail)),
            )
            saved = cur.fetchone()

        new_badges = award_badges(conn, user["id"], milestone_badges(conn, user["id"], saved))

    return {**saved, "new_badges": new_badges}


def recorded_time_ms(client_total_ms: int, server_elapsed_ms: int, n_questions: int) -> int:
    """The player's own timing, kept within what the server actually saw.

    It can't be shorter than the real time minus a little network delay, nor
    longer than the real time, nor faster than humanly possible.
    """
    lower = max(server_elapsed_ms - LATENCY_GRACE_MS, n_questions * MIN_MS_PER_QUESTION)
    upper = max(server_elapsed_ms, lower)
    return int(min(max(client_total_ms, lower), upper))


def milestone_badges(conn: Connection, user_id: str, session: dict) -> list[BadgeEntry]:
    """Work out which badges this session qualifies for (already-earned ones are skipped later)."""
    badges: list[BadgeEntry] = ["mathlympics_first_session"]

    with conn.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM mathlympics_sessions WHERE user_id = %s", (user_id,))
        if cur.fetchone()["n"] >= 100:
            badges.append("milestone_100_sessions")

        if session["score"] == session["set_size"] and session["category"] in PERFECT_BADGES:
            badges.append(PERFECT_BADGES[session["category"]])

        if session["avg_time_ms"] < 5000:
            badges.append("mathlympics_speed_demon")

        if session["set_size"] == 40:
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
            (session["category"], session["set_size"]),
        )
        for rank, row in enumerate(cur.fetchall()):
            if str(row["user_id"]) == str(user_id):
                badges.append((MEDALS[rank], {"category": session["category"]}))
                break

    return badges
