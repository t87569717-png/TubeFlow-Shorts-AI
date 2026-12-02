import os
import streamlit as st

from tubeflow.database import Database
from tubeflow.ui import init_page, unavailable

init_page("Script Studio", "Review and store scripts for human approval")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
jobs = db.list_jobs()

if not jobs:
    st.info("Create a short first.")
else:
    selected = st.selectbox("Production job", jobs, format_func=lambda job: f"#{job['id']} - {job['title']}")
    job = db.get_job(selected["id"])
    st.caption(f"Niche: {job['niche']}  •  Target: {job['duration']} seconds  •  Style: {job['language_mode']}")
    script = st.text_area("Script", value=job.get("script") or "", height=360)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Save script", type="primary"):
            db.update_job(job["id"], script=script, status="script_ready")
            st.success("Script saved.")
    with col2:
        unavailable("Ollama / local script generation")
