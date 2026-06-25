from __future__ import annotations

import uuid

import librosa
from fastapi import APIRouter, File, UploadFile, HTTPException, status

from api.models.schemas import UploadResponse
from core.database import create_job, update_job_fields
from core.job_runner import run_job_in_thread
from storage.file_store import ensure_dirs, save_upload_bytes

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_audio(file: UploadFile = File(...)):
    ensure_dirs()
    job_id = str(uuid.uuid4())
    data = await file.read()
    # Server-side guards: limit file size and validate content-type/extension
    max_bytes = 500 * 1024 * 1024  # 500 MB
    if len(data) > max_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large (max 500MB)")
    allowed = ("audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3", "audio/mp4", "audio/m4a", "audio/ogg", "audio/webm")
    content_type = (file.content_type or "").lower()
    if content_type and content_type not in allowed:
        # allow unknown but check extension fallback
        ext = (file.filename or "").lower()
        if not any(ext.endswith(s) for s in (".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac")):
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported audio format")
    path = save_upload_bytes(job_id, data, file.filename or "recording.wav")

    duration = 0.0
    try:
        duration = float(librosa.get_duration(path=path))
    except Exception:
        pass

    create_job(
        job_id,
        filename=file.filename or "recording.wav",
        file_path=path,
        audio_duration_seconds=duration,
    )
    update_job_fields(job_id, status="queued", stage="queued")
    run_job_in_thread(job_id, path)
    return UploadResponse(job_id=job_id, status="queued")
