from __future__ import annotations

import asyncio
import gc
import os
import time
from typing import Any

import torch

from core.config import get_settings
from core.database import update_job_fields
from core.gpu_manager import clear_gpu_memory, get_gpu_status, log_vram
from core.model_manager import model_manager
from pipeline.acoustic.acoustic_emotion import classify_acoustic_segments, load_speechbrain
from pipeline.acoustic.feature_extractor import extract_prosody
from pipeline.acoustic.sound_classifier import classify_sounds
from pipeline.asr.whisper_transcriber import load_whisper, transcribe
from pipeline.behaviour.dynamics_analyzer import compute_dynamics
from pipeline.behaviour.linguistic_profiler import profile_linguistics
from pipeline.diarization.pyannote_diarizer import diarize, load_pyannote
from pipeline.fusion.fusion_engine import fuse_all, update_profiles_emotions
from pipeline.intelligence.llm_summarizer import generate_intelligence, load_llama
from pipeline.nlp.intent_classifier import classify_intent, load_intent_classifier
from pipeline.nlp.keyword_extractor import extract_keywords_all, keywords_by_speaker
from pipeline.nlp.ner_extractor import destroy_spacy, extract_entities, load_spacy
from pipeline.nlp.text_emotion import classify_text_emotion, load_emotion_classifier
from pipeline.nlp.topic_modeler import model_topics
from pipeline.preprocessing.noise_reduction import reduce_noise
from pipeline.preprocessing.resampler import load_audio, resample_audio
from pipeline.preprocessing.vad import detect_speech, load_silero_vad
from pipeline.silence.silence_analyzer import analyze_silences, extract_silence_gaps, merge_asr_diarization
from storage.result_store import load_result, save_result

_peak_vram = 0.0


def _track_vram():
    global _peak_vram
    st = get_gpu_status()
    if st.get("cuda_available"):
        _peak_vram = max(_peak_vram, float(st.get("vram_used_gb", 0)))


def _set_stage(job_id: str, stage: str):
    update_job_fields(job_id, stage=stage)


def _speaker_diagnostics(
    source: str,
    speaker_segments: list[dict],
    utterances: list[dict],
) -> dict:
    speakers = sorted({u.get("speaker") or "SPEAKER_00" for u in utterances}) if utterances else ["SPEAKER_00"]
    confidences = [
        float(u.get("speaker_confidence", 0.0))
        for u in utterances
        if "speaker_confidence" in u
    ]
    avg_conf = round(sum(confidences) / len(confidences), 3) if confidences else 0.0
    low_conf = sum(1 for c in confidences if c < 0.45)
    return {
        "source": source,
        "speaker_count": len(speakers),
        "speakers": speakers,
        "segment_count": len(speaker_segments),
        "utterance_count": len(utterances),
        "avg_assignment_confidence": avg_conf,
        "low_confidence_utterance_count": low_conf,
        "needs_review": source != "pyannote" or low_conf > max(2, len(utterances) * 0.2),
    }


def _register_models_once():
    if getattr(_register_models_once, "_done", False):
        return
    settings = get_settings()

    def kill_cuda_model(m):
        try:
            del m
        except Exception:
            pass
        clear_gpu_memory()
        gc.collect()

    model_manager.register("whisper", load_whisper, kill_cuda_model)
    model_manager.register(
        "pyannote",
        lambda: load_pyannote(settings.hf_token),
        kill_cuda_model,
    )
    model_manager.register("speechbrain", load_speechbrain, kill_cuda_model)
    model_manager.register("emotion_text", load_emotion_classifier, kill_cuda_model)
    model_manager.register("bart_intent", load_intent_classifier, kill_cuda_model)
    model_manager.register("spacy", load_spacy, destroy_spacy)

    _register_models_once._done = True


async def run_pipeline_job(job_id: str, file_path: str) -> dict:
    global _peak_vram
    _peak_vram = 0.0
    _register_models_once()
    settings = get_settings()
    module_errors: list[str] = []
    t0 = time.time()
    gpu_used = torch.cuda.is_available()

    update_job_fields(job_id, status="processing", started_at=_utc(), gpu_used=1 if gpu_used else 0)

    filename = os.path.basename(file_path)

    # Stage 1 — preprocessing
    _set_stage(job_id, "preprocessing")
    audio_np, sr = load_audio(file_path)
    duration_seconds = float(len(audio_np) / max(sr, 1))
    update_job_fields(job_id, audio_duration_seconds=duration_seconds)
    audio_clean = reduce_noise(audio_np, sr)
    audio_16k, sr16 = resample_audio(audio_clean, sr, 16000)

    # Stage 2 — VAD
    _set_stage(job_id, "voice_detection")
    speech_segments = []
    try:
        vad_model, vad_utils = load_silero_vad()
        log_vram("vad loaded")
        speech_segments = detect_speech(vad_model, vad_utils, audio_16k, 16000)
        del vad_model
        clear_gpu_memory()
        gc.collect()
    except Exception as e:
        module_errors.append("vad")
        print(f"[vad] {e}")
        speech_segments = [{"start": 0.0, "end": duration_seconds}]

    silence_gaps = extract_silence_gaps(speech_segments, len(audio_16k) / 16000)

    # Stage 3 — ASR
    _set_stage(job_id, "transcribing")
    words: list[dict] = []
    try:
        with model_manager.use("whisper") as whisper_model:
            _track_vram()
            words = transcribe(whisper_model, audio_16k)
        model_manager.offload("whisper")
        clear_gpu_memory()
        gc.collect()
    except Exception as e:
        module_errors.append("whisper")
        print(f"[whisper] {e}")

    # Stage 4 — Diarization
    _set_stage(job_id, "identifying_speakers")
    speaker_segments: list[dict] = []
    diarization_source = "heuristic"
    if settings.hf_token:
        try:
            with model_manager.use("pyannote") as dpipe:
                _track_vram()
                speaker_segments = diarize(dpipe, audio_16k, 16000)
            diarization_source = "pyannote"
            model_manager.offload("pyannote")
            clear_gpu_memory()
            gc.collect()
        except Exception as e:
            module_errors.append("pyannote")
            print(f"[pyannote] {e}")
            speaker_segments = diarize(None, audio_16k, 16000)
            diarization_source = "heuristic"
    else:
        module_errors.append("pyannote_missing_token")
        speaker_segments = diarize(None, audio_16k, 16000)
        diarization_source = "heuristic"

    utterances = merge_asr_diarization(words, speaker_segments)
    if not utterances and words:
        utterances = merge_asr_diarization(words, [])
    if not utterances:
        utterances = [
            {
                "speaker": "SPEAKER_00",
                "start": 0.0,
                "end": max(0.5, float(duration_seconds) or 0.5),
                "text": "(No transcribed speech detected.)",
            }
        ]

    silence_pack = analyze_silences(utterances, silence_gaps)
    utterances = silence_pack["utterances"]
    silence_summary = silence_pack["silence_summary"]
    diarization_diagnostics = _speaker_diagnostics(diarization_source, speaker_segments, utterances)

    # Stage 5 — Text emotion
    _set_stage(job_id, "analyzing_emotions")
    text_emotions: list[dict] = []
    try:
        with model_manager.use("emotion_text") as emotion_clf:
            _track_vram()
            text_emotions = [classify_text_emotion(emotion_clf, u["text"]) for u in utterances]
        model_manager.offload("emotion_text")
        clear_gpu_memory()
        gc.collect()
    except Exception as e:
        module_errors.append("emotion_text")
        print(f"[emotion_text] {e}")
        text_emotions = [classify_text_emotion(None, u["text"]) for u in utterances]

    # Stage 6 — Intent
    _set_stage(job_id, "classifying_intents")
    intents: list[tuple[str, float]] = []
    try:
        with model_manager.use("bart_intent") as intent_clf:
            _track_vram()
            intents = [classify_intent(intent_clf, u["text"]) for u in utterances]
        model_manager.offload("bart_intent")
        clear_gpu_memory()
        gc.collect()
    except Exception as e:
        module_errors.append("bart_intent")
        print(f"[bart_intent] {e}")
        intents = [("small talk", 0.2)] * len(utterances)

    # Stage 7 — NER
    _set_stage(job_id, "extracting_entities")
    entities: list[list[dict]] = []
    try:
        with model_manager.use("spacy") as nlp:
            _track_vram()
            entities = [extract_entities(nlp, u["text"]) for u in utterances]
        model_manager.offload("spacy")
        clear_gpu_memory()
        gc.collect()
    except Exception as e:
        module_errors.append("spacy")
        print(f"[spacy] {e}")
        entities = [[] for _ in utterances]

    # Stage 8 — Keywords + topics
    _set_stage(job_id, "finding_topics")
    kw_map: dict[int, list[str]] = {}
    topics: list[dict] = []
    try:
        kw_map = extract_keywords_all(utterances)
        topics = model_topics([u["text"] for u in utterances])
        clear_gpu_memory()
        gc.collect()
    except Exception as e:
        module_errors.append("keywords_topics")
        print(f"[keywords_topics] {e}")

    # Stage 9 — Acoustic emotion + prosody
    _set_stage(job_id, "analyzing_voice")
    acoustic_emotions: list[dict] = []
    acoustic_features: list[dict] = []
    acoustic_timeline: list[dict] = []
    try:
        with model_manager.use("speechbrain") as sb_model:
            _track_vram()
            acoustic_emotions = classify_acoustic_segments(sb_model, audio_16k, utterances, 16000)
        model_manager.offload("speechbrain")
        clear_gpu_memory()
        gc.collect()
        acoustic_features, acoustic_timeline = extract_prosody(audio_16k, utterances, 16000)
    except Exception as e:
        module_errors.append("acoustic_emotion")
        print(f"[acoustic_emotion] {e}")
        acoustic_emotions = [{"dominant": "neutral", "score": 0.5}] * len(utterances)
        acoustic_features, acoustic_timeline = extract_prosody(audio_16k, utterances, 16000)

    # Stage 10 — Sounds (internally loads/unloads PANNs)
    _set_stage(job_id, "classifying_sounds")
    sound_events: list[dict] = []
    try:
        sound_events = classify_sounds(audio_16k, 16000)
        _track_vram()
    except Exception as e:
        module_errors.append("sound_classifier")
        print(f"[sound_classifier] {e}")

    # Stage 11 — silence summary already computed
    _set_stage(job_id, "analyzing_silence")

    # Stage 12 — Behaviour dynamics
    _set_stage(job_id, "profiling_behavior")
    dynamics = compute_dynamics(utterances)

    # Stage 13 — Fusion
    _set_stage(job_id, "fusing_signals")
    fused = fuse_all(
        utterances,
        text_emotions,
        acoustic_emotions,
        intents,
        entities,
        kw_map,
        acoustic_features,
    )

    update_profiles_emotions(dynamics, fused)

    # Stage 14 — LLM CPU
    _set_stage(job_id, "generating_insights")
    llama = None
    linguistic: dict[str, dict] = {}
    intelligence: dict[str, Any] = {}
    try:
        llama = load_llama()
        intelligence = generate_intelligence(llama, fused, dynamics)
        linguistic = profile_linguistics(llama, utterances)
    except Exception as e:
        module_errors.append("llm")
        print(f"[llm] {e}")
        intelligence = generate_intelligence(None, fused, dynamics)
        linguistic = {}
    finally:
        try:
            del llama
        except Exception:
            pass
        gc.collect()

    for sp, meta in linguistic.items():
        if sp in dynamics:
            dynamics[sp]["formality_score"] = float(meta.get("formality_score", dynamics[sp]["formality_score"]))
            dynamics[sp]["persuasion_tactics"] = meta.get("persuasion_tactics", [])
            dynamics[sp]["deception_signals"] = meta.get("deception_signals", [])

    # Stage 15 — Save
    _set_stage(job_id, "finalizing")
    keyword_scores = keywords_by_speaker(utterances, kw_map)
    speakers_sorted = sorted({u["speaker"] for u in utterances}) if utterances else ["SPEAKER_00"]

    result = {
        "job_id": job_id,
        "filename": filename,
        "duration_seconds": round(duration_seconds, 3),
        "processing_time_seconds": round(time.time() - t0, 3),
        "gpu_used": gpu_used,
        "speakers": speakers_sorted,
        "transcript": fused,
        "sound_events": sound_events,
        "speaker_profiles": dynamics,
        "diarization": diarization_diagnostics,
        "meeting_analysis": intelligence.get("meeting_analysis", {}),
        "intelligence": intelligence,
        "topics": topics,
        "keyword_scores_by_speaker": {k: [{"phrase": p, "score": s} for p, s in v] for k, v in keyword_scores.items()},
        "acoustic_timeline": acoustic_timeline,
        "silence_summary": silence_summary,
        "gpu_stats": {
            "device": get_gpu_status().get("gpu_name", "CPU"),
            "cuda_version": str(torch.version.cuda or ""),
            "peak_vram_gb": round(_peak_vram, 2),
            "total_processing_seconds": round(time.time() - t0, 3),
        },
        "module_errors": module_errors,
    }

    if module_errors:
        result["warning"] = "Some modules failed — see module_errors."

    path = save_result(job_id, result)
    update_job_fields(
        job_id,
        status="done",
        stage="done",
        completed_at=_utc(),
        processing_time_seconds=result["processing_time_seconds"],
        result_path=path,
    )
    return result


def run_pipeline_sync(job_id: str, file_path: str) -> dict:
    return asyncio.run(run_pipeline_job(job_id, file_path))


def _utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


async def load_existing(job_id: str) -> dict | None:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, load_result, job_id)
