from __future__ import annotations

import numpy as np
import noisereduce as nr


def reduce_noise(audio_np: np.ndarray, sr: int) -> np.ndarray:
    if audio_np.size == 0:
        return audio_np
    audio_f = audio_np.astype(np.float32)
    try:
        reduced = nr.reduce_noise(y=audio_f, sr=sr, stationary=True, prop_decrease=0.75)
        return reduced.astype(np.float32)
    except Exception:
        return audio_f
