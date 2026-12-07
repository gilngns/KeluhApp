"""EchoMirror API — FastAPI.

Alur:
  POST   /api/sessions                    -> buat sesi anonim (tanpa login)
  POST   /api/sessions/{id}/consent       -> catat persetujuan; wajib sebelum mengirim audio
  POST   /api/sessions/{id}/analyze       -> upload audio; emosi suara + Whisper jalan paralel
  POST   /api/sessions/{id}/sahut         -> satu giliran obrolan: disalin lalu dibalas Nuvo
  POST   /api/sessions/{id}/selesai       -> akhiri obrolan: analisis seluruh ceritanya
  POST   /api/sessions/{id}/text          -> curhat lewat tulisan (tanpa analisis suara)
  POST   /api/sessions/{id}/reframe       -> LLM lokal (Ollama) membedah distorsi kognitif
  GET    /api/sessions/{id}/voice         -> status "Pesan untukmu" (teks dikirim begitu suaranya siap)
  POST   /api/sessions/{id}/ingat         -> ringkasan cerita terakhir dari perangkat, ditanyakan kabarnya sekali
  POST   /api/sessions/{id}/sahut/cicil   -> salin ucapan selagi pengguna bicara; siapkan jawaban saat jeda
  POST   /api/sessions/{id}/sahut/pakai   -> pakai jawaban yang sudah disiapkan
  GET    /api/sessions/{id}/sahut/suara   -> suara jawaban Nuvo, dialirkan selagi dibuat
  GET    /api/sessions/{id}/voice/audio   -> audio WAV pesan utuh (dari ElevenLabs, disimpan di RAM)
  GET    /api/sessions/{id}               -> ambil hasil lengkap (untuk ekspor)
  DELETE /api/sessions/{id}               -> Akhiri Sesi: hapus semua data dari RAM
"""
from __future__ import annotations

import asyncio
import contextlib
import gc
import itertools
import logging
import threading

import numpy as np
from fastapi import FastAPI, File, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool

from . import audio as audio_io
from . import consent, distortions, llm, luar_curhat, reframe, safety, sahut, scoring, voice
from .config import settings
from .emotion import emotion_model
from .safety import SUPPORT, crisis_signal
from .sessions import store
from .transcribe import keterangan as stt_keterangan, pakai_awan, transcriber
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
    sahut.panaskan()  # terakhir: obrolan suara yang paling sering dipakai pertama


async def _janitor() -> None:
    while True:
        await asyncio.sleep(60)
        n = store.sweep()
        if n:
            gc.collect()
            log.info("Sesi kedaluwarsa dihapus: %d", n)


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    log.info("Transkripsi: %s", stt_keterangan())
    threading.Thread(target=_warmup, daemon=True).start()
    task = asyncio.create_task(_janitor())
    yield
    task.cancel()


app = FastAPI(title="Keluh API", version="1.0.0", lifespan=lifespan,
              docs_url="/api/docs" if settings.enable_docs else None,
              openapi_url="/api/openapi.json" if settings.enable_docs else None, redoc_url=None)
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
    awan = llm.awan_aktif()
    return {
        "ok": True,
        "llm_provider": "awan" if awan else "lokal",
        "chat_model": settings.cloud_model if awan else settings.chat_model,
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
        "whisper": {"model": settings.whisper_model, "compute": settings.whisper_compute_type,
                    "cloud": f"Groq ({settings.groq_stt_model})" if pakai_awan() else None},
        "llm": ({"model": settings.cloud_model, "cloud": True, "fallback": settings.ollama_model}
                if llm.awan_aktif() else {"model": settings.ollama_model, "online": reframe.ollama_health()}),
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


class IngatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=240)
    kapan: Literal["tadi", "kemarin", "dua hari lalu", "tiga hari lalu"]


@app.post("/api/sessions/{sid}/ingat")
def remember(sid: str, body: IngatIn):
    """Ringkasan satu kalimat cerita terakhir, dari riwayat di perangkat pengguna: Nuvo menanyakan kabarnya sekali."""
    s = consent.require(sid)
    teks = " ".join(body.text.split())
    s.ingatan, s.ingatan_dipakai = ((teks, body.kapan), False) if any(c.isalpha() for c in teks) else (None, False)
    return {"ok": s.ingatan is not None}


class TextIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(max_length=MAX_TEXT_CHARS)
    sudah_diajak: bool = False  # Nuvo sudah sekali meminta cerita lebih lengkap; tulisan pendek kini dianalisis


@app.post("/api/sessions/{sid}/text")
def submit_text(sid: str, body: TextIn):
    """Curhat lewat tulisan: tanpa audio, jadi tanpa analisis suara. Persetujuan tetap wajib."""
    s = consent.require(sid)
    text = body.text.strip()
    if not any(c.isalnum() for c in text):
        raise HTTPException(422, "Tulis dulu ceritamu, ya.")
    if luar_curhat.bukan_curhat(text):
        # "bisa bikinin landing page?": bukan cerita, jadi tidak dianalisis model dan tidak dibuatkan kartu
        return {"vocal": None, "transcript": None, "crisis": False, "support": None,
                "luar_curhat": True, "balasan": luar_curhat.BALASAN}
    if (luar_curhat.jumlah_kata(text) < luar_curhat.MIN_KATA and not body.sudah_diajak
            and not crisis_signal(text)):
        # "capek" saja belum cukup untuk dibaca: minta cerita sedikit lagi, sekali
        return {"vocal": None, "transcript": None, "crisis": False, "support": None,
                "pendek": True, "balasan": luar_curhat.AJAK}
    s.vocal = None
    s.tanpa_suara = True  # orang yang mengetik biasanya sedang tidak bisa bersuara; hemat kredit ElevenLabs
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


async def _salin_giliran(sid: str, audio: UploadFile, ukur_diam: bool = False,
                         salin: bool = True) -> tuple[dict, np.ndarray | None]:
    """Satu potongan obrolan -> (hasil salinan, audionya yang sudah dipotong hening). Audio None bila tak ada ucapan.
    salin=False: potongan di tengah bicara hanya perlu diukur diamnya; disalin hanya bila ternyata sudah jeda
    (teksnya baru dibutuhkan untuk menyiapkan jawaban). Hemat GPU, dan hemat jatah Groq per menit."""
    data = await audio.read(settings.max_upload_bytes + 1)
    await audio.close()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Rekaman terlalu besar")
    async with _sahut_gate:
        consent.require(sid)
        try:
            y = await asyncio.to_thread(audio_io.decode_bytes, data)
        except audio_io.AudioTooLong as exc:
            raise HTTPException(422, str(exc)) from exc
        except audio_io.AudioError as exc:
            raise HTTPException(400, str(exc)) from exc
        finally:
            del data
        if audio_io.duration(y) < 0.4:
            return {"text": "", "segments": []}, None
        diam = await asyncio.to_thread(sahut.detik_diam, audio_io.peak_normalize(y)) if ukur_diam else 0.0
        start, end = audio_io.voiced_bounds(y)
        y = y[start:end]
        if not salin and diam < sahut.DIAM_DRAF:
            return {"text": "", "segments": [], "diam": diam}, y
        stt = await asyncio.to_thread(sahut.penyalin.transcribe, audio_io.peak_normalize(y))
    stt = {**stt, "diam": diam}
    if not any(c.isalnum() for c in stt["text"]):
        return {"text": "", "segments": []}, None
    return stt, y


def _giliran(stt: dict, y: np.ndarray) -> tuple[str, list, np.ndarray]:
    # int16: setengah RAM dibanding float32
    return stt["text"].strip(), stt["segments"], (np.clip(y, -1, 1) * 32767).astype(np.int16)


def _kosong() -> dict:
    return {"user": "", "text": "", "clips": [], "voice": False, "done": False, "crisis": False, "support": None}


async def _rencanakan(s, stt: dict, y: np.ndarray, masih_perlu=None) -> dict:
    """Putuskan balasan untuk satu ucapan TANPA mengubah sesi, agar bisa disiapkan sebelum giliran benar-benar selesai."""
    ucapan = stt["text"].strip()
    r = {"ucapan": ucapan, "krisis": crisis_signal(ucapan), "jenis": None, "cerita": True, "penuh": False, "teks": None}
    if r["krisis"]:  # tidak dibalas: browser mengakhiri obrolan dan menampilkan bantuan
        return r
    jenis = sahut.aturan(ucapan)
    if jenis == "izin" and s.giliran:
        jenis = None  # di tengah cerita, "aku mau cerita soal ..." adalah bagian ceritanya
    r["jenis"], r["cerita"] = jenis, jenis not in sahut.LANGSUNG  # sapaan dan sejenisnya bukan cerita: tidak ikut dianalisis
    if r["cerita"]:
        r["penuh"] = sum(len(g[2]) for g in s.giliran) + len(y) >= sahut.MAKS_DETIK_OBROLAN * settings.sample_rate
    # sapaan pertama biasanya rekaman; bila ada cerita kemarin, Nuvo menanyakan kabarnya (sekali, hanya bila disapa)
    if s.ingatan and not s.ingatan_dipakai and not s.obrolan and jenis in ("sapa", "panggil"):
        r["teks"], r["ingat"] = sahut.sapa_ingat(*s.ingatan), True
        return r
    if not (r["penuh"] or jenis == "selesai" or jenis in sahut.DIREKAM):
        async with _llm_gate:
            if store.get(s.id) is not s:
                raise HTTPException(404, consent.NO_SESSION)
            if masih_perlu is None or masih_perlu():
                r["teks"] = await asyncio.to_thread(sahut.jawab, ucapan, list(s.obrolan))
    return r


def _terapkan(s, stt: dict, y: np.ndarray, r: dict) -> dict:
    """Giliran ini sah: simpan ceritanya di RAM dan kembalikan balasan Nuvo."""
    if store.get(s.id) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    s.draf = None
    ucapan = r["ucapan"]
    if r["krisis"]:
        s.giliran.append(_giliran(stt, y))
        _siapkan_kartu()
        return {**_kosong(), "user": ucapan, "done": True, "crisis": True, "support": SUPPORT}
    if r["cerita"]:
        s.giliran.append(_giliran(stt, y))
    teks = r["teks"]
    s.ingatan_dipakai = True  # hanya giliran pertama yang boleh menanyakan cerita terakhir
    if teks:
        s.obrolan.append((ucapan, teks))
        # teksnya dikirim sekarang juga; suaranya diambil browser lewat /sahut/suara dan diputar selagi dibuat
        s.belum_disuarakan = (teks, ucapan) if voice.tts_ready() else None
        return {**_kosong(), "user": ucapan, "text": teks, "voice": s.belum_disuarakan is not None}
    clips, teks = sahut.baku("selesai" if r["penuh"] else r["jenis"], s.terpakai)
    s.obrolan.append((ucapan, teks))
    selesai = r["penuh"] or r["jenis"] == "selesai"
    if selesai:
        _siapkan_kartu()
    return {**_kosong(), "user": ucapan, "text": teks, "clips": clips, "done": selesai}


def _siapkan_kartu() -> None:
    """Obrolan selesai: muat model kartu (qwen) sekarang, selagi penutup diputar dan cerita dirangkum. GPU kecil hanya
    menahan satu model, dan memuat ulang ±5 dtk; tanpa ini waktu itu baru terpakai saat kartu diminta."""
    threading.Thread(target=reframe.warmup, daemon=True).start()


@app.post("/api/sessions/{sid}/sahut")
async def converse(sid: str, audio: UploadFile = File(...)):
    """Satu giliran obrolan: salin, simpan ceritanya di RAM, lalu jawaban Nuvo."""
    s = consent.require(sid)
    stt, y = await _salin_giliran(sid, audio)
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    if y is None:
        return _kosong()
    return _terapkan(s, stt, y, await _rencanakan(s, stt, y))


@app.post("/api/sessions/{sid}/sahut/cicil")
async def converse_early(sid: str, audio: UploadFile = File(...), balas: bool = False):
    """Ucapan sejauh ini, dikirim selagi pengguna masih dalam gilirannya: salinannya langsung dikembalikan, beserta
    lamanya sudah diam. Bila sedang jeda (kata browser lewat balas=true, atau kata pendeteksi bicara server), jawabannya
    mulai disiapkan, dan baru berlaku bila diambil lewat /sahut/pakai."""
    s = consent.require(sid)
    stt, y = await _salin_giliran(sid, audio, ukur_diam=True, salin=balas)
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    if y is None:
        return {"user": "", "draf": None, "diam": 0.0}
    ucapan, diam = stt["text"].strip(), stt["diam"]
    if not ucapan or not (balas or diam >= sahut.DIAM_DRAF):
        return {"user": ucapan, "draf": None, "diam": diam}
    lama = s.draf
    if lama and lama[1]["text"].strip() == ucapan and not (lama[3].done() and lama[3].exception()):
        s.draf = (lama[0], stt, y, lama[3])  # kata-katanya sama: jawaban yang sedang disiapkan tetap dipakai
        return {"user": ucapan, "draf": lama[0], "diam": diam}
    s.nomor_draf += 1
    n = s.nomor_draf
    tugas = asyncio.create_task(_rencanakan(s, stt, y, lambda: s.nomor_draf == n))  # draf lama tidak memakai model
    tugas.add_done_callback(lambda t: t.cancelled() or t.exception())  # draf yang tidak diambil tidak perlu dilaporkan
    s.draf = (n, stt, y, tugas)
    return {"user": ucapan, "draf": n, "diam": diam}


@app.post("/api/sessions/{sid}/sahut/pakai")
async def converse_commit(sid: str, draf: int):
    """Pengguna ternyata sudah selesai: jawaban yang disiapkan sejak jeda tadi dipakai."""
    s = consent.require(sid)
    siap = s.draf
    if siap is None or siap[0] != draf:
        raise HTTPException(409, "Draf sudah tidak berlaku")
    s.draf = None  # sekali pakai
    _, stt, y, tugas = siap
    return _terapkan(s, stt, y, await tugas)


@app.get("/api/sessions/{sid}/sahut/suara")
async def reply_voice(sid: str):
    """Suara jawaban terakhir sebagai aliran PCM 16-bit 24 kHz mono. Sekali ambil, agar kredit suara tidak terpakai ulang."""
    s = consent.require(sid)
    antre, s.belum_disuarakan = s.belum_disuarakan, None
    if antre is None:
        raise HTTPException(404, "Tidak ada suara yang menunggu")
    aliran = sahut.suara(*antre)
    awal = await asyncio.to_thread(next, aliran, None)  # gagal sebelum bunyi pertama: browser memakai cadangannya
    if awal is None:
        raise HTTPException(502, "Suara jawaban sedang tidak tersedia")
    return StreamingResponse(itertools.chain([awal], aliran), media_type="application/octet-stream",
                             headers={"X-Accel-Buffering": "no"})  # Nginx meneruskan tiap potongan, tanpa menampung


@app.post("/api/sessions/{sid}/selesai")
async def finish_conversation(sid: str, audio: UploadFile | None = File(None)):
    """Akhiri obrolan: seluruh giliran cerita (plus potongan terakhir yang belum terkirim) dianalisis sekaligus.
    Bisa diulang: daftar giliran di sesi tidak diubah di sini."""
    s = consent.require(sid)
    _siapkan_kartu()
    giliran = list(s.giliran)
    if audio is not None:
        stt, y = await _salin_giliran(sid, audio)
        if y is not None and sahut.aturan(stt["text"]) not in sahut.LANGSUNG:
            giliran.append(_giliran(stt, y))
    if not giliran:
        raise HTTPException(422, "Belum ada cerita yang bisa dirangkum. Ngobrol dulu sedikit, ya.")
    if luar_curhat.bukan_curhat(" ".join(g[0] for g in giliran)):
        # seluruh obrolan cuma tanya/minta hal di luar curhat: tidak ada kartu, model tidak dipakai
        return {"vocal": None, "transcript": None, "crisis": False, "support": None,
                "luar_curhat": True, "balasan": luar_curhat.BALASAN}

    async with _audio_gate:
        consent.require(sid)
        y = audio_io.peak_normalize(np.concatenate([g[2] for g in giliran]).astype(np.float32) / 32767)
        dur = audio_io.duration(y)
        if dur < settings.min_seconds:
            raise HTTPException(422, "Ceritanya masih terlalu singkat untuk dirangkum. Ngobrol sedikit lagi, ya.")
        vocal = await asyncio.to_thread(emotion_model.analyze, y)
        del y
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)

    teks, segmen, mulai = [], [], 0.0
    for ucapan, segs, pcm in giliran:
        teks.append(ucapan)
        segmen += [{**g, "start": round(g["start"] + mulai, 2), "end": round(g["end"] + mulai, 2)} for g in segs]
        mulai += len(pcm) / settings.sample_rate
    s.vocal = {**vocal.to_dict(), "offset": 0.0, "recorded": round(dur, 2), "window": settings.segment_seconds}
    s.tanpa_suara = True  # ringkasan obrolan dibaca sendiri: tidak ada pesan suara
    return _store_transcript(s, {"text": " ".join(teks), "segments": segmen, "language": settings.whisper_language})


@app.post("/api/sessions/{sid}/reframe")
async def run_reframe(sid: str):
    s = _session(sid)
    if s.transcript is None:
        raise HTTPException(409, "Ceritakan dulu, lewat suara atau tulisan")
    if s.crisis:
        # Sinyal krisis sudah terbaca dari ceritanya: kartunya toh hanya berisi dukungan tetap (tanpa temuan model),
        # jadi jangan membuat orang yang sedang dalam bahaya menunggu antrean model ±10 dtk.
        result = {**reframe.build_result(s.transcript["text"], None), "risk": True, "findings": [], "feelings": [],
                  "topics": [], "summary": safety.CRISIS_SUMMARY, "reflection_question": safety.CRISIS_QUESTION,
                  "small_step": safety.CRISIS_STEP}
    else:
        async with _llm_gate:
            if store.get(sid) is not s:  # diakhiri selagi mengantre
                raise HTTPException(404, consent.NO_SESSION)
            result = await asyncio.to_thread(reframe.analyze, s.transcript["text"])
        threading.Thread(target=sahut.panaskan, daemon=True).start()  # siap untuk obrolan berikutnya
    if store.get(sid) is not s:  # diakhiri selagi diproses: hasilnya dibuang, pesan suara tidak dibuat
        raise HTTPException(404, consent.NO_SESSION)
    s.reframe = result
    if s.vocal:
        s.mirror = scoring.mirror(s.vocal["stress"], result["text_negativity"])
    else:
        s.mirror = scoring.text_mirror(result["text_negativity"])
    s.crisis = s.crisis or result["risk"]
    _start_voice(s)
    return {"reframe": s.reframe, "mirror": s.mirror, "crisis": s.crisis,
            "support": SUPPORT if s.crisis else None}


# ------------------------------------------------------------------------------------------- pesan untukmu
def _start_voice(s) -> None:
    if s.voice:
        s.voice.get("audio", []).clear()
    if s.crisis or s.tanpa_suara:
        # Saat ada sinyal krisis (atau sesudah obrolan), yang tampil hanya kartu dukungan profesional (tanpa pesan suara)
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
