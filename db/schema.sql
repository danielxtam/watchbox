
-- WatchBox schema (catalog only). Safe to re-run: drops and recreates every table.
-- Usage:  sqlite3 watchlist.db < schema.sql
--
-- User data (lists, watched history, ratings) is NOT stored in this database.
-- It lives in the browser and is imported/exported as JSON, referencing
-- media by media_id. Because of that, media_id values must stay stable:
-- never renumber or reuse an ID once it has been published.
--
-- NOTE: SQLite only enforces foreign keys when `PRAGMA foreign_keys = ON`
-- is set on each connection. The application must do this every time it
-- opens the database; the PRAGMA below only affects this script's session.

PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

-- Drop child tables first
DROP TABLE IF EXISTS media_actors;
DROP TABLE IF EXISTS media_genres;
DROP TABLE IF EXISTS genres;
DROP TABLE IF EXISTS actors;
DROP TABLE IF EXISTS media;

-- ---------------------------------------------------------------------
-- Core entities
-- ---------------------------------------------------------------------

CREATE TABLE media (
    media_id         INTEGER PRIMARY KEY,
    title            TEXT NOT NULL,
    release_year     INTEGER NOT NULL CHECK (release_year BETWEEN 1888 AND 2100),
    duration_minutes INTEGER CHECK (duration_minutes > 0),
    UNIQUE (title, release_year)
);

CREATE TABLE actors (
    actor_id   INTEGER PRIMARY KEY,
    actor_name TEXT NOT NULL UNIQUE
);

CREATE TABLE genres (
    genre_id   INTEGER PRIMARY KEY,
    genre_name TEXT NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Many-to-many links for media metadata
-- ---------------------------------------------------------------------

CREATE TABLE media_actors (
    media_id INTEGER NOT NULL,
    actor_id INTEGER NOT NULL,
    PRIMARY KEY (media_id, actor_id),
    FOREIGN KEY (media_id) REFERENCES media(media_id)  ON DELETE CASCADE,
    FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE CASCADE
);

CREATE TABLE media_genres (
    media_id INTEGER NOT NULL,
    genre_id INTEGER NOT NULL,
    PRIMARY KEY (media_id, genre_id),
    FOREIGN KEY (media_id) REFERENCES media(media_id)  ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES genres(genre_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- Indexes for foreign keys that are not the leading column of a primary
-- key (the composite PKs already cover lookups by their first column).
-- ---------------------------------------------------------------------

CREATE INDEX idx_media_actors_actor_id ON media_actors(actor_id);
CREATE INDEX idx_media_genres_genre_id ON media_genres(genre_id);

COMMIT;