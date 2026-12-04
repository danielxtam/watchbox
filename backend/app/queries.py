"""All SQL lives here.

Functions take an open sqlite3 connection and return plain dicts, so they
can be tested without FastAPI. Lists of IDs are passed to SQLite as a single
JSON parameter and unpacked with json_each(), which avoids building huge
IN (...) clauses and SQLite's limit on bound parameters.
"""

import json
import sqlite3
from typing import Any

# Whitelist: user input picks a key, never a raw column name.
SORT_COLUMNS = {
    "title": "m.title COLLATE NOCASE",
    "release_year": "m.release_year",
    "duration": "m.duration_minutes",
}


def _like(text: str) -> str:
    """Build a 'contains' LIKE pattern, escaping the LIKE wildcards."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _unique(ids: list[int]) -> list[int]:
    """De-duplicate while keeping the caller's order."""
    return list(dict.fromkeys(ids))


def _genres_by_media(con: sqlite3.Connection, media_ids: list[int]) -> dict[int, list[str]]:
    rows = con.execute(
        """
        SELECT mg.media_id, g.genre_name
        FROM media_genres mg
        JOIN genres g ON g.genre_id = mg.genre_id
        WHERE mg.media_id IN (SELECT value FROM json_each(?))
        ORDER BY g.genre_name
        """,
        (json.dumps(media_ids),),
    ).fetchall()
    result: dict[int, list[str]] = {i: [] for i in media_ids}
    for row in rows:
        result[row["media_id"]].append(row["genre_name"])
    return result


def _with_genres(con: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    genres = _genres_by_media(con, [r["media_id"] for r in rows])
    return [{**dict(r), "genres": genres[r["media_id"]]} for r in rows]


# ---------------------------------------------------------------- media


def search_media(
    con: sqlite3.Connection,
    *,
    search: str | None = None,
    genres: list[str] | None = None,
    actor: str | None = None,
    year_min: int | None = None,
    year_max: int | None = None,
    max_runtime: int | None = None,
    sort: str = "title",
    order: str = "asc",
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    """Filtered, sorted, paginated media. Returns (items, total_matches).

    ``genres`` matches movies that have ANY of the given genres.
    """
    where: list[str] = []
    params: list[Any] = []

    if search:
        where.append("m.title LIKE ? ESCAPE '\\'")
        params.append(_like(search))
    if genres:
        marks = ",".join("?" * len(genres))
        where.append(
            f"""EXISTS (
                SELECT 1 FROM media_genres mg
                JOIN genres g ON g.genre_id = mg.genre_id
                WHERE mg.media_id = m.media_id AND lower(g.genre_name) IN ({marks}))"""
        )
        params.extend(g.lower() for g in genres)
    if actor:
        where.append(
            """EXISTS (
                SELECT 1 FROM media_actors ma
                JOIN actors a ON a.actor_id = ma.actor_id
                WHERE ma.media_id = m.media_id AND a.actor_name LIKE ? ESCAPE '\\')"""
        )
        params.append(_like(actor))
    if year_min is not None:
        where.append("m.release_year >= ?")
        params.append(year_min)
    if year_max is not None:
        where.append("m.release_year <= ?")
        params.append(year_max)
    if max_runtime is not None:
        where.append("m.duration_minutes <= ?")
        params.append(max_runtime)

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    direction = "DESC" if order == "desc" else "ASC"
    sort_sql = SORT_COLUMNS.get(sort, SORT_COLUMNS["title"])

    total = con.execute(f"SELECT COUNT(*) FROM media m {where_sql}", params).fetchone()[0]
    rows = con.execute(
        f"""
        SELECT m.media_id, m.title, m.release_year, m.duration_minutes
        FROM media m
        {where_sql}
        ORDER BY {sort_sql} {direction}, m.media_id
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()
    return _with_genres(con, rows), total


def get_media(con: sqlite3.Connection, media_id: int) -> dict[str, Any] | None:
    row = con.execute(
        "SELECT media_id, title, release_year, duration_minutes FROM media WHERE media_id = ?",
        (media_id,),
    ).fetchone()
    if row is None:
        return None
    media = _with_genres(con, [row])[0]
    media["cast"] = [
        dict(r)
        for r in con.execute(
            """
            SELECT a.actor_id, a.actor_name
            FROM media_actors ma
            JOIN actors a ON a.actor_id = ma.actor_id
            WHERE ma.media_id = ?
            ORDER BY a.actor_name
            """,
            (media_id,),
        )
    ]
    return media


def lookup_media(con: sqlite3.Connection, ids: list[int]) -> tuple[list[dict[str, Any]], list[int]]:
    """Resolve IDs (e.g. from an imported list) to media.

    Returns (found items in the order requested, ids that do not exist).
    """
    ids = _unique(ids)
    rows = con.execute(
        """
        SELECT media_id, title, release_year, duration_minutes
        FROM media WHERE media_id IN (SELECT value FROM json_each(?))
        """,
        (json.dumps(ids),),
    ).fetchall()
    by_id = {item["media_id"]: item for item in _with_genres(con, rows)}
    found = [by_id[i] for i in ids if i in by_id]
    missing = [i for i in ids if i not in by_id]
    return found, missing


# ---------------------------------------------------------------- genres


def list_genres(con: sqlite3.Connection) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in con.execute(
            """
            SELECT g.genre_id, g.genre_name, COUNT(mg.media_id) AS media_count
            FROM genres g
            LEFT JOIN media_genres mg ON mg.genre_id = g.genre_id
            GROUP BY g.genre_id
            ORDER BY g.genre_name
            """
        )
    ]


# ---------------------------------------------------------------- actors


def search_actors(
    con: sqlite3.Connection, *, search: str | None = None, limit: int = 20, offset: int = 0
) -> tuple[list[dict[str, Any]], int]:
    where_sql = "WHERE a.actor_name LIKE ? ESCAPE '\\'" if search else ""
    params: list[Any] = [_like(search)] if search else []

    total = con.execute(f"SELECT COUNT(*) FROM actors a {where_sql}", params).fetchone()[0]
    rows = con.execute(
        f"""
        SELECT a.actor_id, a.actor_name, COUNT(ma.media_id) AS media_count
        FROM actors a
        LEFT JOIN media_actors ma ON ma.actor_id = a.actor_id
        {where_sql}
        GROUP BY a.actor_id
        ORDER BY a.actor_name COLLATE NOCASE
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()
    return [dict(r) for r in rows], total


def get_actor(con: sqlite3.Connection, actor_id: int) -> dict[str, Any] | None:
    actor = con.execute(
        "SELECT actor_id, actor_name FROM actors WHERE actor_id = ?", (actor_id,)
    ).fetchone()
    if actor is None:
        return None
    films = con.execute(
        """
        SELECT m.media_id, m.title, m.release_year, m.duration_minutes
        FROM media_actors ma
        JOIN media m ON m.media_id = ma.media_id
        WHERE ma.actor_id = ?
        ORDER BY m.release_year DESC, m.title
        """,
        (actor_id,),
    ).fetchall()
    return {**dict(actor), "filmography": _with_genres(con, films)}


# ---------------------------------------------------------------- stats


def compute_stats(con: sqlite3.Connection, ids: list[int]) -> dict[str, Any]:
    """Aggregate statistics for a set of media IDs (e.g. one of the user's lists)."""
    ids = _unique(ids)
    id_json = json.dumps(ids)
    selected = "SELECT value FROM json_each(?)"

    summary = con.execute(
        f"""
        SELECT COUNT(*)                                   AS media_count,
               COALESCE(SUM(duration_minutes), 0)         AS total_runtime_minutes,
               ROUND(AVG(duration_minutes), 1)            AS average_runtime_minutes,
               SUM(duration_minutes IS NULL)              AS unknown_runtime_count,
               ROUND(AVG(release_year), 1)                AS average_release_year
        FROM media WHERE media_id IN ({selected})
        """,
        (id_json,),
    ).fetchone()

    def extreme(direction: str) -> dict[str, Any] | None:
        row = con.execute(
            f"""
            SELECT media_id, title, release_year, duration_minutes
            FROM media
            WHERE media_id IN ({selected}) AND duration_minutes IS NOT NULL
            ORDER BY duration_minutes {direction}, media_id LIMIT 1
            """,
            (id_json,),
        ).fetchone()
        return _with_genres(con, [row])[0] if row else None

    genres = con.execute(
        f"""
        SELECT g.genre_name AS genre, COUNT(*) AS count
        FROM media_genres mg
        JOIN genres g ON g.genre_id = mg.genre_id
        WHERE mg.media_id IN ({selected})
        GROUP BY g.genre_id
        ORDER BY count DESC, g.genre_name
        """,
        (id_json,),
    ).fetchall()

    top_actors = con.execute(
        f"""
        SELECT a.actor_id, a.actor_name, COUNT(*) AS count
        FROM media_actors ma
        JOIN actors a ON a.actor_id = ma.actor_id
        WHERE ma.media_id IN ({selected})
        GROUP BY a.actor_id
        ORDER BY count DESC, a.actor_name
        LIMIT 10
        """,
        (id_json,),
    ).fetchall()

    decades = con.execute(
        f"""
        SELECT (release_year / 10) * 10 AS decade, COUNT(*) AS count
        FROM media WHERE media_id IN ({selected})
        GROUP BY decade ORDER BY decade
        """,
        (id_json,),
    ).fetchall()

    found = con.execute(
        f"SELECT media_id FROM media WHERE media_id IN ({selected})", (id_json,)
    ).fetchall()
    found_ids = {r["media_id"] for r in found}

    return {
        **dict(summary),
        "unknown_runtime_count": summary["unknown_runtime_count"] or 0,
        "missing_ids": [i for i in ids if i not in found_ids],
        "longest": extreme("DESC"),
        "shortest": extreme("ASC"),
        "genres": [dict(r) for r in genres],
        "top_actors": [dict(r) for r in top_actors],
        "decades": [dict(r) for r in decades],
    }
