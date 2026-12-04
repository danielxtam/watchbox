import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import queries
from ..db import get_db
from ..schemas import LookupResult, MediaDetail, MediaIds, MediaPage

router = APIRouter(prefix="/api/media", tags=["media"])
Db = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("", response_model=MediaPage, summary="Search and filter the catalog")
def list_media(
    con: Db,
    search: Annotated[str | None, Query(max_length=100, description="Title contains")] = None,
    genre: Annotated[
        list[str] | None, Query(description="Repeat to allow several; matches ANY of them")
    ] = None,
    actor: Annotated[str | None, Query(max_length=100, description="Cast member name contains")] = None,
    year_min: Annotated[int | None, Query(ge=1888, le=2100)] = None,
    year_max: Annotated[int | None, Query(ge=1888, le=2100)] = None,
    max_runtime: Annotated[int | None, Query(gt=0, description="Minutes")] = None,
    sort: Literal["title", "release_year", "duration"] = "title",
    order: Literal["asc", "desc"] = "asc",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = queries.search_media(
        con,
        search=search,
        genres=genre,
        actor=actor,
        year_min=year_min,
        year_max=year_max,
        max_runtime=max_runtime,
        sort=sort,
        order=order,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.post(
    "/lookup",
    response_model=LookupResult,
    summary="Resolve media IDs, e.g. from an imported list",
)
def lookup_media(body: MediaIds, con: Db):
    items, missing = queries.lookup_media(con, body.media_ids)
    return {"items": items, "missing_ids": missing}


@router.get("/{media_id}", response_model=MediaDetail, summary="One movie with its cast")
def get_media(media_id: int, con: Db):
    media = queries.get_media(con, media_id)
    if media is None:
        raise HTTPException(status_code=404, detail="Media not found")
    return media
