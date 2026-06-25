from __future__ import annotations

import torch

from core.gpu_manager import DEVICE


def load_silero_vad():
    model, utils = torch.hub.load(
        repo_or_dir="snakers4/silero-vad",
        model="silero_vad",
        force_reload=False,
        trust_repo=True,
    )
    model = model.to(DEVICE)
    return model, utils


def detect_speech(model, utils, audio_np, sr: int):
    get_speech_timestamps, _, _, _, _ = utils
    audio_tensor = torch.tensor(audio_np, dtype=torch.float32).to(DEVICE)
    timestamps = get_speech_timestamps(
        audio_tensor,
        model,
        sampling_rate=sr,
        threshold=0.5,
        min_speech_duration_ms=250,
        min_silence_duration_ms=100,
    )
    return [{"start": t["start"] / sr, "end": t["end"] / sr} for t in timestamps]
