from __future__ import annotations

import re

from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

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
    # Common ASR/conversation fillers that otherwise dominate short clusters.
    "ah", "uh", "um", "hmm", "yeah", "yes", "okay", "ok", "right", "well", "actually",
    "basically", "thank", "thanks", "sorry", "please", "gonna", "wanna", "gotta",
    "all", "any", "arguably", "back", "even", "ever", "get", "got", "know", "less",
    "let", "little", "lot", "make", "many", "more", "most", "much", "need", "one",
    "part", "said", "say", "see", "some", "talk", "tell", "thing", "things", "think",
    "two", "want",
}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _is_good_phrase(phrase: str) -> bool:
    words = re.findall(r"[a-z][a-z0-9'-]*", phrase.lower())
    if not words:
        return False
    meaningful = [w for w in words if len(w) > 2 and w not in _STOP_WORDS]
    return bool(meaningful) and len(meaningful) >= max(1, min(2, len(words)))


def _title_phrase(phrase: str) -> str:
    words = re.findall(r"[A-Za-z][A-Za-z0-9'-]*", phrase)
    return " ".join(w.capitalize() for w in words if w.lower() not in _STOP_WORDS)[:64]


def _top_phrases(docs: list[str], limit: int = 6) -> list[str]:
    cleaned = [_clean_text(d) for d in docs if len(_clean_text(d)) > 3]
    if not cleaned:
        return []
    try:
        vectorizer = TfidfVectorizer(
            stop_words=list(_STOP_WORDS),
            ngram_range=(1, 3),
            min_df=1,
            max_df=1.0,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9'-]{2,}\b",
        )
        matrix = vectorizer.fit_transform(cleaned)
        scores = matrix.sum(axis=0).A1
        terms = vectorizer.get_feature_names_out()
        ranked = sorted(zip(terms, scores), key=lambda item: (item[1], len(item[0])), reverse=True)
        phrases: list[str] = []
        seen_words: set[str] = set()
        for term, _ in ranked:
            if not _is_good_phrase(term):
                continue
            term_words = set(term.lower().split())
            if phrases and term_words <= seen_words:
                continue
            phrases.append(term)
            seen_words.update(term_words)
            if len(phrases) >= limit:
                break
        return phrases
    except Exception:
        return []


def _fallback_topics(docs: list[str]) -> list[dict]:
    phrases = _top_phrases(docs)
    if not phrases:
        return []
    return [
        {
            "topic_id": 0,
            "label": _title_phrase(phrases[0]) or "Main Topic",
            "utterance_count": len(docs),
            "keywords": [_title_phrase(p).lower() for p in phrases if _title_phrase(p)][:6],
        }
    ]


def model_topics(texts: list[str]) -> list[dict]:
    docs = [_clean_text(t) for t in texts if len(_clean_text(t)) > 3]
    if len(docs) < 4:
        return _fallback_topics(docs)
    device = "cuda" if DEVICE == "cuda" else "cpu"
    try:
        embed = SentenceTransformer("all-MiniLM-L6-v2", device=device)
        vectorizer = CountVectorizer(
            stop_words=list(_STOP_WORDS),
            ngram_range=(1, 3),
            min_df=1,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9'-]{2,}\b",
        )
        topic_model = BERTopic(
            embedding_model=embed,
            vectorizer_model=vectorizer,
            verbose=False,
            calculate_probabilities=False,
            min_topic_size=2,
            nr_topics=min(8, max(2, len(docs) // 3)),
        )
        topics, _ = topic_model.fit_transform(docs)
        info = topic_model.get_topic_info()
        results: list[dict] = []
        for _, row in info.iterrows():
            tid = int(row["Topic"])
            if tid == -1:
                continue
            topic_docs = [doc for doc, assigned in zip(docs, topics) if assigned == tid]
            topic_words = [
                str(word)
                for word, _ in (topic_model.get_topic(tid) or [])
                if _is_good_phrase(str(word))
            ]
            phrases = _top_phrases(topic_docs)
            keywords = []
            for phrase in phrases + topic_words:
                clean = _title_phrase(phrase).lower()
                if clean and clean not in keywords:
                    keywords.append(clean)
            count = int(row.get("Count", 0))
            label = _title_phrase((phrases or topic_words or [f"Topic {tid}"])[0]) or f"Topic {tid}"
            results.append(
                {
                    "topic_id": tid,
                    "label": label,
                    "utterance_count": count,
                    "keywords": keywords[:6],
                }
            )
        return (results or _fallback_topics(docs))[:12]
    except Exception:
        return _fallback_topics(docs)
