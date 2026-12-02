# Phase One Progress

## Completed

- Modular Streamlit application with a dedicated Python package
- Reproducible Codespaces/devcontainer configuration
- SQLite initialization, CRUD for jobs, settings, and uploaded media metadata
- Dashboard for totals and recent jobs
- Create Short draft workflow
- Script Studio storage workflow
- Voice upload workflow
- Local media library upload workflow
- Production queue with human approval gate
- Video preview placeholder with no fake export
- Settings for target, approval, Ollama URL/model, theme, and diagnostics
- CPU, RAM, disk, FFmpeg, and Ollama detection
- Automated database and module tests
- Private port 8501 configuration for Codespaces

## Phase Two Completed

- Ollama integration with connection diagnostics and configurable model selection
- `qwen2.5:1.5b-instruct` approved lightweight model support
- Live topic generation smoke test with five returned suggestions
- Five-topic discovery for all defined niches and custom niches
- SQLite topic-history deduplication
- Real public Wikipedia research with stored source URLs and excerpts
- Fiction/factual content classification
- Structured Pakistani Urdu script generation and validation
- Script editing, saving, regeneration, approval, download and source display

## Phase Three Completed

- Piper CPU Urdu voice synthesis integration
- Aegis female voice downloaded for testing at 63.5 MB
- Voice model, config and license/model-card artifacts stored locally
- Scene-by-scene Urdu voiceover rendering and WAV concatenation
- Actual rendered-duration scene timing
- Urdu and Roman Urdu SRT/VTT generation
- Voice Studio upload and generated narration workflows
- SQLite voice status, model, caption and rights fields

## Phase Four Completed

- Ollama-based structured visual planning for approved voiced scenes
- Actual narration timing persisted and reused in the storyboard
- Multi-niche visual presets and continuity-aware scene directions
- Modular Wikimedia Commons provider with official API metadata and licensed filtering
- Optional Pexels photo and video provider with session environment key support
- Candidate ranking for relevance, vertical shape, resolution and commercial eligibility
- Real asset downloads, SHA-256 checksums, duplicate-cache detection and storage limits
- User uploads with explicit usage-right confirmation
- Vertical 9:16 crop previews for raster images
- SQLite visual scene and visual asset persistence
- Streamlit Visual Studio with plan, search, preview, replacement, approval and storyboard workflows
- Lightweight Pillow gradient and static number assets
- Real three-niche storyboard and download smoke tests

## Phase Five Completed

- Safe SQLite render-job schema and repeated-initialization migration tests
- FFmpeg/FFprobe 360x640 preview and 1080x1920 final MP4 renderer
- H.264, AAC, 30 FPS, fast-start MP4 exports
- Actual voice-derived scene timeline and master-duration validation
- Sequential CPU rendering with two FFmpeg threads
- Hard-cut and niche-specific transition timeline fields
- Ken Burns-style zoom, vertical scaling and cover cropping
- Libass Urdu/Roman Urdu subtitle timeline generation
- Optional narration/music mixing, normalization and limiter controls
- Cancel flag, retry status, render progress and error persistence
- Editable Streamlit timeline and Video Editor workflow
- Static PNG and genuine animated counter MP4 graphics
- Real 30-second private Moon tides test exports
- FFprobe stream, codec, resolution and duration verification
- Black-frame, audio-volume and temporary-storage checks
- Streamlit AppTest coverage across supported pages

## Pending in later phases


- Independent voice/training-data rights clearance for commercial monetization
- Faster Whisper model approval and word-level alignment
- Automatic niche source ranking beyond the initial Wikipedia adapter
- Extended real-world script-generation benchmarks on the 2-CPU Codespace
- Faster Whisper transcription and model-level word alignment
- Pexels video/photograph API key configuration in the user's Codespace environment
- Advanced crossfade/slide/zoom-transition composition beyond the timeline foundation
- 30-60 second export and preview
- Scheduling for five Shorts per day
- SEO title, description, and thumbnail workflows
- YouTube publishing integration with approval enforcement
- Background job workers and retries

## Local constraints

The requested `qwen2.5:1.5b-instruct` model is approved and may be installed from Ollama. The Aegis female Piper voice is approved only for testing. Its MIT-tagged repository does not independently establish the original speaker/training-data rights for commercial use. Factual script generation requires retrieved public sources; fictional niches are explicitly labeled and do not receive invented references. No paid AI API is used.
