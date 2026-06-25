from __future__ import annotations


def _dominant_emotion(scores: dict[str, float]) -> str:
    if not scores:
        return "neutral"
    return max(scores.items(), key=lambda x: x[1])[0]


def fuse_all(
    utterances: list[dict],
    text_emotions: list[dict],
    acoustic_emotions: list[dict],
    intents: list[tuple[str, float]],
    entities: list[list[dict]],
    keywords: dict[int, list[str]],
    acoustic_features: list[dict],
    silence_blocks: list[dict] | None = None,
) -> list[dict]:
    """Late fusion of text affect vs acoustic affect + credibility gap detection."""
    fused: list[dict] = []
    for i, u in enumerate(utterances):
        te = text_emotions[i] if i < len(text_emotions) else {}
        ae = acoustic_emotions[i] if i < len(acoustic_emotions) else {"dominant": "neutral", "score": 0.5}
        intent, isc = intents[i] if i < len(intents) else ("small talk", 0.3)
        ents = entities[i] if i < len(entities) else []
        kws = keywords.get(i, [])
        prosody = acoustic_features[i] if i < len(acoustic_features) else {}

        dt = _dominant_emotion(te)
        da = ae.get("dominant", "neutral")

        w_text = 0.62
        w_ac = 0.38
        blend = {
            "neutral": 0.0,
            "joy": 0.0,
            "anger": 0.0,
            "fear": 0.0,
            "sadness": 0.0,
            "surprise": 0.0,
            "disgust": 0.0,
        }
        for k in blend:
            blend[k] += w_text * float(te.get(k, 0.0))
        da_key = da if da in blend else "neutral"
        blend[da_key] = blend.get(da_key, 0.0) + w_ac * float(ae.get("score", 0.5))

        dom = max(blend.items(), key=lambda x: x[1])[0]
        conflict = dt in ("joy", "neutral") and da in ("anger", "fear", "sadness") and float(ae.get("score", 0)) > 0.55
        credibility_gap = conflict or (dt == "anger" and da == "joy")

        silence_after = u.get("silence_after") or {"duration_seconds": 0.0, "label": "normal", "context": "end"}

        fused.append(
            {
                "id": i,
                "speaker": u.get("speaker"),
                "speaker_confidence": round(float(u.get("speaker_confidence", 0.0)), 3),
                "start": u["start"],
                "end": u["end"],
                "text": u.get("text", ""),
                "entities": ents,
                "intent": intent,
                "intent_score": round(float(isc), 3),
                "keywords": kws,
                "text_emotion": te,
                "acoustic_emotion": ae,
                "prosody": prosody,
                "fused_emotion": {
                    "dominant": dom,
                    "scores": {k: round(float(v), 3) for k, v in blend.items()},
                    "credibility_gap": credibility_gap,
                    "credibility_gap_detail": (
                        "Voice affect diverges from wording"
                        if credibility_gap
                        else ""
                    ),
                },
                "silence_after": silence_after,
            }
        )
    return fused


def update_profiles_emotions(speaker_profiles: dict[str, dict], fused: list[dict]) -> None:
    dom_map: dict[str, dict[str, float]] = {}
    for row in fused:
        sp = row.get("speaker") or "SPEAKER_00"
        dom_map.setdefault(sp, {})
        d = row["fused_emotion"]["dominant"]
        dom_map[sp][d] = dom_map[sp].get(d, 0.0) + 1.0
    for sp, prof in speaker_profiles.items():
        scores = dom_map.get(sp, {})
        if scores:
            prof["dominant_emotion"] = max(scores.items(), key=lambda x: x[1])[0]
