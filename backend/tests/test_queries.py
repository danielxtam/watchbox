"""Tests for the SQL layer. No FastAPI needed: run with `python -m pytest`
(or `python -m unittest discover -s tests -t .` from backend/)."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import queries
from app.db import connect, init_db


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
        _, horror = queries.search_media(self.con, genres=["horror"])
        _, musical = queries.search_media(self.con, genres=["Musical"])
        _, either = queries.search_media(self.con, genres=["Horror", "Musical"])
        self.assertGreater(horror, 0)
        self.assertLessEqual(either, horror + musical)
        self.assertGreaterEqual(either, max(horror, musical))

    def test_actor_filter(self):
        items, total = queries.search_media(self.con, actor="tom hanks")
        self.assertEqual(total, 4)
        self.assertIn("Forrest Gump", [i["title"] for i in items])

    def test_year_and_runtime_filters(self):
        items, _ = queries.search_media(self.con, year_max=1990, limit=100)
        self.assertTrue(items and all(i["release_year"] <= 1990 for i in items))
        items, _ = queries.search_media(self.con, max_runtime=90, limit=100)
        self.assertTrue(items and all(i["duration_minutes"] <= 90 for i in items))

    def test_sorting_and_pagination(self):
        items, total = queries.search_media(self.con, sort="duration", order="desc", limit=3)
        self.assertEqual(total, 84)
        self.assertEqual(items[0]["title"], "Titanic")
        page2, _ = queries.search_media(self.con, sort="duration", order="desc", limit=3, offset=3)
        self.assertFalse({i["media_id"] for i in items} & {i["media_id"] for i in page2})

    def test_unknown_sort_falls_back_safely(self):
        items, _ = queries.search_media(self.con, sort="title; DROP TABLE media")
        self.assertTrue(items)

    # ---- detail / lookup
    def test_media_detail_has_cast_and_genres(self):
        media = queries.get_media(self.con, 31)
        self.assertEqual(media["title"], "Moana")
        self.assertIn("Auli'i Cravalho", [a["actor_name"] for a in media["cast"]])
        self.assertIn("Animation", media["genres"])
        self.assertIsNone(queries.get_media(self.con, 9999))

    def test_lookup_keeps_order_and_reports_missing(self):
        items, missing = queries.lookup_media(self.con, [61, 9999, 54, 61])
        self.assertEqual([i["media_id"] for i in items], [61, 54])
        self.assertEqual(missing, [9999])

    def test_lookup_empty(self):
        self.assertEqual(queries.lookup_media(self.con, []), ([], []))

    # ---- genres / actors
    def test_genres_with_counts(self):
        genres = queries.list_genres(self.con)
        self.assertEqual(len(genres), 18)
        self.assertEqual(sum(g["media_count"] for g in genres), 220)

    def test_actor_search_and_filmography(self):
        items, total = queries.search_actors(self.con, search="hanks")
        self.assertEqual(total, 1)
        self.assertEqual(items[0]["media_count"], 4)
        actor = queries.get_actor(self.con, items[0]["actor_id"])
        years = [f["release_year"] for f in actor["filmography"]]
        self.assertEqual(years, sorted(years, reverse=True))
        self.assertIsNone(queries.get_actor(self.con, 99999))

    # ---- stats
    def test_stats(self):
        stats = queries.compute_stats(self.con, [54, 61, 75, 9999])  # Toy Story, Gump, Ryan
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
