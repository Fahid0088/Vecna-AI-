from __future__ import annotations

import asyncio
import threading
import time
from typing import Callable

from core.database import get_job, update_job_fields
from pipeline.orchestrator import run_pipeline_job


def run_job_in_thread(job_id: str, file_path: str, loop_cleanup: Callable[[], None] | None = None) -> None:
    def _worker():
        started = time.time()
        try:
            asyncio.run(run_pipeline_job(job_id, file_path))
        except Exception as e:
            update_job_fields(job_id, status="error", error=str(e), completed_at=_iso_now())
            print(f"[job_runner] {job_id} failed: {e}")
        finally:
            if loop_cleanup:
                loop_cleanup()
            row = get_job(job_id)
            if row and row.get("status") not in ("done", "error"):
                update_job_fields(job_id, status="error", error="Pipeline aborted", completed_at=_iso_now())

    t = threading.Thread(target=_worker, daemon=True)
    t.start()


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
