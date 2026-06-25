from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.models.schemas import JobStatusResponse
from core.database import get_job
from storage.result_store import load_result

router = APIRouter()


@router.get("/job/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    row = get_job(job_id)
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")

    result = None
    if row.get("status") == "done":
        result = load_result(job_id)

    return JobStatusResponse(
        id=row["id"],
        status=row["status"],
        stage=row.get("stage") or "",
        filename=row.get("filename"),
        error=row.get("error"),
        result_path=row.get("result_path"),
        processing_time_seconds=row.get("processing_time_seconds"),
        gpu_used=int(row.get("gpu_used") or 0),
        audio_duration_seconds=row.get("audio_duration_seconds"),
        result=result,
    )
