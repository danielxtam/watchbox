"""SQLite connection handling and database initialisation.

The database file is a build artifact: it is created from ``db/schema.sql``
and ``db/seed.sql`` the first time the app starts, and is never committed.

Rebuild it from scratch with:  python -m app.db --reset
"""

import argparse
import os
import sqlite3
from pathlib import Path
from typing import Iterator

REPO_ROOT = Path(__file__).resolve().parents[2]


def get_sql_dir() -> Path:
    return Path(os.environ.get("WATCHBOX_SQL_DIR", REPO_ROOT / "db"))


def get_db_path() -> Path:
    return Path(os.environ.get("WATCHBOX_DB", REPO_ROOT / "backend" / "watchbox.db"))


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    """Open a connection with rows as dict-like objects and foreign keys ON.

    SQLite only enforces foreign keys per connection, so the PRAGMA must be
    issued every time a connection is opened.
    """
    # check_same_thread=False: FastAPI may run a dependency and the endpoint
    # that uses it on different worker threads. Each request gets its own
    # connection, so nothing is shared between threads.
    con = sqlite3.connect(path or get_db_path(), check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db(path: Path | str | None = None, *, reset: bool = False) -> bool:
    """Create the database from the SQL files. Returns True if it was (re)built."""
    path = Path(path or get_db_path())
    if path.exists() and not reset:
        return False

    sql_dir = get_sql_dir()
    schema = (sql_dir / "schema.sql").read_text(encoding="utf-8")
    seed = (sql_dir / "seed.sql").read_text(encoding="utf-8")

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()

    con = sqlite3.connect(path)
    try:
        con.executescript(schema)
        con.executescript(seed)
    except Exception:
        con.close()
        path.unlink(missing_ok=True)  # don't leave a half-built database behind
        raise
    con.close()
    return True


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request, always closed."""
    con = connect()
    try:
        yield con
    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the WatchBox database.")
    parser.add_argument("--reset", action="store_true", help="delete and rebuild")
    args = parser.parse_args()
    built = init_db(reset=args.reset)
    print(f"{'Built' if built else 'Already exists:'} {get_db_path()}")
