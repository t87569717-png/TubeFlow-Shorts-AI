import streamlit as st


CSS = """
<style>
[data-testid="stAppViewContainer"] { background: var(--app-bg); }
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1280px; padding-top: 2rem; }
.metric-card, .panel {
  border: 1px solid rgba(128,128,128,.18);
  border-radius: 8px;
  background: var(--secondary-background-color);
  padding: 1rem;
}
.status-pill {
  display:inline-block; border-radius:999px; padding:.22rem .55rem;
  font-size:.78rem; font-weight:700; background:#ef444420; color:#ef4444;
}
.small-muted { color: #9ca3af; font-size:.86rem; }
</style>
"""


def init_page(title: str, caption: str | None = None) -> None:
    st.set_page_config(page_title=f"{title} - TubeFlow", page_icon="▶", layout="wide")
    theme = st.session_state.get("theme", "dark")
    if theme == "light":
        st.markdown("<style>[data-testid='stAppViewContainer']{background:#F7F8FA !important;color:#171A21;} [data-testid='stAppViewContainer'] p,[data-testid='stAppViewContainer'] label,[data-testid='stAppViewContainer'] h1,[data-testid='stAppViewContainer'] h2,[data-testid='stAppViewContainer'] h3{color:#171A21;} .metric-card,.panel{background:#FFFFFF;border-color:#DDE1E7;}</style>", unsafe_allow_html=True)
    st.markdown(CSS, unsafe_allow_html=True)
    st.title(title)
    if caption:
        st.caption(caption)


def unavailable(feature: str) -> None:
    st.warning(f"{feature} is pending Phase One integration. No generated or fetched result is shown until implementation is complete.")
