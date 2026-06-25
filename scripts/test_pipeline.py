"""Run the analysis pipeline on a sample audio file (blocking test)."""

from __future__ import annotations

import argparse
import os
import sys
import uuid

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
sys.path.insert(0, BACKEND)

os.chdir(BACKEND)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", required=True, help="Path to WAV/MP3/etc.")
    args = parser.parse_args()

    from core.database import create_job, init_db
    from pipeline.orchestrator import run_pipeline_sync
    from storage.file_store import save_upload

    init_db()
    job_id = str(uuid.uuid4())
    stored = save_upload(job_id, args.audio)
    create_job(
        job_id,
        filename=os.path.basename(args.audio),
        file_path=stored,
        audio_duration_seconds=0.0,
    )

    print(f"Running pipeline for job {job_id}...")
    result = run_pipeline_sync(job_id, stored)
    print("Done. Keys:", list(result.keys()))
    print("Speakers:", result.get("speakers"))
    print("Utterances:", len(result.get("transcript", [])))


if __name__ == "__main__":
    main()
