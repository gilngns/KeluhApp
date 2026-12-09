from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    sample_rate: int = 16_000
    max_upload_bytes: int = int(_env("ECHO_MAX_UPLOAD_BYTES", str(8 * 1024 * 1024)))
    min_seconds: float = float(_env("ECHO_MIN_SECONDS", "3"))
    max_seconds: float = float(_env("ECHO_MAX_SECONDS", "90"))
    max_decode_seconds: float = float(_env("ECHO_MAX_DECODE_SECONDS", "180"))
    max_pending_uploads: int = int(_env("ECHO_MAX_PENDING_UPLOADS", "6"))

    emotion_model_path: Path = Path(_env("ECHO_EMOTION_MODEL", str(BASE_DIR / "models" / "emotion.joblib")))
    segment_seconds: float = float(_env("ECHO_SEGMENT_SECONDS", "3.0"))

    whisper_model: str = _env("ECHO_WHISPER_MODEL", "small")
    whisper_compute_type: str = _env("ECHO_WHISPER_COMPUTE", "int8")
    whisper_threads: int = int(_env("ECHO_WHISPER_THREADS", "2"))
    whisper_language: str = _env("ECHO_WHISPER_LANG", "id")
    whisper_beam: int = int(_env("ECHO_WHISPER_BEAM", "2"))
    whisper_vad_threshold: float = float(_env("ECHO_WHISPER_VAD_THRESHOLD", "0.5"))
    whisper_prompt: str = _env("ECHO_WHISPER_PROMPT", "gaul")

    whisper_quick_model: str = _env("ECHO_WHISPER_QUICK_MODEL", "large-v3-turbo")
    whisper_quick_cpu_model: str = _env("ECHO_WHISPER_QUICK_CPU_MODEL", "small")
    chat_model: str = _env("ECHO_CHAT_MODEL", "gemma3:4b")
    reply_timeout: float = float(_env("ECHO_SAHUT_TIMEOUT", "25"))
    reply_tts_model: str = _env("ECHO_SAHUT_TTS_MODEL", "eleven_v3")
    whisper_quick_device: str = _env("ECHO_WHISPER_QUICK_DEVICE", "auto")

    stt_provider: str = _env("ECHO_STT_PROVIDER", "auto").strip().lower()
    groq_api_key: str = _env("GROQ_API_KEY", "")
    groq_stt_model: str = _env("ECHO_GROQ_STT_MODEL", "whisper-large-v3-turbo")
    groq_stt_rpm: int = int(_env("ECHO_GROQ_STT_RPM", "18"))
    groq_timeout: float = float(_env("ECHO_GROQ_TIMEOUT", "8"))

    llm_provider: str = _env("ECHO_LLM_PROVIDER", "auto").strip().lower()
    cloud_url: str = _env("ECHO_CLOUD_URL", "").rstrip("/")
    cloud_key: str = _env("ECHO_CLOUD_KEY", "")
    cloud_model: str = _env("ECHO_CLOUD_MODEL", "")
    cloud_card_model: str = _env("ECHO_CLOUD_CARD_MODEL", "")
    cloud_timeout: float = float(_env("ECHO_CLOUD_TIMEOUT", "30"))
    llm_concurrency: int = int(_env("ECHO_LLM_CONCURRENCY", "4"))

    ollama_url: str = _env("ECHO_OLLAMA_URL", "http://127.0.0.1:11434")
    ollama_model: str = _env("ECHO_OLLAMA_MODEL", "qwen2.5:3b")
    ollama_timeout: float = float(_env("ECHO_OLLAMA_TIMEOUT", "120"))
    ollama_num_predict: int = int(_env("ECHO_OLLAMA_NUM_PREDICT", "500"))
    ollama_num_ctx: int = int(_env("ECHO_OLLAMA_NUM_CTX", "4096"))
    ollama_keep_alive: str = _env("ECHO_OLLAMA_KEEP_ALIVE", "30m")

    tts_provider: str = _env("ECHO_TTS_PROVIDER", "elevenlabs").strip().lower()
    elevenlabs_api_key: str = _env("ELEVENLABS_API_KEY", "")
    elevenlabs_voice_id: str = _env("ELEVENLABS_VOICE_ID", "")
    elevenlabs_model: str = _env("ELEVENLABS_MODEL", "eleven_v3")
    tts_timeout: float = float(_env("ECHO_TTS_TIMEOUT", "20"))

    session_ttl_seconds: int = int(_env("ECHO_SESSION_TTL", "1800"))
    max_sessions: int = int(_env("ECHO_MAX_SESSIONS", "120"))

    enable_docs: bool = _env("ECHO_DOCS", "").strip() in ("1", "true", "yes")

    cors_origins: tuple[str, ...] = tuple(
        o.strip() for o in _env("ECHO_CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()
    )


settings = Settings()
