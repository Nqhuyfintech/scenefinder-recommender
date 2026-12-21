from html import escape
from pathlib import Path

import streamlit as st

from recommender import common_points, load_catalog, recommend

st.set_page_config(page_title="SceneFinder · Content discovery", layout="wide")

BASE_DIR = Path(__file__).resolve().parent


def load_styles():
    css = (BASE_DIR / "styles.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def catalog(kind):
    return load_catalog(kind)


def text(value):
    return escape(str(value or ""))


def values(value):
    return [item.strip() for item in str(value or "").split(",") if item.strip()]


def metadata_line(row):
    details = []
    genres = values(row.get("genres", ""))
    if genres:
        details.append(", ".join(genres[:2]))
    for column in ("country", "release_year", "rating"):
        value = str(row.get(column, "")).strip()
        if value:
            details.append(value)
    return " · ".join(details)


def genre_markup(row):
    return "".join(f'<span class="genre">{text(genre)}</span>' for genre in values(row.get("genres", "")))


def recommendation_markup(row, rank, points, featured=False):
    title_class = "feature-title" if featured else "list-title"
    description_class = "description" if featured else "description description-clip"
    common = f'<div class="common">Điểm chung: {text(" · ".join(points))}</div>' if points else ""
    return (
        f'<div class="{"feature-panel" if featured else "list-item"}">'
        f'<div class="{"feature-rank" if featured else "list-rank"}">{rank:02d}</div>'
        f'<div><h3 class="{title_class}">{text(row.get("title", ""))}</h3>'
        f'<div class="meta">{text(metadata_line(row))}</div>'
        f'<div>{genre_markup(row)}</div>{common}'
        f'<p class="{description_class}">{text(row.get("description", ""))}</p>'
        f'</div></div>'
    )


def selected_markup(row):
    cast = text(row.get("cast", "")) or "Chưa có dữ liệu"
    description = text(row.get("description", "")) or "Chưa có mô tả."
    return (
        '<div class="selected-panel">'
        '<div class="section-label">Đang xem xét</div>'
        f'<h2 class="selected-title">{text(row.get("title", ""))}</h2>'
        f'<div class="meta">{text(metadata_line(row))}</div>'
        f'<div class="details"><strong>Diễn viên:</strong> {cast}</div>'
        f'<p class="description">{description}</p>'
        '</div>'
    )


if st.session_state.pop("clear_search", False):
    st.session_state["title_query"] = ""
    st.session_state["last_query"] = ""

load_styles()

st.markdown(
    '<header class="scene-header">'
    '<div class="wordmark">SceneFinder</div>'
    '<div class="header-note">Gợi ý nội dung theo những gì bạn đã thích</div>'
    '</header>',
    unsafe_allow_html=True,
)

st.markdown('<div class="section-label">Tìm một điểm bắt đầu</div>', unsafe_allow_html=True)
st.markdown(
    '<p class="intro">Chọn một phim hoặc chương trình. SceneFinder sẽ tìm những nội dung có chất liệu tương đồng từ catalog hiện có.</p>',
    unsafe_allow_html=True,
)

kind = st.radio("Danh mục", ["Movies", "TV shows"], horizontal=True, key="catalog_kind")
if st.session_state.get("loaded_kind") != kind:
    st.session_state["loaded_kind"] = kind
    st.session_state.pop("discovery", None)
    st.session_state["title_query"] = ""
    st.session_state["last_query"] = ""

try:
    with st.spinner("Đang mở catalog…"):
        frame, matrix = catalog(kind)
except (OSError, ValueError, KeyError):
    st.error("Không thể tải catalog này. Hãy kiểm tra lại dữ liệu rồi thử lại.")
    st.stop()

st.markdown('<div class="search-row">', unsafe_allow_html=True)
query = st.text_input(
    "Tên phim hoặc chương trình",
    placeholder="Gõ tên để tìm…",
    key="title_query",
)
if query != st.session_state.get("last_query", ""):
    st.session_state["discovery"] = None
    st.session_state["last_query"] = query
query_matches = []
if query.strip():
    query_matches = frame[
        frame["title"].astype(str).str.contains(query.strip(), case=False, na=False, regex=False)
    ].sort_values("title", kind="stable").index.tolist()

selected_index = None
if query_matches:
    selected_index = st.selectbox(
        "Kết quả phù hợp",
        query_matches,
        format_func=lambda index: f'{frame.at[index, "title"]} · {frame.at[index, "release_year"]}',
        key=f"matched_title_{kind}",
    )
    find_clicked = st.button("Find similar", type="primary", use_container_width=True)
    if find_clicked:
        st.session_state["discovery"] = (kind, selected_index)
elif query.strip():
    st.warning("Không tìm thấy nội dung phù hợp với tên bạn nhập.")
    find_clicked = False
else:
    st.info("Nhập một phần tên phim để bắt đầu tìm kiếm.")
    find_clicked = False
st.markdown('</div>', unsafe_allow_html=True)

selection = st.session_state.get("discovery")
if not selection or selection[0] != kind or selection[1] not in frame.index:
    st.markdown('<p class="empty-copy">Kết quả sẽ xuất hiện ở đây sau khi bạn chọn một nội dung.</p>', unsafe_allow_html=True)
else:
    selected_index = selection[1]
    selected_row = frame.loc[selected_index]
    st.markdown(selected_markup(selected_row), unsafe_allow_html=True)

    try:
        results = recommend(frame, matrix, selected_index)
    except (IndexError, ValueError):
        st.error("Không thể tạo gợi ý cho nội dung này.")
        st.stop()

    if results.empty:
        st.warning("Chưa tìm thấy nội dung tương tự trong catalog này.")
    else:
        st.markdown('<div class="section-label">Đề xuất từ catalog</div>', unsafe_allow_html=True)
        first_index, first_row = next(results.iterrows())
        first_points = common_points(selected_row, first_row)
        st.markdown(recommendation_markup(first_row, 1, first_points, featured=True), unsafe_allow_html=True)
        if st.button("Tìm tiếp từ phim này", key=f"continue-{kind}-{first_index}", type="secondary"):
            st.session_state["discovery"] = (kind, first_index)
            st.session_state["clear_search"] = True
            st.rerun()

        for rank, (candidate_index, row) in enumerate(results.iloc[1:].iterrows(), start=2):
            points = common_points(selected_row, row)
            st.markdown(recommendation_markup(row, rank, points), unsafe_allow_html=True)
            with st.expander("Xem mô tả đầy đủ", expanded=False):
                st.write(row.get("description", "") or "Chưa có mô tả.")
            if st.button("Tìm tiếp từ phim này", key=f"continue-{kind}-{candidate_index}", type="secondary"):
                st.session_state["discovery"] = (kind, candidate_index)
                st.session_state["clear_search"] = True
                st.rerun()

st.markdown(
    '<footer class="footer-note">SceneFinder · Catalog lịch sử · Không liên kết với Netflix</footer>',
    unsafe_allow_html=True,
)
