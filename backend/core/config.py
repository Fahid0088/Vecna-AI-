from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    hf_token: str = ""
    upload_dir: str = "uploads"
    results_dir: str = "results"
    models_cache_dir: str = "models_cache"
    database_path: str = "vecna.db"
    llama_model_path: str = "models_cache/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf"
    panns_weights_path: str = "models_cache/panns_cnn14.pth"
    cors_origins: str = "http://localhost:3000"
    whisper_model_size: str = "small"
    whisper_beam_size: int = 5
    whisper_condition_on_previous_text: bool = False
    whisper_vad_filter: bool = True
    whisper_vad_min_silence_ms: int = 250
    diarization_min_speakers: int = 1
    diarization_max_speakers: int = 6
    diarization_min_segment_seconds: float = 0.8
    diarization_merge_gap_seconds: float = 0.25
    diarization_assignment_collar_seconds: float = 0.35
    utterance_max_gap_seconds: float = 0.8
    utterance_max_duration_seconds: float = 18.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
