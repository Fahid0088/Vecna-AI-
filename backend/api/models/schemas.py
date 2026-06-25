from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    job_id: str
    status: str = "queued"


class JobStatusResponse(BaseModel):
    id: str
    status: str
    stage: str = ""
    filename: str | None = None
    error: str | None = None
    result_path: str | None = None
    processing_time_seconds: float | None = None
    gpu_used: int = 0
    audio_duration_seconds: float | None = None
    result: dict[str, Any] | None = None


class GpuStatusResponse(BaseModel):
    model_config = {"extra": "ignore"}

    cuda_available: bool
    gpu_name: str = "None"
    vram_total_gb: float = 0
    vram_used_gb: float = 0
    vram_free_gb: float = 0
    vram_reserved_gb: float | None = None
    cuda_version: str | None = None
    pytorch_version: str | None = None
