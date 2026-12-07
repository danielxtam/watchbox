# WatchBox backend

FastAPI + SQLite. The server only holds the **movie catalog** (media, actors,
genres). A user's lists and watch history live in the browser and are
imported/exported as JSON, so the API never stores user data.

Requires **Python 3.10 or newer**.

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

- Interactive API docs: http://127.0.0.1:8000/docs
- On first start the database (`backend/watchbox.db`, git-ignored) is built
  from `db/schema.sql` and `db/seed.sql`. To rebuild it from scratch:
  `python -m app.db --reset`
- If `frontend/dist` exists (after `npm run build`), the same server also serves
  the built frontend at `/`. Set `WATCHBOX_STATIC_DIR` to use a different folder.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/media` | Search/filter/sort/paginate the catalog |
| GET | `/api/media/{id}` | One movie with genres and cast |
| POST | `/api/media/lookup` | Resolve a list of IDs (e.g. an imported list) to movies |
| GET | `/api/genres` | All genres with movie counts |
| GET | `/api/actors` | Search actors by name |
| GET | `/api/actors/{id}` | One actor with filmography |
| POST | `/api/stats` | Runtime, genre/decade breakdown, top actors for a set of IDs |
| GET | `/api/health` | Health check |

`GET /api/media` query parameters: `search`, `genre` (repeatable, matches any),
`actor`, `year_min`, `year_max`, `max_runtime`, `sort`
(`title` / `release_year` / `duration`), `order`, `limit` (max 100), `offset`.

## Tests

```bash
python -m pytest
```

- `tests/test_queries.py` covers the SQL layer and `tests/test_api.py` covers the HTTP layer.
  Both run against a small catalog defined in `tests/helpers.py` (built from the real
  `db/schema.sql`), so they don't change as `db/seed.sql` grows.
- `tests/test_seed.py` checks the real seed for things that must always be true: it loads
  with no foreign key problems, and the original movie IDs are unchanged.

## Layout

```
app/
  main.py        app setup, CORS, routers, optional static frontend
  db.py          connections (foreign keys ON), database initialisation
  queries.py     every SQL statement; plain functions returning dicts
  schemas.py     Pydantic request/response models
  routers/       thin HTTP handlers: media, genres, actors, stats
tests/          helpers.py (small test catalog), test_queries.py, test_api.py, test_seed.py
```

## Notes

- Every connection runs `PRAGMA foreign_keys = ON` (SQLite doesn't enforce
  foreign keys otherwise).
- User input never reaches SQL as text: values are bound parameters, sort
  fields come from a whitelist, and `LIKE` wildcards in search text are escaped.
- Lists of IDs are passed as one JSON parameter and unpacked with
  `json_each()`, avoiding huge `IN (...)` clauses.
- CORS allows the Vite dev server by default; override with
  `WATCHBOX_CORS_ORIGINS` (comma-separated). In production the frontend is
  served from the same origin, so CORS isn't involved.
- Environment variables: `WATCHBOX_DB` (database path), `WATCHBOX_SQL_DIR`
  (where `schema.sql`/`seed.sql` live), `WATCHBOX_STATIC_DIR` (built frontend).
