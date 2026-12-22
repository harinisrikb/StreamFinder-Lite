"""Offline tests: algorithms, SQLite, and Flask routes with mocked TMDB."""
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import requests
from algorithms import merge_sort, hash_index, hash_lookup, dp_optimizer, IntervalTree
import database
import tmdb_engine

# Never write test records into a user's actual database.
_TEMP = tempfile.TemporaryDirectory()
_ORIGINAL = database.DB_PATH
database.DB_PATH = Path(_TEMP.name) / "test.db"
from app import app


class AlgorithmsTest(unittest.TestCase):
    def test_merge_sort(self):
        self.assertEqual(merge_sort([5, 3, 8, 2, 3]), [2, 3, 3, 5, 8])
        self.assertEqual(merge_sort([]), [])
        self.assertEqual(merge_sort([3, 1, 2], reverse=True), [3, 2, 1])

    def test_hashing(self):
        index = hash_index(["Inception", "INCEPTION", "Dune"], str.casefold)
        self.assertEqual(hash_lookup(index, "inception"), "Inception")
        self.assertIsNone(hash_lookup(index, "missing"))
        self.assertEqual(len(index), 2)

    def test_dp_optimal(self):
        movies = list("ABCDEF")
        coverage = {"A": set("ABCD"), "B": set("ABE"), "C": set("CDF")}
        result = dp_optimizer(movies, coverage, dict.fromkeys(coverage, 100))
        self.assertEqual(result["total_cost"], 200)
        self.assertEqual(set(result["platforms"]), {"B", "C"})

    def test_dp_partial_coverage(self):
        result = dp_optimizer(["X", "Y"], {"A": {"X"}, "B": {"X"}}, {"A": 9, "B": 4})
        self.assertEqual(result["total_cost"], 4)
        self.assertEqual(result["uncovered_movies"], ["Y"])
        self.assertEqual(dp_optimizer([], {}, {})["total_cost"], 0)
        with self.assertRaises(ValueError):
            dp_optimizer(list(range(21)), {}, {})

    def test_interval_tree_inclusive(self):
        records = [{"id": 1, "start_date": "2026-01-01", "end_date": "2026-06-01"},
                   {"id": 2, "start_date": "2026-06-01", "end_date": "2026-12-31"},
                   {"id": 3, "start_date": "2027-01-01", "end_date": "2027-12-31"}]
        tree = IntervalTree(records)
        day = date(2026, 6, 1)
        self.assertEqual({r["id"] for r in tree.search(day, day)}, {1, 2})
        self.assertEqual(IntervalTree([]).search(day, day), [])
        self.assertEqual(tree.search(date(2025,1,1), date(2025,12,31)), [])


class ApplicationTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pages(self):
        for path in ("/", "/bulk", "/global", "/optimizer", "/licensing", "/watchlist", "/analysis"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_input_validation(self):
        for method, path, data in (
            ("get", "/api/availability/1?country=XX", None),
            ("post", "/api/optimize", {"movies": []}),
            ("post", "/api/global-availability", {"movie":"Dune","countries":["XX"]}),
            ("post", "/api/bulk-search", {"movies":["Dune"],"country":[]}),
            ("post", "/api/licensing", {"movie":"Dune","country":"IN","date":"2026-99-99"}),
            ("get", "/api/watchlist?sort=invalid", None),
            ("post", "/api/optimize", ["invalid"]),
        ):
            with self.subTest(path=path):
                self.assertEqual(getattr(self.client, method)(path, json=data).status_code, 400)

    def test_network_failure(self):
        with patch("app.search_movies", side_effect=requests.ConnectionError):
            response = self.client.get("/api/search?query=Dune")
        self.assertEqual(response.status_code, 503)

    def test_watchlist_lifecycle(self):
        movie = {"movie_id": 123456, "movie_title":"Sample", "rating":8, "country":"IN"}
        self.assertEqual(self.client.post("/api/watchlist/add", json=movie).status_code, 201)
        self.assertEqual(self.client.post("/api/watchlist/add", json=movie).status_code, 409)
        self.assertEqual(self.client.get("/api/watchlist?query=sample").json["total_movies"], 1)
        self.assertIn({"movie_id":123456,"country":"IN"}, self.client.get("/api/watchlist/keys").json["saved_movies"])
        self.assertEqual(self.client.post("/api/watchlist/remove", json=movie).status_code, 200)
        self.assertEqual(self.client.post("/api/watchlist/remove", json=movie).status_code, 404)

    def test_licensing(self):
        response = self.client.post("/api/licensing", json={"movie":"Interstellar","country":"IN","date":"2026-12-16"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["active_licenses"], 2)
        self.assertEqual(response.json["nearest_expiration"]["expiry_date"], "2026-12-31")

    def test_benchmarks(self):
        result = self.client.get("/api/analysis")
        self.assertEqual(result.status_code, 200)
        data = result.json
        self.assertEqual(len(data["sorting"]), 4)
        self.assertTrue(all(r["hits"] == 50 for r in data["hashing"]))
        self.assertTrue(all(r["input_size"] == r["covered_movies"] for r in data["optimizer"]))
        self.assertTrue(all(r["queries"] == 100 for r in data["licensing"]))

    def test_live_feature_contracts_with_mock_data(self):
        def fake_data(endpoint, params=None):
            movie = {"id": 20 if params and params.get("query")=="Dune" else 10,
                     "title": params.get("query") if params else "Interstellar", "vote_average":8.5}
            if endpoint.endswith("/watch/providers"):
                return {"results": {c:{"flatrate":[{"provider_name":"Netflix"}]} for c in tmdb_engine.COUNTRIES}}
            return {"results":[movie]}
        with patch("tmdb_engine.get_data", side_effect=fake_data):
            self.assertEqual(self.client.get("/api/search?query=Dune").json[0]["title"], "Dune")
            self.assertEqual(self.client.get("/api/trending").status_code, 200)
            self.assertEqual(self.client.get("/api/availability/10?country=AU").json["subscription"][0]["provider_name"], "Netflix")
            bulk = self.client.post("/api/bulk-search", json={"movies":["Dune","dune","Interstellar"]}).json
            self.assertEqual(bulk["total_movies"], 2)
            glob = self.client.post("/api/global-availability", json={"movie":"Dune","countries":["IN","AU"]}).json
            self.assertEqual(glob["available_countries"], 2)
            opt = self.client.post("/api/optimize", json={"movies":["Dune","Interstellar"]}).json
            self.assertEqual(opt["dynamic_programming"]["total_cost"], 199)
            self.assertEqual(opt["dynamic_programming"]["covered_movies"], 2)
            self.assertNotIn("greedy", opt)


def tearDownModule():
    database.DB_PATH = _ORIGINAL
    _TEMP.cleanup()


if __name__ == "__main__":
    unittest.main()
