# Troubleshooting

## Ollama is unavailable

- Confirm the Ollama server is running: `ollama serve`
- Confirm the API: `curl http://127.0.0.1:11434/api/tags`
- Install the approved model: `ollama pull qwen2.5:1.5b-instruct`
- Verify the configured model name in Settings.

## Wikimedia Commons search or download fails

- The provider uses the official Commons API and may reject unsuitable or unknown licenses.
- Some Codespace HTTP clients receive 403 responses from Wikimedia thumbnails. The provider retries with curl.
- PDFs and SVG assets are excluded from visual candidate selection.
- A zero-result response means no licensed visual candidate was found; use manual media or another search query.

## Pexels is unavailable

- Pexels is optional. The application works without a key.
- Create a Pexels API key outside Git, then enter it in Settings or set `PEXELS_API_KEY` in the Codespace environment.
- The key is not stored in SQLite and must be reapplied after a full environment restart.

## Storage limit is reached

- Increase `media_storage_limit_mb` in Settings, or remove unused files from `media/`.
- Downloads are capped by both per-file and workspace media storage usage.

## Voiceover or captions are missing

- Approve the structured script in Script Studio.
- Generate voiceover or upload narration in Voice Studio.
- Visual planning requires `voice_timing_json`, not estimated scene durations.
- Aegis audio is testing-only until commercial voice and data provenance are independently verified.

## Graphics dependency is missing

- Install dependencies: `python3 -m pip install -r requirements.txt`
- Pillow generates static PNG assets only. Animations require a later FFmpeg renderer.
