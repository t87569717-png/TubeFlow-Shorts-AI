import os
from pathlib import Path

import streamlit as st

from tubeflow.database import Database
from tubeflow.ui import init_page, unavailable

init_page("Voice Studio", "Upload narration or configure a future local TTS engine")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
jobs = db.list_jobs()

if not jobs:
    st.info("Create a short first.")
else:
    selected = st.selectbox("Production job", jobs, format_func=lambda job: f"#{job['id']} - {job['title']}")
    upload = st.file_uploader("Upload Pakistani Urdu narration", type=["wav", "mp3", "m4a"])
    if upload:
        target = Path("media") / f"job_{selected['id']}" / "voice"
        target.mkdir(parents=True, exist_ok=True)
        voice_path = target / upload.name
        voice_path.write_bytes(upload.getvalue())
        db.update_job(selected["id"], voice_path=str(voice_path), status="voice_ready")
        st.success("Narration uploaded and linked to the job.")
        st.audio(str(voice_path))

    unavailable("Commercially permitted Urdu TTS generation")
