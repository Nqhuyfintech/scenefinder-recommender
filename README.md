# SceneFinder — Content-based recommendation app

A polished Streamlit app for discovering movies and TV shows with similar content. It uses precomputed similarity matrices generated from catalog metadata such as genres, cast, country and description.

## Features

- Vietnamese discovery interface with separate Movies and TV shows catalogs.
- Literal, case-insensitive title search plus genre, release-year and age-classification filters.
- A preview of the selected title, with expandable cast and director information.
- Up to 10 content-based recommendations with explanations from shared catalog metadata.
- Continue discovery from any recommended or saved title.
- A session watchlist: save and remove titles across both catalogs without signing in.
- Catalog counts and release-year ranges calculated from the real dataset.
- Independent-cinema styling, keyboard focus indicators and a single-column mobile layout.
- Local data paths that work from any launch directory.
- No account or external API key required.

## Use the app

1. Choose **Khám phá**, then **Movies** or **TV shows**.
2. Enter part of a title, optionally open **Bộ lọc catalog**, and select a matching title.
3. Select **Find similar** to generate recommendations. Filters apply to the starting-title picker, not to the recommendation ranking; the similarity algorithm is unchanged.
4. Select **Lưu để xem** to add a title to **Đã lưu**, or **Tìm tiếp từ phim này** to use it as the next starting point.

The `rating` field is an age/content classification, not an audience review score. The app does not invent star ratings, poster images or streaming availability.

The watchlist exists only in the current Streamlit session. It is not stored in a database or synchronized between devices, and can be lost when the session ends. Changing Movies/TV shows clears incompatible recommendations but does not clear the watchlist.

## Run locally

```bash
python -m venv .venv
# Windows
.venv\\Scripts\\activate
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
streamlit run rcm.py
```

## Deploy with Streamlit Community Cloud

1. Push this repository to GitHub.
2. Open [share.streamlit.io](https://share.streamlit.io/) and choose **Create app**.
3. Select this repository and branch `main`.
4. Set the main file path to `rcm.py` and deploy.

The repository includes the required CSV/NPZ data files and `.streamlit/config.toml`; no secrets are required.

## Tests

```bash
python -m unittest -q
```

## Data

The catalog is based on the [Netflix Shows dataset](https://www.kaggle.com/datasets/shivamb/netflix-shows), a historical snapshot. This project is not affiliated with Netflix, and availability on any streaming service is not guaranteed.
