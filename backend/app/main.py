import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db
from .routers import actors, genres, media, stats


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # builds the database from db/*.sql on first run
    yield


app = FastAPI(
    title="WatchBox API",
    description="Read-only movie catalog plus list statistics. "
    "User lists are stored in the browser and never on the server.",
    version="0.1.0",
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
