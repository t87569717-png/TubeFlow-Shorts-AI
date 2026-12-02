import os
import streamlit as st

from tubeflow.database import Database
from tubeflow.ollama import OllamaClient
from tubeflow.ui import init_page


db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
init_page("Dashboard", "Production control center")

counts = db.dashboard_counts()
settings = db.get_settings()

col1, col2, col3, col4 = st.columns(4)
for column, label, value in (
    (col1, "Total jobs", counts["total"]),
    (col2, "Draft scripts", counts["draft"]),
    (col3, "Ready", counts["ready"]),
    (col4, "Approved", counts["approved"]),
):
    with column:
        st.metric(label, value)

st.divider()
left, right = st.columns([2, 1])
with left:
    st.subheader("Recent production")
    jobs = db.list_jobs(8)
    if not jobs:
        st.info("No jobs yet. Create the first short from Create Short.")
    else:
        for job in jobs:
            with st.container(border=True):
                a, b = st.columns([3, 1])
                with a:
                    st.markdown(f"**{job['title']}**")
                    st.caption(f"{job['niche']}  •  {job['topic']}  •  {job['duration']} sec")
                with b:
                    st.markdown(f"<span class='status-pill'>{job['status'].upper()}</span>", unsafe_allow_html=True)

with right:
    st.subheader("Daily target")
    target = int(settings.get("target_daily_shorts", "5"))
    today_ready = counts["ready"]
    st.progress(min(today_ready / target, 1.0) if target else 0.0)
    st.metric("Target", f"{today_ready} / {target}")
    st.caption("Today's count uses the database-ready status and will be replaced by date-aware scheduling.")

st.divider()
st.subheader("System status")
status1, status2, status3, status4 = st.columns(4)
status1.metric("Database", "Connected")
ollama_status = OllamaClient(settings.get("ollama_url", "http://127.0.0.1:11434"), settings.get("ollama_model", "")).diagnostics()
status2.metric("Ollama", "Connected" if ollama_status["reachable"] else "Unavailable")
status3.metric("FFmpeg", "Available" if __import__("shutil").which("ffmpeg") else "Not found")
status4.metric("Publisher", "Approval required")
