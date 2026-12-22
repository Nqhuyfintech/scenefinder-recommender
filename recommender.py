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


def filter_catalog(frame, query="", genres=(), years=None, ratings=()):
    """Filter metadata without changing the row indices used by the matrix.

    Genres match any selected genre; separate filter groups are combined with AND.
    The rating column contains age classifications, not audience review scores.
    """
    mask = pd.Series(True, index=frame.index)
    if query.strip():
        mask &= frame["title"].str.casefold().str.contains(
            query.strip().casefold(), regex=False, na=False
        )
    if genres:
        wanted = {genre.casefold() for genre in genres}
        mask &= frame["genres"].map(lambda value: bool(wanted.intersection(_values(value))))
    if years is not None:
        mask &= pd.to_numeric(frame["release_year"], errors="coerce").between(*years)
    if ratings:
        mask &= frame["rating"].isin(ratings)
    return frame.loc[mask]


def catalog_options(frame):
    """Derive filter choices and headline figures from the current catalog."""
    years = pd.to_numeric(frame["release_year"], errors="coerce").dropna()
    return {
        "genres": sorted({genre.strip() for value in frame["genres"] for genre in str(value).split(",") if genre.strip()}),
        "ratings": sorted({str(value).strip() for value in frame["rating"] if str(value).strip()}),
        "years": (int(years.min()), int(years.max())) if not years.empty else None,
        "total": len(frame),
    }


def recommend(frame, matrix, selected_index, limit=10):
    """Exclude the selected row explicitly, including when similarity scores tie."""
    scores = matrix[selected_index]
    ranked = np.argsort(-scores, kind="stable")
    ranked = ranked[ranked != selected_index][:limit]
    result = frame.iloc[ranked].copy()
    result["similarity"] = scores[ranked]
    return result
