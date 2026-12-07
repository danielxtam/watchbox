#!/usr/bin/env python3
"""Grow db/seed.sql with real movies from TMDB (https://www.themoviedb.org).

    export TMDB_TOKEN="your key or read access token"
    python scripts/generate_seed_tmdb.py --count 1000

What it does
  * Reads the current db/seed.sql and KEEPS everything in it (same IDs).
  * Fetches top-rated movies from TMDB (title, year, runtime, genres, top cast).
  * Adds the ones not already present, then rewrites db/seed.sql.
  * Checks the new seed loads into SQLite with no foreign key errors before
    replacing the file. If anything is wrong, your current seed.sql is untouched.

Saved user files refer to movies by media_id, so IDs must never change:
  * media_id for a TMDB movie is 1,000,000 + its TMDB id, so it is the same no
    matter when or in what order you run this. Your original movies keep their IDs.
  * Running it again only adds movies that are not in the file yet.

Uses only the Python standard library. TMDB data comes with terms: see the
"Attribution" notes in the README before publishing.
"""

import argparse
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = ROOT / "db" / "seed.sql"
SCHEMA_PATH = ROOT / "db" / "schema.sql"
CACHE_DIR = Path(__file__).resolve().parent / ".tmdb_cache"

API = "https://api.themoviedb.org/3"
ID_OFFSET = 1_000_000

# TMDB genre name -> the name used in our catalog. "TV Movie" is dropped.
GENRE_MAP = {"Science Fiction": "Sci-Fi", "TV Movie": None}


# ------------------------------------------------------------ the catalog


def normalize(text: str) -> str:
    """Lowercase, strip accents, drop punctuation and spaces: 'Timothée' == 'timothee'."""
    decomposed = unicodedata.normalize("NFKD", text)
    no_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", "", no_accents.casefold())


@dataclass
class Catalog:
    genres: dict[int, str] = field(default_factory=dict)
    media: dict[int, tuple[str, int, int | None]] = field(default_factory=dict)
    actors: dict[int, str] = field(default_factory=dict)
    media_genres: set[tuple[int, int]] = field(default_factory=set)
    media_actors: set[tuple[int, int]] = field(default_factory=set)

    def __post_init__(self) -> None:
        # Lookup tables so adding a movie doesn't scan everything each time.
        self.genre_by_name = {name: gid for gid, name in self.genres.items()}
        self.title_keys = {(normalize(t), y) for t, y, _ in self.media.values()}
        self.actor_names = set(self.actors.values())
        # Hand-entered actors (small IDs) can be matched by name; TMDB actors by ID.
        self.legacy_actor_by_name = {
            normalize(n): aid for aid, n in self.actors.items() if aid < ID_OFFSET and normalize(n)
        }


_MEDIA = re.compile(
    r"INSERT INTO media \(media_id, title, release_year, duration_minutes\) "
    r"VALUES \((\d+), '((?:[^']|'')*)', (\d+), (\d+|NULL)\);"
)
_ACTOR = re.compile(r"INSERT INTO actors \(actor_id, actor_name\) VALUES \((\d+), '((?:[^']|'')*)'\);")
_GENRE = re.compile(r"INSERT INTO genres \(genre_id, genre_name\) VALUES \((\d+), '((?:[^']|'')*)'\);")
_MEDIA_GENRE = re.compile(r"INSERT INTO media_genres \(media_id, genre_id\) VALUES \((\d+), (\d+)\);")
_MEDIA_ACTOR = re.compile(r"INSERT INTO media_actors \(media_id, actor_id\) VALUES \((\d+), (\d+)\);")


def _unquote(text: str) -> str:
    return text.replace("''", "'")


def parse_seed(sql: str) -> Catalog:
    media = {
        int(m[1]): (_unquote(m[2]), int(m[3]), None if m[4] == "NULL" else int(m[4]))
        for m in _MEDIA.finditer(sql)
    }
    if not media:
        sys.exit("No movies found in the seed file. Is this the right file?")
    return Catalog(
        genres={int(m[1]): _unquote(m[2]) for m in _GENRE.finditer(sql)},
        media=media,
        actors={int(m[1]): _unquote(m[2]) for m in _ACTOR.finditer(sql)},
        media_genres={(int(m[1]), int(m[2])) for m in _MEDIA_GENRE.finditer(sql)},
        media_actors={(int(m[1]), int(m[2])) for m in _MEDIA_ACTOR.finditer(sql)},
    )


def _quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def render_seed(cat: Catalog) -> str:
    lines = [
        "-- WatchBox seed data: genres, media, actors, and the links between them.",
        "-- Catalog data only. Run AFTER schema.sql.",
        "-- Movies with IDs from 1,000,000 up were imported from TMDB by",
        "-- scripts/generate_seed_tmdb.py (media_id = 1,000,000 + the TMDB id).",
        "-- Usage:  sqlite3 watchlist.db < schema.sql && sqlite3 watchlist.db < seed.sql",
        "",
        "PRAGMA foreign_keys = ON;",
        "BEGIN TRANSACTION;",
        "",
        "-- Genres",
    ]
    lines += [f"INSERT INTO genres (genre_id, genre_name) VALUES ({i}, {_quote(n)});" for i, n in sorted(cat.genres.items())]
    lines += ["", "-- Media (duration_minutes is the runtime in minutes)"]
    for i, (title, year, minutes) in sorted(cat.media.items()):
        value = "NULL" if minutes is None else str(minutes)
        lines.append(
            f"INSERT INTO media (media_id, title, release_year, duration_minutes) "
            f"VALUES ({i}, {_quote(title)}, {year}, {value});"
        )
    lines += ["", "-- Actors"]
    lines += [f"INSERT INTO actors (actor_id, actor_name) VALUES ({i}, {_quote(n)});" for i, n in sorted(cat.actors.items())]
    lines += ["", "-- Media <-> genres"]
    lines += [f"INSERT INTO media_genres (media_id, genre_id) VALUES ({m}, {g});" for m, g in sorted(cat.media_genres)]
    lines += ["", "-- Media <-> actors"]
    lines += [f"INSERT INTO media_actors (media_id, actor_id) VALUES ({m}, {a});" for m, a in sorted(cat.media_actors)]
    lines += ["", "COMMIT;", ""]
    return "\n".join(lines)


# ------------------------------------------------- turning TMDB data into rows


def _genre_id(cat: Catalog, tmdb_name: str) -> int | None:
    name = GENRE_MAP.get(tmdb_name, tmdb_name)
    if name is None:
        return None
    if name not in cat.genre_by_name:
        new_id = max(cat.genres, default=0) + 1
        cat.genres[new_id] = name
        cat.genre_by_name[name] = new_id
    return cat.genre_by_name[name]


def _actor_id(cat: Catalog, person_id: int, name: str) -> int:
    tmdb_id = ID_OFFSET + person_id
    if tmdb_id in cat.actors:  # already imported
        return tmdb_id
    legacy = cat.legacy_actor_by_name.get(normalize(name))
    if legacy is not None:  # same name as a hand-entered actor: reuse that row
        return legacy
    if name in cat.actor_names:  # a different person who shares a name (actor names are unique)
        name = f"{name} ({person_id})"
    cat.actors[tmdb_id] = name
    cat.actor_names.add(name)
    return tmdb_id


def add_movie(cat: Catalog, detail: dict, cast_limit: int = 5) -> str:
    """Add one TMDB movie (the /movie/{id}?append_to_response=credits JSON).

    Returns 'added', 'duplicate' (already in the catalog), or 'incomplete'
    (missing a title, release year, or runtime).
    """
    title = (detail.get("title") or "").strip()
    date = detail.get("release_date") or ""
    runtime = detail.get("runtime") or 0
    if not title or not re.match(r"^\d{4}", date) or runtime <= 0 or detail.get("adult"):
        return "incomplete"
    year = int(date[:4])
    if not 1888 <= year <= 2100:
        return "incomplete"

    media_id = ID_OFFSET + int(detail["id"])
    if media_id in cat.media or (normalize(title), year) in cat.title_keys:
        return "duplicate"

    cat.media[media_id] = (title, year, int(runtime))
    cat.title_keys.add((normalize(title), year))

    for genre in detail.get("genres") or []:
        gid = _genre_id(cat, genre.get("name", ""))
        if gid is not None:
            cat.media_genres.add((media_id, gid))

    cast = (detail.get("credits") or {}).get("cast") or []
    for person in sorted(cast, key=lambda p: p.get("order", 9999))[:cast_limit]:
        name = (person.get("name") or "").strip()
        if name and "id" in person:
            cat.media_actors.add((media_id, _actor_id(cat, int(person["id"]), name)))
    return "added"


def verify(schema_sql: str, seed_sql: str) -> str:
    """Load the result into a throwaway database. Returns a summary or raises."""
    con = sqlite3.connect(":memory:")
    try:
        try:
            con.executescript(schema_sql)
            con.executescript(seed_sql)
        except sqlite3.Error as error:  # the seed turns foreign keys on, so bad links fail here
            raise ValueError(f"the generated seed does not load: {error}") from error
        problems = con.execute("PRAGMA foreign_key_check").fetchall()
        if problems:
            raise ValueError(f"{len(problems)} foreign key problems in the generated seed")
        counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("media", "actors", "genres")}
    finally:
        con.close()
    return f"{counts['media']} movies, {counts['actors']} actors, {counts['genres']} genres"


# ------------------------------------------------------------ talking to TMDB


class TMDB:
    def __init__(self, token: str) -> None:
        self.token = token

    def get(self, path: str, **params: object) -> dict:
        headers = {"accept": "application/json"}
        if len(self.token) == 32:  # a v3 API key goes in the URL...
            params["api_key"] = self.token
        else:  # ...a v4 "read access token" goes in a header
            headers["Authorization"] = f"Bearer {self.token}"
        request = urllib.request.Request(f"{API}{path}?{urllib.parse.urlencode(params)}", headers=headers)

        for attempt in range(5):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                if error.code == 401:
                    sys.exit("TMDB rejected the key or token (401). Check TMDB_TOKEN.")
                if error.code == 429:  # rate limited: wait as long as TMDB asks
                    time.sleep(int(error.headers.get("Retry-After", "2")) + 1)
                elif error.code >= 500:
                    time.sleep(2**attempt)
                else:
                    raise
            except (urllib.error.URLError, TimeoutError):
                time.sleep(2**attempt)
        raise RuntimeError(f"TMDB request failed repeatedly: {path}")


def cached_detail(client: TMDB, tmdb_id: int) -> dict:
    """Fetch one movie with its credits, remembering the answer on disk."""
    cache_file = CACHE_DIR / f"{tmdb_id}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))
    detail = client.get(f"/movie/{tmdb_id}", append_to_response="credits", language="en-US")
    CACHE_DIR.mkdir(exist_ok=True)
    cache_file.write_text(json.dumps(detail), encoding="utf-8")
    time.sleep(0.03)  # stay well inside TMDB's rate limit
    return detail


def main() -> None:
    parser = argparse.ArgumentParser(description="Add real movies from TMDB to db/seed.sql")
    parser.add_argument("--count", type=int, default=1000, help="how many NEW movies to add (default 1000)")
    parser.add_argument("--cast", type=int, default=5, help="top-billed actors to keep per movie (default 5)")
    parser.add_argument("--source", choices=["top_rated", "popular"], default="top_rated")
    args = parser.parse_args()

    token = os.environ.get("TMDB_TOKEN", "").strip()
    if not token:
        sys.exit("Set the TMDB_TOKEN environment variable first (see the top of this file).")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    catalog = parse_seed(SEED_PATH.read_text(encoding="utf-8"))
    before = len(catalog.media)
    client = TMDB(token)

    tally = {"added": 0, "duplicate": 0, "incomplete": 0}
    page = 1
    while tally["added"] < args.count and page <= 500:  # TMDB serves at most 500 pages
        listing = client.get(f"/movie/{args.source}", language="en-US", page=page)
        for item in listing.get("results", []):
            if tally["added"] >= args.count:
                break
            if ID_OFFSET + item["id"] in catalog.media:
                tally["duplicate"] += 1
                continue
            result = add_movie(catalog, cached_detail(client, item["id"]), args.cast)
            tally[result] += 1
            if result == "added" and tally["added"] % 25 == 0:
                print(f"  {tally['added']} added...", flush=True)
        if page >= listing.get("total_pages", 500):
            break
        page += 1

    new_seed = render_seed(catalog)
    try:
        summary = verify(schema_sql, new_seed)
    except Exception as error:  # nothing has been written yet
        sys.exit(f"The generated seed did not load cleanly, so {SEED_PATH.name} was NOT changed: {error}")

    # Write to a temp file first, then swap it in, so a crash can't leave half a file.
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=SEED_PATH.parent, delete=False) as tmp:
        tmp.write(new_seed)
    os.replace(tmp.name, SEED_PATH)

    print(f"Added {tally['added']} movies (skipped {tally['duplicate']} already present, "
          f"{tally['incomplete']} missing data). Catalog grew from {before} to {len(catalog.media)}.")
    print(f"Verified: {summary}.")
    print("Next: from backend/, run  python -m app.db --reset  to rebuild your local database.")


if __name__ == "__main__":
    main()
