from __future__ import annotations

import numpy as np
from faster_whisper import WhisperModel

from core.config import get_settings
from core.gpu_manager import DEVICE, clear_gpu_memory, log_vram


def load_whisper():
    log_vram("before whisper load")
    settings = get_settings()
    cache = settings.models_cache_dir + "/whisper"
    model = WhisperModel(
        settings.whisper_model_size,
        device=DEVICE,
        compute_type="float16" if DEVICE == "cuda" else "default",
        download_root=cache,
    )
    log_vram("after whisper load")
    return model


def transcribe(model: WhisperModel, audio_np: np.ndarray) -> list[dict]:
    settings = get_settings()
    segments, _info = model.transcribe(
        audio_np.astype(np.float32),
        word_timestamps=True,
        vad_filter=settings.whisper_vad_filter,
        vad_parameters={"min_silence_duration_ms": settings.whisper_vad_min_silence_ms},
        beam_size=max(1, int(settings.whisper_beam_size)),
        best_of=1,
        temperature=0.0,
        condition_on_previous_text=settings.whisper_condition_on_previous_text,
        language=None,
    )
    words: list[dict] = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                words.append({"word": (w.word or "").strip(), "start": float(w.start), "end": float(w.end)})
        elif seg.text.strip():
            words.append(
                {
                    "word": seg.text.strip(),
                    "start": float(seg.start),
                    "end": float(seg.end),
                }
            )
    return [w for w in words if w["word"]]
