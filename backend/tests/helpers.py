"""A small, readable catalog that the tests own.

Tests need known inputs to have known outputs, so they run against this tiny
dataset instead of db/seed.sql, which keeps growing. It is built from the real
db/schema.sql, so the tests still exercise the real tables and constraints.
(tests/test_seed.py separately checks the real seed, without hard-coding its size.)

Cheat sheet for the data below:
  Tom Hanks is in Toy Story, Forrest Gump and Saving Private Ryan (3 films)
  Moana and Moana 2 are the only titles containing "moana"
  Longest movie: Titanic (194 min). Shortest: Toy Story (81 min)
  Genre counts: Animation 3, Comedy 2, Drama 3, Fantasy 1, Horror 1, Musical 3, Romance 1, War 1
"""

import atexit
import os
import shutil
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_sql_dir: Path | None = None

TEST_SEED_SQL = """
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

INSERT INTO genres (genre_id, genre_name) VALUES (1, 'Animation');
INSERT INTO genres (genre_id, genre_name) VALUES (2, 'Comedy');
INSERT INTO genres (genre_id, genre_name) VALUES (3, 'Drama');
INSERT INTO genres (genre_id, genre_name) VALUES (4, 'Fantasy');
INSERT INTO genres (genre_id, genre_name) VALUES (5, 'Horror');
INSERT INTO genres (genre_id, genre_name) VALUES (6, 'Musical');
INSERT INTO genres (genre_id, genre_name) VALUES (7, 'Romance');
INSERT INTO genres (genre_id, genre_name) VALUES (8, 'War');

INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (1, 'Moana', 2016, 107);
INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (2, 'Moana 2', 2024, 100);
INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (3, 'Toy Story', 1995, 81);
INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (4, 'Forrest Gump', 1994, 142);
INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (5, 'Saving Private Ryan', 1998, 169);
INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (6, 'Titanic', 1997, 194);
INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (7, 'Nosferatu', 2024, 133);
INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (8, 'Wicked', 2024, 160);

INSERT INTO actors (actor_id, actor_name) VALUES (1, 'Auli''i Cravalho');
INSERT INTO actors (actor_id, actor_name) VALUES (2, 'Dwayne Johnson');
INSERT INTO actors (actor_id, actor_name) VALUES (3, 'Tom Hanks');
INSERT INTO actors (actor_id, actor_name) VALUES (4, 'Tim Allen');
INSERT INTO actors (actor_id, actor_name) VALUES (5, 'Robin Wright');
INSERT INTO actors (actor_id, actor_name) VALUES (6, 'Matt Damon');
INSERT INTO actors (actor_id, actor_name) VALUES (7, 'Leonardo DiCaprio');
INSERT INTO actors (actor_id, actor_name) VALUES (8, 'Kate Winslet');
INSERT INTO actors (actor_id, actor_name) VALUES (9, 'Lily-Rose Depp');
INSERT INTO actors (actor_id, actor_name) VALUES (10, 'Nicholas Hoult');
INSERT INTO actors (actor_id, actor_name) VALUES (11, 'Cynthia Erivo');
INSERT INTO actors (actor_id, actor_name) VALUES (12, 'Ariana Grande');

INSERT INTO media_genres (media_id, genre_id) VALUES (1, 1);
INSERT INTO media_genres (media_id, genre_id) VALUES (1, 6);
INSERT INTO media_genres (media_id, genre_id) VALUES (2, 1);
INSERT INTO media_genres (media_id, genre_id) VALUES (2, 6);
INSERT INTO media_genres (media_id, genre_id) VALUES (3, 1);
INSERT INTO media_genres (media_id, genre_id) VALUES (3, 2);
INSERT INTO media_genres (media_id, genre_id) VALUES (4, 2);
INSERT INTO media_genres (media_id, genre_id) VALUES (4, 3);
INSERT INTO media_genres (media_id, genre_id) VALUES (5, 3);
INSERT INTO media_genres (media_id, genre_id) VALUES (5, 8);
INSERT INTO media_genres (media_id, genre_id) VALUES (6, 3);
INSERT INTO media_genres (media_id, genre_id) VALUES (6, 7);
INSERT INTO media_genres (media_id, genre_id) VALUES (7, 5);
INSERT INTO media_genres (media_id, genre_id) VALUES (8, 4);
INSERT INTO media_genres (media_id, genre_id) VALUES (8, 6);

INSERT INTO media_actors (media_id, actor_id) VALUES (1, 1);
INSERT INTO media_actors (media_id, actor_id) VALUES (1, 2);
INSERT INTO media_actors (media_id, actor_id) VALUES (2, 1);
INSERT INTO media_actors (media_id, actor_id) VALUES (2, 2);
INSERT INTO media_actors (media_id, actor_id) VALUES (3, 3);
INSERT INTO media_actors (media_id, actor_id) VALUES (3, 4);
INSERT INTO media_actors (media_id, actor_id) VALUES (4, 3);
INSERT INTO media_actors (media_id, actor_id) VALUES (4, 5);
INSERT INTO media_actors (media_id, actor_id) VALUES (5, 3);
INSERT INTO media_actors (media_id, actor_id) VALUES (5, 6);
INSERT INTO media_actors (media_id, actor_id) VALUES (6, 7);
INSERT INTO media_actors (media_id, actor_id) VALUES (6, 8);
INSERT INTO media_actors (media_id, actor_id) VALUES (7, 9);
INSERT INTO media_actors (media_id, actor_id) VALUES (7, 10);
INSERT INTO media_actors (media_id, actor_id) VALUES (8, 11);
INSERT INTO media_actors (media_id, actor_id) VALUES (8, 12);

COMMIT;
"""


def use_test_catalog() -> Path:
    """Point the app at the test catalog (safe to call more than once)."""
    global _sql_dir
    if _sql_dir is None:
        folder = Path(tempfile.mkdtemp(prefix="watchbox-sql-"))
        atexit.register(shutil.rmtree, folder, ignore_errors=True)
        shutil.copy(_REPO_ROOT / "db" / "schema.sql", folder / "schema.sql")
        (folder / "seed.sql").write_text(TEST_SEED_SQL, encoding="utf-8")
        _sql_dir = folder
    os.environ["WATCHBOX_SQL_DIR"] = str(_sql_dir)
    return _sql_dir
