import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root for local development (Railway injects real env vars).
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

import logging  # noqa: E402

from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.concurrency import run_in_threadpool  # noqa: E402
from fastapi.middleware.gzip import GZipMiddleware  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from psycopg import OperationalError  # noqa: E402
from psycopg import errors as pg_errors  # noqa: E402
from psycopg_pool import PoolTimeout  # noqa: E402

from ._auth.profile import router as profile_router  # noqa: E402
from ._auth.routes import router as auth_router  # noqa: E402
from ._badges.index import router as badges_router  # noqa: E402
from ._leaderboard.index import router as leaderboard_router  # noqa: E402
from ._lessons.index import router as lessons_index_router  # noqa: E402
from ._lessons.progress import router as lessons_progress_router  # noqa: E402
from ._lib.auth import check_config, google_client_id  # noqa: E402
from ._lib import mailer  # noqa: E402
from ._lib.db import close_pool, get_conn, open_pool  # noqa: E402
from ._mathlympics.history import router as mathlympics_history_router  # noqa: E402
from ._mathlympics.submit import router as mathlympics_submit_router  # noqa: E402
from .init_db import apply_schema  # noqa: E402

# uvicorn configures this logger, so messages show up in Railway's deploy logs.
logger = logging.getLogger("uvicorn.error")


def _auto_migrate_enabled() -> bool:
    return os.environ.get("AUTO_MIGRATE", "true").strip().lower() not in ("0", "false", "no", "off")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    check_config()
    if _auto_migrate_enabled():
        # Create/upgrade tables on boot so a fresh database works without a manual step.
        try:
            await run_in_threadpool(apply_schema, None, False)
            logger.info("Database schema is up to date.")
        except Exception as exc:
            logger.error(
                "Could not connect to / set up the database: %s. "
                "Check the DATABASE_URL variable (Neon > Connect > connection string).",
                exc,
            )
            raise
    open_pool()
    yield
    close_pool()


app = FastAPI(title="Quickmind API", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ── Error handling: log the cause, return a readable JSON message ─────────────

@app.exception_handler(PoolTimeout)
@app.exception_handler(OperationalError)
async def database_unavailable(request: Request, exc: Exception):
    logger.error("Database unavailable during %s %s: %r", request.method, request.url.path, exc)
    return JSONResponse(
        {"detail": "Can't reach the database right now. Please try again in a moment."},
        status_code=503,
    )


@app.exception_handler(pg_errors.UndefinedTable)
async def database_not_initialized(request: Request, exc: Exception):
    logger.error(
        "Database tables are missing (%s). Restart the service or run `python -m api.init_db`.", exc
    )
    return JSONResponse(
        {"detail": "The database isn't set up yet. Please try again shortly."},
        status_code=503,
    )


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    # Starlette re-raises after this, so uvicorn still logs the full traceback.
    return JSONResponse(
        {"detail": "Something went wrong on our side. Please try again."},
        status_code=500,
    )

# Note: /lessons/progress must be registered before any /lessons/{id}-style route.
for r in (
    auth_router,
    profile_router,
    lessons_progress_router,
    lessons_index_router,
    mathlympics_submit_router,
    mathlympics_history_router,
    badges_router,
    leaderboard_router,
):
    app.include_router(r, prefix="/api")


@app.get("/api")
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "quickmind-api"}


@app.get("/api/config")
def public_config():
    """Runtime config the frontend needs (no secrets)."""
    return {
        "google_client_id": google_client_id(),
        "email_enabled": mailer.email_enabled(),  # password reset & verification links
        "contact_email": os.environ.get("CONTACT_EMAIL") or None,
    }


@app.get("/api/stats")
def public_stats():
    """Real numbers for the home page (cached by the browser for a few minutes)."""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
              (SELECT count(*) FROM profiles) AS players,
              (SELECT count(*) FROM mathlympics_sessions) AS games,
              (SELECT coalesce(sum(set_size), 0) FROM mathlympics_sessions) AS problems,
              (SELECT count(*) FROM user_lesson_progress WHERE completed) AS lessons_completed
            """
        )
        stats = cur.fetchone()
    return JSONResponse(stats, headers={"Cache-Control": "public, max-age=300"})


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
def api_not_found(path: str):
    raise HTTPException(status_code=404, detail="Not found")


# ── Serve the built Vue app (dist/) with SPA fallback ──────────────────────────
DIST_DIR = Path(os.environ.get("FRONTEND_DIST", ROOT_DIR / "dist")).resolve()


class CachedStaticFiles(StaticFiles):
    """Vite emits content-hashed files under /assets, so they can be cached forever."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


if (DIST_DIR / "index.html").is_file():
    if (DIST_DIR / "assets").is_dir():
        app.mount("/assets", CachedStaticFiles(directory=DIST_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = (DIST_DIR / full_path).resolve()
        if full_path and candidate.is_file() and DIST_DIR in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(
            DIST_DIR / "index.html",
            headers={
                "Cache-Control": "no-cache",
                # Lets the Google sign-in popup message back to this page.
                "Cross-Origin-Opener-Policy": "same-origin-allow-popups",
            },
        )
