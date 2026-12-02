import os

import streamlit as st

from tubeflow.agents import NICHE_PROMPTS, TopicAgent
from tubeflow.database import Database
from tubeflow.ollama import OllamaClient, OllamaError
from tubeflow.ui import init_page

init_page("Create Short", "Discover, research and create a production job")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
settings = db.get_settings()
ollama = OllamaClient(settings.get("ollama_url", "http://127.0.0.1:11434"), settings.get("ollama_model", "qwen2.5:1.5b-instruct") or "qwen2.5:1.5b-instruct")

niches = list(NICHE_PROMPTS) + ["Custom niche"]
niche = st.selectbox("Niche", niches)
custom_niche = ""
if niche == "Custom niche":
    custom_niche = st.text_input("Custom niche", placeholder="e.g. Pakistani architecture")

col1, col2 = st.columns([2, 1])
with col1:
    if st.button("Generate five unique topics", type="primary"):
        if niche == "Custom niche" and not custom_niche.strip():
            st.error("Enter a custom niche first.")
        else:
            try:
                topics = TopicAgent(db, ollama).generate(niche, custom_niche)
                if topics:
                    st.session_state["generated_topics"] = topics
                else:
                    st.error("The model returned no unique topics.")
            except OllamaError as exc:
                st.error(str(exc))

with col2:
    if st.button("Clear suggestions"):
        st.session_state.pop("generated_topics", None)

if st.session_state.get("generated_topics"):
    st.subheader("Suggested topics")
    for topic in st.session_state["generated_topics"]:
        if st.button(topic, key=f"topic-{topic}"):
            st.session_state["selected_topic"] = topic

with st.form("create-short"):
    title = st.text_input("Project title", placeholder="e.g. 60-second Pakistan history fact")
    topic = st.text_area("Topic", value=st.session_state.get("selected_topic", ""), placeholder="Describe the subject and factual angle")
    language = st.radio("Subtitle / narration style", ["Urdu", "Roman Urdu", "Urdu + Roman Urdu"], horizontal=True)
    duration = st.slider("Target duration (seconds)", 30, 60, 45)
    submitted = st.form_submit_button("Create draft job")

if submitted:
    effective_niche = custom_niche.strip() if niche == "Custom niche" else niche
    if not title.strip() or not topic.strip() or not effective_niche:
        st.error("Add a project title, niche and topic.")
    else:
        job_id = db.create_job(title.strip(), effective_niche, topic.strip(), language, duration)
        st.success(f"Draft job #{job_id} created. Open Script Studio to generate and approve it.")
