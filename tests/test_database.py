from tubeflow.database import Database


def test_database_initializes_and_defaults(tmp_path):
    db = Database(tmp_path / "test.db")
    settings = db.get_settings()
    assert settings["target_daily_shorts"] == "5"
    assert settings["approval_required"] == "1"


def test_create_and_update_job(tmp_path):
    db = Database(tmp_path / "test.db")
    job_id = db.create_job("Urdu facts", "Education", "Riverine wetlands", "Urdu", 45)
    db.update_job(job_id, status="script_ready", script="ایک مختصر اسکرپٹ")

    job = db.get_job(job_id)
    assert job is not None
    assert job["title"] == "Urdu facts"
    assert job["status"] == "script_ready"
    assert job["script"] == "ایک مختصر اسکرپٹ"


def test_repeated_initialization_and_existing_migration(tmp_path):
    db_path = tmp_path / "existing.db"
    first = Database(db_path)
    job_id = first.create_job("Existing", "Science", "Moon", "Urdu", 30)
    first.update_job(job_id, voice_timing_json="[]")
    render_id = first.create_render_job(job_id, "preview", "science", [])

    second = Database(db_path)
    assert second.get_job(job_id)["title"] == "Existing"
    assert second.get_render_job(render_id)["timeline_json"] == []


def test_render_progress_persistence(tmp_path):
    db = Database(tmp_path / "render.db")
    job_id = db.create_job("Render", "Education", "Tides", "Urdu", 30)
    render_id = db.create_render_job(job_id, "final", "science", [{"scene_id": 1}])
    db.update_render_job(render_id, status="failed", progress=25.0, error_log="test error")
    result = db.get_render_job(render_id)
    assert result["status"] == "failed"
    assert result["progress"] == 25.0
    assert result["error_log"] == "test error"


def test_dashboard_counts(tmp_path):
    db = Database(tmp_path / "test.db")
    db.create_job("A", "Tech", "AI", "Roman Urdu", 30)
    db.create_job("B", "Health", "Sleep", "Urdu", 60)

    counts = db.dashboard_counts()
    assert counts["total"] == 2
    assert counts["draft"] == 2
