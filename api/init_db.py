"""Create/upgrade the database schema and load the badge & lesson catalog.

Safe to run repeatedly (every statement is idempotent). Usage:

    python -m api.init_db
"""
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

import psycopg  # noqa: E402

from ._lib.db import get_database_url  # noqa: E402

SQL_FILES = [ROOT_DIR / "sql" / "schema.sql", ROOT_DIR / "sql" / "seed.sql"]


def main() -> int:
    url = get_database_url()
    with psycopg.connect(url, prepare_threshold=None, connect_timeout=30) as conn:
        for path in SQL_FILES:
            print(f"Applying {path.relative_to(ROOT_DIR)} ...")
            # No parameters -> simple query protocol, so a multi-statement script is fine.
            conn.execute(path.read_text(encoding="utf-8"))
        conn.commit()
    print("Database is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
