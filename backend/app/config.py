"""Konfigurasi runtime EchoMirror (dibaca dari environment variable)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    # Audio
    sample_rate: int = 16_000
    max_upload_bytes: int = int(_env("ECHO_MAX_UPLOAD_BYTES", str(8 * 1024 * 1024)))
    min_seconds: float = float(_env("ECHO_MIN_SECONDS", "3"))
    max_seconds: float = float(_env("ECHO_MAX_SECONDS", "90"))
    # Batas durasi unggahan (ditolak bila lebih): file kecil berbitrate rendah bisa mekar jadi ratusan MB di RAM
    max_decode_seconds: float = float(_env("ECHO_MAX_DECODE_SECONDS", "180"))
    # Jumlah unggahan audio yang boleh diterima/mengantre bersamaan (tiap unggahan menahan RAM)
    max_pending_uploads: int = int(_env("ECHO_MAX_PENDING_UPLOADS", "6"))

    # Model emosi suara (hasil ml/train_emotion.py)
    emotion_model_path: Path = Path(_env("ECHO_EMOTION_MODEL", str(BASE_DIR / "models" / "emotion.joblib")))
    segment_seconds: float = float(_env("ECHO_SEGMENT_SECONDS", "3.0"))

    # Whisper
    whisper_model: str = _env("ECHO_WHISPER_MODEL", "small")
    whisper_compute_type: str = _env("ECHO_WHISPER_COMPUTE", "int8")
    whisper_threads: int = int(_env("ECHO_WHISPER_THREADS", "2"))
    whisper_language: str = _env("ECHO_WHISPER_LANG", "id")
    whisper_beam: int = int(_env("ECHO_WHISPER_BEAM", "2"))
    whisper_vad_threshold: float = float(_env("ECHO_WHISPER_VAD_THRESHOLD", "0.5"))  # Silero bawaan
    whisper_prompt: str = _env("ECHO_WHISPER_PROMPT", "gaul")  # gaul | lisan (pertahankan filler "eee", "hmm")

    # Sahutan kilat selagi bercerita (app/sahut.py): salin potongan pendek dengan model kecil, suara model cepat
    whisper_quick_model: str = _env("ECHO_WHISPER_QUICK_MODEL", "large-v3-turbo")  # di GPU ±0,45 dtk per giliran
    whisper_quick_cpu_model: str = _env("ECHO_WHISPER_QUICK_CPU_MODEL", "small")  # tanpa GPU: turbo terlalu lambat (±8 dtk)
    chat_model: str = _env("ECHO_CHAT_MODEL", "gemma3:4b")  # model Ollama yang menjawab di obrolan
    sahut_timeout: float = float(_env("ECHO_SAHUT_TIMEOUT", "25"))  # batas jawaban model obrolan (termasuk memuatnya)
    # eleven_v3 = ekspresif; eleven_flash_v2_5 = lebih cepat (±0,5 dtk, bukan ±3) dan setengah kredit, tetapi datar
    sahut_tts_model: str = _env("ECHO_SAHUT_TTS_MODEL", "eleven_v3")
    whisper_quick_device: str = _env("ECHO_WHISPER_QUICK_DEVICE", "auto")  # auto (GPU bila bisa) | cpu | cuda

    # Transkripsi di Groq (Whisper yang sama, di GPU mereka). auto = Groq bila GROQ_API_KEY ada, selain itu lokal.
    # Whisper lokal tetap dimuat sebagai cadangan: dipakai bila Groq gagal, lambat, atau kuota per menitnya habis.
    stt_provider: str = _env("ECHO_STT_PROVIDER", "auto").strip().lower()  # auto | groq | lokal
    groq_api_key: str = _env("GROQ_API_KEY", "")
    groq_stt_model: str = _env("ECHO_GROQ_STT_MODEL", "whisper-large-v3-turbo")
    groq_stt_rpm: int = int(_env("ECHO_GROQ_STT_RPM", "18"))  # paket gratis 20/menit; sisakan sedikit
    groq_timeout: float = float(_env("ECHO_GROQ_TIMEOUT", "8"))

    # Model bahasa di cloud (endpoint ala-OpenAI, mis. Sumopod: https://ai.sumopod.com/v1, atau gateway lain).
    # Dipakai untuk jawaban obrolan DAN kartu hasil bila ECHO_CLOUD_KEY diisi; bila gagal/kuota habis -> jatuh ke Ollama lokal.
    # PRIVASI: saat aktif, isi cerita (transkrip & tulisan) dikirim ke layanan ini (pihak ketiga). Teks persetujuan
    # dan halaman Tentang WAJIB menyebut ini (lihat ruang/api.js CONSENT_VERSION & app/consent.py). Kunci diisi di .env, tidak di-commit.
    llm_provider: str = _env("ECHO_LLM_PROVIDER", "auto").strip().lower()  # auto (cloud bila ada key) | awan | lokal
    cloud_url: str = _env("ECHO_CLOUD_URL", "").rstrip("/")  # mis. https://ai.sumopod.com/v1
    cloud_key: str = _env("ECHO_CLOUD_KEY", "")
    cloud_model: str = _env("ECHO_CLOUD_MODEL", "")  # model obrolan di cloud (nama persis dari penyedia)
    cloud_card_model: str = _env("ECHO_CLOUD_CARD_MODEL", "")  # model kartu; kosong = sama dengan cloud_model
    cloud_timeout: float = float(_env("ECHO_CLOUD_TIMEOUT", "30"))

    # Ollama
    ollama_url: str = _env("ECHO_OLLAMA_URL", "http://127.0.0.1:11434")
    ollama_model: str = _env("ECHO_OLLAMA_MODEL", "qwen2.5:3b")
    ollama_timeout: float = float(_env("ECHO_OLLAMA_TIMEOUT", "120"))
    ollama_num_predict: int = int(_env("ECHO_OLLAMA_NUM_PREDICT", "500"))
    ollama_num_ctx: int = int(_env("ECHO_OLLAMA_NUM_CTX", "4096"))
    ollama_keep_alive: str = _env("ECHO_OLLAMA_KEEP_ALIVE", "30m")

    # Suara "Pesan untukmu": "elevenlabs" (butuh API key + voice ID) atau "off" (pesan tampil sebagai teks saja).
    tts_provider: str = _env("ECHO_TTS_PROVIDER", "elevenlabs").strip().lower()
    elevenlabs_api_key: str = _env("ELEVENLABS_API_KEY", "")
    elevenlabs_voice_id: str = _env("ELEVENLABS_VOICE_ID", "")
    elevenlabs_model: str = _env("ELEVENLABS_MODEL", "eleven_v3")
    tts_timeout: float = float(_env("ECHO_TTS_TIMEOUT", "20"))  # detik per kalimat

    # Sesi
    session_ttl_seconds: int = int(_env("ECHO_SESSION_TTL", "1800"))
    # 120, bukan 50: saat penuh sesi tertua ditendang (sessions.py), jadi batas terlalu kecil bikin pengguna yang
    # sedang jeda mudah tergusur oleh lonjakan/penyalahgunaan pembuatan sesi. 120 masih jauh di bawah MemoryMax VPS.
    max_sessions: int = int(_env("ECHO_MAX_SESSIONS", "120"))

    # Swagger/OpenAPI (/api/docs, /api/openapi.json): berguna saat development, tapi di produksi hanya membocorkan
    # seluruh permukaan API. Default mati; nyalakan dengan ECHO_DOCS=1 saat perlu.
    enable_docs: bool = _env("ECHO_DOCS", "").strip() in ("1", "true", "yes")

    # CORS (untuk development; di produksi frontend & API satu domain via Nginx)
    cors_origins: tuple[str, ...] = tuple(
        o.strip() for o in _env("ECHO_CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()
    )


settings = Settings()
