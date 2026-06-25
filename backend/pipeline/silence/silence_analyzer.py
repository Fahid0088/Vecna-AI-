from __future__ import annotations

from core.config import get_settings


def extract_silence_gaps(speech_segments: list[dict], duration_seconds: float) -> list[dict]:
    """Convert speech segments (from VAD) into silence gaps."""
    if not speech_segments:
        return [{"start": 0.0, "end": duration_seconds, "duration": duration_seconds}]
    spans = sorted(speech_segments, key=lambda x: x["start"])
    gaps: list[dict] = []
    prev_end = 0.0
    for sp in spans:
        if sp["start"] > prev_end + 0.05:
            gaps.append(
                {
                    "start": prev_end,
                    "end": sp["start"],
                    "duration": sp["start"] - prev_end,
                }
            )
        prev_end = max(prev_end, sp["end"])
    if duration_seconds > prev_end:
        gaps.append(
            {
                "start": prev_end,
                "end": duration_seconds,
                "duration": duration_seconds - prev_end,
            }
        )
    return gaps


def _silence_label(duration: float, ctx: str) -> str:
    if duration > 2.5:
        return "negotiation_pressure" if ctx == "within_turn" else "long_pause"
    if duration > 1.2:
        return "thoughtful_pause"
    return "normal"


def analyze_silences(
    utterances: list[dict],
    silence_gaps: list[dict],
) -> dict:
    """Attach silence_after to utterances (mutates copy) and summary stats."""
    total_audio = 0.0
    if utterances:
        total_audio = utterances[-1]["end"]
    total_silence = sum(g["duration"] for g in silence_gaps)
    notable: list[dict] = []
    for g in silence_gaps:
        if g["duration"] >= 1.0:
            notable.append(
                {
                    "start": round(g["start"], 2),
                    "duration": round(g["duration"], 2),
                    "label": _silence_label(g["duration"], "between"),
                }
            )

    enriched = []
    for i, u in enumerate(utterances):
        nxt = utterances[i + 1] if i + 1 < len(utterances) else None
        gap_dur = 0.0
        ctx = "end"
        if nxt:
            gap_dur = max(0.0, nxt["start"] - u["end"])
            ctx = "turn_change" if nxt.get("speaker") != u.get("speaker") else "within_turn"
        label = _silence_label(gap_dur, "within_turn" if ctx == "within_turn" else "between")
        silence_after = {"duration_seconds": round(gap_dur, 2), "label": label, "context": ctx}
        row = {**u, "silence_after": silence_after}
        enriched.append(row)

    pct = round(100.0 * total_silence / total_audio, 2) if total_audio > 0 else 0.0
    return {
        "utterances": enriched,
        "silence_summary": {
            "total_silence_seconds": round(total_silence, 2),
            "silence_pct": pct,
            "notable_silences": notable[:24],
        },
    }


def merge_asr_diarization(words: list[dict], diar_segments: list[dict]) -> list[dict]:
    if not words:
        return []
    settings = get_settings()
    diar = sorted(diar_segments, key=lambda x: x["start"]) if diar_segments else []
    collar = max(0.0, float(settings.diarization_assignment_collar_seconds))
    max_gap = max(0.1, float(settings.utterance_max_gap_seconds))
    max_duration = max(3.0, float(settings.utterance_max_duration_seconds))

    def overlap(a0, a1, b0, b1) -> float:
        left = max(a0, b0)
        right = min(a1, b1)
        return max(0.0, right - left)

    def assign_sp(t0: float, t1: float) -> tuple[str, float]:
        best = "SPEAKER_00"
        best_score = 0.0
        duration = max(0.01, t1 - t0)
        midpoint = (t0 + t1) / 2.0
        for d in diar:
            ov = overlap(t0, t1, d["start"], d["end"])
            expanded_ov = overlap(t0, t1, d["start"] - collar, d["end"] + collar)
            midpoint_bonus = 0.25 * duration if d["start"] - collar <= midpoint <= d["end"] + collar else 0.0
            score = ov + (0.55 * expanded_ov) + midpoint_bonus
            if score > best_score:
                best_score = score
                best = d["speaker"]
        confidence = min(1.0, best_score / duration)
        return best, round(confidence, 3)

    enriched_words = []
    for w in words:
        sp, conf = assign_sp(float(w["start"]), float(w["end"]))
        enriched_words.append({**w, "speaker": sp, "speaker_confidence": conf})

    utterances: list[dict] = []
    cur: dict | None = None
    for w in enriched_words:
        word = (w.get("word") or "").strip()
        if not word:
            continue
        if cur is None:
            cur = {
                "speaker": w["speaker"],
                "start": w["start"],
                "end": w["end"],
                "text": word,
                "_conf_sum": float(w.get("speaker_confidence", 0.0)),
                "_word_count": 1,
            }
            continue

        gap = max(0.0, float(w["start"]) - float(cur["end"]))
        cur_duration = max(0.0, float(cur["end"]) - float(cur["start"]))
        ends_sentence = str(cur.get("text", "")).rstrip().endswith((".", "?", "!"))
        should_split = (
            w["speaker"] != cur["speaker"]
            or gap > max_gap
            or cur_duration >= max_duration
            or (ends_sentence and gap > 0.25)
        )
        if not should_split:
            cur["text"] = (cur["text"] + " " + word).strip()
            cur["end"] = w["end"]
            cur["_conf_sum"] = float(cur.get("_conf_sum", 0.0)) + float(w.get("speaker_confidence", 0.0))
            cur["_word_count"] = int(cur.get("_word_count", 0)) + 1
        else:
            utterances.append(_finalize_utterance(cur))
            cur = {
                "speaker": w["speaker"],
                "start": w["start"],
                "end": w["end"],
                "text": word,
                "_conf_sum": float(w.get("speaker_confidence", 0.0)),
                "_word_count": 1,
            }
    if cur:
        utterances.append(_finalize_utterance(cur))
    return _smooth_speaker_flips(utterances)


def _finalize_utterance(u: dict) -> dict:
    words = max(1, int(u.pop("_word_count", 1)))
    conf = float(u.pop("_conf_sum", 0.0)) / words
    return {**u, "speaker_confidence": round(conf, 3)}


def _smooth_speaker_flips(utterances: list[dict], min_seconds: float = 0.7) -> list[dict]:
    if len(utterances) < 3:
        return utterances

    smoothed = [dict(u) for u in utterances]
    for i in range(1, len(smoothed) - 1):
        prev_u = smoothed[i - 1]
        cur_u = smoothed[i]
        next_u = smoothed[i + 1]
        cur_len = max(0.0, float(cur_u["end"]) - float(cur_u["start"]))
        if cur_len <= min_seconds and prev_u.get("speaker") == next_u.get("speaker"):
            cur_u["speaker"] = prev_u["speaker"]

    merged: list[dict] = []
    for u in smoothed:
        if not merged:
            merged.append(u)
            continue
        last = merged[-1]
        if u.get("speaker") == last.get("speaker"):
            last_words = max(1, len((last.get("text") or "").split()))
            u_words = max(1, len((u.get("text") or "").split()))
            last_conf = float(last.get("speaker_confidence", 0.0))
            u_conf = float(u.get("speaker_confidence", 0.0))
            last["text"] = (last.get("text", "") + " " + u.get("text", "")).strip()
            last["end"] = max(float(last.get("end", 0.0)), float(u.get("end", 0.0)))
            last["speaker_confidence"] = round(((last_conf * last_words) + (u_conf * u_words)) / (last_words + u_words), 3)
        else:
            merged.append(u)
    return merged
