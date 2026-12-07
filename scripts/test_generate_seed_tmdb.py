"""Tests for the seed generator. They never touch the network or your real seed.sql.

Run from the repo root:  python -m unittest discover -s scripts
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import generate_seed_tmdb as gen

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8")


def small_catalog() -> gen.Catalog:
    """Two hand-entered movies, two hand-entered actors, three genres."""
    return gen.Catalog(
        genres={1: "Animation", 2: "Drama", 3: "Sci-Fi"},
        media={1: ("Dune", 2021, 155), 2: ("Moana", 2016, 107)},
        actors={1: "Timothee Chalamet", 2: "Auli'i Cravalho"},
        media_genres={(1, 3), (2, 1)},
        media_actors={(1, 1), (2, 2)},
    )


SMALL_SEED = gen.render_seed(small_catalog())


def movie(tmdb_id=5000, title="Test Movie", date="2020-05-01", runtime=100, genres=("Drama",), cast=()):
    """A fake TMDB /movie/{id}?append_to_response=credits response."""
    return {
        "id": tmdb_id,
        "title": title,
        "release_date": date,
        "runtime": runtime,
        "adult": False,
        "genres": [{"name": g} for g in genres],
        "credits": {"cast": [{"id": pid, "name": name, "order": order} for pid, name, order in cast]},
    }


def fresh() -> gen.Catalog:
    return gen.parse_seed(SMALL_SEED)


class ParseAndRender(unittest.TestCase):
    def test_parses_seed_statements(self):
        sql = """
        INSERT INTO genres (genre_id, genre_name) VALUES (1, 'Sci-Fi');
        INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (7, 'Ocean''s Eleven', 2001, 116);
        INSERT INTO media (media_id, title, release_year, duration_minutes) VALUES (8, 'No Runtime', 1999, NULL);
        INSERT INTO actors (actor_id, actor_name) VALUES (3, 'Auli''i Cravalho');
        INSERT INTO media_genres (media_id, genre_id) VALUES (7, 1);
        INSERT INTO media_actors (media_id, actor_id) VALUES (7, 3);
        """
        cat = gen.parse_seed(sql)
        self.assertEqual(cat.media, {7: ("Ocean's Eleven", 2001, 116), 8: ("No Runtime", 1999, None)})
        self.assertEqual(cat.actors, {3: "Auli'i Cravalho"})
        self.assertEqual(cat.genres, {1: "Sci-Fi"})
        self.assertEqual((cat.media_genres, cat.media_actors), ({(7, 1)}, {(7, 3)}))

    def test_refuses_a_file_with_no_movies(self):
        with self.assertRaises(SystemExit):
            gen.parse_seed("-- an empty seed")

    def test_round_trip_is_lossless_and_loads(self):
        cat = fresh()
        text = gen.render_seed(cat)
        again = gen.parse_seed(text)
        self.assertEqual(again.media, cat.media)
        self.assertEqual(again.actors, cat.actors)
        self.assertEqual(again.genres, cat.genres)
        self.assertEqual(again.media_genres, cat.media_genres)
        self.assertEqual(again.media_actors, cat.media_actors)
        self.assertIn("2 movies", gen.verify(SCHEMA, text))

    def test_apostrophes_survive(self):
        self.assertIn("Auli'i Cravalho", gen.parse_seed(gen.render_seed(fresh())).actors.values())

    def test_normalize(self):
        self.assertEqual(gen.normalize("Timothée Chalamet"), gen.normalize("timothee  chalamet"))
        self.assertEqual(gen.normalize("J.K. Simmons"), gen.normalize("J. K. Simmons"))
        self.assertNotEqual(gen.normalize("송강호"), "")  # non-Latin names are not erased


class AddMovie(unittest.TestCase):
    def test_adds_with_stable_id_genres_and_limited_cast(self):
        cat = fresh()
        cast = [(900 + i, f"Actor {i}", i) for i in range(7)][::-1]  # deliberately out of order
        result = gen.add_movie(cat, movie(genres=("Science Fiction", "TV Movie", "Western"), cast=cast), cast_limit=5)
        self.assertEqual(result, "added")

        media_id = gen.ID_OFFSET + 5000
        self.assertEqual(cat.media[media_id], ("Test Movie", 2020, 100))

        genres = {cat.genres[g] for m, g in cat.media_genres if m == media_id}
        self.assertEqual(genres, {"Sci-Fi", "Western"})  # mapped, TV Movie dropped, Western is new
        self.assertEqual(cat.genre_by_name["Sci-Fi"], 3)  # reused the existing genre row

        actors = sorted(cat.actors[a] for m, a in cat.media_actors if m == media_id)
        self.assertEqual(actors, [f"Actor {i}" for i in range(5)])  # top five by billing order

    def test_skips_duplicates(self):
        cat = fresh()
        self.assertEqual(gen.add_movie(cat, movie(title="Dune", date="2021-10-22")), "duplicate")
        self.assertEqual(gen.add_movie(cat, movie(title="DUNE!", date="2021-01-01")), "duplicate")  # same after normalizing
        self.assertEqual(gen.add_movie(cat, movie()), "added")
        self.assertEqual(gen.add_movie(cat, movie()), "duplicate")  # same TMDB id again
        self.assertEqual(gen.add_movie(cat, movie(5001, "Dune", "1984-12-14")), "added")  # different year

    def test_skips_incomplete_data(self):
        cat = fresh()
        before = len(cat.media)
        bad = [
            movie(runtime=0), movie(runtime=None), movie(date=""), movie(date="TBD"),
            movie(title="  "), movie(date="1700-01-01"), {**movie(), "adult": True},
        ]
        for i, detail in enumerate(bad):
            detail["id"] = 6000 + i
            self.assertEqual(gen.add_movie(cat, detail), "incomplete")
        self.assertEqual(len(cat.media), before)

    def test_reuses_hand_entered_actor_despite_accents(self):
        cat = fresh()
        gen.add_movie(cat, movie(cast=[(1190668, "Timothée Chalamet", 0)]))
        self.assertIn((gen.ID_OFFSET + 5000, 1), cat.media_actors)  # actor 1 is "Timothee Chalamet"
        self.assertEqual(len(cat.actors), 2)  # no duplicate actor row

    def test_new_actor_gets_stable_id_and_is_shared_between_movies(self):
        cat = fresh()
        gen.add_movie(cat, movie(5000, "One", cast=[(77, "New Person", 0)]))
        gen.add_movie(cat, movie(5001, "Two", cast=[(77, "New Person", 0)]))
        self.assertEqual(cat.actors[gen.ID_OFFSET + 77], "New Person")
        self.assertEqual(sum(1 for n in cat.actors.values() if n == "New Person"), 1)
        self.assertEqual(len(cat.actors), 3)

    def test_two_people_with_the_same_name_stay_separate(self):
        cat = fresh()
        gen.add_movie(cat, movie(5000, "One", cast=[(1, "Sam Smith", 0)]))
        gen.add_movie(cat, movie(5001, "Two", cast=[(2, "Sam Smith", 0)]))
        names = [cat.actors[gen.ID_OFFSET + 1], cat.actors[gen.ID_OFFSET + 2]]
        self.assertEqual(len(set(names)), 2)  # actor names must be unique
        self.assertEqual(names[0], "Sam Smith")

    def test_title_with_apostrophe_and_end_to_end_load(self):
        cat = fresh()
        gen.add_movie(cat, movie(5000, "Ocean's Eleven", "2001-12-07", 116, ("Crime", "Thriller"),
                                 [(1, "George Clooney", 0), (2, "Brad Pitt", 1)]))
        gen.add_movie(cat, movie(5001, "Seven Samurai", "1954-04-26", 207, ("Action", "Drama"), [(3, "Toshiro Mifune", 0)]))
        seed = gen.render_seed(cat)
        self.assertIn("'Ocean''s Eleven'", seed)
        self.assertIn("4 movies", gen.verify(SCHEMA, seed))

    def test_existing_ids_never_change_and_rerun_adds_nothing(self):
        original = fresh()
        cat = fresh()
        gen.add_movie(cat, movie(cast=[(5, "Someone", 0)]))
        rerun = gen.parse_seed(gen.render_seed(cat))
        for media_id, row in original.media.items():
            self.assertEqual(rerun.media[media_id], row)
        self.assertEqual(gen.add_movie(rerun, movie(cast=[(5, "Someone", 0)])), "duplicate")
        self.assertEqual(len(rerun.media), 3)

    def test_verify_rejects_a_broken_seed(self):
        broken = gen.render_seed(fresh()).replace("COMMIT;", "INSERT INTO media_actors (media_id, actor_id) VALUES (999999, 1);\nCOMMIT;")
        with self.assertRaises(ValueError):
            gen.verify(SCHEMA, broken)


class EndToEnd(unittest.TestCase):
    """Runs main() against a fake TMDB, in a temporary folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "db").mkdir()
        self.seed = self.dir / "db" / "seed.sql"
        self.seed.write_text(SMALL_SEED, encoding="utf-8")
        schema = self.dir / "db" / "schema.sql"
        schema.write_text(SCHEMA, encoding="utf-8")

        def fake_get(_client, path, **params):
            if path == "/movie/top_rated":  # 3 pages of 20 movies: ids 100..159
                page = params["page"]
                ids = range(100 + (page - 1) * 20, 100 + page * 20)
                return {"results": [{"id": i} for i in ids], "total_pages": 3}
            tmdb_id = int(path.rsplit("/", 1)[1])
            return movie(tmdb_id, f"Movie {tmdb_id}", cast=[(tmdb_id, f"Actor {tmdb_id}", 0)])

        patches = [
            mock.patch.object(gen, "SEED_PATH", self.seed),
            mock.patch.object(gen, "SCHEMA_PATH", schema),
            mock.patch.object(gen, "CACHE_DIR", self.dir / "cache"),
            mock.patch.object(gen.TMDB, "get", fake_get),
            mock.patch.object(gen.time, "sleep", lambda _s: None),
            mock.patch.dict(os.environ, {"TMDB_TOKEN": "fake-token"}),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def run_main(self, *args):
        with mock.patch.object(sys, "argv", ["generate_seed_tmdb.py", *args]):
            gen.main()

    def test_adds_the_requested_number_and_keeps_the_file_valid(self):
        self.run_main("--count", "30")
        cat = gen.parse_seed(self.seed.read_text(encoding="utf-8"))
        self.assertEqual(len(cat.media), 2 + 30)
        self.assertIn(gen.ID_OFFSET + 100, cat.media)
        self.assertIn("32 movies", gen.verify(SCHEMA, self.seed.read_text(encoding="utf-8")))
        self.assertEqual([p.name for p in (self.dir / "db").iterdir() if p.name.startswith("tmp")], [])

    def test_running_again_adds_only_new_movies(self):
        self.run_main("--count", "30")
        self.run_main("--count", "30")  # the first 30 are skipped, the last 30 are added
        cat = gen.parse_seed(self.seed.read_text(encoding="utf-8"))
        self.assertEqual(len(cat.media), 2 + 60)
        self.run_main("--count", "30")  # nothing left to add
        self.assertEqual(len(gen.parse_seed(self.seed.read_text(encoding="utf-8")).media), 2 + 60)

    def test_needs_a_token(self):
        with mock.patch.dict(os.environ, {"TMDB_TOKEN": ""}):
            with self.assertRaises(SystemExit):
                self.run_main("--count", "5")
        self.assertEqual(self.seed.read_text(encoding="utf-8"), SMALL_SEED)  # untouched


if __name__ == "__main__":
    unittest.main()
