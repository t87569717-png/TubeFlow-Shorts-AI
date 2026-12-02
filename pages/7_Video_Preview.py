import os
from pathlib import Path

import streamlit as st

from tubeflow.database import Database
from tubeflow.ui import init_page, unavailable

init_page("Video Preview", "1080x1920 MP4 preview workspace")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
jobs = db.list_jobs()

if not jobs:
    st.info("No production jobs yet.")
else:
    selected = st.selectbox("Production job", jobs, format_func=lambda job: f"#{job['id']} - {job['title']}")
    video_path = selected.get("video_path")
    if video_path and Path(video_path).is_file():
        st.video(str(video_path))
    else:
        st.info("No exported MP4 is linked to this job.")
    unavailable("FFmpeg composition, subtitles, motion graphics, and 1080x1920 export")
