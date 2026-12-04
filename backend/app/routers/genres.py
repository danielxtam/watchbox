import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends

from .. import queries
from ..db import get_db
from ..schemas import GenreOut

router = APIRouter(prefix="/api/genres", tags=["genres"])
Db = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("", response_model=list[GenreOut], summary="All genres with movie counts")
def list_genres(con: Db):
    return queries.list_genres(con)
