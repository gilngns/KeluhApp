"""EchoMirror API — FastAPI.

Alur:
  POST   /api/sessions                    -> buat sesi anonim (tanpa login)
  POST   /api/sessions/{id}/consent       -> catat persetujuan; wajib sebelum mengirim audio
  POST   /api/sessions/{id}/analyze       -> upload audio; emosi suara + Whisper jalan paralel
  POST   /api/sessions/{id}/sahut         -> sahutan selagi merekam (sapaan atau curhat)
  POST   /api/sessions/{id}/text          -> curhat lewat tulisan (tanpa analisis suara)
  POST   /api/sessions/{id}/reframe       -> LLM lokal (Ollama) membedah distorsi kognitif
  GET    /api/sessions/{id}/voice         -> status "Pesan untukmu" (teks dikirim begitu suaranya siap)
  GET    /api/sessions/{id}/voice/audio   -> audio WAV pesan utuh (dari ElevenLabs, disimpan di RAM)
  GET    /api/sessions/{id}               -> ambil hasil lengkap (untuk ekspor)
  DELETE /api/sessions/{id}               -> Akhiri Sesi: hapus semua data dari RAM
"""
from __future__ import annotations

import asyncio
import contextlib
import gc
import logging
import threading
import time

from fastapi import FastAPI, File, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from . import audio as audio_io
from . import consent, distortions, reframe, sahut, scoring, voice
from .config import settings
from .emotion import emotion_model
from .safety import SUPPORT, crisis_signal
from .sessions import store
from .transcribe import transcriber
from .uploads import UploadGuard, keep_uploads_in_memory

keep_uploads_in_memory()  # sebelum permintaan pertama: unggahan audio tidak boleh pindah ke disk

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("echomirror")
MAX_TEXT_CHARS = 4000  # curhat tulisan; curhat 60 detik jauh di bawah ini

# VPS 2 core: satu analisis audio & satu panggilan LLM pada satu waktu, sisanya antre.
_audio_gate = asyncio.Semaphore(1)
_llm_gate = asyncio.Semaphore(1)
_sahut_gate = asyncio.Semaphore(1)  # sahutan tidak mengantre di belakang analisis rekaman penuh
_voice_tasks: set[asyncio.Task] = set()  # referensi kuat agar tugas latar tidak dibuang garbage collector


def _warmup() -> None:
    emotion_model.ready  # noqa: B018 - memicu load
    try:
        transcriber.warmup()
    except Exception as exc:  # pragma: no cover
        log.warning("Warmup Whisper gagal: %s", exc)
    try:
        sahut.penyalin.warmup()
    except Exception as exc:  # pragma: no cover
        log.warning("Warmup Whisper kecil gagal: %s", exc)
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
app.add_middleware(UploadGuard, gate=consent.problem)  # ditambahkan lebih dulu = berada di dalam CORS, agar 413/503 terbaca browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


@app.middleware("http")
async def no_store(request, call_next):
    """Hasil analisis & data sesi tidak boleh tersimpan di cache browser, proxy, maupun service worker."""
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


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
        "tts": voice.tts_ready(),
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
        "tts": {"model": f"ElevenLabs ({settings.elevenlabs_model})", "online": voice.tts_ready()},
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


class ConsentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str = Field(max_length=32)
    agree: StrictBool  # harus boolean true; "ya", "true", atau 1 ditolak


@app.post("/api/sessions/{sid}/consent")
def give_consent(sid: str, body: ConsentIn):
    return consent.record(_session(sid), body.version, body.agree)


class TextIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(max_length=MAX_TEXT_CHARS)


@app.post("/api/sessions/{sid}/text")
def submit_text(sid: str, body: TextIn):
    """Curhat lewat tulisan: tanpa audio, jadi tanpa analisis suara. Persetujuan tetap wajib."""
    s = consent.require(sid)
    text = body.text.strip()
    if not any(c.isalnum() for c in text):
        raise HTTPException(422, "Tulis dulu ceritamu, ya.")
    s.vocal = None
    return _store_transcript(s, {"text": text, "segments": [], "language": settings.whisper_language})


def _store_transcript(s, stt: dict) -> dict:
    s.transcript = stt
    s.crisis = crisis_signal(stt["text"])
    s.reframe = s.mirror = None
    return {"vocal": s.vocal, "transcript": s.transcript, "crisis": s.crisis,
            "support": SUPPORT if s.crisis else None}


@app.post("/api/sessions/{sid}/analyze")
async def analyze(sid: str, audio: UploadFile = File(...)):
    s = consent.require(sid)  # sudah dicegat UploadGuard sebelum audio dibaca; diperiksa lagi di sini
    data = await audio.read(settings.max_upload_bytes + 1)
    await audio.close()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Rekaman terlalu besar")

    async with _audio_gate:
        consent.require(sid)  # sesi bisa diakhiri selagi mengantre: jangan proses audionya
        try:
            y = await asyncio.to_thread(audio_io.decode_bytes, data)
        except audio_io.AudioTooLong as exc:
            raise HTTPException(422, str(exc)) from exc
        except audio_io.AudioError as exc:
            raise HTTPException(400, str(exc)) from exc
        finally:
            del data  # audio mentah langsung dilepas dari memori
        recorded = audio_io.duration(y)
        start, end = audio_io.voiced_bounds(y)
        offset = start / settings.sample_rate  # hening di awal: waktu grafik digeser agar cocok dengan rekaman asli
        y = audio_io.peak_normalize(y[start:end])
        dur = audio_io.duration(y)
        if dur < settings.min_seconds:
            raise HTTPException(422, f"Suara terlalu pendek ({dur:.1f} dtk). Coba bicara minimal {settings.min_seconds:.0f} detik.")
        if dur > settings.max_seconds:  # ditolak dengan pemberitahuan; tidak pernah dipotong diam-diam
            raise HTTPException(422, f"Rekaman terlalu panjang ({dur:.0f} dtk bicara). Batasnya "
                                     f"{settings.max_seconds:.0f} detik, jadi rekam ulang yang lebih singkat, ya.")

        # Dua analisis paralel: model emosi (CPU ringan) + Whisper
        vocal, stt = await asyncio.gather(asyncio.to_thread(emotion_model.analyze, y),
                                          asyncio.to_thread(transcriber.transcribe, y))
        del y

    if store.get(sid) is not s:  # diakhiri selagi diproses: hasilnya dibuang
        raise HTTPException(404, consent.NO_SESSION)

    # Semua waktu (grafik & segmen transkrip) dinyatakan relatif terhadap rekaman ASLI, bukan audio yang
    # sudah dipotong heningnya, supaya "detik ke-…" di layar cocok dengan yang dialami pengguna.
    s.vocal = {**vocal.to_dict(), "offset": round(offset, 2), "recorded": round(recorded, 2),
               "window": settings.segment_seconds}
    for seg in stt["segments"]:
        seg["start"] = round(seg["start"] + offset, 2)
        seg["end"] = round(seg["end"] + offset, 2)
    return _store_transcript(s, stt)


@app.post("/api/sessions/{sid}/sahut")
async def reply_while_talking(sid: str, audio: UploadFile = File(...)):
    """Sahutan selagi merekam: disapa, dipanggil, atau dicurhati. Rekaman penuhnya tetap dianalisis lewat /analyze."""
    s = consent.require(sid)
    data = await audio.read(settings.max_upload_bytes + 1)
    await audio.close()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Rekaman terlalu besar")
    kosong = {"text": "", "clip": None, "delay": 0, "crisis": False, "support": None}
    async with _sahut_gate:
        consent.require(sid)
        try:
            y = await asyncio.to_thread(audio_io.decode_bytes, data)
        except audio_io.AudioError as exc:
            raise HTTPException(400, str(exc)) from exc
        finally:
            del data
        if audio_io.duration(y) < 0.4:
            return kosong
        stt = await asyncio.to_thread(sahut.penyalin.transcribe, audio_io.peak_normalize(y), None, 1)
        del y
    ucapan = stt["text"]
    if not any(c.isalnum() for c in ucapan):
        return kosong
    if crisis_signal(ucapan):  # tidak disahut: browser langsung mengirim ceritanya dan menampilkan bantuan
        return {**kosong, "crisis": True, "support": SUPPORT}
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    jenis = sahut.aturan(ucapan)
    if jenis is None:
        async with _llm_gate:
            jenis = await asyncio.to_thread(sahut.kenali, ucapan)
    curhat = jenis in sahut.CURHAT
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    if jenis is None or (curhat and time.monotonic() - s.curhat_disahut < sahut.JARAK_CURHAT):
        return kosong
    klip, balasan = sahut.pilih(jenis, s.disahut.get(jenis, 0))
    s.disahut[jenis] = s.disahut.get(jenis, 0) + 1
    if curhat:
        s.curhat_disahut = time.monotonic()
    return {**kosong, "text": balasan, "clip": klip, "delay": sahut.TUNDA_CURHAT if curhat else 0}


@app.post("/api/sessions/{sid}/reframe")
async def run_reframe(sid: str):
    s = _session(sid)
    if s.transcript is None:
        raise HTTPException(409, "Ceritakan dulu, lewat suara atau tulisan")
    async with _llm_gate:
        if store.get(sid) is not s:  # diakhiri selagi mengantre
            raise HTTPException(404, consent.NO_SESSION)
        result = await asyncio.to_thread(reframe.analyze, s.transcript["text"])
    if store.get(sid) is not s:  # diakhiri selagi diproses: hasilnya dibuang, pesan suara tidak dibuat
        raise HTTPException(404, consent.NO_SESSION)
    s.reframe = result
    if s.vocal:
        s.mirror = scoring.mirror(s.vocal["stress"], result["text_negativity"], result.get("spend_shield"))
    else:
        s.mirror = scoring.text_mirror(result["text_negativity"], result.get("spend_shield"))
    s.crisis = s.crisis or result["risk"]
    _start_voice(s)
    return {"reframe": s.reframe, "mirror": s.mirror, "crisis": s.crisis,
            "support": SUPPORT if s.crisis else None}


# ------------------------------------------------------------------------------------------- pesan untukmu
def _start_voice(s) -> None:
    if s.voice:
        s.voice.get("audio", []).clear()
    if s.crisis:
        # Saat ada sinyal krisis, yang tampil hanya kartu dukungan profesional (tanpa pesan suara)
        s.voice = {"status": "off", "sentences": [], "total": 0, "audio": []}
        return
    s.voice = {"status": "writing", "sentences": [], "total": 0, "audio": []}
    task = asyncio.create_task(_prepare_voice(s, s.voice, s.transcript["text"], s.reframe))
    _voice_tasks.add(task)
    task.add_done_callback(_voice_tasks.discard)


async def _prepare_voice(s, v: dict, transcript: str, result: dict) -> None:
    """Susun pesan lalu suarakan. Teks & suara diberikan ke browser BERSAMAAN, sebagai satu audio utuh.
    Berhenti bila sesi dihapus/diulang (s.voice berganti)."""
    try:
        tts_ok = await asyncio.to_thread(voice.tts_ready)
        kalimat = voice.compose(transcript, result)  # tanpa model bahasa kedua: seketika
        if s.voice is not v:
            return
        if not kalimat:
            v["status"] = "failed"
            return
        v["sentences"] = [{"emosi": k["emosi"], "text": voice.display_text(k["teks"])} for k in kalimat]
        v["total"] = len(kalimat)
        if not tts_ok:
            v["status"] = "text_only"
            return
        v["status"] = "speaking"
        if voice.satu_panggilan():
            wav = await asyncio.to_thread(voice.tts_pesan, kalimat)
            if s.voice is v:
                v["audio"], v["done"], v["status"] = [wav], len(kalimat), "ready"
            return
        parts = []
        for k in kalimat:
            wav = await asyncio.to_thread(voice.tts_speak, k)
            if s.voice is not v:
                return
            parts.append(wav)
            v["done"] = len(parts)
        v["audio"] = [voice.join_wav(parts)]
        parts.clear()
        v["status"] = "ready"
    except Exception as exc:  # layanan suara mati di tengah jalan, dll. Pesan tetap ada sebagai teks.
        log.warning("Pesan suara berhenti: %s %s", type(exc).__name__, getattr(exc, "code", ""))  # kode HTTP, tanpa isi
        if s.voice is v:
            v["status"] = "text_only" if v["sentences"] else "failed"


@app.get("/api/sessions/{sid}/voice")
def get_voice(sid: str):
    """Teks pesan dikirim begitu tersusun; suaranya menyusul (status "speaking" → "ready")."""
    v = _session(sid).voice
    if v is None:
        return {"status": "none", "sentences": [], "ready": 0, "total": 0}
    show = v["status"] in ("speaking", "ready", "text_only")
    return {"status": v["status"], "sentences": v["sentences"] if show else [], "ready": v.get("done", 0),
            "total": v["total"]}


@app.get("/api/sessions/{sid}/voice/audio")
def get_voice_audio(sid: str):
    v = _session(sid).voice
    if v is None or v["status"] != "ready" or not v["audio"]:
        raise HTTPException(404, "Pesan suara belum siap")
    return Response(v["audio"][0], media_type="audio/wav")


@app.get("/api/sessions/{sid}")
def get_session(sid: str):
    return _session(sid).public()


@app.delete("/api/sessions/{sid}")
def end_session(sid: str):
    deleted = store.delete(sid)
    gc.collect()
    return {"deleted": deleted}
