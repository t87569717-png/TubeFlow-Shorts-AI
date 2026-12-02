import os
from pathlib import Path

import streamlit as st

from tubeflow.database import Database
from tubeflow.ui import init_page, unavailable

init_page("Media Library", "Organize uploads and future licensed search results")
db = Database(os.getenv("TUBEFLOW_DB", "data/tubeflow.db"))

upload = st.file_uploader("Upload footage or image", type=["jpg", "jpeg", "png", "webp", "mp4", "mov"])
license_name = st.text_input("License / attribution", placeholder="Owner, source, and license URL")
if upload:
    target_dir = Path("media") / "library"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / upload.name
    target.write_bytes(upload.getvalue())
    kind = "video" if upload.type.startswith("video") else "image"
    with db.connect() as connection:
        connection.execute(
            "INSERT INTO media_assets(name, source, path, kind, license) VALUES (?, 'upload', ?, ?, ?)",
            (upload.name, str(target), kind, license_name or None),
        )
    st.success(f"{upload.name} added to the local library.")

with db.connect() as connection:
    assets = [dict(row) for row in connection.execute("SELECT * FROM media_assets ORDER BY id DESC")]

if assets:
    for asset in assets:
        with st.container(border=True):
            st.markdown(f"**{asset['name']}**")
            st.caption(f"{asset['kind']} • {asset['source']} • {asset['license'] or 'No attribution entered'}")
else:
    st.info("The local library is empty.")

unavailable("Wikimedia Commons search and optional Pexels import")
