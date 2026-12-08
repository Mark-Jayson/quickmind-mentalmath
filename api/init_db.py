"""Create/upgrade the database schema and load the badge & lesson catalog.

The API runs this automatically on startup, so a fresh Neon database works
without any manual step. It is idempotent and safe to run repeatedly. To run
it by hand:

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

# Arbitrary constant: serializes concurrent migrations (e.g. two replicas starting at once).
MIGRATION_LOCK_KEY = 7_401_202_611


def apply_schema(url: str | None = None, verbose: bool = True) -> None:
    url = url or get_database_url()
    with psycopg.connect(url, prepare_threshold=None, connect_timeout=30) as conn:
        # Transaction-scoped lock: works through Neon's PgBouncer pooler and is
        # released automatically at commit/rollback.
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_LOCK_KEY,))
        for path in SQL_FILES:
            if verbose:
                print(f"Applying {path.relative_to(ROOT_DIR)} ...", flush=True)
            # No parameters -> simple query protocol, so a multi-statement script is fine.
            conn.execute(path.read_text(encoding="utf-8"))
        conn.commit()
    if verbose:
        print("Database is ready.", flush=True)


def main() -> int:
    apply_schema()
    return 0


if __name__ == "__main__":
    sys.exit(main())
