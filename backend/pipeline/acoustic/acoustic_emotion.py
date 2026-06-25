from __future__ import annotations

import os
import tempfile

import numpy as np
import soundfile as sf
import torch

from core.gpu_manager import DEVICE


def load_speechbrain():
    try:
        from speechbrain.inference.classifiers import EncoderClassifier
    except ImportError:
        try:
            from speechbrain.pretrained import EncoderClassifier
        except Exception as exc:
            print(f"[speechbrain] unavailable: {exc}")
            return None

    try:
        return EncoderClassifier.from_hparams(
            source="speechbrain/emotion-recognition-wav2vec2-IEMOCAP",
            savedir="models_cache/speechbrain_emotion",
            run_opts={"device": DEVICE},
        )
    except Exception as exc:
        print(f"[speechbrain] load failed: {exc}")
        return None


_IEMOCAP_MAP = {
    "neu": "neutral",
    "neutral": "neutral",
    "hap": "joy",
    "happy": "joy",
    "ang": "anger",
    "angry": "anger",
    "sad": "sadness",
    "fea": "fear",
}


def classify_acoustic_segments(
    model,
    audio_np: np.ndarray,
    utterances: list[dict],
    sr: int,
) -> list[dict]:
    results: list[dict] = []
    if not utterances:
        return results
    if model is None:
        return [{"dominant": "neutral", "score": 0.5} for _ in utterances]
    device = DEVICE
    for u in utterances:
        start = int(max(0, u["start"]) * sr)
        end = int(min(len(audio_np), float(u["end"]) * sr))
        if end - start < int(0.15 * sr):
            results.append({"dominant": "neutral", "score": 0.5})
            continue
        chunk = audio_np[start:end].astype(np.float32)
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        path = tmp.name
        tmp.close()
        try:
            sf.write(path, chunk, sr)
            if device == "cuda":
                try:
                    out_prob, score, index, text_lab = model.classify_file(path)
                except Exception:
                    out_prob, score, index, text_lab = model.classify_file(path)
            else:
                out_prob, score, index, text_lab = model.classify_file(path)
            lab = str(text_lab[0]) if isinstance(text_lab, (list, tuple)) else str(text_lab)
            lab_low = lab.lower().strip("[]'\"")
            dom = _IEMOCAP_MAP.get(lab_low.split(":")[-1].strip(), _IEMOCAP_MAP.get(lab_low[:3], "neutral"))
            sc = float(score[0]) if hasattr(score, "__getitem__") else float(score)
            results.append({"dominant": dom, "score": round(min(1.0, max(0.0, sc)), 3)})
        except Exception:
            results.append({"dominant": "neutral", "score": 0.5})
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
    return results
