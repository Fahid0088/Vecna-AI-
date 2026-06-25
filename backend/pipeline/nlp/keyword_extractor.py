from __future__ import annotations

import re
from collections import defaultdict

try:
    from keybert import KeyBERT
    from sentence_transformers import SentenceTransformer
except Exception:
    KeyBERT = None
    SentenceTransformer = None

from core.gpu_manager import DEVICE


_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can",
    "could", "did", "do", "does", "doing", "for", "from", "had", "has", "have", "he",
    "her", "here", "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it",
    "its", "just", "like", "me", "my", "no", "not", "of", "on", "or", "our", "out",
    "over", "really", "she", "so", "that", "the", "their", "them", "then", "there",
    "these", "they", "this", "those", "to", "up", "us", "very", "was", "we", "were",
    "what", "when", "where", "which", "who", "why", "will", "with", "would", "you",
    "your", "yours",
    "ah", "uh", "um", "hmm", "yeah", "yes", "okay", "ok", "right", "well", "actually",
    "basically", "thank", "thanks", "sorry", "please", "gonna", "wanna", "gotta",
    "all", "any", "arguably", "back", "even", "ever", "get", "got", "know", "less",
    "let", "little", "lot", "make", "many", "more", "most", "much", "need", "one",
    "part", "said", "say", "see", "some", "talk", "tell", "thing", "things", "think",
    "two", "want",
}


def _is_good_phrase(phrase: str) -> bool:
    words = re.findall(r"[a-z][a-z0-9'-]*", phrase.lower())
    if not words:
        return False
    meaningful = [w for w in words if len(w) > 2 and w not in _STOP_WORDS]
    return bool(meaningful) and len(meaningful) >= max(1, min(2, len(words)))


def _dedupe_phrases(phrases: list[str], limit: int = 5) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for phrase in phrases:
        clean = re.sub(r"\s+", " ", phrase.lower()).strip(" -_")
        if not clean or clean in seen or not _is_good_phrase(clean):
            continue
        words = set(clean.split())
        if out and any(words <= set(existing.split()) for existing in out):
            continue
        out.append(clean)
        seen.add(clean)
        if len(out) >= limit:
            break
    return out


def _make_kw_model():
    if KeyBERT is None or SentenceTransformer is None:
        return None
    device = "cuda" if DEVICE == "cuda" else "cpu"
    embed = SentenceTransformer("all-MiniLM-L6-v2", device=device)
    return KeyBERT(model=embed)


def _extract_keywords_heuristic(text: str) -> list[str]:
    # Fallback used when keybert isn't available in the environment.
    scored: dict[str, float] = defaultdict(float)
    for sentence in re.split(r"[.!?;:,]+", text.lower()):
        tokens = re.findall(r"[A-Za-z][A-Za-z0-9_-]+", sentence)
        filtered = [t for t in tokens if len(t) >= 4 and t not in _STOP_WORDS]
        for t in filtered:
            scored[t] += 1.0
        for left, right in zip(filtered, filtered[1:]):
            if left != right:
                scored[f"{left} {right}"] += 2.2
        for first, second, third in zip(filtered, filtered[1:], filtered[2:]):
            if len({first, second, third}) == 3:
                scored[f"{first} {second} {third}"] += 2.7
    ranked = [k for k, _ in sorted(scored.items(), key=lambda x: (x[1], len(x[0])), reverse=True)]
    return _dedupe_phrases(ranked)


def extract_keywords_all(utterances: list[dict]) -> dict[int, list[str]]:
    if not utterances:
        return {}
    kw_model = _make_kw_model()
    per_idx: dict[int, list[str]] = {}
    for i, u in enumerate(utterances):
        text = u.get("text") or ""
        if len(text) < 8:
            per_idx[i] = []
            continue
        try:
            if kw_model is None:
                per_idx[i] = _extract_keywords_heuristic(text)
            else:
                kws = kw_model.extract_keywords(
                    text,
                    top_n=12,
                    keyphrase_ngram_range=(1, 3),
                    stop_words=list(_STOP_WORDS),
                    use_mmr=True,
                    diversity=0.35,
                )
                per_idx[i] = _dedupe_phrases([k[0] for k in kws if isinstance(k, tuple)])
        except Exception:
            per_idx[i] = []
    # Speaker aggregates for charts
    return per_idx


def keywords_by_speaker(utterances: list[dict], per_idx: dict[int, list[str]]) -> dict[str, list[tuple[str, float]]]:
    agg: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for i, u in enumerate(utterances):
        sp = u.get("speaker") or "SPEAKER_00"
        for kw in per_idx.get(i, []):
            agg[sp][kw] += 1.0
    out: dict[str, list[tuple[str, float]]] = {}
    for sp, d in agg.items():
        ranked = sorted(d.items(), key=lambda x: x[1], reverse=True)[:8]
        out[sp] = [(k, float(v)) for k, v in ranked]
    return out
