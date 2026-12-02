import os
import shutil

import httpx
import streamlit as st

from tubeflow.database import Database
from tubeflow.ollama import OllamaClient
from tubeflow.diagnostics import system_diagnostics
from tubeflow.ui import init_page

init_page("Settings", "Environment, resource and approval controls")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
settings = db.get_settings()

tab1, tab2, tab3 = st.tabs(["Automation", "Integrations", "Diagnostics"])

with tab1:
    theme = st.segmented_control("Theme", ["dark", "light"], default=settings.get("theme", "dark"), selection_mode="single")
    if theme:
        st.session_state["theme"] = theme
        db.set_setting("theme", theme)

    target = st.number_input("Daily target", 1, 20, int(settings.get("target_daily_shorts", "5")))
    approval = st.toggle("Require human approval before publishing", settings.get("approval_required", "1") == "1")
    if st.button("Save automation settings"):
        db.set_setting("target_daily_shorts", str(target))
        db.set_setting("approval_required", "1" if approval else "0")
        st.success("Automation settings saved.")

with tab2:
    pexels_key = st.text_input("Pexels API key", value=os.getenv("PEXELS_API_KEY", ""), type="password", help="Stored in this Codespace process environment only; never saved in SQLite or Git.")
    if st.button("Apply Pexels key to this session"):
        if pexels_key.strip():
            os.environ["PEXELS_API_KEY"] = pexels_key.strip()
            st.success("Pexels key applied for this session.")
        else:
            os.environ.pop("PEXELS_API_KEY", None)
            st.info("Pexels key cleared.")

    storage_limit = st.number_input("Media storage limit (MB)", 100, 20000, int(settings.get("media_storage_limit_mb", "2048")))
    if st.button("Save media storage limit"):
        db.set_setting("media_storage_limit_mb", str(storage_limit))
        st.success("Media storage limit saved.")

    ollama_url = st.text_input("Ollama URL", settings.get("ollama_url", "http://127.0.0.1:11434"))
    ollama_preview = OllamaClient(ollama_url).diagnostics()
    available_models = ollama_preview.get("models", [])
    saved_model = settings.get("ollama_model", "qwen2.5:1.5b-instruct")
    model_options = list(dict.fromkeys([saved_model] + available_models))
    model = st.selectbox("Ollama model", model_options, index=model_options.index(saved_model) if saved_model in model_options else 0)
    if st.button("Check Ollama"):
        try:
            response = httpx.get(f"{ollama_url.rstrip('/')}/api/tags", timeout=3)
            if response.status_code == 200:
                names = [item["name"] for item in response.json().get("models", [])]
                st.success("Ollama is reachable." if names else "Ollama is reachable, but no models are listed.")
            else:
                st.error(f"Ollama returned HTTP {response.status_code}.")
        except Exception as exc:
            st.error(f"Ollama unavailable: {exc}")
    if st.button("Save integration settings"):
        db.set_setting("ollama_url", ollama_url)
        db.set_setting("ollama_model", model.strip())
        st.success("Integration settings saved.")

with tab3:
    diagnostics = system_diagnostics()
    c1, c2, c3 = st.columns(3)
    c1.metric("CPU", f"{diagnostics['cpu_percent']}%", f"{diagnostics['cpu_count']} logical cores")
    c2.metric("RAM available", f"{diagnostics['memory_available_gb']} GB", f"of {diagnostics['memory_total_gb']} GB")
    c3.metric("Disk free", f"{diagnostics['disk_free_gb']} GB", f"of {diagnostics['disk_total_gb']} GB")
    st.caption(f"FFmpeg: {diagnostics['ffmpeg'] or 'not found'} • Ollama binary: {diagnostics['ollama'] or 'not found'}")
