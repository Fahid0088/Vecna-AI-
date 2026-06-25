from __future__ import annotations

import json
import os

from core.config import get_settings


def result_path_for_job(job_id: str) -> str:
    return os.path.abspath(os.path.join(get_settings().results_dir, f"{job_id}.json"))


def save_result(job_id: str, payload: dict) -> str:
    os.makedirs(get_settings().results_dir, exist_ok=True)
    path = result_path_for_job(job_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return path


def load_result(job_id: str) -> dict | None:
    path = result_path_for_job(job_id)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)
