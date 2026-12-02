import json
import os
from pathlib import Path

import streamlit as st

from tubeflow.database import Database
from tubeflow.graphics import create_gradient_asset, create_stat_asset, GraphicsDependencyError
from tubeflow.ollama import OllamaClient
from tubeflow.ui import init_page
from tubeflow.visual import (
    MediaError,
    PexelsProvider,
    VisualAgent,
    WikimediaProvider,
    download_asset,
    rank_candidates,
)

init_page("Visual Studio", "Plan, collect and approve vertical storyboard visuals")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))
settings = db.get_settings()
jobs = [job for job in db.list_jobs() if job.get("script_approved") or job.get("status") == "approved"]

if not jobs:
    st.info("Approve a structured script and generate or upload narration before visual planning.")
    st.stop()

selected = st.selectbox("Approved project", jobs, format_func=lambda job: f"#{job['id']} - {job['title']}")
job = db.get_job(selected["id"])

if not job.get("voice_timing_json"):
    st.warning("Actual scene timings are unavailable. Generate voiceover or upload narration with timing metadata before visual planning.")

col1, col2 = st.columns([2, 1])
with col1:
    plan_button = st.button("Generate visual plan", type="primary", disabled=not bool(job.get("voice_timing_json") and job.get("script_json")))
with col2:
    providers = st.multiselect("Media providers", ["Wikimedia Commons"] + (["Pexels"] if os.getenv("PEXELS_API_KEY") else []), default=["Wikimedia Commons"])

if plan_button:
    try:
        timed_scenes = json.loads(job["voice_timing_json"])
        script = json.loads(job["script_json"])
        ollama = OllamaClient(settings.get("ollama_url", "http://127.0.0.1:11434"), settings.get("ollama_model", "qwen2.5:1.5b-instruct") or "qwen2.5:1.5b-instruct")
        plan = VisualAgent(ollama).plan(job, timed_scenes)
        db.save_visual_scenes(job["id"], plan)
        st.success(f"Created a storyboard for {len(plan)} scenes.")
    except (json.JSONDecodeError, MediaError, ValueError) as exc:
        st.error(str(exc))

scenes = db.list_visual_scenes(job["id"])
if scenes:
    for scene in scenes:
        st.divider()
        c1, c2 = st.columns([1, 3])
        with c1:
            st.markdown(f"### Scene {scene['scene_number']}")
            duration = scene["end_seconds"] - scene["start_seconds"]
            st.caption(f"{scene['start_seconds']:.2f}s - {scene['end_seconds']:.2f}s • {duration:.2f}s")
            status = scene["approval_status"]
            st.markdown(f"**Status:** {status}")
        with c2:
            st.markdown(f"**{scene['narration']}**")
            st.caption(scene.get("roman_narration") or "")
            st.write(scene.get("visual_direction") or "Manual visual direction needed")
            st.caption("Search: " + " • ".join(scene.get("search_queries", [])))

        selected_asset = None
        if scene.get("selected_asset_id"):
            with db.connect() as connection:
                row = connection.execute("SELECT * FROM visual_assets WHERE id = ?", (scene["selected_asset_id"],)).fetchone()
                if row:
                    selected_asset = dict(row)

        if selected_asset:
            preview_path = selected_asset.get("local_path")
            if preview_path and Path(preview_path).is_file():
                if selected_asset["media_type"] == "video":
                    st.video(preview_path)
                else:
                    st.image(preview_path, width="stretch")
            st.caption(f"Source: {selected_asset.get('source_url') or 'Uploaded media'}")
            st.caption(f"Creator: {selected_asset.get('creator') or 'Unknown'} • License: {selected_asset.get('license_name') or 'Not specified'}")

        button_col, upload_col = st.columns(2)
        with button_col:
            if st.button("Search and rank candidates", key=f"search-{scene['scene_number']}"):
                candidates = []
                errors = []
                for query in scene.get("search_queries", [])[:3]:
                    if "Wikimedia Commons" in providers:
                        found = WikimediaProvider().search(query)
                        candidates.extend(found)
                        if not found:
                            errors.append(f"No Wikimedia results for '{query}'")
                    if "Pexels" in providers:
                        pexels = PexelsProvider(os.getenv("PEXELS_API_KEY"))
                        found = pexels.search(query) + pexels.search_videos(query)
                        candidates.extend(found)
                        if not found:
                            errors.append(f"No Pexels results for '{query}'")
                candidates = rank_candidates(candidates, " ".join(scene.get("search_queries", [])[:2]))
                st.session_state[f"candidates-{job['id']}-{scene['scene_number']}"] = candidates
                if errors:
                    st.info(" • ".join(errors))
                if not candidates:
                    st.warning("No suitable licensed candidates found. Mark for manual review or upload media.")

        candidates = st.session_state.get(f"candidates-{job['id']}-{scene['scene_number']}", [])
        if candidates:
            st.markdown("**Candidate ranking**")
            for index, candidate in enumerate(candidates[:8]):
                preview_col, data_col = st.columns([1, 3])
                with preview_col:
                    if candidate["media_type"] == "image" and candidate.get("download_url"):
                        st.image(candidate["download_url"], width="stretch")
                    elif candidate["media_type"] == "video" and candidate.get("preview_url"):
                        st.image(candidate["preview_url"], width="stretch", caption="Pexels video preview")
                with data_col:
                    st.write(f"Rank {candidate.get('rank_score', 0):.2f}: {candidate['provider']} • {candidate.get('width')}x{candidate.get('height')}")
                    st.caption(candidate.get("source_url", ""))
                    st.caption(f"License: {candidate.get('license_name')} • Creator: {candidate.get('creator')}")
                    if st.button("Download and select", key=f"select-{job['id']}-{scene['scene_number']}-{index}"):
                        try:
                            limit = int(settings.get("media_storage_limit_mb", "2048"))
                            downloaded = download_asset(candidate, job["id"], scene["scene_number"], limit)
                            asset_id = db.save_visual_asset({
                                **downloaded,
                                "job_id": job["id"],
                                "scene_number": scene["scene_number"],
                                "rights_confirmed": 1 if candidate.get("commercial_allowed") else 0,
                                "approval_status": "pending",
                            })
                            db.update_visual_scene(job["id"], scene["scene_number"], selected_asset_id=asset_id, approval_status="pending")
                            st.success("Downloaded and selected" if downloaded["download_status"] == "downloaded" else "Selected from duplicate cache")
                            st.rerun()
                        except MediaError as exc:
                            st.error(str(exc))

        with upload_col:
            rights_confirmed = st.checkbox("I confirmed usage rights", key=f"rights-{scene['scene_number']}")
            upload = st.file_uploader("Replace with user media", type=["jpg", "jpeg", "png", "webp", "mp4", "mov"], key=f"upload-{scene['scene_number']}")
            if upload and rights_confirmed:
                target_dir = Path("media") / f"job_{job['id']}" / "scenes" / f"scene-{scene['scene_number']:03d}"
                target_dir.mkdir(parents=True, exist_ok=True)
                target = target_dir / upload.name
                target.write_bytes(upload.getvalue())
                kind = "video" if upload.type.startswith("video") else "image"
                asset_id = db.save_visual_asset({
                    "asset_id": f"user-{job['id']}-{scene['scene_number']}-{upload.name}",
                    "job_id": job["id"], "scene_number": scene["scene_number"], "provider": "user",
                    "source_url": "User upload", "creator": "User", "license_name": "User-confirmed rights",
                    "attribution": "User", "local_path": str(target), "media_type": kind,
                    "search_query": "manual replacement", "download_status": "downloaded",
                    "approval_status": "pending", "rights_confirmed": 1,
                })
                db.update_visual_scene(job["id"], scene["scene_number"], selected_asset_id=asset_id)
                st.success("User media selected.")
                st.rerun()

        approval_col, crop_col = st.columns(2)
        with approval_col:
            if st.button("Approve scene visuals", key=f"approve-{scene['scene_number']}", disabled=scene["approval_status"] == "approved"):
                db.update_visual_scene(job["id"], scene["scene_number"], approval_status="approved")
                st.rerun()
        with crop_col:
            if selected_asset and selected_asset.get("local_path") and selected_asset["media_type"] == "image":
                try:
                    from PIL import Image
                    image = Image.open(selected_asset["local_path"]).convert("RGB")
                    width, height = image.size
                    if width >= height:
                        crop_height = height
                        crop_width = int(crop_height * 9 / 16)
                        left = max(0, (width - crop_width) // 2)
                        preview = image.crop((left, 0, left + crop_width, crop_height))
                    else:
                        preview = image
                    preview_path = Path(selected_asset["local_path"]).with_name("vertical-crop-preview.jpg")
                    preview.resize((405, 720)).save(preview_path, quality=90)
                    st.image(str(preview_path), width="stretch", caption="Vertical 9:16 crop preview")
                except Exception as exc:
                    st.caption(f"Crop preview unavailable: {exc}")

    st.divider()
    if st.button("Approve all visuals", type="primary"):
        for scene in scenes:
            db.update_visual_scene(job["id"], scene["scene_number"], approval_status="approved")
        st.success("All visual scenes approved.")

with st.expander("Generate basic motion-graphics assets"):
    graphic_scene = st.number_input("Scene number", 1, 99, 1)
    graphic_label = st.text_input("Chart or timeline label", "Statistics")
    graphic_value = st.text_input("Animated number asset value", "60")
    if st.button("Generate static PNG asset"):
        try:
            output_dir = Path("media") / f"job_{job['id']}" / "scenes" / f"scene-{int(graphic_scene):03d}"
            output_dir.mkdir(parents=True, exist_ok=True)
            stat_path = create_stat_asset(output_dir / "stat-number.png", graphic_label, graphic_value)
            gradient_path = create_gradient_asset(output_dir / "gradient-background.png", title=graphic_label)
            st.image(stat_path, width="stretch", caption="Static number asset - animation later")
            st.image(gradient_path, width="stretch", caption="Static gradient background - animation later")
        except GraphicsDependencyError as exc:
            st.error(str(exc))
