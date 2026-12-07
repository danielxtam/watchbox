"""HTTP-level tests. Requires FastAPI's test dependencies (see requirements-dev.txt)."""

import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

_tmp = tempfile.TemporaryDirectory()
os.environ["WATCHBOX_DB"] = str(Path(_tmp.name) / "api_test.db")

# A pretend built frontend, so we can test that it is served alongside the API.
_static = Path(_tmp.name) / "dist"
_static.mkdir()
(_static / "index.html").write_text("<html><body>WatchBox frontend</body></html>", encoding="utf-8")
os.environ["WATCHBOX_STATIC_DIR"] = str(_static)

from .helpers import use_test_catalog  # noqa: E402

use_test_catalog()  # the small catalog described in helpers.py

from app.main import app  # noqa: E402  (must import after the env vars are set)


def tearDownModule():
    _tmp.cleanup()


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._cm = TestClient(app)
        cls.client = cls._cm.__enter__()  # runs startup, which builds the database

    @classmethod
    def tearDownClass(cls):
        cls._cm.__exit__(None, None, None)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json(), {"status": "ok"})

    def test_media_search_and_pagination(self):
        r = self.client.get("/api/media", params={"search": "moana"})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["total"], 2)
        self.assertEqual({"media_id", "title", "release_year", "duration_minutes", "genres"},
                         set(body["items"][0]))

        r = self.client.get("/api/media", params={"limit": 5, "offset": 5})
        self.assertEqual(len(r.json()["items"]), 3)  # 8 movies in the test catalog

    def test_repeated_genre_param(self):
        r = self.client.get("/api/media", params=[("genre", "Horror"), ("genre", "Musical")])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["total"], 4)

    def test_validation_errors(self):
        self.assertEqual(self.client.get("/api/media", params={"limit": 0}).status_code, 422)
        self.assertEqual(self.client.get("/api/media", params={"limit": 101}).status_code, 422)
        self.assertEqual(self.client.get("/api/media", params={"sort": "nope"}).status_code, 422)

    def test_media_detail_and_404(self):
        r = self.client.get("/api/media/1")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["title"], "Moana")
        self.assertTrue(r.json()["cast"])
        self.assertEqual(self.client.get("/api/media/9999").status_code, 404)

    def test_lookup(self):
        r = self.client.post("/api/media/lookup", json={"media_ids": [4, 9999, 3]})
        self.assertEqual(r.status_code, 200)
        self.assertEqual([i["media_id"] for i in r.json()["items"]], [4, 3])
        self.assertEqual(r.json()["missing_ids"], [9999])

    def test_lookup_rejects_bad_input(self):
        self.assertEqual(self.client.post("/api/media/lookup", json={"media_ids": ["a"]}).status_code, 422)
        self.assertEqual(self.client.post("/api/media/lookup", json={"media_ids": [0]}).status_code, 422)
        too_many = list(range(1, 1002))
        self.assertEqual(self.client.post("/api/media/lookup", json={"media_ids": too_many}).status_code, 422)

    def test_genres_and_actors(self):
        self.assertEqual(len(self.client.get("/api/genres").json()), 8)
        r = self.client.get("/api/actors", params={"search": "hanks"})
        actor_id = r.json()["items"][0]["actor_id"]
        detail = self.client.get(f"/api/actors/{actor_id}").json()
        self.assertEqual(len(detail["filmography"]), 3)
        self.assertEqual(self.client.get("/api/actors/99999").status_code, 404)

    def test_serves_built_frontend_without_hiding_the_api(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("WatchBox frontend", home.text)
        self.assertEqual(self.client.get("/api/health").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertEqual(self.client.get("/api/nope").status_code, 404)

    def test_stats(self):
        r = self.client.post("/api/stats", json={"media_ids": [3, 4, 5]})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["total_runtime_minutes"], 392)
        self.assertEqual(body["top_actors"][0]["actor_name"], "Tom Hanks")


if __name__ == "__main__":
    unittest.main()
