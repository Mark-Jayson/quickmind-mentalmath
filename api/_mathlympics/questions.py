"""Server-side Mathlympics question generation and answer checking.

Questions are created and marked on the server so leaderboard results can't
be forged by posting made-up scores. Mirrors the categories in the
frontend's useQuestionGenerator.
"""
import random
from datetime import date, timedelta

_rng = random.SystemRandom()

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_FIRST_DATE = date(1950, 1, 1)
_DATE_SPAN_DAYS = (date(2050, 12, 31) - _FIRST_DATE).days


def _rand_int(lo: int, hi: int) -> int:
    """Random integer in [lo, hi], skipping multiples of 10 (they're too easy)."""
    while True:
        n = _rng.randint(lo, hi)
        if n % 10:
            return n


def _product(a: int, b: int) -> dict:
    return {"display": f"{a} × {b}", "answer": a * b}


def _day_of_week() -> dict:
    d = _FIRST_DATE + timedelta(days=_rng.randint(0, _DATE_SPAN_DAYS))
    return {"display": f"{d:%B} {d.day}, {d.year}", "answer": WEEKDAYS[d.weekday()], "text": True}


GENERATORS = {
    "2x1": lambda: _product(_rand_int(10, 99), _rand_int(2, 9)),
    "3x1": lambda: _product(_rand_int(100, 999), _rand_int(2, 9)),
    "2x2": lambda: _product(_rand_int(10, 99), _rand_int(10, 99)),
    "squaring": lambda: (lambda a: {"display": f"{a}²", "answer": a * a})(_rand_int(10, 99)),
    "multiples_11": lambda: _product(_rand_int(10, 90), 11),
    "day_of_week": _day_of_week,
}


def generate(category: str, count: int) -> list[dict]:
    return [GENERATORS[category]() for _ in range(count)]


def is_correct(question: dict, answer) -> bool:
    if answer is None:
        return False
    if question.get("text"):
        return str(answer).strip().lower() == str(question["answer"]).lower()
    try:
        return int(str(answer).strip()) == question["answer"]
    except (TypeError, ValueError):
        return False


def public_view(questions: list[dict]) -> list[dict]:
    """What the player sees before answering: no answers."""
    return [{"display": q["display"], "text": bool(q.get("text"))} for q in questions]
