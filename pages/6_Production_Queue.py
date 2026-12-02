import os
import streamlit as st

from tubeflow.database import Database
from tubeflow.ui import init_page

init_page("Production Queue", "Jobs require human approval before any publishing step")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
jobs = db.list_jobs()

if not jobs:
    st.info("No production jobs yet.")
else:
    for job in jobs:
        with st.container(border=True):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.markdown(f"**#{job['id']} - {job['title']}**")
                st.caption(f"{job['niche']} • {job['status']} • {job['duration']} sec")
            with col2:
                if st.button("Approve" if not job["approved"] else "Approved", key=f"approve-{job['id']}", disabled=bool(job["approved"])):
                    db.update_job(job["id"], approved=1)
                    st.rerun()
            with col3:
                st.caption("Publish: blocked" if not job["approved"] else "Approval complete")
