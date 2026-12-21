from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
REQUIRED_COLUMNS = {
    "show_id",
    "title",
    "director",
    "cast",
    "country",
    "release_year",
    "rating",
    "duration",
    "genres",
    "description",
}


def load_catalog(kind):
    """Load metadata and its precomputed similarity matrix in matching row order."""
    if kind not in ("Movies", "TV shows"):
        raise ValueError("Unknown catalog")
    csv_name, matrix_name, key = (
        ("movies_df.csv", "movies_sim.npz", "m")
        if kind == "Movies"
        else ("tv_show.csv", "tv_sim.npz", "t")
    )
    frame = pd.read_csv(BASE_DIR / csv_name).fillna("")
    missing_columns = REQUIRED_COLUMNS.difference(frame.columns)
    if missing_columns:
        raise ValueError("Catalog is missing required columns")
    with np.load(BASE_DIR / matrix_name, allow_pickle=False) as archive:
        matrix = archive[key]
    if matrix.shape != (len(frame), len(frame)):
        raise ValueError("Catalog and similarity matrix dimensions do not match")
    return frame, matrix


def _values(value):
    """Return normalized comma-separated values while preserving display spelling."""
    values = {}
    for item in str(value).split(","):
        display = item.strip()
        normalized = display.casefold()
        if display and normalized not in {"nan", "none"}:
            values[normalized] = display
    return values


def common_points(selected_row, candidate_row, limit=3):
    """Return explainable overlap labels based only on catalog fields."""
    if limit <= 0:
        return []
    shared = []
    fields = (
        ("genres", "Thể loại"),
        ("cast", "Diễn viên"),
        ("director", "Đạo diễn"),
        ("country", "Quốc gia"),
    )
    for column, label in fields:
        selected_values = _values(selected_row.get(column, ""))
        candidate_values = _values(candidate_row.get(column, ""))
        overlap = [candidate_values[key] for key in selected_values if key in candidate_values]
        if overlap:
            shared.append(f"{label}: {', '.join(overlap[:2])}")
        if len(shared) >= limit:
            break
    return shared


def recommend(frame, matrix, selected_index, limit=10):
    """Exclude the selected row explicitly, including when similarity scores tie."""
    scores = matrix[selected_index]
    ranked = np.argsort(-scores, kind="stable")
    ranked = ranked[ranked != selected_index][:limit]
    result = frame.iloc[ranked].copy()
    result["similarity"] = scores[ranked]
    return result
