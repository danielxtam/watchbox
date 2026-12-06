import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .db import REPO_ROOT, init_db
from .routers import actors, genres, media, stats


def get_static_dir() -> Path:
    """Where the built frontend lives (created by `npm run build`)."""
    return Path(os.environ.get("WATCHBOX_STATIC_DIR", REPO_ROOT / "frontend" / "dist"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # builds the database from db/*.sql on first run
    yield


app = FastAPI(
    title="WatchBox API",
    description="Read-only movie catalog plus list statistics. "
    "User lists are stored in the browser and never on the server.",
    version="1.0.0",
    lifespan=lifespan,
)

origins = os.environ.get(
    "WATCHBOX_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(media.router)
app.include_router(genres.router)
app.include_router(actors.router)
app.include_router(stats.router)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}


# Serve the built frontend from the same server (used in production / Docker).
# Mounted LAST so the API routes and /docs above take priority. If the frontend
# hasn't been built, nothing is mounted and the API works exactly as before.
_static_dir = get_static_dir()
if _static_dir.is_dir():
    app.mount("/", StaticFiles(directory=_static_dir, html=True), name="frontend")
