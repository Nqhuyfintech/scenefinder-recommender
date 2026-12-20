import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from recommender import load_catalog, recommend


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

    def test_streamlit_discovery_and_catalog_switch(self):
        app = AppTest.from_file(str(Path(__file__).with_name("rcm.py")), default_timeout=60).run()
        self.assertEqual(len(app.exception), 0)
        app.button[0].click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.subheader), 1)
        app.radio[0].set_value("TV shows").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.subheader), 0)
        app.button[0].click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.subheader), 1)


if __name__ == "__main__":
    unittest.main()
