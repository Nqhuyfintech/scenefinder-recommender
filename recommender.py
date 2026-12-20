from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent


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
    with np.load(BASE_DIR / matrix_name, allow_pickle=False) as archive:
        matrix = archive[key]
    if matrix.shape != (len(frame), len(frame)):
        raise ValueError("Catalog and similarity matrix dimensions do not match")
    return frame, matrix


def recommend(frame, matrix, selected_index, limit=10):
    """Exclude the selected row explicitly, including when similarity scores tie."""
    scores = matrix[selected_index]
    ranked = np.argsort(-scores, kind="stable")
    ranked = ranked[ranked != selected_index][:limit]
    result = frame.iloc[ranked].copy()
    result["similarity"] = scores[ranked]
    return result
