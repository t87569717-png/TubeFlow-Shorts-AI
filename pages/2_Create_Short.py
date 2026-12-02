import os
import streamlit as st

from tubeflow.database import Database
from tubeflow.ui import init_page

init_page("Create Short", "Create a production job before any AI or media work begins")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))

with st.form("create-short"):
    col1, col2 = st.columns(2)
    with col1:
        title = st.text_input("Project title", placeholder="e.g. 60-second Pakistan history fact")
        niche = st.selectbox("Niche", ["Education", "Technology", "Health", "History", "Islamic", "Business", "Current affairs"])
    with col2:
        topic = st.text_area("Topic", placeholder="Describe the subject and factual angle")
        language = st.radio("Subtitle / narration style", ["Urdu", "Roman Urdu", "Urdu + Roman Urdu"], horizontal=True)
    duration = st.slider("Target duration (seconds)", 30, 60, 45)
    submitted = st.form_submit_button("Create draft job", type="primary")

if submitted:
    if not title.strip() or not topic.strip():
        st.error("Add both a title and topic.")
    else:
        job_id = db.create_job(title.strip(), niche, topic.strip(), language, duration)
        st.success(f"Draft job #{job_id} created.")
