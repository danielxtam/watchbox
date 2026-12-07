"""Tests for the SQL layer, run against the small catalog in tests/helpers.py. No FastAPI needed: run with `python -m pytest`
(or `python -m unittest discover -s tests -t .` from backend/)."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import queries
from app.db import connect, init_db

from .helpers import use_test_catalog

use_test_catalog()  # the small catalog described in helpers.py


class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        path = Path(cls._tmp.name) / "test.db"
        init_db(path)
        cls.con = connect(path)

    @classmethod
    def tearDownClass(cls):
        cls.con.close()
        cls._tmp.cleanup()

    # ---- database setup
    def test_foreign_keys_are_enforced(self):
        self.assertEqual(self.con.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("INSERT INTO media_actors (media_id, actor_id) VALUES (9999, 1)")

    def test_init_db_does_not_overwrite_existing(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.db"
            self.assertTrue(init_db(path))
            self.assertFalse(init_db(path))
            self.assertTrue(init_db(path, reset=True))

    # ---- search
    def test_search_by_title_is_case_insensitive(self):
        items, total = queries.search_media(self.con, search="moana")
        self.assertEqual(total, 2)
        self.assertEqual([i["title"] for i in items], ["Moana", "Moana 2"])

    def test_like_wildcards_are_escaped(self):
        _, total = queries.search_media(self.con, search="%")
        self.assertEqual(total, 0)
        _, total = queries.search_media(self.con, search="_")
        self.assertEqual(total, 0)

    def test_genre_filter_matches_any(self):
        _, horror = queries.search_media(self.con, genres=["horror"])  # case-insensitive
        _, musical = queries.search_media(self.con, genres=["Musical"])
        _, either = queries.search_media(self.con, genres=["Horror", "Musical"])
        self.assertEqual((horror, musical, either), (1, 3, 4))

    def test_genre_filter_does_not_double_count_movies_in_several_chosen_genres(self):
        # Moana and Moana 2 are both Animation AND Musical; each must appear once.
        items, total = queries.search_media(self.con, genres=["Animation", "Musical"], limit=100)
        self.assertEqual(total, 4)  # Moana, Moana 2, Toy Story, Wicked
        self.assertEqual(len(items), 4)

    def test_actor_filter(self):
        items, total = queries.search_media(self.con, actor="tom hanks")
        self.assertEqual(total, 3)
        self.assertEqual({i["title"] for i in items}, {"Toy Story", "Forrest Gump", "Saving Private Ryan"})

    def test_year_and_runtime_filters(self):
        items, _ = queries.search_media(self.con, year_max=1995, limit=100)
        self.assertEqual({i["title"] for i in items}, {"Toy Story", "Forrest Gump"})
        items, _ = queries.search_media(self.con, year_min=2024, year_max=2024, limit=100)
        self.assertEqual({i["title"] for i in items}, {"Moana 2", "Nosferatu", "Wicked"})
        items, _ = queries.search_media(self.con, max_runtime=100, limit=100)
        self.assertEqual({i["title"] for i in items}, {"Toy Story", "Moana 2"})

    def test_sorting_and_pagination(self):
        items, total = queries.search_media(self.con, sort="duration", order="desc", limit=3)
        self.assertEqual(total, 8)
        self.assertEqual([i["title"] for i in items], ["Titanic", "Saving Private Ryan", "Wicked"])
        page2, _ = queries.search_media(self.con, sort="duration", order="desc", limit=3, offset=3)
        self.assertEqual([i["title"] for i in page2], ["Forrest Gump", "Nosferatu", "Moana"])
        by_year, _ = queries.search_media(self.con, sort="release_year", order="asc", limit=2)
        self.assertEqual([i["title"] for i in by_year], ["Forrest Gump", "Toy Story"])

    def test_unknown_sort_falls_back_safely(self):
        items, _ = queries.search_media(self.con, sort="title; DROP TABLE media")
        self.assertTrue(items)

    # ---- detail / lookup
    def test_media_detail_has_cast_and_genres(self):
        media = queries.get_media(self.con, 1)
        self.assertEqual(media["title"], "Moana")
        self.assertIn("Auli'i Cravalho", [a["actor_name"] for a in media["cast"]])
        self.assertEqual(media["genres"], ["Animation", "Musical"])
        self.assertIsNone(queries.get_media(self.con, 9999))

    def test_lookup_keeps_order_and_reports_missing(self):
        items, missing = queries.lookup_media(self.con, [4, 9999, 3, 4])
        self.assertEqual([i["media_id"] for i in items], [4, 3])
        self.assertEqual(missing, [9999])

    def test_lookup_empty(self):
        self.assertEqual(queries.lookup_media(self.con, []), ([], []))

    # ---- genres / actors
    def test_genres_with_counts(self):
        genres = queries.list_genres(self.con)
        self.assertEqual(len(genres), 8)
        self.assertEqual(sum(g["media_count"] for g in genres), 15)
        self.assertEqual({g["genre_name"]: g["media_count"] for g in genres}["Drama"], 3)

    def test_actor_search_and_filmography(self):
        items, total = queries.search_actors(self.con, search="hanks")
        self.assertEqual(total, 1)
        self.assertEqual(items[0]["media_count"], 3)
        actor = queries.get_actor(self.con, items[0]["actor_id"])
        years = [f["release_year"] for f in actor["filmography"]]
        self.assertEqual(years, [1998, 1995, 1994])
        self.assertIsNone(queries.get_actor(self.con, 99999))

    # ---- stats
    def test_stats(self):
        stats = queries.compute_stats(self.con, [3, 4, 5, 9999])  # Toy Story, Gump, Ryan
        self.assertEqual(stats["media_count"], 3)
        self.assertEqual(stats["total_runtime_minutes"], 81 + 142 + 169)
        self.assertEqual(stats["missing_ids"], [9999])
        self.assertEqual(stats["longest"]["title"], "Saving Private Ryan")
        self.assertEqual(stats["shortest"]["title"], "Toy Story")
        self.assertEqual(stats["top_actors"][0]["actor_name"], "Tom Hanks")
        self.assertEqual(stats["top_actors"][0]["count"], 3)
        self.assertEqual({d["decade"] for d in stats["decades"]}, {1990})
        top = {g["genre"]: g["count"] for g in stats["genres"][:2]}
        self.assertEqual(top, {"Comedy": 2, "Drama": 2})  # tie, broken alphabetically

    def test_stats_empty_list(self):
        stats = queries.compute_stats(self.con, [])
        self.assertEqual(stats["media_count"], 0)
        self.assertEqual(stats["total_runtime_minutes"], 0)
        self.assertIsNone(stats["longest"])
        self.assertEqual(stats["genres"], [])


if __name__ == "__main__":
    unittest.main()
