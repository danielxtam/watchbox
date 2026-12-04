import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import queries
from ..db import get_db
from ..schemas import ActorDetail, ActorPage

router = APIRouter(prefix="/api/actors", tags=["actors"])
Db = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("", response_model=ActorPage, summary="Search actors by name")
def list_actors(
    con: Db,
    search: Annotated[str | None, Query(max_length=100, description="Name contains")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = queries.search_actors(con, search=search, limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{actor_id}", response_model=ActorDetail, summary="One actor with their filmography")
def get_actor(actor_id: int, con: Db):
    actor = queries.get_actor(con, actor_id)
    if actor is None:
        raise HTTPException(status_code=404, detail="Actor not found")
    return actor
