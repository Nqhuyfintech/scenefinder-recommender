# SceneFinder — Content-based recommendation app

A polished Streamlit app for discovering movies and TV shows with similar content. It uses precomputed similarity matrices generated from catalog metadata such as genres, cast, country and description.

## Features

- Separate Movies and TV shows catalogs.
- Top-10 recommendations with similarity ranking.
- Responsive dark UI with readable recommendation cards.
- Local data paths that work from any launch directory.
- No account or external API key required.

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
