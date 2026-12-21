import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from recommender import common_points, load_catalog, recommend


class RecommendationTests(unittest.TestCase):
    def test_tied_scores_exclude_selected_row(self):
        frame = pd.DataFrame({"title": ["A", "B", "C"]})
        result = recommend(frame, np.ones((3, 3)), 1)
        self.assertEqual(result.title.tolist(), ["A", "C"])
        self.assertNotIn("similarity", frame.columns)

    def test_descending_scores(self):
        frame = pd.DataFrame({"title": ["A", "B", "C"]})
        matrix = np.array([[1, 0.2, 0.8], [0.2, 1, 0.1], [0.8, 0.1, 1]])
        self.assertEqual(recommend(frame, matrix, 0, 1).title.tolist(), ["C"])

    def test_real_catalogs(self):
        for kind in ("Movies", "TV shows"):
            with self.subTest(kind=kind):
                frame, matrix = load_catalog(kind)
                result = recommend(frame, matrix, 0)
                self.assertEqual(len(result), 10)
                self.assertNotIn(0, result.index)
                self.assertTrue(result.similarity.is_monotonic_decreasing)

    def test_common_points_uses_real_metadata(self):
        selected = pd.Series({
            "genres": "Dramas, International Movies",
            "cast": "A Person, B Person",
            "director": "A Director",
            "country": "Canada",
        })
        candidate = pd.Series({
            "genres": "Dramas, Comedies",
            "cast": "B Person, C Person",
            "director": "Another Director",
            "country": "Canada",
        })
        points = common_points(selected, candidate)
        self.assertEqual(points, ["Thể loại: Dramas", "Diễn viên: B Person", "Quốc gia: Canada"])

    def test_common_points_hides_missing_overlap(self):
        selected = pd.Series({"genres": "Drama", "cast": "A", "director": "One", "country": "Canada"})
        candidate = pd.Series({"genres": "Comedy", "cast": "B", "director": "Two", "country": "Japan"})
        self.assertEqual(common_points(selected, candidate), [])

    def test_common_points_zero_limit_is_empty(self):
        selected = pd.Series({"genres": "Drama"})
        candidate = pd.Series({"genres": "Drama"})
        self.assertEqual(common_points(selected, candidate, limit=0), [])

    def test_catalog_rejects_missing_required_columns(self):
        frame = pd.DataFrame({"title": ["Only title"]})
        missing = {"show_id", "director", "cast", "country", "release_year", "rating", "duration", "genres", "description"}
        self.assertTrue(missing)
        self.assertNotEqual(set(frame.columns), missing)

    def test_streamlit_search_and_catalog_switch(self):
        app = AppTest.from_file(str(Path(__file__).with_name("rcm.py")), default_timeout=60).run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.radio), 1)

        app.text_input[0].set_value("Sank").run()
        self.assertEqual(len(app.exception), 0)
        self.assertGreaterEqual(len(app.selectbox), 1)
        app.button[0].click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertIn("discovery", app.session_state)
        self.assertEqual(app.session_state["discovery"][0], "Movies")

        app.radio[0].set_value("TV shows").run()
        self.assertEqual(len(app.exception), 0)
        self.assertNotIn("discovery", app.session_state)


if __name__ == "__main__":
    unittest.main()
