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
                    ('ollama_model', ''),
                    ('ollama_url', 'http://127.0.0.1:11434');
                """
            )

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
        allowed = {"title", "niche", "topic", "language_mode", "duration", "status", "script", "voice_path", "video_path", "approved"}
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

    def set_setting(self, key: str, value: str) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
