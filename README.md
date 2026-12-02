# TubeFlow Shorts AI

TubeFlow Shorts AI is a local-first, multi-niche YouTube Shorts production dashboard for Pakistani Urdu narration. Phase One provides the database, dashboard, project workflow, media upload, approval gate, settings, and environment diagnostics. It does not claim to generate scripts, voice, or videos until the corresponding integrations are implemented.

## Platform

- Python 3.12 in the devcontainer
- Streamlit dashboard on port 8501
- SQLite for jobs and settings
- FFmpeg for later composition and export
- Ollama for local topic and Urdu script workflows
- `qwen2.5:1.5b-instruct` as the approved lightweight initial model
- Piper for local Urdu voiceover; Aegis female is testing-only
- Faster Whisper package installed; transcription model download is pending approval
- Wikimedia Commons licensed image/video search and optional Pexels photo/video search
- Intelligent visual planning, ranked candidates, vertical storyboard and lightweight graphics
- CPU FFmpeg timeline rendering, 360x640 previews and 1080x1920 MP4 exports

## Open in Codespaces

Open this repository in GitHub Codespaces. The provided devcontainer installs FFmpeg, SQLite, and Python dependencies during creation. Port `8501` is forwarded with private visibility by default.

To run manually:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.port 8501
```

Open the forwarded `8501` port in the Codespaces Ports panel.

## Tests

```bash
python3 -m pytest
```

## Data

Local database and uploads are stored in:

- `data/tubeflow.db`
- `media/library/`
- `media/job_<id>/voice/`

These directories are ignored by Git.

## Safety and scope

- No paid API credentials are required.
- No AI model is downloaded during setup.
- No publishing action is implemented in Phase One.
- Aegis-generated audio is testing-only until commercial voice and training-data rights are independently verified.
- Rendered Aegis test videos must remain private or testing-only and cannot receive commercial-ready approval in-app.
- All production jobs default to requiring human approval.
- Optional integrations must remain within model licenses and source media licenses.

See [PROGRESS.md](PROGRESS.md) for completed and pending work.
