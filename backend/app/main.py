"""EchoMirror API — FastAPI.

Alur:
  POST   /api/sessions                    -> buat sesi anonim (tanpa login)
  POST   /api/sessions/{id}/analyze       -> upload audio; emosi suara + Whisper jalan paralel
  POST   /api/sessions/{id}/reframe       -> LLM lokal (Ollama) membedah distorsi kognitif
  GET    /api/sessions/{id}               -> ambil hasil lengkap (untuk ekspor)
  DELETE /api/sessions/{id}               -> Akhiri Sesi: hapus semua data dari RAM
"""
from __future__ import annotations

import asyncio
import contextlib
import gc
import logging
import threading

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from . import audio as audio_io
from . import distortions, reframe, scoring
from .config import settings
from .emotion import emotion_model
from .safety import SUPPORT, crisis_signal
from .sessions import store
from .transcribe import transcriber

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("echomirror")

# VPS 2 core: satu analisis audio & satu panggilan LLM pada satu waktu, sisanya antre.
_audio_gate = asyncio.Semaphore(1)
_llm_gate = asyncio.Semaphore(1)


def _warmup() -> None:
    emotion_model.ready  # noqa: B018 - memicu load
    try:
        transcriber.warmup()
    except Exception as exc:  # pragma: no cover
        log.warning("Warmup Whisper gagal: %s", exc)
    reframe.warmup()


async def _janitor() -> None:
    while True:
        await asyncio.sleep(60)
        n = store.sweep()
        if n:
            gc.collect()
            log.info("Sesi kedaluwarsa dihapus: %d", n)


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    threading.Thread(target=_warmup, daemon=True).start()
    task = asyncio.create_task(_janitor())
    yield
    task.cancel()


app = FastAPI(title="EchoMirror API", version="1.0.0", lifespan=lifespan,
              docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


def _session(sid: str):
    s = store.get(sid)
    if s is None:
        raise HTTPException(404, "Sesi tidak ditemukan atau sudah berakhir")
    return s


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "ollama": reframe.ollama_health(),
        "ollama_model": settings.ollama_model,
        "whisper_model": settings.whisper_model,
        "emotion": emotion_model.info(),
        "active_sessions": len(store),
    }


@app.get("/api/about")
def about():
    """Informasi transparansi untuk halaman 'Tentang model'."""
    from . import features

    return {
        "emotion": emotion_model.info(),
        "features": {"count": features.N_FEATURES, "version": features.FEATURE_VERSION},
        "whisper": {"model": settings.whisper_model, "compute": settings.whisper_compute_type},
        "llm": {"model": settings.ollama_model, "online": reframe.ollama_health()},
        "session_ttl_minutes": settings.session_ttl_seconds // 60,
        "distortions": catalog(),
    }


@app.get("/api/distortions")
def catalog():
    return [{"id": d.id, "name": d.name, "short": d.short, "question": d.question} for d in distortions.CATALOG]


@app.get("/api/support")
def support():
    return SUPPORT


@app.post("/api/sessions", status_code=201)
def create_session():
    s = store.create()
    return {"session_id": s.id, "ttl": settings.session_ttl_seconds}


@app.post("/api/sessions/{sid}/analyze")
async def analyze(sid: str, audio: UploadFile = File(...)):
    s = _session(sid)
    data = await audio.read(settings.max_upload_bytes + 1)
    await audio.close()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Rekaman terlalu besar")

    async with _audio_gate:
        try:
            y = await asyncio.to_thread(audio_io.decode_bytes, data)
        except audio_io.AudioError as exc:
            raise HTTPException(400, str(exc)) from exc
        finally:
            del data  # audio mentah langsung dilepas dari memori
        y = audio_io.peak_normalize(audio_io.trim_silence(y))
        dur = audio_io.duration(y)
        if dur < settings.min_seconds:
            raise HTTPException(422, f"Suara terlalu pendek ({dur:.1f} dtk). Coba bicara minimal {settings.min_seconds:.0f} detik.")
        if dur > settings.max_seconds:
            y = y[: int(settings.max_seconds * settings.sample_rate)]

        # Dua analisis paralel: model emosi (CPU ringan) + Whisper
        vocal_task = asyncio.to_thread(emotion_model.analyze, y)
        stt_task = asyncio.to_thread(transcriber.transcribe, y)
        vocal, stt = await asyncio.gather(vocal_task, stt_task)
        del y

    s.vocal = vocal.to_dict()
    s.transcript = stt
    s.crisis = crisis_signal(stt["text"])
    s.reframe = s.mirror = None
    return {"vocal": s.vocal, "transcript": s.transcript, "crisis": s.crisis,
            "support": SUPPORT if s.crisis else None}


@app.post("/api/sessions/{sid}/reframe")
async def run_reframe(sid: str):
    s = _session(sid)
    if s.transcript is None or s.vocal is None:
        raise HTTPException(409, "Rekam dan analisis suara dulu")
    async with _llm_gate:
        result = await asyncio.to_thread(reframe.analyze, s.transcript["text"])
    s.reframe = result
    s.mirror = scoring.mirror(s.vocal["stress"], result["text_negativity"])
    s.crisis = s.crisis or result["risk"]
    return {"reframe": s.reframe, "mirror": s.mirror, "crisis": s.crisis,
            "support": SUPPORT if s.crisis else None}


@app.get("/api/sessions/{sid}")
def get_session(sid: str):
    return _session(sid).public()


@app.delete("/api/sessions/{sid}")
def end_session(sid: str):
    deleted = store.delete(sid)
    gc.collect()
    return {"deleted": deleted}
