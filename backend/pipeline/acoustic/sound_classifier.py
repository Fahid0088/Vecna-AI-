from __future__ import annotations

import os

import librosa
import numpy as np
import torch

from core.config import get_settings
from core.gpu_manager import DEVICE, clear_gpu_memory, log_vram
from pipeline.acoustic.label_loader import ensure_audioset_labels
from pipeline.acoustic.panns_arch import Cnn14


def _build_model():
    # Match the common AudioSet Cnn14 checkpoint layout used by the downloader.
    return Cnn14(
        sample_rate=32000,
        window_size=1024,
        hop_size=320,
        mel_bins=64,
        fmin=50,
        fmax=14000,
        classes_num=527,
    )


def _load_cnn14(weights_path: str, device: torch.device) -> Cnn14:
    model = _build_model()
    model.eval()
    if not os.path.isfile(weights_path):
        raise FileNotFoundError(f"PANNs weights missing: {weights_path}")
    try:
        ckpt = torch.load(weights_path, map_location="cpu", weights_only=False)
    except TypeError:
        ckpt = torch.load(weights_path, map_location="cpu")
    state = ckpt["model"] if isinstance(ckpt, dict) and "model" in ckpt else ckpt
    if isinstance(state, dict):
        state = {k.replace("module.", ""): v for k, v in state.items()}
        model.load_state_dict(state, strict=False)
    model.to(device)
    return model


def classify_sounds(audio_np: np.ndarray, sr: int, chunk_duration: float = 2.0) -> list[dict]:
    events: list[dict] = []
    if audio_np.size == 0:
        return events
    settings = get_settings()
    weights = settings.panns_weights_path
    if not os.path.isabs(weights):
        weights = os.path.join(os.getcwd(), weights)
    cache_dir = settings.models_cache_dir
    if not os.path.isabs(cache_dir):
        cache_dir = os.path.join(os.getcwd(), cache_dir)
    labels = ensure_audioset_labels(cache_dir)
    device = torch.device(DEVICE if DEVICE == "cuda" else "cpu")
    try:
        log_vram("before panns load")
        model = _load_cnn14(weights, device)
        log_vram("after panns load")
    except Exception as e:
        print(f"[sound_classifier] PANNs unavailable: {e}")
        clear_gpu_memory()
        return events

    audio_32 = librosa.resample(audio_np.astype(np.float64), orig_sr=sr, target_sr=32000).astype(np.float32)
    chunk_samples = int(chunk_duration * 32000)
    n = len(audio_32)
    step = chunk_samples
    meeting_keywords = (
        "speech",
        "laughter",
        "clapping",
        "typing",
        "door",
        "telephone",
        "music",
        "silence",
        "inside",
        "applause",
    )

    try:
        with torch.no_grad():
            for start in range(0, n, step):
                chunk = audio_32[start : start + chunk_samples]
                if chunk.size < 3200:
                    continue
                wav = torch.from_numpy(chunk).unsqueeze(0).to(device)
                out = model(wav)["clipwise_output"].squeeze(0).detach().cpu().numpy()
                idxs = np.argsort(out)[::-1][:6]
                ts = start / 32000.0
                for i in idxs:
                    conf = float(out[i])
                    if conf < 0.3:
                        continue
                    name = labels[i] if i < len(labels) else f"class_{i}"
                    low = name.lower()
                    if not any(k in low for k in meeting_keywords) and conf < 0.55:
                        continue
                    events.append({"timestamp": round(ts, 3), "label": name, "confidence": round(conf, 3)})
    finally:
        del model
        clear_gpu_memory()
        log_vram("after panns unload")

    return events
