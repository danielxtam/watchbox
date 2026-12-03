
-- WatchBox schema. Safe to re-run: drops and recreates every table.
-- Usage:  sqlite3 watchlist.db < schema.sql

PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

-- Drop child tables first
DROP TABLE IF EXISTS watch_list_media;
DROP TABLE IF EXISTS media_actors;
DROP TABLE IF EXISTS lists;
DROP TABLE IF EXISTS actors;
DROP TABLE IF EXISTS media;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT
);

CREATE TABLE lists (
    list_id INTEGER PRIMARY KEY AUTOINCREMENT,
    list_name TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE media (
    media_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    release_year INTEGER,
    duration TEXT
);

CREATE TABLE actors (
    actor_id INTEGER PRIMARY KEY,
    actor_name TEXT NOT NULL
);

CREATE TABLE watch_list_media (
    list_id INTEGER NOT NULL,
    media_id INTEGER NOT NULL,
    PRIMARY KEY (list_id, media_id),
    FOREIGN KEY (list_id) REFERENCES lists(list_id),
    FOREIGN KEY (media_id) REFERENCES media(media_id)
);

CREATE TABLE media_actors (
    media_id INTEGER NOT NULL,
    actor_id INTEGER NOT NULL,
    PRIMARY KEY (media_id, actor_id),
    FOREIGN KEY (media_id) REFERENCES media(media_id),
    FOREIGN KEY (actor_id) REFERENCES actors(actor_id)
);

COMMIT;