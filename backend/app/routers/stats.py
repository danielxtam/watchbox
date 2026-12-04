import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends

from .. import queries
from ..db import get_db
from ..schemas import MediaIds, StatsOut

router = APIRouter(prefix="/api/stats", tags=["stats"])
Db = Annotated[sqlite3.Connection, Depends(get_db)]


@router.post("", response_model=StatsOut, summary="Statistics for a set of media IDs")
def stats(body: MediaIds, con: Db):
    """Total runtime, genre and decade breakdowns, and most common actors for
    the movies in a list. The list itself lives in the browser; the client
    sends just the IDs."""
    return queries.compute_stats(con, body.media_ids)
