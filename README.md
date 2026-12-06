# WatchBox

A movie catalog and watchlist tracker. Browse and search a SQL-backed catalog,
build your own lists, mark what you've watched, rate it, and see stats about any
list. There are **no accounts**: your lists live in your browser and move
between sessions as a JSON file you import and export.

<!-- Add screenshots here, e.g. ![Browse page](docs/screenshots/browse.png) -->

## Features

- **Browse** 84 movies with title search, genre filter, sorting, and pagination
- **Movie details** with genres and cast
- **Lists:** create, rename, and delete lists; add and remove movies
- **Watch history:** mark movies watched and rate them 1 to 10
- **Stats** for any list or for everything you've watched: total and average runtime,
  longest and shortest movie, genre and decade breakdowns, most common actors
- **Import / export** your data as JSON, plus automatic saving in the browser

## How it works

The server holds only the read-only catalog. Your lists and ratings never reach
it: they are stored in `localStorage` and exported to a file you control. Lists
reference movies by ID, and the browser asks the API for titles and statistics
when it needs them. This keeps the server stateless and safe to host publicly,
since there is no user data to protect and visitors can't affect each other.

The file format is documented in [`docs/file-format.md`](docs/file-format.md).

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, Vitest |
| Backend | Python, FastAPI, Pydantic, pytest |
| Database | SQLite (plain SQL, no ORM) |

## Data model

```mermaid
erDiagram
    MEDIA ||--o{ MEDIA_ACTORS : "has cast"
    ACTORS ||--o{ MEDIA_ACTORS : "appears in"
    MEDIA ||--o{ MEDIA_GENRES : "has"
    GENRES ||--o{ MEDIA_GENRES : "classifies"

    MEDIA {
        int media_id PK
        text title
        int release_year
        int duration_minutes
    }
    ACTORS {
        int actor_id PK
        text actor_name
    }
    GENRES {
        int genre_id PK
        text genre_name
    }
    MEDIA_ACTORS {
        int media_id FK
        int actor_id FK
    }
    MEDIA_GENRES {
        int media_id FK
        int genre_id FK
    }
```

The schema is in [`db/schema.sql`](db/schema.sql) and the data in
[`db/seed.sql`](db/seed.sql). Constraints include unique `(title, release_year)`,
`CHECK`s on year and runtime, cascading deletes on the link tables, and indexes
on the foreign keys.

## Getting started

You need **Python 3.10+** and a current **Node.js LTS**.

**1. Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

The database is created automatically on first run. API docs are at
http://127.0.0.1:8000/docs.

**2. Frontend** (in a second terminal)

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173). Vite forwards `/api`
requests to the backend on port 8000.

## Tests

```bash
cd backend && python -m pytest     # SQL layer and HTTP layer
cd frontend && npm test            # file format, state logic, API client, storage
```

## Run it in one container

```bash
docker build -t watchbox .
docker run -p 8000:8000 watchbox
```

Then open http://localhost:8000. The container builds the frontend and serves it
from the same FastAPI process as the API.

## Project structure

```
db/         schema.sql, seed.sql
backend/    FastAPI app (see backend/README.md)
frontend/   React app
  src/lib/        file format, state reducer, storage, API client (no React; fully tested)
  src/hooks/      useWatchbox: loads, updates, and autosaves the user's data
  src/pages/      Browse, My lists, Stats
  src/components/ movie details dialog
docs/       file-format.md
```

## Design decisions

- **Catalog on the server, user data in the browser.** Removes accounts and
  passwords, and makes hosting safe and simple.
- **Plain SQL instead of an ORM**, so the queries (joins, aggregates, filters) stay visible.
- **Validation at every boundary.** Imported files are checked field by field, and
  the API validates every request with Pydantic.
- **Logic separated from the UI.** State changes are one pure reducer, and the
  file format and API client are plain TypeScript, so most of the app is tested without a browser.
- **Stable movie IDs.** Saved files refer to movies by `media_id`, so IDs are never renumbered.

## History

WatchBox started as a command-line database course assignment (Python and
SQLite). That version is preserved at the `v1.0-assignment` tag and was later
rebuilt as a web app with a redesigned schema.

## Ideas for later

- Filter by several genres or by actor in the UI
- Merge on import instead of replacing
- Pull real movie data from an external API
