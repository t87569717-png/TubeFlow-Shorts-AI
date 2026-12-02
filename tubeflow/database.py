from __future__ import annotations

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
                    ('whisper_model', '');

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

                CREATE UNIQUE INDEX IF NOT EXISTS idx_topic_history_unique
                    ON topic_history(lower(niche), lower(topic));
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
        allowed = {"title", "niche", "topic", "language_mode", "duration", "status", "script", "script_json", "research_json", "script_approved", "voice_path", "video_path", "voice_status", "voice_model", "captions_path", "roman_captions_path", "rights_status", "approved"}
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

    def set_setting(self, key: str, value: str) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
