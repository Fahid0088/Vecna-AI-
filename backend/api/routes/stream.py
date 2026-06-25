from __future__ import annotations

import asyncio
import json
import os
import tempfile
import time
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from core.database import create_job, update_job_fields
from core.job_runner import run_job_in_thread
from storage.file_store import ensure_dirs

# Limits to protect backend
MAX_BUFFER_BYTES = 200 * 1024 * 1024  # 200 MB
MAX_INACTIVITY_SECONDS = 120  # close if no messages for 2 minutes

router = APIRouter()


def _guess_name(payload: dict) -> str:
    filename = str(payload.get("filename") or "recording.webm")
    if not os.path.splitext(filename)[1]:
        filename += ".webm"
    return filename


@router.websocket("/ws/stream")
async def stream_audio(ws: WebSocket):
    await ws.accept()
    session_id = str(uuid.uuid4())
    buffer = bytearray()
    filename = "recording.webm"
    live_mode = False
    try:
        await ws.send_json(
            {
                "type": "ready",
                "message": "Vecna AI stream connected",
                "session_id": session_id,
            }
        )
        last_activity = time.time()
        while True:
            # Wait for message with inactivity timeout to allow graceful close
            try:
                msg = await asyncio.wait_for(ws.receive(), timeout=MAX_INACTIVITY_SECONDS)
            except asyncio.TimeoutError:
                await ws.send_json({"type": "live_error", "message": "Stream idle timeout"})
                break

            if msg["type"] == "websocket.disconnect":
                break
            last_activity = time.time()
            if "bytes" in msg and msg["bytes"]:
                chunk = msg["bytes"]
                # Protect server from runaway buffers
                if len(buffer) + len(chunk) > MAX_BUFFER_BYTES:
                    await ws.send_json({"type": "live_error", "message": "Stream buffer exceeded limit"})
                    buffer.clear()
                    live_mode = False
                    continue
                buffer.extend(chunk)
                live_mode = True
                await ws.send_json(
                    {
                        "type": "chunk_ack",
                        "bytes": len(chunk),
                        "buffered_bytes": len(buffer),
                        "session_id": session_id,
                    }
                )
            elif "text" in msg and msg["text"]:
                try:
                    payload = json.loads(msg["text"])
                except json.JSONDecodeError:
                    payload = {"raw": msg["text"]}
                if payload.get("type") == "ping":
                    await ws.send_json({"type": "pong", "session_id": session_id})
                elif payload.get("type") == "start":
                    live_mode = True
                    filename = _guess_name(payload)
                    await ws.send_json(
                        {
                            "type": "live_started",
                            "session_id": session_id,
                            "filename": filename,
                        }
                    )
                elif payload.get("type") == "stop":
                    if not live_mode and not buffer:
                        await ws.send_json({"type": "live_error", "message": "No stream data received"})
                        continue
                    ensure_dirs()
                    job_id = str(uuid.uuid4())
                    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1] or ".webm") as tmp:
                        tmp.write(buffer)
                        temp_path = tmp.name
                    create_job(
                        job_id=job_id,
                        filename=filename,
                        file_path=temp_path,
                        audio_duration_seconds=0.0,
                    )
                    update_job_fields(job_id, status="queued", stage="queued")
                    run_job_in_thread(job_id, temp_path)
                    await ws.send_json(
                        {
                            "type": "job_created",
                            "session_id": session_id,
                            "job_id": job_id,
                            "status": "queued",
                        }
                    )
                    buffer.clear()
                    live_mode = False
            # If connection idle too long, close
            if time.time() - last_activity > MAX_INACTIVITY_SECONDS:
                await ws.send_json({"type": "live_error", "message": "Stream idle timeout"})
                break
    except WebSocketDisconnect:
        pass
