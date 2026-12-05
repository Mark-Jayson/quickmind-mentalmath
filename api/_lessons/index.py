from fastapi import APIRouter

from .._lib.db import get_conn

router = APIRouter()


@router.get("/lessons")
def get_lessons():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM lessons ORDER BY sort_order ASC")
        return cur.fetchall()
