from __future__ import annotations

import json
import os
import re

from pipeline.behaviour.dynamics_analyzer import summarize_meeting_control

try:
    from llama_cpp import Llama
except Exception:
    Llama = None

from core.config import get_settings


def load_llama():
    if Llama is None:
        return None
    path = get_settings().llama_model_path
    if not os.path.isabs(path):
        path = os.path.join(os.getcwd(), path)
    if not os.path.isfile(path):
        return None
    return Llama(
        model_path=path,
        n_ctx=8192,
        n_threads=max(4, (os.cpu_count() or 8) // 2),
        n_gpu_layers=0,
        verbose=False,
    )


def generate_intelligence(llama, fused_utterances: list[dict], dynamics: dict[str, dict]) -> dict:
    transcript = "\n".join(
        f'{u.get("speaker")}: {u.get("text","")} [{u.get("intent","")}]'
        for u in fused_utterances[:200]
    )
    meeting = summarize_meeting_control(fused_utterances, dynamics)
    base = {
        "summary": _fallback_summary(fused_utterances),
        "action_items": [],
        "deal_readiness_score": _heuristic_deal_score(fused_utterances, dynamics),
        "risk_flags": [],
        "key_moments": [],
        "meeting_analysis": meeting,
        "decision_recommendation": _decision_recommendation(fused_utterances, dynamics, meeting),
    }
    if llama is None:
        base["risk_flags"].append("LLM model file missing — heuristic summary only.")
        base["key_moments"] = _key_moments_heuristic(fused_utterances)
        base["summary"] = _meeting_summary(base["summary"], meeting, base["decision_recommendation"])
        return base

    prompt = (
        "You are Vecna AI. Read this meeting transcript and output STRICT JSON only:\n"
        '{"summary":"...", "action_items":[{"speaker":"SPEAKER_00","item":"...","urgency":"high|medium|low"}], '
        '"deal_readiness_score":0-100, "risk_flags":["..."], '
        '"key_moments":[{"timestamp":"00:00:00","speaker":"SPEAKER_00","type":"credibility_gap","note":"..."}]}\n'
        f"Transcript:\n{transcript[:12000]}"
    )
    try:
        out = llama(prompt, max_tokens=900, temperature=0.2, stop=["```"])
        text = out["choices"][0]["text"]
        m = re.search(r"\{[\s\S]*\}", text)
        if not m:
            raise ValueError("no json")
        data = json.loads(m.group())
        base["summary"] = str(data.get("summary", base["summary"]))[:8000]
        base["action_items"] = _normalize_actions(data.get("action_items", []))
        base["deal_readiness_score"] = int(min(100, max(0, int(data.get("deal_readiness_score", base["deal_readiness_score"])))))
        base["risk_flags"] = [str(x) for x in data.get("risk_flags", [])][:16]
        base["key_moments"] = _normalize_moments(data.get("key_moments", []), fused_utterances)
    except Exception:
        base["key_moments"] = _key_moments_heuristic(fused_utterances)
    if not base["key_moments"]:
        base["key_moments"] = _key_moments_heuristic(fused_utterances)
    base["summary"] = _meeting_summary(base["summary"], meeting, base["decision_recommendation"])
    return base


def _normalize_actions(items) -> list[dict]:
    out = []
    for it in items[:24]:
        if isinstance(it, dict):
            out.append(
                {
                    "speaker": str(it.get("speaker", "SPEAKER_00")),
                    "item": str(it.get("item", ""))[:500],
                    "urgency": str(it.get("urgency", "medium")),
                }
            )
    return out


def _normalize_moments(items, fused: list[dict]) -> list[dict]:
    out = []
    for it in items[:24]:
        if not isinstance(it, dict):
            continue
        ts = str(it.get("timestamp", "00:00:00"))
        out.append(
            {
                "timestamp": ts,
                "speaker": str(it.get("speaker", "SPEAKER_00")),
                "type": str(it.get("type", "note")),
                "note": str(it.get("note", ""))[:400],
            }
        )
    return out


def _fallback_summary(fused: list[dict]) -> str:
    if not fused:
        return "No transcript content."
    bullets = [u.get("text", "")[:160] for u in fused[:8]]
    return " ".join(bullets)


def _heuristic_deal_score(fused: list[dict], dynamics: dict[str, dict]) -> int:
    score = 55
    for u in fused:
        if u.get("intent") in ("commitment", "approval", "agreement"):
            score += 4
        if u.get("fused_emotion", {}).get("credibility_gap"):
            score -= 6
    if dynamics:
        avg_commit = sum(p.get("commitment_score", 0) for p in dynamics.values()) / len(dynamics)
        avg_hedge = sum(p.get("hedging_score", 0) for p in dynamics.values()) / len(dynamics)
        talk_shares = [float(p.get("talk_time_pct", 0.0)) for p in dynamics.values()]
        balance_bonus = 0
        if talk_shares:
            spread = max(talk_shares) - min(talk_shares)
            balance_bonus = 10 if spread <= 25 else -min(12, int((spread - 25) / 5))
        score += int(avg_commit * 24)
        score -= int(avg_hedge * 14)
        score += balance_bonus
    return int(min(100, max(15, score)))


def _decision_recommendation(fused: list[dict], dynamics: dict[str, dict], meeting: dict) -> str:
    score = _heuristic_deal_score(fused, dynamics)
    dominant_gap = float(meeting.get("dominance_gap_pct", 0.0))
    control_shifts = int(meeting.get("control_shift_count", 0))
    if score >= 72 and dominant_gap <= 25 and control_shifts >= 2:
        return "go_ahead"
    if score >= 58 and dominant_gap <= 40:
        return "caution"
    return "do_not_go"


def _meeting_summary(summary: str, meeting: dict, recommendation: str) -> str:
    dominant = meeting.get("dominant_speaker", "SPEAKER_00")
    gap = meeting.get("dominance_gap_pct", 0.0)
    shifts = meeting.get("control_shift_count", 0)
    return (
        f"{summary} Dominant speaker: {dominant}. "
        f"Control shifts observed: {shifts}. "
        f"Talk-balance gap: {gap:.1f}%. "
        f"Decision: {recommendation.replace('_', ' ')}."
    )


def _key_moments_heuristic(fused: list[dict]) -> list[dict]:
    moments = []
    for u in fused:
        if u.get("fused_emotion", {}).get("credibility_gap"):
            t = u.get("start", 0)
            h = int(t // 3600)
            m = int((t % 3600) // 60)
            s = int(t % 60)
            moments.append(
                {
                    "timestamp": f"{h:02d}:{m:02d}:{s:02d}",
                    "speaker": str(u.get("speaker")),
                    "type": "credibility_gap",
                    "note": u["fused_emotion"].get("credibility_gap_detail") or "Affective mismatch",
                }
            )
        if len(moments) >= 10:
            break
    return moments
