from html import escape
from pathlib import Path

import streamlit as st

from recommender import catalog_options, common_points, filter_catalog, load_catalog, recommend

st.set_page_config(page_title="SceneFinder · Phim cùng gu", layout="wide")
BASE_DIR = Path(__file__).resolve().parent


@st.cache_resource(show_spinner=False)
def catalog(kind):
    return load_catalog(kind)


@st.cache_data(show_spinner=False)
def stylesheet():
    return (BASE_DIR / "styles.css").read_text(encoding="utf-8")


def text(value):
    return escape(str(value) if value is not None else "")


def metadata_line(row):
    return " · ".join(
        str(row.get(column, "")).strip()
        for column in ("release_year", "duration", "rating", "country")
        if str(row.get(column, "")).strip()
    )


def genre_markup(row):
    return "".join(
        f'<span class="genre">{text(genre.strip())}</span>'
        for genre in str(row.get("genres", "")).split(",") if genre.strip()
    )


def clear_discovery():
    st.session_state.pop("discovery", None)


def reset_search():
    clear_discovery()
    st.session_state["matched_title"] = None


def reset_catalog():
    reset_search()
    st.session_state["title_query"] = ""
    st.session_state["filter_genres"] = []
    st.session_state["filter_ratings"] = []
    st.session_state.pop("filter_years", None)


def find_similar(kind, index):
    st.session_state["discovery"] = (kind, index)


def continue_from(kind, index):
    st.session_state["pending_title"] = (kind, index)
    st.session_state["page"] = "Khám phá"


def toggle_saved(kind, show_id):
    saved = list(st.session_state["watchlist"])
    identity = (kind, show_id)
    if identity in saved:
        saved.remove(identity)
    else:
        saved.append(identity)
    st.session_state["watchlist"] = saved


def save_button(kind, row, context):
    show_id = str(row["show_id"])
    saved = (kind, show_id) in st.session_state["watchlist"]
    st.button(
        "Bỏ lưu" if saved else "Lưu để xem", key=f"save-{context}-{kind}-{show_id}",
        on_click=toggle_saved, args=(kind, show_id), use_container_width=True,
        help=f'{"Bỏ" if saved else "Thêm"} {row["title"]} {"khỏi" if saved else "vào"} danh sách đã lưu',
    )


def details(row):
    with st.expander("Diễn viên & thông tin đầy đủ"):
        fields = (
            ("Đạo diễn", row.get("director", "")),
            ("Diễn viên", row.get("cast", "")),
            ("Quốc gia", row.get("country", "")),
            ("Phân loại độ tuổi", row.get("rating", "")),
        )
        items = "".join(
            f'<div><dt>{label}</dt><dd>{text(value) or "Chưa có dữ liệu"}</dd></div>'
            for label, value in fields
        )
        st.markdown(f'<dl class="film-details">{items}</dl>', unsafe_allow_html=True)


def render_result(kind, index, row, rank, selected_row=None, saved_page=False):
    featured = rank == 1 and not saved_page
    container_key = "featured-result" if featured else f"program-result-{rank}"
    with st.container(key=container_key):
        label = kind if saved_page else f"{rank:02d}"
        heading = "h2" if featured else "h3"
        points = common_points(selected_row, row) if selected_row is not None else []
        overlap = (
            f'<p class="common"><span>Điểm chung</span> {text(" · ".join(points))}</p>'
            if points else ""
        )
        st.markdown(
            f'<article class="program-entry {"featured" if featured else ""}">'
            f'<div class="program-rank">{text(label)}</div>'
            f'<div class="program-body"><{heading} class="film-title">{text(row["title"])}</{heading}>'
            f'<p class="meta">{text(metadata_line(row))}</p>'
            f'<div class="genre-list">{genre_markup(row)}</div>'
            f'{overlap}<p class="description {"" if featured else "description-clip"}">'
            f'{text(row["description"]) or "Chưa có mô tả cho nội dung này."}</p>'
            '</div></article>', unsafe_allow_html=True,
        )
        if not featured:
            with st.expander("Đọc mô tả đầy đủ"):
                st.text(row["description"] or "Chưa có mô tả cho nội dung này.")
        details(row)
        with st.container(key=f"result-actions-{rank}"):
            discover, save = st.columns(2, gap="small")
            with discover:
                st.button(
                    "Tìm tiếp từ phim này", key=f"continue-{kind}-{row['show_id']}",
                    on_click=continue_from, args=(kind, int(index)), use_container_width=True,
                    help=f'Tìm nội dung tương tự {row["title"]}',
                )
            with save:
                save_button(kind, row, f"result-{rank}")


def render_watchlist():
    st.markdown('<h1 class="page-title">Để dành một buổi xem.</h1>', unsafe_allow_html=True)
    st.caption("Danh sách của riêng phiên này. Đóng hoặc mất phiên làm việc có thể làm mất các mục đã lưu.")
    saved = st.session_state["watchlist"]
    if not saved:
        st.info("Chưa có nội dung đã lưu. Chọn ‘Lưu để xem’ ở một phim trong mục Khám phá.")
        return
    st.markdown(
        f'<p class="section-label">{len(saved)} nội dung đã lưu · mới lưu trước</p>',
        unsafe_allow_html=True,
    )
    for rank, (kind, show_id) in enumerate(reversed(saved), start=1):
        try:
            frame, _ = catalog(kind)
        except (OSError, ValueError, KeyError):
            st.error(f"Không thể mở catalog {kind} cho danh sách đã lưu.")
            continue
        matches = frame[frame["show_id"].eq(show_id)]
        if not matches.empty:
            index = matches.index[0]
            render_result(kind, index, matches.iloc[0], rank, saved_page=True)


def render_discovery(pending):
    st.markdown('<h1 class="page-title">Tìm phim cùng gu.</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="intro">Bắt đầu từ một tựa phim bạn thích. Tìm thêm những câu chuyện '
        'có chung thể loại, diễn viên và chất liệu.</p>', unsafe_allow_html=True,
    )
    kind = st.radio("Danh mục", ["Movies", "TV shows"], horizontal=True, key="catalog_kind")
    if st.session_state.get("loaded_kind") != kind:
        reset_catalog()
        st.session_state["loaded_kind"] = kind
    try:
        with st.spinner("Đang mở catalog…"):
            frame, matrix = catalog(kind)
    except (OSError, ValueError, KeyError):
        st.error("Không thể tải catalog này. Hãy kiểm tra dữ liệu rồi tải lại trang.")
        return
    options = catalog_options(frame)
    if frame.empty:
        st.info("Catalog này chưa có nội dung để khám phá.")
        return

    if pending and pending[0] == kind and pending[1] in frame.index:
        reset_catalog()
        st.session_state["title_query"] = str(frame.at[pending[1], "title"])
        st.session_state["matched_title"] = pending[1]
        st.session_state["discovery"] = pending

    year_label = "–".join(str(year) for year in options["years"]) if options["years"] else "Chưa có"
    st.markdown(
        '<section class="catalog-stats" aria-label="Thông tin catalog hiện tại">'
        f'<div class="catalog-stat"><span>Nội dung trong catalog</span><strong>{options["total"]:,}</strong></div>'
        f'<div class="catalog-stat"><span>Thể loại</span><strong>{len(options["genres"])}</strong></div>'
        f'<div class="catalog-stat"><span>Năm phát hành</span><strong>{year_label}</strong></div>'
        '</section>', unsafe_allow_html=True,
    )

    with st.container(key="search-panel"):
        st.markdown('<h2 class="panel-title">Chọn điểm bắt đầu</h2>', unsafe_allow_html=True)
        query = st.text_input(
            "Tên phim hoặc chương trình", placeholder="Ví dụ: Sankofa, Blood & Water…",
            key="title_query", on_change=reset_search,
        )
        with st.expander("Bộ lọc catalog"):
            genre_col, year_col, rating_col = st.columns(3)
            with genre_col:
                genres = st.multiselect(
                    "Thể loại", options["genres"], key="filter_genres", on_change=reset_search,
                    placeholder="Tất cả thể loại",
                )
            with year_col:
                years = options["years"]
                if years and years[0] != years[1]:
                    years = st.slider(
                        "Năm phát hành", min_value=years[0], max_value=years[1], value=years,
                        key="filter_years", on_change=reset_search,
                    )
                else:
                    st.caption("Catalog chưa có khoảng năm để lọc.")
            with rating_col:
                ratings = st.multiselect(
                    "Phân loại độ tuổi", options["ratings"], key="filter_ratings", on_change=reset_search,
                    placeholder="Tất cả phân loại", help="Đây là phân loại độ tuổi, không phải điểm đánh giá khán giả.",
                )
            st.caption("Bộ lọc chỉ áp dụng khi chọn phim gốc, không làm thay đổi thuật toán hoặc thứ hạng gợi ý.")
        matches = filter_catalog(frame, query, genres, years, ratings).sort_values("title", kind="stable")
        st.caption(f"{len(matches):,} nội dung phù hợp trong {kind}.")
        candidate = None
        if matches.empty:
            st.info("Không tìm thấy nội dung phù hợp. Hãy rút ngắn tên hoặc bỏ bớt bộ lọc.")
        else:
            if st.session_state.get("matched_title") not in matches.index:
                st.session_state["matched_title"] = None
            candidate = st.selectbox(
                "Chọn nội dung", matches.index.tolist(), index=None, key="matched_title",
                format_func=lambda index: f'{frame.at[index, "title"]} · {frame.at[index, "release_year"]}',
                placeholder="Chọn hoặc gõ tên trong danh sách…", on_change=clear_discovery,
            )
        st.button(
            "Find similar", key="find_similar", type="primary", use_container_width=True,
            disabled=candidate is None, on_click=find_similar, args=(kind, candidate),
        )

    selection = st.session_state.get("discovery")
    selected_index = selection[1] if selection and selection[0] == kind else candidate
    if selected_index is None or selected_index not in frame.index:
        st.markdown(
            '<div class="empty-state"><span class="section-label">Chưa chọn nội dung</span>'
            '<p>Chọn một phim trong catalog để đọc thông tin và khám phá các gợi ý tương tự.</p></div>',
            unsafe_allow_html=True,
        )
        return
    selected_row = frame.loc[selected_index]
    with st.container(key="selected-panel"):
        st.markdown(
            '<div class="section-label">Nội dung đã chọn</div>'
            f'<h2 class="selected-title">{text(selected_row["title"])}</h2>'
            f'<p class="meta">{text(metadata_line(selected_row))}</p>'
            f'<div class="genre-list">{genre_markup(selected_row)}</div>'
            f'<p class="description">{text(selected_row["description"]) or "Chưa có mô tả."}</p>',
            unsafe_allow_html=True,
        )
        details(selected_row)
        save_button(kind, selected_row, "selected")
    if not selection:
        st.caption("Chọn Find similar để tìm tối đa 10 nội dung có chất liệu tương đồng.")
        return
    try:
        with st.spinner("Đang tìm nội dung tương tự…"):
            results = recommend(frame, matrix, selected_index)
    except (IndexError, ValueError):
        st.error("Không thể tạo gợi ý cho nội dung này. Hãy chọn một tựa khác.")
        return
    if results.empty:
        st.info("Chưa có nội dung tương tự trong catalog này.")
        return
    st.markdown(
        f'<div class="results-heading"><h2>{len(results)} đề xuất tương tự</h2>'
        '<p>Gợi ý theo nội dung, không phải bảng xếp hạng độ hay.</p></div>', unsafe_allow_html=True,
    )
    for rank, (index, row) in enumerate(results.iterrows(), start=1):
        render_result(kind, index, row, rank, selected_row)


st.session_state.setdefault("watchlist", [])
pending = st.session_state.pop("pending_title", None)
if pending:
    st.session_state["catalog_kind"] = pending[0]
st.markdown(f"<style>{stylesheet()}</style>", unsafe_allow_html=True)
st.markdown(
    '<header class="scene-header"><div class="brand"><span class="brand-mark" aria-hidden="true">sf.</span>'
    '<span class="wordmark">SceneFinder</span></div>'
    '<p class="header-note">Một catalog.<br>Nhiều lối khám phá.</p></header>', unsafe_allow_html=True,
)
with st.container(key="main-navigation"):
    page = st.radio(
        "Điều hướng", ["Khám phá", "Đã lưu"], horizontal=True, key="page", label_visibility="collapsed",
    )
if page == "Đã lưu":
    render_watchlist()
else:
    render_discovery(pending)
st.markdown(
    '<footer class="footer-note"><span>SceneFinder</span><p>Catalog lịch sử · '
    'Không bảo đảm nội dung hiện còn trên nền tảng streaming · Không liên kết với Netflix</p></footer>',
    unsafe_allow_html=True,
)
