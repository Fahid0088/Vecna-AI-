import gc

import torch

try:
    import pynvml

    pynvml.nvmlInit()
    NVML_AVAILABLE = True
except Exception:
    NVML_AVAILABLE = False

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def get_gpu_status() -> dict:
    if not torch.cuda.is_available():
        return {
            "cuda_available": False,
            "gpu_name": "None",
            "vram_total_gb": 0.0,
            "vram_used_gb": 0.0,
            "vram_free_gb": 0.0,
            "vram_reserved_gb": 0.0,
            "cuda_version": None,
            "pytorch_version": torch.__version__,
        }

    props = torch.cuda.get_device_properties(0)
    vram_total = props.total_memory / 1e9
    vram_reserved = torch.cuda.memory_reserved(0) / 1e9
    vram_allocated = torch.cuda.memory_allocated(0) / 1e9
    vram_free = (props.total_memory - torch.cuda.memory_reserved(0)) / 1e9

    return {
        "cuda_available": True,
        "gpu_name": props.name,
        "vram_total_gb": round(vram_total, 2),
        "vram_used_gb": round(vram_allocated, 2),
        "vram_reserved_gb": round(vram_reserved, 2),
        "vram_free_gb": round(vram_free, 2),
        "cuda_version": torch.version.cuda,
        "pytorch_version": torch.__version__,
    }


def clear_gpu_memory():
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
    gc.collect()


def log_vram(label: str):
    if torch.cuda.is_available():
        used = torch.cuda.memory_allocated(0) / 1e9
        reserved = torch.cuda.memory_reserved(0) / 1e9
        print(f"[VRAM] {label}: {used:.2f}GB allocated / {reserved:.2f}GB reserved")
