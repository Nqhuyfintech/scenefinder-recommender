from html import escape

import streamlit as st

from recommender import load_catalog, recommend

st.set_page_config(page_title="SceneFinder · Discover your next watch", page_icon="🎬", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp {font-family:'DM Sans',sans-serif;}
.stApp {background:radial-gradient(ellipse at 85% 0%,#282040 0%,#101019 48%);color:#f4f1fa;}
.block-container {max-width:1200px;padding-top:2.4rem;padding-bottom:3rem;}
.brand {font-size:1.1rem;font-weight:700;letter-spacing:.04em;margin-bottom:3rem;}
.brand span {color:#c4b5fd;}
.eyebrow {color:#c4b5fd;font-size:.78rem;font-weight:700;letter-spacing:.18em;text-transform:uppercase;}
.hero {font-size:clamp(2.5rem,6vw,4.6rem);font-weight:700;line-height:1.08;letter-spacing:-.055em;margin:.8rem 0 1.2rem;max-width:850px;}
.hero span {color:#c4b5fd;}
.intro {color:#aaa6ba;font-size:1.08rem;max-width:650px;line-height:1.7;margin-bottom:2rem;}
.card {background:linear-gradient(145deg,#232132,#181722);border:1px solid #383347;border-radius:18px;padding:24px;margin-bottom:18px;min-height:310px;}
.card .number {color:#bba5fa;font-size:.8rem;letter-spacing:.12em;margin-bottom:18px;}
.card h3 {font-size:1.3rem;line-height:1.35;color:#faf8ff;margin:0 0 10px;}
.meta {color:#b6afc9;font-size:.82rem;margin-bottom:14px;}
.genre {display:inline-block;border:1px solid #514466;border-radius:30px;padding:4px 10px;color:#d4c5ef;font-size:.72rem;margin:0 5px 10px 0;}
.description {color:#c3bdcf;font-size:.9rem;line-height:1.65;}
.details {color:#aaa1ba;font-size:.78rem;line-height:1.6;margin-top:15px;}
.footer {border-top:1px solid #332d43;color:#938bA5;font-size:.8rem;margin-top:2.5rem;padding-top:1.2rem;}
div.stButton > button[kind="primary"] {border:0;border-radius:10px;background:#c4b5fd;color:#211536;font-weight:700;min-height:3rem;}
@media(max-width:640px){.block-container{padding-top:1.5rem}.brand{margin-bottom:2rem}.card{min-height:0}}
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def catalog(kind):
    return load_catalog(kind)


def text(value):
    return escape(str(value))


st.markdown('<div class="brand">◈ <span>Scene</span>Finder</div>', unsafe_allow_html=True)
st.markdown('<div class="eyebrow">Less scrolling. More discovering.</div>', unsafe_allow_html=True)
st.markdown('<div class="hero">Your next great watch.<br><span>Found in a moment.</span></div>', unsafe_allow_html=True)
st.markdown('<p class="intro">Start with a movie or show you love. Discover stories with similar genres, casts and creative DNA — no account needed.</p>', unsafe_allow_html=True)

kind = st.radio("Choose your catalog", ["Movies", "TV shows"], horizontal=True)
with st.spinner("Opening the catalog…"):
    frame, matrix = catalog(kind)

with st.form("discover"):
    options = frame.sort_values("title", kind="stable").index.tolist()
    selected = st.selectbox(
        "What did you enjoy watching?", options,
        format_func=lambda index: f"{frame.at[index, 'title']} ({frame.at[index, 'release_year']}) · {frame.at[index, 'show_id']}",
    )
    submitted = st.form_submit_button("Discover my next watch  →", type="primary", use_container_width=True)

# Keep results visible across reruns, but never carry a selection into another catalog.
if submitted:
    st.session_state["discovery"] = (kind, selected)

selection = st.session_state.get("discovery")
if selection and selection[0] == kind:
    selected_row = selection[1]
    results = recommend(frame, matrix, selected_row)
    st.divider()
    st.subheader("Made for your watchlist")
    st.caption(f"Because you liked {frame.at[selected_row, 'title']} · {len(results)} similar picks")
    columns = st.columns(2)
    for rank, (_, row) in enumerate(results.iterrows(), start=1):
        genres = "".join(f'<span class="genre">{text(genre.strip())}</span>' for genre in str(row["genres"]).split(",")[:3])
        with columns[(rank - 1) % 2]:
            st.markdown(
                f'<article class="card"><div class="number">PICK {rank:02d}</div>'
                f'<h3>{text(row["title"])}</h3>'
                f'<div class="meta">{text(row["release_year"])} · {text(row["duration"])} · {text(row["rating"])}</div>'
                f'<div>{genres}</div><div class="description">{text(row["description"])}</div>'
                f'<div class="details">Cast: {text(row["cast"] or "Not listed")}<br>Country: {text(row["country"] or "Not listed")}</div></article>',
                unsafe_allow_html=True,
            )
    with st.expander("How these recommendations work"):
        st.write("These picks use precomputed content similarity based on catalog metadata, not your viewing history. They are not a guarantee of quality or current streaming availability. Catalog data is a historical snapshot, not a live Netflix listing.")
else:
    st.info("Choose a title above, then select Discover my next watch to reveal your recommendations.")

st.markdown('<div class="footer">SceneFinder · Content-based discovery · Historical catalog data · Not affiliated with Netflix</div>', unsafe_allow_html=True)
