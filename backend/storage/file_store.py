from __future__ import annotations

import os
import shutil
import uuid

from core.config import get_settings


def ensure_dirs() -> None:
    s = get_settings()
    os.makedirs(s.upload_dir, exist_ok=True)
    os.makedirs(s.results_dir, exist_ok=True)
    os.makedirs(s.models_cache_dir, exist_ok=True)


def save_upload(job_id: str, src_path: str) -> str:
    ensure_dirs()
    ext = os.path.splitext(src_path)[1] or ".wav"
    dest = os.path.join(get_settings().upload_dir, f"{job_id}{ext}")
    shutil.copy2(src_path, dest)
    return os.path.abspath(dest)


def save_upload_bytes(job_id: str, data: bytes, filename: str) -> str:
    ensure_dirs()
    ext = os.path.splitext(filename)[1] or ".wav"
    dest = os.path.join(get_settings().upload_dir, f"{job_id}{ext}")
    with open(dest, "wb") as f:
        f.write(data)
    return os.path.abspath(dest)
