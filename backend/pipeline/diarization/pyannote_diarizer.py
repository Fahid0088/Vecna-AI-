from __future__ import annotations

import numpy as np
import torch

from core.config import get_settings
from core.gpu_manager import DEVICE


def load_pyannote(hf_token: str):
    try:
        from pyannote.audio import Pipeline
    except Exception as exc:
        print(f"[pyannote] unavailable: {exc}")
        return None

    try:
        pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            token=hf_token,
        )
    except TypeError:
        pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=hf_token,
        )
    except Exception as exc:
        print(f"[pyannote] load failed: {exc}")
        return None

    try:
        pipeline.to(torch.device(DEVICE))
    except Exception as exc:
        print(f"[pyannote] device transfer failed: {exc}")
    return pipeline


def diarize(pipeline, audio_np: np.ndarray, sr: int) -> list[dict]:
    settings = get_settings()
    if pipeline is None:
        duration = float(len(audio_np) / max(sr, 1))
        segments = _heuristic_diarization(
            audio_np,
            sr,
            duration,
            min_speakers=max(1, int(settings.diarization_min_speakers)),
            max_speakers=max(1, int(settings.diarization_max_speakers)),
        )
        return _stabilize_segments(
            segments,
            duration,
            settings.diarization_min_segment_seconds,
            settings.diarization_merge_gap_seconds,
        )

    wav = torch.from_numpy(audio_np.astype(np.float32)).unsqueeze(0).to(DEVICE)
    try:
        diarization = pipeline(
            {"waveform": wav, "sample_rate": sr},
            min_speakers=max(1, int(settings.diarization_min_speakers)),
            max_speakers=max(1, int(settings.diarization_max_speakers)),
        )
    except TypeError:
        diarization = pipeline({"waveform": wav, "sample_rate": sr})
    segments: list[dict] = []
    for turn, _, speaker in diarization.itertracks(yield_label=True):
        segments.append({"speaker": str(speaker), "start": float(turn.start), "end": float(turn.end)})
    if not segments:
        duration = float(len(audio_np) / max(sr, 1))
        segments = _heuristic_diarization(
            audio_np,
            sr,
            duration,
            min_speakers=max(1, int(settings.diarization_min_speakers)),
            max_speakers=max(1, int(settings.diarization_max_speakers)),
        )
    duration = float(len(audio_np) / max(sr, 1))
    return _stabilize_segments(
        segments,
        duration,
        settings.diarization_min_segment_seconds,
        settings.diarization_merge_gap_seconds,
    )


def _stabilize_segments(
    segments: list[dict],
    duration: float,
    min_segment_seconds: float,
    merge_gap_seconds: float,
) -> list[dict]:
    if not segments:
        return [{"speaker": "SPEAKER_00", "start": 0.0, "end": max(0.0, duration)}]

    min_len = max(0.3, float(min_segment_seconds))
    merge_gap = max(0.0, float(merge_gap_seconds))
    segs = sorted(segments, key=lambda x: (x["start"], x["end"]))

    # Merge adjacent same-speaker segments split by tiny timing gaps.
    merged: list[dict] = [dict(segs[0])]
    for s in segs[1:]:
        prev = merged[-1]
        if s["speaker"] == prev["speaker"] and s["start"] - prev["end"] <= merge_gap:
            prev["end"] = max(prev["end"], s["end"])
        else:
            merged.append(dict(s))

    # Smooth very short flips between the same neighbor speaker.
    smoothed: list[dict] = []
    for idx, s in enumerate(merged):
        cur = dict(s)
        cur_len = max(0.0, cur["end"] - cur["start"])
        if 0 < idx < len(merged) - 1 and cur_len < min_len:
            left = merged[idx - 1]
            right = merged[idx + 1]
            if left["speaker"] == right["speaker"]:
                cur["speaker"] = left["speaker"]
        smoothed.append(cur)

    # Re-merge after smoothing and relabel speakers by speaking-time rank for stable IDs.
    rem: list[dict] = [smoothed[0]]
    for s in smoothed[1:]:
        prev = rem[-1]
        if s["speaker"] == prev["speaker"] and s["start"] - prev["end"] <= merge_gap:
            prev["end"] = max(prev["end"], s["end"])
        else:
            rem.append(s)

    dur_by_sp: dict[str, float] = {}
    for s in rem:
        dur_by_sp[s["speaker"]] = dur_by_sp.get(s["speaker"], 0.0) + max(0.0, s["end"] - s["start"])
    ranked = sorted(dur_by_sp.items(), key=lambda kv: kv[1], reverse=True)
    remap = {sp: f"SPEAKER_{i:02d}" for i, (sp, _d) in enumerate(ranked)}

    stable = []
    for s in rem:
        start = max(0.0, min(float(s["start"]), duration))
        end = max(start, min(float(s["end"]), duration))
        stable.append({"speaker": remap.get(s["speaker"], "SPEAKER_00"), "start": round(start, 3), "end": round(end, 3)})
    return stable


def _extract_mfcc_features(audio_np: np.ndarray, sr: int, start_sec: float, end_sec: float, n_mfcc: int = 13) -> np.ndarray:
    """Extract MFCC features for a segment."""
    try:
        import librosa
        
        start_frame = max(0, int(start_sec * sr))
        end_frame = min(len(audio_np), int(end_sec * sr))
        
        if end_frame <= start_frame:
            return np.zeros(n_mfcc)
        
        segment = audio_np[start_frame:end_frame]
        
        mfccs = librosa.feature.mfcc(y=segment, sr=sr, n_mfcc=n_mfcc)
        delta = librosa.feature.delta(mfccs)
        energy = librosa.feature.rms(y=segment)
        zcr = librosa.feature.zero_crossing_rate(segment)
        return np.concatenate(
            [
                np.mean(mfccs, axis=1),
                np.std(mfccs, axis=1),
                np.mean(delta, axis=1),
                np.array([float(np.mean(energy)), float(np.std(energy)), float(np.mean(zcr))]),
            ]
        )
    except Exception:
        return np.zeros((n_mfcc * 3) + 3)


def _cluster_speakers(
    segments_with_features: list[tuple[float, float, np.ndarray]],
    min_speakers: int,
    max_speakers: int,
) -> list[int]:
    """Cluster segments by acoustic similarity."""
    try:
        if not segments_with_features:
            return []

        features = np.array([f[2] for f in segments_with_features])
        if len(features) <= 1:
            return [0] * len(features)

        min_speakers = max(1, min(int(min_speakers), len(features)))
        max_speakers = max(min_speakers, min(int(max_speakers), len(features)))
        features = np.nan_to_num(features)
        std = np.std(features, axis=0)
        features = (features - np.mean(features, axis=0)) / np.where(std < 1e-6, 1.0, std)

        try:
            from sklearn.cluster import AgglomerativeClustering
            from sklearn.metrics import silhouette_score

            best_labels: list[int] | None = None
            best_score = -1.0
            for n_clusters in range(min_speakers, max_speakers + 1):
                if n_clusters == 1:
                    labels = [0] * len(features)
                    score = 0.0
                else:
                    model = AgglomerativeClustering(n_clusters=n_clusters, linkage="ward")
                    labels = [int(x) for x in model.fit_predict(features)]
                    score = silhouette_score(features, labels) if len(set(labels)) > 1 else 0.0
                if score > best_score:
                    best_score = float(score)
                    best_labels = labels
            return best_labels or [0] * len(features)
        except Exception:
            from scipy.cluster.hierarchy import fcluster, linkage

            linkage_matrix = linkage(features, method="ward")
            labels = fcluster(linkage_matrix, max_speakers, criterion="maxclust")
            return (labels - 1).tolist()
    except Exception:
        try:
            labels = []
            cluster_centers = []
            for _, _, feat in segments_with_features:
                if not cluster_centers:
                    labels.append(0)
                    cluster_centers.append(feat)
                else:
                    distances = [np.linalg.norm(feat - c) for c in cluster_centers]
                    min_dist = min(distances)
                    min_idx = np.argmin(distances)
                    
                    # If far from all clusters and under limit, create new cluster
                    if min_dist > 2.0 and len(cluster_centers) < max_speakers:
                        labels.append(len(cluster_centers))
                        cluster_centers.append(feat)
                    else:
                        labels.append(min_idx)
            return labels
        except Exception:
            return [0 for _ in segments_with_features]


def _heuristic_diarization(
    audio_np: np.ndarray,
    sr: int,
    duration: float,
    min_speakers: int = 1,
    max_speakers: int = 2,
) -> list[dict]:
    """Improved fallback diarization using speaker clustering.
    
    Unlike the old version that just alternated labels randomly,
    this version:
    1. Detects speech segments (turn boundaries)
    2. Extracts MFCC features from each segment
    3. Clusters segments by acoustic similarity (likely same speaker)
    4. Assigns consistent speaker labels based on clustering
    """
    if duration <= 0:
        return [{"speaker": "SPEAKER_00", "start": 0.0, "end": 0.0}]

    frame = max(int(sr * 0.5), 1)
    hop = max(int(sr * 0.25), 1)
    if len(audio_np) < frame:
        return [{"speaker": "SPEAKER_00", "start": 0.0, "end": duration}]

    energies: list[tuple[float, float, float]] = []
    for start in range(0, len(audio_np) - frame + 1, hop):
        chunk = audio_np[start : start + frame]
        rms = float(np.sqrt(np.mean(np.square(chunk))))
        energies.append((start / sr, (start + frame) / sr, rms))

    if not energies:
        return [{"speaker": "SPEAKER_00", "start": 0.0, "end": duration}]

    rms_values = np.array([e[2] for e in energies])
    threshold = max(0.006, float(np.percentile(rms_values, 35)) * 1.2)
    speech_frames = [(s, e) for s, e, rms in energies if rms >= threshold]
    if not speech_frames:
        return [{"speaker": "SPEAKER_00", "start": 0.0, "end": duration}]

    merged: list[tuple[float, float]] = []
    cur_start, cur_end = speech_frames[0]
    for start, end in speech_frames[1:]:
        if start - cur_end <= 0.55:
            cur_end = end
        else:
            if cur_end - cur_start >= 0.7:
                merged.append((cur_start, cur_end))
            cur_start, cur_end = start, end
    if cur_end - cur_start >= 0.7:
        merged.append((cur_start, min(cur_end, duration)))
    if not merged:
        merged = [(0.0, duration)]

    # Extract MFCC features for each segment
    segments_with_features: list[tuple[float, float, np.ndarray]] = []
    for start, end in merged:
        features = _extract_mfcc_features(audio_np, sr, start, end)
        segments_with_features.append((start, end, features))

    # Cluster segments by acoustic similarity
    labels = _cluster_speakers(
        segments_with_features,
        min_speakers=min_speakers,
        max_speakers=max_speakers,
    )

    # Build final segments with speaker labels
    segments: list[dict] = []
    for idx, (start, end) in enumerate(merged):
        speaker_id = labels[idx] if idx < len(labels) else 0
        segments.append({
            "speaker": f"SPEAKER_{speaker_id:02d}",
            "start": round(start, 2),
            "end": round(end, 2)
        })
    
    return segments
