import json
import os
from pathlib import Path

import streamlit as st

from tubeflow.captions import write_caption_files
from tubeflow.database import Database
from tubeflow.speech import PiperSynthesizer, SpeechError
from tubeflow.ui import init_page

init_page("Voice Studio", "Generate local Pakistani Urdu narration and synchronized scene captions")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
jobs = db.list_jobs()

st.warning("Aegis is enabled for testing only. Its training provenance is incomplete, so do not use generated output commercially until rights review is complete.")

if not jobs:
    st.info("Create a short first.")
else:
    selected = st.selectbox("Production job", jobs, format_func=lambda job: f"#{job['id']} - {job['title']}")
    job = db.get_job(selected["id"])

    upload = st.file_uploader("Upload Pakistani Urdu narration", type=["wav", "mp3", "m4a"])
    if upload:
        target = Path("media") / f"job_{job['id']}" / "voice"
        target.mkdir(parents=True, exist_ok=True)
        voice_path = target / upload.name
        voice_path.write_bytes(upload.getvalue())
        db.update_job(job["id"], voice_path=str(voice_path), voice_status="uploaded", voice_model="uploaded", rights_status="needs-review", status="voice_ready")
        st.success("Narration uploaded and linked to the job.")
        st.audio(str(voice_path))

    model_path = Path("data/models/piper/ur_PK-aegis_female-medium.onnx")
    synthesizer = PiperSynthesizer(model_path)
    st.caption("Voice: Aegis female • Engine: Piper CPU • License: MIT • Commercial status: testing only")

    if st.button("Generate Urdu voiceover", type="primary", disabled=not synthesizer.available()):
        if not job.get("script_json"):
            st.error("Generate and save a structured script in Script Studio first.")
        else:
            try:
                script = json.loads(job["script_json"])
                output_dir = Path("media") / f"job_{job['id']}" / "voice"
                result = synthesizer.render_scenes(job, script, output_dir)
                caption_paths = write_caption_files(result["timed_scenes"], output_dir, "captions")
                db.update_job(
                    job["id"],
                    voice_path=result["voice_path"],
                    voice_status="generated",
                    voice_model="ur_PK-aegis_female-medium",
                    captions_path=caption_paths["urdu_srt"],
                    roman_captions_path=caption_paths["roman_srt"],
                    rights_status="testing-only",
                    voice_timing_json=json.dumps(result["timed_scenes"], ensure_ascii=False),
                    status="voice_ready",
                )
                st.success(f"Generated {result['duration']:.1f} seconds of narration with scene captions.")
                st.audio(result["voice_path"])
                col1, col2 = st.columns(2)
                col1.download_button("Download Urdu SRT", data=Path(caption_paths["urdu_srt"]).read_text(encoding="utf-8"), file_name="urdu-captions.srt", mime="application/x-subrip")
                col2.download_button("Download Roman Urdu SRT", data=Path(caption_paths["roman_srt"]).read_text(encoding="utf-8"), file_name="roman-urdu-captions.srt", mime="application/x-subrip")
            except (json.JSONDecodeError, SpeechError, KeyError) as exc:
                st.error(str(exc))

    if job.get("voice_path") and Path(job["voice_path"]).is_file():
        st.subheader("Saved voiceover")
        st.audio(job["voice_path"])
