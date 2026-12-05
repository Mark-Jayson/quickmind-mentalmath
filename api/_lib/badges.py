"""Badge awarding shared by lessons and Mathlympics."""
from typing import Iterable, Optional, Tuple, Union

from psycopg import Connection
from psycopg.types.json import Jsonb

BadgeEntry = Union[str, Tuple[str, Optional[dict]]]


def award_badges(conn: Connection, user_id: str, entries: Iterable[BadgeEntry]) -> list[dict]:
    """Award badges the user doesn't already have and credit their XP.

    Each entry is a badge id, or a (badge_id, metadata) tuple. A badge with
    metadata (e.g. a medal for a specific category) can be earned once per
    distinct metadata value. Duplicates are skipped atomically via the
    unique index on user_badges, so concurrent requests can't double-award.
    Returns the newly awarded badges (with metadata attached).
    """
    new_badges: list[dict] = []
    xp_earned = 0

    with conn.cursor() as cur:
        for entry in entries:
            badge_id, metadata = entry if isinstance(entry, tuple) else (entry, None)

            cur.execute(
                """
                INSERT INTO user_badges (user_id, badge_id, metadata)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
                RETURNING id
                """,
                (user_id, badge_id, Jsonb(metadata) if metadata else None),
            )
            if cur.fetchone() is None:
                continue  # already earned

            cur.execute("SELECT * FROM badges WHERE id = %s", (badge_id,))
            badge = cur.fetchone()
            if badge:
                badge = dict(badge)
                if metadata:
                    badge["metadata"] = metadata
                xp_earned += badge.get("xp_reward") or 0
                new_badges.append(badge)

        if xp_earned > 0:
            cur.execute(
                "UPDATE profiles SET xp = xp + %s, updated_at = now() WHERE id = %s",
                (xp_earned, user_id),
            )

    return new_badges
