import json
import os
import threading
from pathlib import Path

import streamlit as st

from tubeflow.database import Database
from tubeflow.video import RenderError, VideoRenderer, ffprobe_duration
from tubeflow.ui import init_page

init_page("Video Editor", "Review the timeline and export a vertical MP4")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
jobs = [job for job in db.list_jobs() if job.get("script_approved") or job.get("status") in {"approved", "voice_ready"}]

if not jobs:
    st.info("Approve a script and generate or upload narration before editing.")
    st.stop()

selected = st.selectbox("Approved project", jobs, format_func=lambda job: f"#{job['id']} - {job['title']}")
job = db.get_job(selected["id"])
if not job.get("voice_path") or not Path(job["voice_path"]).is_file():
    st.warning("No real narration audio is linked to this project.")

try:
    timing = json.loads(job.get("voice_timing_json") or "[]")
except json.JSONDecodeError:
    timing = []

visual_scenes = db.list_visual_scenes(job["id"])
assets = db.list_visual_assets(job["id"])
asset_by_scene = {}
for visual in visual_scenes:
    selected_asset_id = visual.get("selected_asset_id")
    selected_asset = next((asset for asset in assets if asset["id"] == selected_asset_id), None)
    if selected_asset:
        asset_by_scene[visual["scene_number"]] = selected_asset
if not asset_by_scene and assets:
    first_asset = assets[0]
    asset_by_scene = {scene["scene_number"]: first_asset for scene in visual_scenes}

preset_options = ["science", "history", "animals", "facts", "horror", "technology", "motivation", "education", "custom"]
preset = st.selectbox("Editing preset", preset_options, index=preset_options.index("science") if "science" in preset_options else 0)

renderer = VideoRenderer()
elapsed = 0.0
timeline = []
for voice in timing:
    duration = max(0.1, float(voice["end_seconds"] - voice["start_seconds"]))
    scene_number = int(voice["order"])
    visual = next((item for item in visual_scenes if item["scene_number"] == scene_number), None)
    timeline.append({
        "scene_id": scene_number,
        "start": elapsed,
        "end": elapsed + duration,
        "duration": duration,
        "narration": voice["urdu_caption"],
        "urdu_caption": voice["urdu_caption"],
        "roman_caption": voice.get("roman_urdu_caption", ""),
        "selected_asset": asset_by_scene.get(scene_number),
        "crop_position": "center",
        "camera_movement": "zoom_in",
        "transition": "hard_cut",
        "visual_direction": visual.get("visual_direction", "") if visual else "",
        "graphic_overlays": [],
        "audio_track": "voiceover",
    })
    elapsed += duration

st.subheader("Editable timeline")
timeline_text = st.text_area("Timeline JSON", value=json.dumps(timeline, ensure_ascii=False, indent=2), height=320)
try:
    edited_timeline = json.loads(timeline_text)
    if not isinstance(edited_timeline, list):
        raise ValueError("Timeline must be a JSON array")
except (json.JSONDecodeError, ValueError) as exc:
    st.error(str(exc))
    edited_timeline = []

caption_language = st.segmented_control("Caption language", ["Urdu", "Roman Urdu"], default="Urdu")
font_size = st.slider("Caption font size", 38, 72, 54)
col1, col2 = st.columns(2)
with col1:
    narration_volume = st.slider("Narration volume", 0.0, 2.0, 1.0, 0.05)
with col2:
    music_volume = st.slider("Music volume", 0.0, 1.0, 0.12, 0.01)

music = st.file_uploader("Optional background music", type=["mp3", "wav", "m4a", "aac"])
music_path = None
if music:
    music_dir = Path("media") / f"job_{job['id']}" / "audio"
    music_dir.mkdir(parents=True, exist_ok=True)
    music_path = music_dir / music.name
    music_path.write_bytes(music.getvalue())
    rights_confirmed = st.checkbox("I confirmed music usage and license rights", key="music-rights")
    if not rights_confirmed:
        music_path = None
        st.warning("Music will not be used until rights are confirmed.")

render_dir = Path("media") / f"job_{job['id']}" / "renders"
render_dir.mkdir(parents=True, exist_ok=True)

preview_button, final_button = st.columns(2)
with preview_button:
    preview_requested = st.button("Render 360x640 preview", type="primary", disabled=not timing or not edited_timeline)
with final_button:
    final_requested = st.button("Render 1080x1920 final", disabled=not timing or not edited_timeline)

render_thread_key = f"render-thread-{job['id']}"
cancel_flag = render_dir / "cancel.flag"

if preview_requested or final_requested:
    mode = "final" if final_requested else "preview"
    render_id = db.create_render_job(job["id"], mode, preset, edited_timeline)
    db.update_render_job(render_id, status="rendering", progress=0)
    output = render_dir / ("preview.mp4" if mode == "preview" else "final.mp4")
    cancel_flag.unlink(missing_ok=True)

    def progress(value: float) -> None:
        db.update_render_job(render_id, progress=round(value, 1))

    def worker() -> None:
        try:
            result = renderer.render(
                job,
                edited_timeline,
                job["voice_path"],
                str(music_path) if music_path else None,
                output,
                preview=(mode == "preview"),
                language="Roman Urdu" if caption_language == "Roman Urdu" else "Urdu",
                font_size=font_size,
                narration_volume=narration_volume,
                music_volume=music_volume,
                progress_callback=progress,
                cancel_flag=cancel_flag,
            )
            db.update_render_job(render_id, status="completed", output_path=str(output), preview_path=str(output) if mode == "preview" else None, duration=result["duration"], resolution=result["resolution"], file_size=result["file_size"], progress=100, error_log=None)
        except Exception as exc:
            db.update_render_job(render_id, status="cancelled" if cancel_flag.exists() else "failed", progress=0, error_log=str(exc))

    thread = threading.Thread(target=worker, daemon=True)
    st.session_state[render_thread_key] = thread
    thread.start()
    st.success("Real render started. Progress will be read from FFmpeg scene/export state.")

render_jobs = db.list_render_jobs(job["id"], limit=5)
if render_jobs:
    latest = render_jobs[0]
    st.subheader("Render status")
    st.progress(min(max(latest["progress"] / 100.0, 0.0), 1.0))
    st.caption(f"Status: {latest['status']} • Progress: {latest['progress']:.1f}%")
    if latest["status"] == "rendering":
        if st.button("Cancel rendering"):
            cancel_flag.write_text("cancel", encoding="utf-8")
            st.warning("Cancellation requested. The renderer will stop at the next safe point.")
    if latest["status"] == "failed":
        st.error(latest.get("error_log") or "Unknown render error")
        if st.button("Retry failed render"):
            st.session_state.pop(render_thread_key, None)
            st.info("Edit the timeline or choose the render mode, then run it again.")

    playable = latest.get("preview_path") or latest.get("output_path")
    if latest["status"] == "completed" and playable and Path(playable).is_file():
        st.video(playable)
        st.download_button("Download MP4", data=Path(playable).read_bytes(), file_name=Path(playable).name, mime="video/mp4")
        st.caption(f"Duration: {latest['duration']}s • Resolution: {latest['resolution']} • Size: {(latest['file_size'] or 0)/1048576:.2f} MB")
        if latest["mode"] == "final":
            commercial_blocked = job.get("rights_status") == "testing-only"
            final_approval = st.checkbox("Approve final test MP4 for private use", value=bool(latest["final_approval"]), disabled=commercial_blocked)
            if final_approval and not commercial_blocked:
                db.update_render_job(latest["id"], final_approval=1)
            if commercial_blocked:
                st.warning("Commercial-ready approval is blocked because Aegis voice rights are unresolved.")
