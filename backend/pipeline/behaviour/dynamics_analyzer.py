from __future__ import annotations

from collections import defaultdict


def compute_dynamics(utterances: list[dict]) -> dict[str, dict]:
    """Turn-taking statistics per speaker."""
    if not utterances:
        return {}
    by_sp: dict[str, list[dict]] = defaultdict(list)
    for u in utterances:
        by_sp[u.get("speaker") or "SPEAKER_00"].append(u)

    total_time = utterances[-1]["end"] - utterances[0]["start"]
    profiles: dict[str, dict] = {}
    interrupters = _detect_interruptions(utterances)

    for sp, turns in by_sp.items():
        dur = sum(max(0.0, t["end"] - t["start"]) for t in turns)
        pct = round(100.0 * dur / total_time, 2) if total_time > 0 else 0.0
        q_count = sum(1 for t in turns if "?" in (t.get("text") or ""))
        hedging = _hedging_score(turns)
        commitment = _commitment_score(turns)
        profiles[sp] = {
            "talk_time_seconds": round(dur, 2),
            "talk_time_pct": pct,
            "turn_count": len(turns),
            "interruption_count": interrupters.get(sp, 0),
            "question_count": q_count,
            "avg_response_time_seconds": _avg_response(utterances, sp),
            "dominant_emotion": "neutral",
            "hedging_score": round(hedging, 3),
            "commitment_score": round(commitment, 3),
            "formality_score": 0.65,
            "persuasion_tactics": [],
            "deception_signals": [],
            "behaviour_tags": _tags(hedging, commitment, q_count),
            "trust_score": int(min(100, max(40, 55 + commitment * 40 - hedging * 30))),
            "engagement_score": int(min(100, max(35, 50 + pct * 0.5))),
        }
    return profiles


def summarize_meeting_control(utterances: list[dict], dynamics: dict[str, dict]) -> dict:
    if not utterances or not dynamics:
        return {
            "dominant_speaker": "SPEAKER_00",
            "dominant_share_pct": 0.0,
            "runner_up_share_pct": 0.0,
            "dominance_gap_pct": 0.0,
            "control_shift_count": 0,
            "control_shifts": [],
            "speaker_rankings": [],
        }

    ordered = sorted(dynamics.items(), key=lambda item: item[1].get("talk_time_pct", 0), reverse=True)
    dominant_speaker, dominant_meta = ordered[0]
    runner_up_share = ordered[1][1].get("talk_time_pct", 0) if len(ordered) > 1 else 0.0
    control_shifts: list[dict] = []

    for idx in range(1, len(utterances)):
        prev = utterances[idx - 1]
        cur = utterances[idx]
        if cur.get("speaker") == prev.get("speaker"):
            continue
        control_shifts.append(
            {
                "index": idx,
                "speaker": cur.get("speaker") or "SPEAKER_00",
                "start": round(float(cur.get("start", 0.0)), 2),
                "from": prev.get("speaker") or "SPEAKER_00",
            }
        )

    return {
        "dominant_speaker": dominant_speaker,
        "dominant_share_pct": round(float(dominant_meta.get("talk_time_pct", 0.0)), 2),
        "runner_up_share_pct": round(float(runner_up_share), 2),
        "dominance_gap_pct": round(float(dominant_meta.get("talk_time_pct", 0.0)) - float(runner_up_share), 2),
        "control_shift_count": len(control_shifts),
        "control_shifts": control_shifts[:24],
        "speaker_rankings": [
            {
                "speaker": speaker,
                "talk_time_pct": round(float(meta.get("talk_time_pct", 0.0)), 2),
                "turn_count": int(meta.get("turn_count", 0)),
                "interruption_count": int(meta.get("interruption_count", 0)),
            }
            for speaker, meta in ordered[:8]
        ],
    }


def _hedging_score(turns: list[dict]) -> float:
    hedges = ("maybe", "perhaps", "might", "sort of", "kind of", "i think", "probably")
    hits = 0
    words = 0
    for t in turns:
        tx = (t.get("text") or "").lower()
        ws = tx.split()
        words += len(ws)
        hits += sum(1 for h in hedges if h in tx)
    return min(1.0, hits / max(words / 20.0, 1.0))


def _commitment_score(turns: list[dict]) -> float:
    strong = ("will", "definitely", "agreed", "confirm", "finalize", "sign", "deal")
    hits = 0
    for t in turns:
        tx = (t.get("text") or "").lower()
        hits += sum(1 for s in strong if s in tx)
    return min(1.0, hits / max(len(turns), 1))


def _tags(hedge: float, commit: float, qn: int) -> list[str]:
    tags = []
    if commit > 0.35:
        tags.append("committed")
    if hedge > 0.25:
        tags.append("cautious")
    if qn >= 3:
        tags.append("inquisitive")
    if not tags:
        tags.append("neutral")
    return tags[:6]


def _avg_response(utterances: list[dict], speaker: str) -> float:
    gaps = []
    for i in range(len(utterances) - 1):
        if utterances[i].get("speaker") != speaker:
            continue
        nxt = utterances[i + 1]
        if nxt.get("speaker") == speaker:
            continue
        gaps.append(max(0.0, nxt["start"] - utterances[i]["end"]))
    if not gaps:
        return 0.0
    return round(sum(gaps) / len(gaps), 2)


def _detect_interruptions(utterances: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for i in range(len(utterances) - 1):
        a, b = utterances[i], utterances[i + 1]
        if a["speaker"] != b["speaker"] and b["start"] < a["end"] - 0.05:
            counts[b["speaker"]] += 1
    return dict(counts)
