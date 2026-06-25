from __future__ import annotations

import gc

import spacy

from core.gpu_manager import DEVICE


def load_spacy():
    if DEVICE == "cuda":
        try:
            spacy.require_gpu()
        except Exception:
            pass
    try:
        return spacy.load("en_core_web_trf")
    except Exception:
        try:
            return spacy.load("en_core_web_sm")
        except Exception:
            return spacy.blank("en")


def destroy_spacy(nlp):
    """Release transformer-backed spaCy pipeline."""
    try:
        del nlp
    except Exception:
        pass
    gc.collect()


def extract_entities(nlp, text: str) -> list[dict]:
    if not text.strip():
        return []
    try:
        doc = nlp(text[:5120])
        return [{"text": e.text, "label": e.label_} for e in doc.ents]
    except Exception:
        return []
