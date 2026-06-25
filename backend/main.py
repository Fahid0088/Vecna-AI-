from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import gpu, jobs, stream, upload
from core.config import get_settings
from core.database import init_db
from storage.file_store import ensure_dirs


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ensure_dirs()
    yield


app = FastAPI(title="Vecna AI API", lifespan=lifespan)

settings = get_settings()
origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, tags=["upload"])
app.include_router(jobs.router, tags=["jobs"])
app.include_router(gpu.router, tags=["gpu"])
app.include_router(stream.router, tags=["stream"])


@app.get("/")
def root():
    return {
        "name": "Vecna AI API",
        "status": "ok",
        "health": "/health",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
