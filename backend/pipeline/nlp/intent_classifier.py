from __future__ import annotations

from transformers import pipeline

from core.gpu_manager import DEVICE


def load_intent_classifier():
    return pipeline(
        "zero-shot-classification",
        model="valhalla/distilbart-mnli-12-1",
        device=0 if DEVICE == "cuda" else -1,
    )


LABELS = [
    "agreement",
    "objection",
    "question",
    "commitment",
    "price negotiation",
    "small talk",
    "request",
    "clarification",
    "hesitation",
    "complaint",
    "approval",
]


def classify_intent(clf, text: str) -> tuple[str, float]:
    if not text.strip():
        return "small talk", 0.2
    try:
        r = clf(text[:1024], candidate_labels=LABELS, multi_label=False)
        return str(r["labels"][0]), float(r["scores"][0])
    except Exception:
        return "small talk", 0.2
