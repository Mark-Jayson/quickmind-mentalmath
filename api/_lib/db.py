"""Postgres connection pool (works with Neon's pooled or direct connection strings)."""
import os
from contextlib import contextmanager

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

_pool: ConnectionPool | None = None


def get_database_url() -> str:
    url = (os.environ.get("DATABASE_URL") or "").strip()
    # Tolerate common copy/paste slips from Neon's "Connect" dialog:
    # a leading `psql ` and surrounding quotes.
    if url.lower().startswith("psql "):
        url = url[5:].strip()
    url = url.strip("'\"").strip()
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Use your Neon connection string, e.g. "
            "postgresql://user:password@ep-xxx-pooler.region.aws.neon.tech/neondb?sslmode=require"
        )
    if not url.startswith(("postgresql://", "postgres://")):
        raise RuntimeError(
            "DATABASE_URL must start with postgresql:// (copy the connection string from Neon > Connect)."
        )
    return url


def open_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=get_database_url(),
            min_size=1,
            max_size=int(os.environ.get("DB_POOL_MAX_SIZE", "10")),
            # Neon closes idle connections (and can scale to zero), so
            # validate connections on checkout and recycle idle ones.
            check=ConnectionPool.check_connection,
            max_idle=300,
            kwargs={
                "row_factory": dict_row,
                # Neon's "-pooler" endpoint runs PgBouncer in transaction
                # mode; server-side prepared statements must be disabled.
                "prepare_threshold": None,
            },
            open=False,
        )
        _pool.open(wait=False)
    return _pool


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


@contextmanager
def get_conn():
    """Yield a pooled connection inside a transaction (committed on success)."""
    pool = open_pool()
    with pool.connection() as conn:
        yield conn
