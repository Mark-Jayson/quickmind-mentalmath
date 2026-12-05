from fastapi import APIRouter, Depends, HTTPException

from .._lib.auth import get_current_user
from .._lib.badges import award_badges
from .._lib.db import get_conn
from .._lib.models import LessonComplete

router = APIRouter()


@router.get("/lessons/progress")
def get_progress(user: dict = Depends(get_current_user)):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM user_lesson_progress WHERE user_id = %s", (user["id"],))
        return cur.fetchall()


@router.post("/lessons/progress", status_code=201)
def complete_lesson(completion: LessonComplete, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, badge_id FROM lessons WHERE id = %s", (completion.lesson_id,))
            lesson = cur.fetchone()
            if lesson is None:
                raise HTTPException(status_code=404, detail="Lesson not found")

            # Re-taking a lesson keeps the best quiz score.
            cur.execute(
                """
                INSERT INTO user_lesson_progress (user_id, lesson_id, completed, quiz_score, completed_at)
                VALUES (%s, %s, true, %s, now())
                ON CONFLICT (user_id, lesson_id) DO UPDATE SET
                  completed = true,
                  quiz_score = GREATEST(user_lesson_progress.quiz_score, EXCLUDED.quiz_score),
                  completed_at = COALESCE(user_lesson_progress.completed_at, EXCLUDED.completed_at)
                RETURNING *
                """,
                (user["id"], completion.lesson_id, completion.quiz_score),
            )
            progress = cur.fetchone()

            to_award = []
            if lesson["badge_id"]:
                to_award.append(lesson["badge_id"])

            # Milestone: every lesson in the curriculum completed.
            cur.execute(
                """
                SELECT
                  (SELECT count(*) FROM lessons) AS total,
                  (SELECT count(*) FROM user_lesson_progress ulp
                     JOIN lessons l ON l.id = ulp.lesson_id
                    WHERE ulp.user_id = %s AND ulp.completed) AS done
                """,
                (user["id"],),
            )
            counts = cur.fetchone()
            if counts["total"] > 0 and counts["done"] >= counts["total"]:
                to_award.append("milestone_all_lessons")

        new_badges = award_badges(conn, user["id"], to_award)

    return {**progress, "new_badges": new_badges}
