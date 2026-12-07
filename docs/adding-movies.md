# Adding more movies

`db/seed.sql` starts with 84 hand-entered movies. `scripts/generate_seed_tmdb.py`
grows it with real data from [TMDB](https://www.themoviedb.org) (title, year,
runtime, genres, and top-billed cast), without changing any existing movie ID.

## Steps

1. **Get a TMDB key.** Create a free TMDB account, then request API access in your
   account settings (the menu names change; look for "API"). Copy the
   **API Read Access Token** (a long string) or the shorter v3 API key.
2. **Run the script** from the repo root:
   ```bash
   export TMDB_TOKEN="paste-your-token-here"     # PowerShell: $env:TMDB_TOKEN="..."
   python scripts/generate_seed_tmdb.py --count 1000
   ```
   It takes a few minutes: it makes one request per movie and waits politely
   between them. Answers are cached in `scripts/.tmdb_cache/`, so an interrupted
   run resumes quickly.
3. **Rebuild your local database** from `backend/`:
   ```bash
   python -m app.db --reset
   ```
4. **Review and commit** `db/seed.sql`. If you don't like the result, undo it with
   `git checkout db/seed.sql`.

Options: `--count N` (new movies to add), `--cast N` (actors kept per movie,
default 5), `--source popular` (instead of top rated).

## Good to know

- **IDs are stable.** A TMDB movie gets `media_id = 1,000,000 + its TMDB id`, so the
  same movie always has the same ID, no matter when or in what order you run the
  script. That keeps exported list files valid. Your original movies keep their small IDs.
- **Re-running is safe.** It only adds movies that aren't in the file yet.
- **Actors are matched by name** against the hand-entered ones (ignoring accents and
  punctuation), so "Timothée Chalamet" reuses the existing "Timothee Chalamet" row.
  Two different people who share a name get separate rows; the second one's name
  has its TMDB id appended, because actor names are unique in the schema.
- **The script checks its own work.** It loads the result into a temporary SQLite
  database and runs a foreign key check before replacing `db/seed.sql`. If anything is wrong,
  your current file is left untouched.
- **Genres:** TMDB's "Science Fiction" becomes "Sci-Fi", "TV Movie" is dropped, and
  genres that don't exist yet (Documentary, History, Western) are added.
- **Tests don't depend on the seed's size.** The backend tests run against a small
  catalog defined in `backend/tests/helpers.py`, so growing `db/seed.sql` never
  breaks them. `backend/tests/test_seed.py` checks the real seed for things that must
  always hold (it loads cleanly, and the original movie IDs are unchanged).
  Test the script itself with `python -m unittest discover -s scripts`.

## Attribution

TMDB's terms require attribution when you use their data, and their free API is for
non-commercial use. Read the current terms before publishing, and include this
notice (their guidelines also ask for their logo):

> This product uses the TMDB API but is not endorsed or certified by TMDB.

Put it in the README and in the app's footer once you import TMDB data.
