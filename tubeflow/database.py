from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class Database:
    def __init__(self, path: str | Path = "data/tubeflow.db") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    niche TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    language_mode TEXT NOT NULL DEFAULT 'Urdu',
                    duration INTEGER NOT NULL DEFAULT 45,
                    status TEXT NOT NULL DEFAULT 'draft',
                    script TEXT,
                    voice_path TEXT,
                    video_path TEXT,
                    approved INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS media_assets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    source TEXT NOT NULL,
                    path TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    license TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                INSERT OR IGNORE INTO settings(key, value) VALUES
                    ('theme', 'dark'),
                    ('target_daily_shorts', '5'),
                    ('approval_required', '1'),
                    ('ollama_model', 'qwen2.5:1.5b-instruct'),
                    ('ollama_url', 'http://127.0.0.1:11434'),
                    ('tts_model', 'ur_PK-aegis_female-medium'),
                    ('tts_voice_gender', 'female'),
                    ('tts_commercial_status', 'testing-only'),
                    ('tts_rights_status', 'provenance-incomplete'),
                    ('whisper_model', ''),
                    ('media_storage_limit_mb', '2048'),
                    ('visual_provider', 'wikimedia');

                UPDATE settings
                SET value = 'qwen2.5:1.5b-instruct'
                WHERE key = 'ollama_model' AND (value = '' OR value IS NULL);

                CREATE TABLE IF NOT EXISTS topic_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    niche TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'ollama',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS research_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    excerpt TEXT NOT NULL,
                    source_type TEXT NOT NULL DEFAULT 'public',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(job_id) REFERENCES jobs(id)
                );

                CREATE TABLE IF NOT EXISTS render_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    mode TEXT NOT NULL DEFAULT 'preview',
                    preset TEXT NOT NULL DEFAULT 'science',
                    status TEXT NOT NULL DEFAULT 'pending',
                    timeline_json TEXT,
                    preview_path TEXT,
                    output_path TEXT,
                    duration REAL,
                    resolution TEXT,
                    file_size INTEGER,
                    progress REAL NOT NULL DEFAULT 0,
                    error_log TEXT,
                    final_approval INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(job_id) REFERENCES jobs(id)
                );

                CREATE UNIQUE INDEX IF NOT EXISTS idx_topic_history_unique
                    ON topic_history(lower(niche), lower(topic));

                CREATE TABLE IF NOT EXISTS visual_scenes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    scene_number INTEGER NOT NULL,
                    narration TEXT NOT NULL,
                    roman_narration TEXT,
                    start_seconds REAL NOT NULL,
                    end_seconds REAL NOT NULL,
                    subject TEXT,
                    location TEXT,
                    action TEXT,
                    environment TEXT,
                    mood TEXT,
                    visual_type TEXT NOT NULL DEFAULT 'manual_review',
                    visual_direction TEXT,
                    search_queries TEXT,
                    selected_asset_id INTEGER,
                    approval_status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(job_id, scene_number),
                    FOREIGN KEY(job_id) REFERENCES jobs(id)
                );

                CREATE TABLE IF NOT EXISTS visual_assets (
                    id INTEGER PRIMARY KEY,
                    asset_id TEXT NOT NULL UNIQUE,
                    job_id INTEGER,
                    scene_number INTEGER,
                    provider TEXT NOT NULL,
                    source_url TEXT,
                    creator TEXT,
                    license_name TEXT,
                    license_url TEXT,
                    attribution TEXT,
                    local_path TEXT,
                    width INTEGER,
                    height INTEGER,
                    media_type TEXT,
                    video_duration REAL,
                    search_query TEXT,
                    download_status TEXT NOT NULL DEFAULT 'not_downloaded',
                    approval_status TEXT NOT NULL DEFAULT 'pending',
                    checksum TEXT,
                    file_size INTEGER,
                    commercial_allowed INTEGER,
                    rights_confirmed INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            self._ensure_job_columns(connection)

    @staticmethod
    def _ensure_job_columns(connection: sqlite3.Connection) -> None:
        existing = {row["name"] for row in connection.execute("PRAGMA table_info(jobs)").fetchall()}
        additions = {
            "script_json": "TEXT",
            "research_json": "TEXT",
            "script_approved": "INTEGER NOT NULL DEFAULT 0",
            "voice_status": "TEXT NOT NULL DEFAULT 'none'",
            "voice_model": "TEXT",
            "captions_path": "TEXT",
            "roman_captions_path": "TEXT",
            "rights_status": "TEXT NOT NULL DEFAULT 'testing-only'",
            "voice_timing_json": "TEXT",
            "render_invalidated": "INTEGER NOT NULL DEFAULT 0",
        }
        for name, definition in additions.items():
            if name not in existing:
                connection.execute(f"ALTER TABLE jobs ADD COLUMN {name} {definition}")

    def create_job(self, title: str, niche: str, topic: str, language_mode: str, duration: int) -> int:
        with self.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO jobs(title, niche, topic, language_mode, duration, status)
                   VALUES (?, ?, ?, ?, ?, 'draft')""",
                (title, niche, topic, language_mode, duration),
            )
            return int(cursor.lastrowid)

    def list_jobs(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(row) for row in rows]

    def update_job(self, job_id: int, **fields: Any) -> None:
        allowed = {"title", "niche", "topic", "language_mode", "duration", "status", "script", "script_json", "research_json", "script_approved", "voice_path", "video_path", "voice_status", "voice_model", "captions_path", "roman_captions_path", "rights_status", "voice_timing_json", "render_invalidated", "approved"}
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return
        assignments = ", ".join(f"{key} = ?" for key in updates)
        values = list(updates.values()) + [job_id]
        with self.connect() as connection:
            connection.execute(
                f"UPDATE jobs SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                values,
            )
        if updates.keys() & {"script", "script_json", "voice_path", "voice_status", "captions_path", "roman_captions_path", "voice_timing_json"}:
            self.invalidate_renders(job_id)

    def get_job(self, job_id: int) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            return dict(row) if row else None

    def dashboard_counts(self) -> dict[str, int]:
        with self.connect() as connection:
            total = connection.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            draft = connection.execute("SELECT COUNT(*) FROM jobs WHERE status = 'draft'").fetchone()[0]
            approved = connection.execute("SELECT COUNT(*) FROM jobs WHERE approved = 1").fetchone()[0]
            ready = connection.execute("SELECT COUNT(*) FROM jobs WHERE status = 'ready'").fetchone()[0]
            return {"total": total, "draft": draft, "approved": approved, "ready": ready}

    def get_settings(self) -> dict[str, str]:
        with self.connect() as connection:
            rows = connection.execute("SELECT key, value FROM settings").fetchall()
            return {row["key"]: row["value"] for row in rows}

    def record_topics(self, niche: str, topics: list[str]) -> None:
        with self.connect() as connection:
            for topic in topics:
                try:
                    connection.execute(
                        "INSERT INTO topic_history(niche, topic, source) VALUES (?, ?, 'ollama')",
                        (niche, topic.strip()),
                    )
                except sqlite3.IntegrityError:
                    continue

    def list_topic_history(self, niche: str | None = None, limit: int = 100) -> list[str]:
        with self.connect() as connection:
            if niche:
                rows = connection.execute(
                    "SELECT topic FROM topic_history WHERE lower(niche) = lower(?) ORDER BY id DESC LIMIT ?",
                    (niche, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT topic FROM topic_history ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
            return [row["topic"] for row in rows]

    def save_research_sources(self, job_id: int, sources: list[dict[str, str]]) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM research_sources WHERE job_id = ?", (job_id,))
            for source in sources:
                connection.execute(
                    """INSERT INTO research_sources(job_id, title, url, excerpt, source_type)
                       VALUES (?, ?, ?, ?, ?)""",
                    (job_id, source["title"], source["url"], source["excerpt"], source.get("source_type", "public")),
                )

    def list_research_sources(self, job_id: int) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM research_sources WHERE job_id = ? ORDER BY id", (job_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def save_visual_scenes(self, job_id: int, scenes: list[dict[str, Any]]) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM visual_scenes WHERE job_id = ?", (job_id,))
            for scene in scenes:
                connection.execute(
                    """INSERT INTO visual_scenes(job_id, scene_number, narration, roman_narration,
                       start_seconds, end_seconds, subject, location, action, environment, mood,
                       visual_type, visual_direction, search_queries)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (job_id, scene["scene_number"], scene["narration"], scene.get("roman_narration"),
                     scene["start_seconds"], scene["end_seconds"], scene.get("subject"), scene.get("location"),
                     scene.get("action"), scene.get("environment"), scene.get("mood"),
                     scene.get("visual_type", "manual_review"), scene.get("visual_direction"),
                     json.dumps(scene.get("search_queries", []), ensure_ascii=False)),
                )

    def list_visual_scenes(self, job_id: int) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM visual_scenes WHERE job_id = ? ORDER BY scene_number", (job_id,)
            ).fetchall()
            scenes = []
            for row in rows:
                scene = dict(row)
                scene["search_queries"] = json.loads(scene["search_queries"] or "[]")
                scenes.append(scene)
            return scenes

    def update_visual_scene(self, job_id: int, scene_number: int, **fields: Any) -> None:
        allowed = {"subject", "location", "action", "environment", "mood", "visual_type", "visual_direction", "search_queries", "selected_asset_id", "approval_status"}
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return
        if "search_queries" in updates:
            updates["search_queries"] = json.dumps(updates["search_queries"], ensure_ascii=False)
        assignments = ", ".join(f"{key} = ?" for key in updates)
        values = list(updates.values()) + [job_id, scene_number]
        with self.connect() as connection:
            connection.execute(
                f"UPDATE visual_scenes SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE job_id = ? AND scene_number = ?",
                values,
            )
        self.invalidate_renders(job_id)

    def save_visual_asset(self, asset: dict[str, Any]) -> int:
        with self.connect() as connection:
            cursor = connection.execute(
                """INSERT OR REPLACE INTO visual_assets(asset_id, job_id, scene_number, provider,
                   source_url, creator, license_name, license_url, attribution, local_path, width,
                   height, media_type, video_duration, search_query, download_status, approval_status,
                   checksum, file_size, commercial_allowed, rights_confirmed)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (asset["asset_id"], asset.get("job_id"), asset.get("scene_number"), asset["provider"],
                 asset.get("source_url"), asset.get("creator"), asset.get("license_name"), asset.get("license_url"),
                 asset.get("attribution"), asset.get("local_path"), asset.get("width"), asset.get("height"),
                 asset.get("media_type"), asset.get("video_duration"), asset.get("search_query"),
                 asset.get("download_status", "not_downloaded"), asset.get("approval_status", "pending"),
                 asset.get("checksum"), asset.get("file_size"), asset.get("commercial_allowed"),
                 asset.get("rights_confirmed", 0)),
            )
            return int(cursor.lastrowid)

    def list_visual_assets(self, job_id: int, scene_number: int | None = None) -> list[dict[str, Any]]:
        with self.connect() as connection:
            if scene_number is None:
                rows = connection.execute("SELECT * FROM visual_assets WHERE job_id = ? ORDER BY id", (job_id,)).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM visual_assets WHERE job_id = ? AND scene_number = ? ORDER BY id",
                    (job_id, scene_number),
                ).fetchall()
            return [dict(row) for row in rows]

    def invalidate_renders(self, job_id: int) -> None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE render_jobs SET status = 'stale', updated_at = CURRENT_TIMESTAMP WHERE job_id = ? AND status != 'completed'",
                (job_id,),
            )
            connection.execute("UPDATE jobs SET render_invalidated = 1 WHERE id = ?", (job_id,))

    def create_render_job(self, job_id: int, mode: str, preset: str, timeline: list[dict[str, Any]]) -> int:
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO render_jobs(job_id, mode, preset, status, timeline_json, progress) VALUES (?, ?, ?, 'pending', ?, 0)",
                (job_id, mode, preset, json.dumps(timeline, ensure_ascii=False)),
            )
            connection.execute("UPDATE jobs SET render_invalidated = 0 WHERE id = ?", (job_id,))
            return int(cursor.lastrowid)

    def update_render_job(self, render_id: int, **fields: Any) -> None:
        allowed = {"status", "timeline_json", "preview_path", "output_path", "duration", "resolution", "file_size", "progress", "error_log", "final_approval"}
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return
        if "timeline_json" in updates:
            updates["timeline_json"] = json.dumps(updates["timeline_json"], ensure_ascii=False)
        assignments = ", ".join(f"{key} = ?" for key in updates)
        values = list(updates.values()) + [render_id]
        with self.connect() as connection:
            connection.execute(
                f"UPDATE render_jobs SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                values,
            )

    def get_render_job(self, render_id: int) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM render_jobs WHERE id = ?", (render_id,)).fetchone()
            if not row:
                return None
            result = dict(row)
            result["timeline_json"] = json.loads(result["timeline_json"] or "[]")
            return result

    def list_render_jobs(self, job_id: int, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM render_jobs WHERE job_id = ? ORDER BY id DESC LIMIT ?", (job_id, limit)
            ).fetchall()
            results = []
            for row in rows:
                item = dict(row)
                item["timeline_json"] = json.loads(item["timeline_json"] or "[]")
                results.append(item)
            return results

    def set_setting(self, key: str, value: str) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
