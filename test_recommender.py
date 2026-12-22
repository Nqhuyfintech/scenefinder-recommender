import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from recommender import catalog_options, common_points, filter_catalog, load_catalog, recommend

APP_PATH = str(Path(__file__).with_name("rcm.py"))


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
            "genres": "Dramas, International Movies", "cast": "A Person, B Person",
            "director": "A Director", "country": "Canada",
        })
        candidate = pd.Series({
            "genres": "Dramas, Comedies", "cast": "B Person, C Person",
            "director": "Another Director", "country": "Canada",
        })
        self.assertEqual(common_points(selected, candidate), [
            "Thể loại: Dramas", "Diễn viên: B Person", "Quốc gia: Canada",
        ])

    def test_common_points_hides_missing_overlap(self):
        selected = pd.Series({"genres": "Drama", "cast": "A", "director": "One", "country": "Canada"})
        candidate = pd.Series({"genres": "Comedy", "cast": "B", "director": "Two", "country": "Japan"})
        self.assertEqual(common_points(selected, candidate), [])

    def test_common_points_zero_limit_is_empty(self):
        self.assertEqual(common_points({"genres": "Drama"}, {"genres": "Drama"}, limit=0), [])

    def test_catalog_rejects_missing_required_columns(self):
        with patch("recommender.pd.read_csv", return_value=pd.DataFrame({"title": ["Only title"]})):
            with self.assertRaisesRegex(ValueError, "required columns"):
                load_catalog("Movies")


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({
            "title": ["A[1]", "Sankofa", "Other"],
            "genres": ["Dramas, Comedies", "Dramas", "TV Dramas"],
            "release_year": [2020, 1993, ""],
            "rating": ["PG", "TV-MA", ""],
        }, index=[8, 3, 10])

    def test_title_search_is_case_insensitive_and_literal(self):
        self.assertEqual(filter_catalog(self.frame, query=" SANK ").index.tolist(), [3])
        self.assertEqual(filter_catalog(self.frame, query="[1]").index.tolist(), [8])

    def test_combined_filters_preserve_matrix_indices(self):
        result = filter_catalog(self.frame, genres=["Dramas"], years=(1990, 2000), ratings=["TV-MA"])
        self.assertEqual(result.index.tolist(), [3])
        self.assertEqual(self.frame.index.tolist(), [8, 3, 10])

    def test_genres_are_exact_tokens_and_match_any(self):
        self.assertEqual(filter_catalog(self.frame, genres=["dramas"]).index.tolist(), [8, 3])
        self.assertEqual(filter_catalog(self.frame, genres=["Comedies", "TV Dramas"]).index.tolist(), [8, 10])

    def test_no_matches_and_empty_catalog(self):
        self.assertTrue(filter_catalog(self.frame, query="unlisted").empty)
        self.assertTrue(filter_catalog(self.frame.iloc[:0], genres=["Dramas"]).empty)
        self.assertEqual(catalog_options(self.frame.iloc[:0])["years"], None)

    def test_options_and_counts_come_from_data(self):
        options = catalog_options(self.frame)
        self.assertEqual(options["total"], 3)
        self.assertEqual(options["years"], (1993, 2020))
        self.assertEqual(options["genres"], ["Comedies", "Dramas", "TV Dramas"])
        self.assertEqual(options["ratings"], ["PG", "TV-MA"])


class InterfaceTests(unittest.TestCase):
    def app(self):
        app = AppTest.from_file(APP_PATH, default_timeout=45).run()
        self.assertEqual(len(app.exception), 0)
        return app

    def choose(self, app, kind="Movies", query="Sankofa"):
        if app.radio(key="catalog_kind").value != kind:
            app.radio(key="catalog_kind").set_value(kind).run()
        app.text_input(key="title_query").set_value(query).run()
        option = app.selectbox(key="matched_title").options[0]
        app.selectbox(key="matched_title").select(option).run()
        app.button(key="find_similar").click().run()
        self.assertEqual(len(app.exception), 0)
        return app

    def test_empty_state_and_no_search_matches(self):
        app = self.app()
        self.assertTrue(app.button(key="find_similar").disabled)
        app.text_input(key="title_query").set_value("__no_such_catalog_title__").run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(app.button(key="find_similar").disabled)
        self.assertTrue(any("Không tìm thấy" in message.value for message in app.info))

    def test_search_results_survive_rerun_but_not_catalog_switch(self):
        app = self.choose(self.app())
        selection = app.session_state["discovery"]
        self.assertEqual(selection[0], "Movies")
        app.run()
        self.assertEqual(app.session_state["discovery"], selection)
        self.assertEqual(len(app.get("markdown")), len(app.markdown))
        app.radio(key="catalog_kind").set_value("TV shows").run()
        self.assertEqual(len(app.exception), 0)
        self.assertNotIn("discovery", app.session_state)
        self.assertEqual(app.text_input(key="title_query").value, "")
        app.radio(key="catalog_kind").set_value("Movies").run()
        self.assertNotIn("discovery", app.session_state)

    def test_query_and_filters_clear_old_recommendations(self):
        app = self.choose(self.app())
        app.text_input(key="title_query").set_value("Starling").run()
        self.assertNotIn("discovery", app.session_state)
        self.assertIsNone(app.selectbox(key="matched_title").value)
        self.choose(app)
        app.multiselect(key="filter_genres").set_value(["Dramas"]).run()
        self.assertEqual(len(app.exception), 0)
        self.assertNotIn("discovery", app.session_state)
        self.assertIsNone(app.selectbox(key="matched_title").value)

    def test_continue_updates_query_and_keeps_results(self):
        app = self.choose(self.app())
        original = app.session_state["discovery"]
        continue_button = next(button for button in app.button if button.key.startswith("continue-"))
        continue_button.click().run()
        self.assertEqual(len(app.exception), 0)
        selection = app.session_state["discovery"]
        self.assertNotEqual(original, selection)
        frame, _ = load_catalog(selection[0])
        self.assertEqual(app.text_input(key="title_query").value, frame.at[selection[1], "title"])
        self.assertEqual(app.selectbox(key="matched_title").value, selection[1])

    def test_watchlist_survives_navigation_and_can_remove(self):
        app = self.choose(self.app())
        selection = app.session_state["discovery"]
        save = next(button for button in app.button if button.key.startswith("save-selected-"))
        save.click().run()
        self.assertEqual(len(app.session_state["watchlist"]), 1)
        self.assertEqual(app.session_state["discovery"], selection)
        app.radio(key="page").set_value("Đã lưu").run()
        self.assertEqual(len(app.exception), 0)
        app.run()
        self.assertEqual(len(app.session_state["watchlist"]), 1)
        self.assertTrue(any("Sankofa" in markdown.value for markdown in app.markdown))
        remove = next(button for button in app.button if button.key.startswith("save-result-"))
        remove.click().run()
        self.assertEqual(app.session_state["watchlist"], [])

    def test_watchlist_continue_switches_catalog_correctly(self):
        app = self.choose(self.app(), "TV shows", "Blood & Water")
        selected = app.session_state["discovery"]
        save = next(button for button in app.button if button.key.startswith("save-selected-"))
        save.click().run()
        app.radio(key="catalog_kind").set_value("Movies").run()
        app.radio(key="page").set_value("Đã lưu").run()
        next(button for button in app.button if button.key.startswith("continue-")).click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.radio(key="catalog_kind").value, "TV shows")
        self.assertEqual(app.session_state["discovery"], selected)

    def test_catalog_errors_have_user_facing_message(self):
        with patch("recommender.load_catalog", side_effect=ValueError("Invalid catalog")):
            app = self.app()
            self.assertTrue(any("Không thể tải catalog" in message.value for message in app.error))

    def test_empty_recommendations_have_user_facing_message(self):
        with patch("recommender.recommend", return_value=pd.DataFrame()):
            app = self.choose(self.app())
            self.assertTrue(any("Chưa có nội dung tương tự" in message.value for message in app.info))

    def test_recommendation_data_is_escaped(self):
        frame, _ = load_catalog("Movies")
        result = frame.iloc[[1]].copy()
        result["title"] = '<script>alert("unsafe")</script>'
        result["description"] = '<img src=x onerror="alert(1)">'
        with patch("recommender.recommend", return_value=result):
            app = self.choose(self.app())
            markup = "".join(item.value for item in app.markdown)
            self.assertNotIn('<script>alert("unsafe")</script>', markup)
            self.assertIn("&lt;script&gt;", markup)
            self.assertIn("&lt;img", markup)


if __name__ == "__main__":
    unittest.main()
