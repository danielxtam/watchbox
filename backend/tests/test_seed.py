"""Checks on the REAL db/seed.sql.

These deliberately avoid hard-coding how many movies there are, so they keep
passing as the seed grows. They check what must always be true instead.
"""

import sqlite3
import unittest
from pathlib import Path

DB_DIR = Path(__file__).resolve().parents[2] / "db"

# Saved list files refer to movies by media_id, so these must never change.
ORIGINAL_MOVIES = {
    1: "Wicked",
    3: "Moana 2",
    31: "Moana",
    54: "Toy Story",
    61: "Forrest Gump",
    75: "Saving Private Ryan",
}


class RealSeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = sqlite3.connect(":memory:")
        cls.con.executescript((DB_DIR / "schema.sql").read_text(encoding="utf-8"))
        cls.con.executescript((DB_DIR / "seed.sql").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def count(self, table: str) -> int:
        return self.con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_loads_with_no_foreign_key_problems(self):
        self.assertEqual(self.con.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_original_movie_ids_are_unchanged(self):
        for media_id, title in ORIGINAL_MOVIES.items():
            row = self.con.execute("SELECT title FROM media WHERE media_id = ?", (media_id,)).fetchone()
            self.assertIsNotNone(row, f"movie {media_id} ({title}) is missing")
            self.assertEqual(row[0], title)

    def test_has_a_real_catalog(self):
        self.assertGreaterEqual(self.count("media"), 84)
        self.assertGreater(self.count("actors"), 0)
        self.assertGreater(self.count("genres"), 0)
        self.assertGreater(self.count("media_genres"), 0)
        self.assertGreater(self.count("media_actors"), 0)

    def test_every_movie_has_a_runtime(self):
        missing = self.con.execute("SELECT COUNT(*) FROM media WHERE duration_minutes IS NULL").fetchone()[0]
        self.assertEqual(missing, 0)


if __name__ == "__main__":
    unittest.main()
