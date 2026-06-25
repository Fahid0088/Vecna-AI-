from __future__ import annotations

from transformers import pipeline

from core.gpu_manager import DEVICE


def load_emotion_classifier():
    return pipeline(
        "text-classification",
        model="j-hartmann/emotion-english-distilroberta-base",
        return_all_scores=True,
        device=0 if DEVICE == "cuda" else -1,
    )


_EMOTION_KEYS = ["joy", "anger", "fear", "sadness", "surprise", "disgust", "neutral"]


def _normalize_label(label: str) -> str:
    l = label.lower().replace("_", " ").strip()
    mapping = {
        "happiness": "joy",
        "happy": "joy",
        "love": "joy",
        "joy": "joy",
        "anger": "anger",
        "angry": "anger",
        "fear": "fear",
        "sadness": "sadness",
        "sad": "sadness",
        "surprise": "surprise",
        "disgust": "disgust",
        "neutral": "neutral",
    }
    return mapping.get(l.split()[0] if l else "neutral", "neutral")


def classify_text_emotion(clf, text: str) -> dict[str, float]:
    scores_dict = {k: 0.03 for k in _EMOTION_KEYS}
    scores_dict["neutral"] = 0.79
    if clf is None:
        return scores_dict
    if not text.strip():
        return scores_dict
    try:
        out = clf(text[:512])[0]
        total = 0.0
        raw: dict[str, float] = {}
        for item in out:
            lab = _normalize_label(item["label"])
            raw[lab] = raw.get(lab, 0.0) + float(item["score"])
            total += float(item["score"])
        if total <= 0:
            return scores_dict
        for k in _EMOTION_KEYS:
            scores_dict[k] = raw.get(k, 0.0) / total
        return scores_dict
    except Exception:
        return scores_dict
