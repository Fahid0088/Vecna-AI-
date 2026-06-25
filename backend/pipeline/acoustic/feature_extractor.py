from __future__ import annotations

import numpy as np
import librosa

try:
    import parselmouth
except Exception:
    parselmouth = None


def extract_prosody(audio_np: np.ndarray, utterances: list[dict], sr: int) -> tuple[list[dict], list[dict]]:
    """Return per-utterance prosody and timeline samples for charts."""
    per_u: list[dict] = []
    timeline: list[dict] = []
    if audio_np.size == 0:
        return per_u, timeline

    rms_full = librosa.feature.rms(y=audio_np, frame_length=2048, hop_length=512)[0]
    times_rms = librosa.frames_to_time(np.arange(len(rms_full)), sr=sr, hop_length=512)
    sound = None
    if parselmouth is not None:
        try:
            sound = parselmouth.Sound(audio_np, sampling_frequency=sr)
        except Exception:
            sound = None

    for j, u in enumerate(utterances):
        sidx = int(max(0, u["start"]) * sr)
        eidx = int(min(len(audio_np), u["end"] * sr))
        seg = audio_np[sidx:eidx]
        if seg.size < 256:
            per_u.append(
                {
                    "mean_pitch_hz": 0.0,
                    "rms_energy": 0.0,
                    "speech_rate_wps": 0.0,
                    "formant_f1_hz": 0.0,
                    "formant_f2_hz": 0.0,
                    "jitter_local": 0.0,
                    "shimmer_local": 0.0,
                }
            )
            continue
        rms = float(np.sqrt(np.mean(seg**2)))
        try:
            f0 = librosa.yin(seg, fmin=60, fmax=400, sr=sr)
            pitch = float(np.nanmedian(f0[np.isfinite(f0)])) if np.any(np.isfinite(f0)) else 0.0
        except Exception:
            pitch = 0.0
        formant_f1 = 0.0
        formant_f2 = 0.0
        jitter = 0.0
        shimmer = 0.0
        if sound is not None:
            try:
                part = sound.extract_part(from_time=float(u["start"]), to_time=float(u["end"]), preserve_times=False)
                if part is not None and part.get_total_duration() > 0.08:
                    pitch_obj = part.to_pitch()
                    if pitch_obj is not None:
                        try:
                            point_process = part.to_point_process_cc()
                            jitter = float(part.get_jitter_local(point_process))
                            shimmer = float(part.get_shimmer_local(point_process))
                        except Exception:
                            jitter = 0.0
                            shimmer = 0.0
                    formants = part.to_formant_burg()
                    if formants is not None:
                        mid_t = max(0.01, part.get_total_duration() / 2.0)
                        formant_f1 = float(formants.get_value_at_time(1, mid_t) or 0.0)
                        formant_f2 = float(formants.get_value_at_time(2, mid_t) or 0.0)
            except Exception:
                formant_f1 = 0.0
                formant_f2 = 0.0
                jitter = 0.0
                shimmer = 0.0
        duration = max(u["end"] - u["start"], 1e-3)
        wc = len((u.get("text") or "").split())
        rate = wc / duration
        per_u.append(
            {
                "mean_pitch_hz": round(pitch, 2),
                "rms_energy": round(rms, 6),
                "speech_rate_wps": round(rate, 2),
                "formant_f1_hz": round(formant_f1, 2),
                "formant_f2_hz": round(formant_f2, 2),
                "jitter_local": round(jitter, 4),
                "shimmer_local": round(shimmer, 4),
            }
        )

        mid_t = (u["start"] + u["end"]) / 2.0
        fi = int(np.searchsorted(times_rms, mid_t))
        fi = min(fi, len(rms_full) - 1)
        energy = float(rms_full[fi]) if len(rms_full) else rms
        timeline.append(
            {
                "time": round(mid_t, 2),
                "speaker": u.get("speaker") or "SPEAKER_00",
                "pitch": round(pitch, 2),
                "energy": round(energy, 5),
                "speech_rate": round(rate, 2),
                "formant_f1_hz": round(formant_f1, 2),
                "formant_f2_hz": round(formant_f2, 2),
            }
        )

    return per_u, timeline
