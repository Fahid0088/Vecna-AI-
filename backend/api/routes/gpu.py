from __future__ import annotations

from fastapi import APIRouter

from api.models.schemas import GpuStatusResponse
from core.gpu_manager import get_gpu_status

router = APIRouter()


@router.get("/gpu-status", response_model=GpuStatusResponse)
async def gpu_status():
    return GpuStatusResponse.model_validate(get_gpu_status())
