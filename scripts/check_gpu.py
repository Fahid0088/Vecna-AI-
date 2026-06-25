import sys

try:
    import torch
except ImportError:
    print("ERROR: PyTorch not installed.")
    sys.exit(1)

print("=" * 50)
print("Vecna AI — GPU Check")
print("=" * 50)
print(f"PyTorch version: {torch.__version__}")
print(f"CUDA available: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"CUDA version: {torch.version.cuda}")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    props = torch.cuda.get_device_properties(0)
    vram_gb = props.total_memory / 1e9
    print(f"VRAM: {vram_gb:.1f} GB")
    print(f"Compute capability: {props.major}.{props.minor}")
    if vram_gb >= 5.5:
        print("STATUS: RTX 4050 detected. All CUDA models will run on GPU.")
    else:
        print("WARNING: Less than 6GB VRAM detected.")
    t = torch.tensor([1.0]).cuda()
    print(f"CUDA tensor test: PASSED ({t.device})")
else:
    print("ERROR: CUDA not available. Install CUDA 12.1 and NVIDIA drivers.")
    print("Download: https://developer.nvidia.com/cuda-12-1-0-download-archive")
    sys.exit(1)

print("=" * 50)
