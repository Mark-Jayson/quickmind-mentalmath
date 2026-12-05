import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root for local development (Railway injects real env vars).
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.gzip import GZipMiddleware  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from ._auth.profile import router as profile_router  # noqa: E402
from ._auth.routes import router as auth_router  # noqa: E402
from ._badges.index import router as badges_router  # noqa: E402
from ._leaderboard.index import router as leaderboard_router  # noqa: E402
from ._lessons.index import router as lessons_index_router  # noqa: E402
from ._lessons.progress import router as lessons_progress_router  # noqa: E402
from ._lib.auth import check_config, google_client_id  # noqa: E402
from ._lib.db import close_pool, open_pool  # noqa: E402
from ._mathlympics.history import router as mathlympics_history_router  # noqa: E402
from ._mathlympics.submit import router as mathlympics_submit_router  # noqa: E402


@asynccontextmanager
async def lifespan(_app: FastAPI):
    check_config()
    open_pool()
    yield
    close_pool()


app = FastAPI(title="Quickmind API", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)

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
    return {"google_client_id": google_client_id()}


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
        return FileResponse(DIST_DIR / "index.html", headers={"Cache-Control": "no-cache"})
