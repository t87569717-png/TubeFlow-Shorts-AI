import httpx

from tubeflow.database import Database
from tubeflow.visual import MediaError, download_asset, rank_candidates, safe_project_asset_path


def test_rank_candidates_prefers_vertical_and_commercial():
    candidates = [
        {"source_url": "a", "search_query": "moon tide", "width": 1920, "height": 1080, "commercial_allowed": 1},
        {"source_url": "b", "search_query": "moon tide", "width": 1080, "height": 1920, "commercial_allowed": 1},
    ]
    ranked = rank_candidates(candidates, "moon tide")
    assert ranked[0]["height"] == 1920


def test_safe_project_asset_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = safe_project_asset_path(12, 2, "asset.jpg")
    assert "job_12" in str(path)
    assert "scene-002" in str(path)


def test_database_visual_scene_persistence(tmp_path):
    db = Database(tmp_path / "visual.db")
    job_id = db.create_job("Tides", "Science and space", "Moon tides", "Urdu", 30)
    db.save_visual_scenes(job_id, [{"scene_number": 1, "narration": "چاند", "roman_narration": "Chaand", "start_seconds": 0.0, "end_seconds": 2.5, "subject": "Moon", "search_queries": ["moon earth tide"]}])
    scenes = db.list_visual_scenes(job_id)
    assert scenes[0]["narration"] == "چاند"
    assert scenes[0]["search_queries"] == ["moon earth tide"]


def test_duplicate_download_returns_cache_status(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    class Response:
        content = b"same media bytes"

        def raise_for_status(self):
            return None

    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: Response())
    candidate = {"download_url": "https://example.org/a.jpg", "media_type": "image", "asset_id": "test", "provider": "wikimedia"}
    first = download_asset(candidate, 1, 1, storage_limit_mb=100)
    second = download_asset(candidate, 1, 1, storage_limit_mb=100)
    assert first["download_status"] == "downloaded"
    assert second["download_status"] == "duplicate-cache"


def test_storage_limit_rejected_before_download(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    candidate = {"download_url": "https://example.org/a.jpg", "media_type": "image", "asset_id": "test"}
    try:
        download_asset(candidate, 1, 1, storage_limit_mb=0)
    except MediaError:
        return
    raise AssertionError("Storage limit should reject downloads")
