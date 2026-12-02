import json
import os

import streamlit as st

from tubeflow.agents import ScriptAgent
from tubeflow.database import Database
from tubeflow.ollama import OllamaClient, OllamaError
from tubeflow.research import is_fiction_topic, search_public_sources
from tubeflow.ui import init_page

init_page("Script Studio", "Research, generate and approve structured Urdu scripts")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
settings = db.get_settings()
jobs = db.list_jobs()

if not jobs:
    st.info("Create a short first.")
else:
    selected = st.selectbox("Production job", jobs, format_func=lambda job: f"#{job['id']} - {job['title']}")
    job = db.get_job(selected["id"])
    st.caption(f"Niche: {job['niche']}  •  Target: {job['duration']} seconds  •  Style: {job['language_mode']}")

    action1, action2, action3 = st.columns(3)
    with action1:
        research = st.button("Retrieve research")
    with action2:
        generate = st.button("Generate Urdu script", type="primary")
    with action3:
        regenerate = st.button("Regenerate script")

    sources = db.list_research_sources(job["id"])
    if research:
        if is_fiction_topic(job["niche"]):
            sources = [{"title": "Fiction label", "url": "", "excerpt": "This niche is fictional. No factual source claims are used.", "source_type": "fiction"}]
            db.save_research_sources(job["id"], sources)
        else:
            sources = search_public_sources(job["topic"])
            if not sources:
                st.error("No public research results were retrieved. Do not generate factual claims without sources.")
            else:
                db.save_research_sources(job["id"], sources)

    if sources:
        with st.expander("View research sources", expanded=False):
            for source in sources:
                if source["url"]:
                    st.markdown(f"**[{source['title']}]({source['url']})**")
                else:
                    st.markdown(f"**{source['title']}**")
                st.caption(source["excerpt"])

    if generate or regenerate:
        if not is_fiction_topic(job["niche"]) and not sources:
            st.error("Retrieve research sources before generating a factual script.")
        else:
            ollama = OllamaClient(settings.get("ollama_url", "http://127.0.0.1:11434"), settings.get("ollama_model", "qwen2.5:1.5b-instruct") or "qwen2.5:1.5b-instruct")
            try:
                script = ScriptAgent(db, ollama).generate(job, sources)
                db.update_job(job["id"], script_json=json.dumps(script, ensure_ascii=False), research_json=json.dumps(sources, ensure_ascii=False), script_approved=0, status="script_ready")
                st.session_state[f"script-{job['id']}"] = script
                st.success("Structured script generated and awaiting approval.")
            except (OllamaError, ValueError) as exc:
                st.error(str(exc))

    existing_json = st.session_state.get(f"script-{job['id']}")
    if existing_json is None and job.get("script_json"):
        try:
            existing_json = json.loads(job["script_json"])
        except json.JSONDecodeError:
            existing_json = None

    if existing_json:
        script_text = json.dumps(existing_json, ensure_ascii=False, indent=2)
    else:
        script_text = job.get("script") or ""

    edited = st.text_area("Editable script JSON", value=script_text, height=420)
    col_save, col_approve, col_download = st.columns(3)
    with col_save:
        if st.button("Save project", type="primary"):
            try:
                parsed = json.loads(edited)
                ScriptAgent(db, None).validate(parsed, sources, is_fiction_topic(job["niche"]))
                db.update_job(job["id"], script=edited, script_json=edited, status="script_ready")
                st.success("Script project saved.")
            except (json.JSONDecodeError, ValueError) as exc:
                st.error(f"Invalid script JSON: {exc}")
    with col_approve:
        disabled = bool(job["script_approved"])
        if st.button("Approve script", disabled=disabled):
            try:
                parsed = json.loads(edited)
                ScriptAgent(db, None).validate(parsed, sources, is_fiction_topic(job["niche"]))
                db.update_job(job["id"], script=edited, script_json=edited, script_approved=1, status="approved")
                st.success("Script approved.")
                st.rerun()
            except (json.JSONDecodeError, ValueError) as exc:
                st.error(f"Cannot approve invalid script: {exc}")
    with col_download:
        st.download_button("Download script", data=edited, file_name=f"tube-flow-job-{job['id']}.json", mime="application/json")
