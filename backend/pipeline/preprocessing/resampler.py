from __future__ import annotations

import numpy as np
import librosa
import soundfile as sf


def load_audio(file_path: str) -> tuple[np.ndarray, int]:
    audio, sr = sf.read(file_path, always_2d=False)
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    audio = audio.astype(np.float32)
    return audio, int(sr)


def resample_audio(audio_np: np.ndarray, sr: int, target_sr: int = 16000) -> tuple[np.ndarray, int]:
    if sr == target_sr:
        return audio_np.astype(np.float32), sr
    y = librosa.resample(audio_np.astype(np.float64), orig_sr=sr, target_sr=target_sr)
    return y.astype(np.float32), target_sr
