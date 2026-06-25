from __future__ import annotations

import json
import re


def profile_linguistics(llama, utterances: list[dict]) -> dict[str, dict]:
    """Lightweight per-speaker linguistic hints using LLM when available."""
    if not utterances:
        return {}
    by_sp: dict[str, list[str]] = {}
    for u in utterances:
        sp = u.get("speaker") or "SPEAKER_00"
        by_sp.setdefault(sp, []).append(u.get("text") or "")
    out: dict[str, dict] = {}
    for sp, texts in by_sp.items():
        combined = " ".join(texts)[:6000]
        prompt = (
            f"You analyze business dialogue. Speaker {sp} said:\n{combined}\n\n"
            'Reply ONLY JSON: {"formality_score":0-1,"persuasion":["authority"],"deception_signals":[]}'
        )
        parsed = _run_llm_json(llama, prompt)
        out[sp] = {
            "formality_score": float(parsed.get("formality_score", 0.65)),
            "persuasion_tactics": list(parsed.get("persuasion", []))[:6],
            "deception_signals": list(parsed.get("deception_signals", []))[:6],
        }
    return out


def _run_llm_json(llama, prompt: str) -> dict:
    if llama is None:
        return {"formality_score": 0.65, "persuasion": [], "deception_signals": []}
    try:
        resp = llama(
            prompt,
            max_tokens=220,
            temperature=0.15,
            stop=["</s>", "```"],
        )
        text = resp["choices"][0]["text"].strip()
        m = re.search(r"\{[^{}]*\}", text, re.DOTALL)
        if m:
            return json.loads(m.group())
    except Exception:
        pass
    return {"formality_score": 0.65, "persuasion": [], "deception_signals": []}
