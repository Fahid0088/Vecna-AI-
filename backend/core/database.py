from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any

from core.config import get_settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    status TEXT DEFAULT 'queued',
    stage TEXT DEFAULT '',
    filename TEXT,
    file_path TEXT,
    created_at TEXT,
    started_at TEXT,
    completed_at TEXT,
    processing_time_seconds REAL,
    error TEXT,
    result_path TEXT,
    gpu_used INTEGER DEFAULT 0,
    audio_duration_seconds REAL
);
"""


def _conn() -> sqlite3.Connection:
    settings = get_settings()
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(path))
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        c.executescript(_SCHEMA)
        c.commit()


def create_job(
    job_id: str,
    filename: str,
    file_path: str,
    audio_duration_seconds: float = 0.0,
) -> None:
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with _conn() as c:
        c.execute(
            """
            INSERT INTO jobs (id, status, stage, filename, file_path, created_at, audio_duration_seconds)
            VALUES (?, 'queued', '', ?, ?, ?, ?)
            """,
            (job_id, filename, file_path, now, audio_duration_seconds),
        )
        c.commit()


def update_job_fields(job_id: str, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    vals = list(fields.values())
    vals.append(job_id)
    with _conn() as c:
        c.execute(f"UPDATE jobs SET {cols} WHERE id = ?", vals)
        c.commit()


def get_job(job_id: str) -> dict[str, Any] | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None
