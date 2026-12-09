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
from . import consent, distortions, llm, offtopic, reframe, safety, talk, scoring, voice
from .config import settings
from .emotion import emotion_model
from .safety import SUPPORT, crisis_signal
from .sessions import store
from .transcribe import note as stt_note, use_cloud, transcriber
from .uploads import UploadGuard, keep_uploads_in_memory

keep_uploads_in_memory()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("echomirror")
MAX_TEXT_CHARS = 4000

_audio_gate = asyncio.Semaphore(1)
_llm_gate = asyncio.Semaphore(1)
_talk_gate = asyncio.Semaphore(1)
_voice_tasks: set[asyncio.Task] = set()


def _warmup() -> None:
    emotion_model.ready  # noqa: B018 - memicu load
    try:
        transcriber.warmup()
    except Exception as exc:  # pragma: no cover
        log.warning("Warmup Whisper gagal: %s", exc)
    try:
        talk.quick_transcriber.warmup()
    except Exception as exc:  # pragma: no cover
        log.warning("Warmup Whisper kecil gagal: %s", exc)
    reframe.warmup()
    talk.warmup()


async def _janitor() -> None:
    while True:
        await asyncio.sleep(60)
        n = store.sweep()
        if n:
            gc.collect()
            log.info("Sesi kedaluwarsa dihapus: %d", n)


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    global _llm_gate
    log.info("Transkripsi: %s", stt_note())
    if llm.cloud_active() and settings.llm_concurrency > 1:
        _llm_gate = asyncio.Semaphore(settings.llm_concurrency)
        log.info("LLM cloud aktif: paralel %d", settings.llm_concurrency)
    threading.Thread(target=_warmup, daemon=True).start()
    task = asyncio.create_task(_janitor())
    yield
    task.cancel()


app = FastAPI(title="Keluh API", version="1.0.0", lifespan=lifespan,
              docs_url="/api/docs" if settings.enable_docs else None,
              openapi_url="/api/openapi.json" if settings.enable_docs else None, redoc_url=None)
app.add_middleware(UploadGuard, gate=consent.problem)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


@app.middleware("http")
async def no_store(request, call_next):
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
    cloud = llm.cloud_active()
    return {
        "ok": True,
        "llm_provider": "awan" if cloud else "lokal",
        "chat_model": settings.cloud_model if cloud else settings.chat_model,
        "ollama": reframe.ollama_health(),
        "ollama_model": settings.ollama_model,
        "whisper_model": settings.whisper_model,
        "emotion": emotion_model.info(),
        "tts": voice.tts_ready(),
        "active_sessions": len(store),
    }


@app.get("/api/about")
def about():
    from . import features

    return {
        "emotion": emotion_model.info(),
        "features": {"count": features.N_FEATURES, "version": features.FEATURE_VERSION},
        "whisper": {"model": settings.whisper_model, "compute": settings.whisper_compute_type,
                    "cloud": f"Groq ({settings.groq_stt_model})" if use_cloud() else None},
        "llm": ({"model": settings.cloud_model, "cloud": True, "fallback": settings.ollama_model}
                if llm.cloud_active() else {"model": settings.ollama_model, "online": reframe.ollama_health()}),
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
    agree: StrictBool


@app.post("/api/sessions/{sid}/consent")
def give_consent(sid: str, body: ConsentIn):
    return consent.record(_session(sid), body.version, body.agree)


class RememberIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=240)
    when: Literal["tadi", "kemarin", "dua hari lalu", "tiga hari lalu"]


@app.post("/api/sessions/{sid}/remember")
def remember(sid: str, body: RememberIn):
    s = consent.require(sid)
    text = " ".join(body.text.split())
    s.memory, s.memory_used = ((text, body.when), False) if any(c.isalpha() for c in text) else (None, False)
    return {"ok": s.memory is not None}


class TextIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(max_length=MAX_TEXT_CHARS)
    invited: bool = False


@app.post("/api/sessions/{sid}/text")
def submit_text(sid: str, body: TextIn):
    s = consent.require(sid)
    text = body.text.strip()
    if not any(c.isalnum() for c in text):
        raise HTTPException(422, "Tulis dulu ceritamu, ya.")
    if offtopic.off_topic(text):
        return {"vocal": None, "transcript": None, "crisis": False, "support": None,
                "offtopic": True, "replyText": offtopic.FALLBACK_REPLY}
    if (offtopic.word_count(text) < offtopic.MIN_WORDS and not body.invited
            and not crisis_signal(text)):
        return {"vocal": None, "transcript": None, "crisis": False, "support": None,
                "shortClip": True, "replyText": offtopic.INVITE}
    s.vocal = None
    s.text_only = True
    return _store_transcript(s, {"text": text, "segments": [], "language": settings.whisper_language})


def _store_transcript(s, stt: dict) -> dict:
    s.transcript = stt
    s.crisis = crisis_signal(stt["text"])
    s.reframe = s.mirror = None
    return {"vocal": s.vocal, "transcript": s.transcript, "crisis": s.crisis,
            "support": SUPPORT if s.crisis else None}


@app.post("/api/sessions/{sid}/analyze")
async def analyze(sid: str, audio: UploadFile = File(...)):
    s = consent.require(sid)
    data = await audio.read(settings.max_upload_bytes + 1)
    await audio.close()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Rekaman terlalu besar")

    async with _audio_gate:
        consent.require(sid)
        try:
            y = await asyncio.to_thread(audio_io.decode_bytes, data)
        except audio_io.AudioTooLong as exc:
            raise HTTPException(422, str(exc)) from exc
        except audio_io.AudioError as exc:
            raise HTTPException(400, str(exc)) from exc
        finally:
            del data
        recorded = audio_io.duration(y)
        start, end = audio_io.voiced_bounds(y)
        offset = start / settings.sample_rate
        y = audio_io.peak_normalize(y[start:end])
        dur = audio_io.duration(y)
        if dur < settings.min_seconds:
            raise HTTPException(422, f"Suara terlalu pendek ({dur:.1f} dtk). Coba bicara minimal {settings.min_seconds:.0f} detik.")
        if dur > settings.max_seconds:
            raise HTTPException(422, f"Rekaman terlalu panjang ({dur:.0f} dtk bicara). Batasnya "
                                     f"{settings.max_seconds:.0f} detik, jadi rekam ulang yang lebih singkat, ya.")

        vocal, stt = await asyncio.gather(asyncio.to_thread(emotion_model.analyze, y),
                                          asyncio.to_thread(transcriber.transcribe, y))
        del y

    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)

    s.vocal = {**vocal.to_dict(), "offset": round(offset, 2), "recorded": round(recorded, 2),
               "window": settings.segment_seconds}
    for seg in stt["segments"]:
        seg["start"] = round(seg["start"] + offset, 2)
        seg["end"] = round(seg["end"] + offset, 2)
    return _store_transcript(s, stt)


async def _copy_turn(sid: str, audio: UploadFile, measure_silence: bool = False,
                         copy_turn: bool = True) -> tuple[dict, np.ndarray | None]:
    data = await audio.read(settings.max_upload_bytes + 1)
    await audio.close()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Rekaman terlalu besar")
    async with _talk_gate:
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
        silence = await asyncio.to_thread(talk.trailing_silence, audio_io.peak_normalize(y)) if measure_silence else 0.0
        start, end = audio_io.voiced_bounds(y)
        y = y[start:end]
        if not copy_turn and silence < talk.SILENCE_DRAFT:
            return {"text": "", "segments": [], "silence": silence}, y
        stt = await asyncio.to_thread(talk.quick_transcriber.transcribe, audio_io.peak_normalize(y))
    stt = {**stt, "silence": silence}
    if not any(c.isalnum() for c in stt["text"]):
        return {"text": "", "segments": []}, None
    return stt, y


def _turn(stt: dict, y: np.ndarray) -> tuple[str, list, np.ndarray]:
    return stt["text"].strip(), stt["segments"], (np.clip(y, -1, 1) * 32767).astype(np.int16)


def _empty() -> dict:
    return {"user": "", "text": "", "clips": [], "voice": False, "done": False, "crisis": False, "support": None}


async def _plan(s, stt: dict, y: np.ndarray, still_needs=None) -> dict:
    utterance = stt["text"].strip()
    r = {"utterance": utterance, "crisis": crisis_signal(utterance), "kind": None, "story": True, "full": False, "text": None}
    if r["crisis"]:
        return r
    kind = talk.intent(utterance)
    if kind == "izin" and s.turns:
        kind = None
    r["kind"], r["story"] = kind, kind not in talk.DIRECT
    if r["story"]:
        r["full"] = sum(len(g[2]) for g in s.turns) + len(y) >= talk.MAX_CHAT_SECONDS * settings.sample_rate
    if s.memory and not s.memory_used and not s.chat_log and kind in ("sapa", "panggil"):
        r["text"], r["recalled"] = talk.greet_recall(*s.memory), True
        return r
    if not (r["full"] or kind == "selesai" or kind in talk.RECORDED):
        async with _llm_gate:
            if store.get(s.id) is not s:
                raise HTTPException(404, consent.NO_SESSION)
            if still_needs is None or still_needs():
                r["text"] = await asyncio.to_thread(talk.reply, utterance, list(s.chat_log))
    return r


def _apply(s, stt: dict, y: np.ndarray, r: dict) -> dict:
    if store.get(s.id) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    s.draft = None
    utterance = r["utterance"]
    if r["crisis"]:
        s.turns.append(_turn(stt, y))
        _prepare_card()
        return {**_empty(), "user": utterance, "done": True, "crisis": True, "support": SUPPORT}
    if r["story"]:
        s.turns.append(_turn(stt, y))
    text = r["text"]
    s.memory_used = True
    if text:
        s.chat_log.append((utterance, text))
        s.not_voiced = (text, utterance) if voice.tts_ready() else None
        return {**_empty(), "user": utterance, "text": text, "voice": s.not_voiced is not None}
    clips, text = talk.canned("selesai" if r["full"] else r["kind"], s.usage)
    s.chat_log.append((utterance, text))
    done_flag = r["full"] or r["kind"] == "selesai"
    if done_flag:
        _prepare_card()
    return {**_empty(), "user": utterance, "text": text, "clips": clips, "done": done_flag}


def _prepare_card() -> None:
    threading.Thread(target=reframe.warmup, daemon=True).start()


@app.post("/api/sessions/{sid}/reply")
async def converse(sid: str, audio: UploadFile = File(...)):
    s = consent.require(sid)
    stt, y = await _copy_turn(sid, audio)
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    if y is None:
        return _empty()
    return _apply(s, stt, y, await _plan(s, stt, y))


@app.post("/api/sessions/{sid}/reply/early")
async def converse_early(sid: str, audio: UploadFile = File(...), reply: bool = False):
    s = consent.require(sid)
    stt, y = await _copy_turn(sid, audio, measure_silence=True, copy_turn=reply)
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)
    if y is None:
        return {"user": "", "draft": None, "silence": 0.0}
    utterance, silence = stt["text"].strip(), stt["silence"]
    if not utterance or not (reply or silence >= talk.SILENCE_DRAFT):
        return {"user": utterance, "draft": None, "silence": silence}
    prev = s.draft
    if prev and prev[1]["text"].strip() == utterance and not (prev[3].done() and prev[3].exception()):
        s.draft = (prev[0], stt, y, prev[3])
        return {"user": utterance, "draft": prev[0], "silence": silence}
    s.draft_no += 1
    n = s.draft_no
    task = asyncio.create_task(_plan(s, stt, y, lambda: s.draft_no == n))
    task.add_done_callback(lambda t: t.cancelled() or t.exception())
    s.draft = (n, stt, y, task)
    return {"user": utterance, "draft": n, "silence": silence}


@app.post("/api/sessions/{sid}/reply/commit")
async def converse_commit(sid: str, draft: int):
    s = consent.require(sid)
    ready_draft = s.draft
    if ready_draft is None or ready_draft[0] != draft:
        raise HTTPException(409, "Draf sudah tidak berlaku")
    s.draft = None
    _, stt, y, task = ready_draft
    return _apply(s, stt, y, await task)


@app.get("/api/sessions/{sid}/reply/voice")
async def reply_voice(sid: str):
    s = consent.require(sid)
    backlog, s.not_voiced = s.not_voiced, None
    if backlog is None:
        raise HTTPException(404, "Tidak ada suara yang menunggu")
    stream = talk.speak(*backlog)
    onset = await asyncio.to_thread(next, stream, None)
    if onset is None:
        raise HTTPException(502, "Suara jawaban sedang tidak tersedia")
    return StreamingResponse(itertools.chain([onset], stream), media_type="application/octet-stream",
                             headers={"X-Accel-Buffering": "no"})


@app.post("/api/sessions/{sid}/finish")
async def finish_conversation(sid: str, audio: UploadFile | None = File(None)):
    s = consent.require(sid)
    _prepare_card()
    turns = list(s.turns)
    if audio is not None:
        stt, y = await _copy_turn(sid, audio)
        if y is not None and talk.intent(stt["text"]) not in talk.DIRECT:
            turns.append(_turn(stt, y))
    if not turns:
        raise HTTPException(422, "Belum ada cerita yang bisa dirangkum. Ngobrol dulu sedikit, ya.")
    if offtopic.off_topic(" ".join(g[0] for g in turns)):
        return {"vocal": None, "transcript": None, "crisis": False, "support": None,
                "offtopic": True, "replyText": offtopic.FALLBACK_REPLY}

    async with _audio_gate:
        consent.require(sid)
        y = audio_io.peak_normalize(np.concatenate([g[2] for g in turns]).astype(np.float32) / 32767)
        dur = audio_io.duration(y)
        if dur < settings.min_seconds:
            raise HTTPException(422, "Ceritanya masih terlalu singkat untuk dirangkum. Ngobrol sedikit lagi, ya.")
        vocal = await asyncio.to_thread(emotion_model.analyze, y)
        del y
    if store.get(sid) is not s:
        raise HTTPException(404, consent.NO_SESSION)

    text, segment, begin = [], [], 0.0
    for utterance, segs, pcm in turns:
        text.append(utterance)
        segment += [{**g, "start": round(g["start"] + begin, 2), "end": round(g["end"] + begin, 2)} for g in segs]
        begin += len(pcm) / settings.sample_rate
    s.vocal = {**vocal.to_dict(), "offset": 0.0, "recorded": round(dur, 2), "window": settings.segment_seconds}
    s.text_only = True
    return _store_transcript(s, {"text": " ".join(text), "segments": segment, "language": settings.whisper_language})


@app.post("/api/sessions/{sid}/reframe")
async def run_reframe(sid: str):
    s = _session(sid)
    if s.transcript is None:
        raise HTTPException(409, "Ceritakan dulu, lewat suara atau tulisan")
    if s.crisis:
        result = {**reframe.build_result(s.transcript["text"], None), "risk": True, "findings": [], "feelings": [],
                  "topics": [], "summary": safety.CRISIS_SUMMARY, "reflection_question": safety.CRISIS_QUESTION,
                  "small_step": safety.CRISIS_STEP}
    else:
        async with _llm_gate:
            if store.get(sid) is not s:
                raise HTTPException(404, consent.NO_SESSION)
            result = await asyncio.to_thread(reframe.analyze, s.transcript["text"])
        threading.Thread(target=talk.warmup, daemon=True).start()
    if store.get(sid) is not s:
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


def _start_voice(s) -> None:
    if s.voice:
        s.voice.get("audio", []).clear()
    if s.crisis or s.text_only:
        s.voice = {"status": "off", "sentences": [], "total": 0, "audio": []}
        return
    s.voice = {"status": "writing", "sentences": [], "total": 0, "audio": []}
    task = asyncio.create_task(_prepare_voice(s, s.voice, s.transcript["text"], s.reframe))
    _voice_tasks.add(task)
    task.add_done_callback(_voice_tasks.discard)


async def _prepare_voice(s, v: dict, transcript: str, result: dict) -> None:
    try:
        tts_ok = await asyncio.to_thread(voice.tts_ready)
        sentence = voice.compose(transcript, result)
        if s.voice is not v:
            return
        if not sentence:
            v["status"] = "failed"
            return
        v["sentences"] = [{"emotion": k["emotion"], "text": voice.display_text(k["text"])} for k in sentence]
        v["total"] = len(sentence)
        if not tts_ok:
            v["status"] = "text_only"
            return
        v["status"] = "speaking"
        if voice.one_call():
            wav = await asyncio.to_thread(voice.tts_message, sentence)
            if s.voice is v:
                v["audio"], v["done"], v["status"] = [wav], len(sentence), "ready"
            return
        parts = []
        for k in sentence:
            wav = await asyncio.to_thread(voice.tts_speak, k)
            if s.voice is not v:
                return
            parts.append(wav)
            v["done"] = len(parts)
        v["audio"] = [voice.join_wav(parts)]
        parts.clear()
        v["status"] = "ready"
    except Exception as exc:
        log.warning("Pesan suara berhenti: %s %s", type(exc).__name__, getattr(exc, "code", ""))
        if s.voice is v:
            v["status"] = "text_only" if v["sentences"] else "failed"


@app.get("/api/sessions/{sid}/voice")
def get_voice(sid: str):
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
