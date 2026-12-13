"""Shared helpers for the integration tests."""
import os

import psycopg
from psycopg.rows import dict_row


def db_execute(sql, params=()):
    """Run SQL against the test database and return the rows (as dicts)."""
    with psycopg.connect(os.environ["TEST_DATABASE_URL"], row_factory=dict_row) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else []
