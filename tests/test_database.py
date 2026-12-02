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


def test_dashboard_counts(tmp_path):
    db = Database(tmp_path / "test.db")
    db.create_job("A", "Tech", "AI", "Roman Urdu", 30)
    db.create_job("B", "Health", "Sleep", "Urdu", 60)

    counts = db.dashboard_counts()
    assert counts["total"] == 2
    assert counts["draft"] == 2
