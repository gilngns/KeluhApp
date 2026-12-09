from __future__ import annotations

import collections
import glob
import io
import json
import logging
import os
import threading
import time
import urllib.error
import urllib.request
import uuid
import wave

import numpy as np

from .config import settings

log = logging.getLogger("echomirror.stt")

SLANG_PROMPT = (
    "Jadi gini, aku lagi cerita aja ya. Gue tuh ngerasa nggak enak, kayaknya emang lagi susah sih. "
    "Kuliah, kerjaan, temen-temen, keluarga, semuanya kepikiran banget."
)
SPOKEN_PROMPT = (
    "Hmm, gimana ya. Eee, aku tuh, aku tuh bingung. Terus, eh, ya udah gue diem aja, kayak males ngomong. "
    "Kuliah, kerjaan, temen-temen, keluarga, semuanya kepikiran."
)
PROMPTS = {"gaul": None, "lisan": SPOKEN_PROMPT}


def _setup_cuda() -> None:
    if os.name != "nt":
        return
    for d in glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\lib\ollama\cuda_v1*")):
        if glob.glob(os.path.join(d, "cublas64_12.dll")) and d not in os.environ["PATH"]:
            os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]


class Transcriber:
    def __init__(self, name: str = settings.whisper_model, device: str = "cpu", cpu_name: str | None = None):
        self.name = name
        self.cpu_name = cpu_name
        self.device = device
        self._model = None
        self._lock = threading.Lock()
        self._run_lock = threading.Lock()

    def _get(self):
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel

                if self.device != "cpu":
                    try:
                        _setup_cuda()
                        m = WhisperModel(self.name, device="cuda", compute_type="int8_float16")
                        list(m.transcribe(np.zeros(16_000, dtype=np.float32), language="id")[0])
                        log.info("Whisper %s berjalan di GPU", self.name)
                        self._model = m
                        return m
                    except Exception as exc:  # noqa: BLE001 - tanpa GPU / DLL / memori: pakai CPU
                        log.info("Whisper %s tidak bisa di GPU (%s), pakai CPU", self.name, type(exc).__name__)

                if self.device != "cpu" and self.cpu_name:
                    self.name = self.cpu_name
                log.info("Memuat Whisper %s (%s)…", self.name, settings.whisper_compute_type)
                self._model = WhisperModel(
                    self.name,
                    device="cpu",
                    compute_type=settings.whisper_compute_type,
                    cpu_threads=settings.whisper_threads,
                )
            return self._model

    def warmup(self) -> None:
        self.transcribe(np.zeros(16_000, dtype=np.float32))

    def transcribe(self, y: np.ndarray, prompt: str | None = None, beam_size: int | None = None) -> dict:
        model = self._get()
        if prompt is None:
            prompt = PROMPTS.get(settings.whisper_prompt) or SLANG_PROMPT
        with self._run_lock:
            segments, info = model.transcribe(
                y.astype(np.float32),
                language=settings.whisper_language or None,
                beam_size=beam_size or settings.whisper_beam,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 400, "threshold": settings.whisper_vad_threshold},
                condition_on_previous_text=False,
                initial_prompt=prompt,
            )
            segs = [
                {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
                for s in segments
                if s.text.strip()
            ]
        text = " ".join(s["text"] for s in segs).strip()
        return {"text": text, "segments": segs, "language": getattr(info, "language", None)}


class GroqCloud:

    URL = "https://api.groq.com/openai/v1/audio/transcriptions"
    _time: collections.deque[float] = collections.deque()
    _lock = threading.Lock()
    _pause_until = 0.0

    def __init__(self, local: Transcriber, key: str):
        self.local = local
        self._key = key

    @classmethod
    def _pause(cls, secs: float) -> None:
        cls._pause_until = time.monotonic() + secs

    @property
    def name(self) -> str:
        return f"groq:{settings.groq_stt_model}"

    def warmup(self) -> None:
        self.local.warmup()

    def _allowed(self) -> bool:
        with self._lock:
            now_ = time.monotonic()
            while self._time and now_ - self._time[0] >= 60:
                self._time.popleft()
            if now_ < self._pause_until or len(self._time) >= settings.groq_stt_rpm:
                return False
            self._time.append(now_)
            return True

    def _send(self, y: np.ndarray, prompt: str) -> dict:
        wav = io.BytesIO()
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(settings.sample_rate)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
        limit = "----keluh" + uuid.uuid4().hex
        part = [("model", settings.groq_stt_model), ("response_format", "verbose_json"), ("temperature", "0"),
                  ("prompt", prompt)]
        if settings.whisper_language:
            part.append(("language", settings.whisper_language))
        content = b"".join(f'--{limit}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in part)
        content += (f'--{limit}\r\nContent-Disposition: form-data; name="file"; filename="giliran.wav"\r\n'
                f"Content-Type: audio/wav\r\n\r\n").encode() + wav.getvalue() + f"\r\n--{limit}--\r\n".encode()
        req = urllib.request.Request(self.URL, data=content, method="POST", headers={
            "Authorization": f"Bearer {self._key}", "Content-Type": f"multipart/form-data; boundary={limit}",
            "User-Agent": "keluh-app"})
        with urllib.request.urlopen(req, timeout=settings.groq_timeout) as r:  # noqa: S310 (URL tetap)
            return json.loads(r.read().decode())

    def transcribe(self, y: np.ndarray, prompt: str | None = None, beam_size: int | None = None) -> dict:
        if prompt is None:
            prompt = PROMPTS.get(settings.whisper_prompt) or SLANG_PROMPT
        if self._allowed():
            try:
                data = self._send(y.astype(np.float32), prompt)
                segs = [{"start": round(float(s.get("start", 0)), 2), "end": round(float(s.get("end", 0)), 2),
                         "text": str(s.get("text", "")).strip()}
                        for s in data.get("segments") or [] if str(s.get("text", "")).strip()]
                if not segs and str(data.get("text", "")).strip():
                    segs = [{"start": 0.0, "end": round(len(y) / settings.sample_rate, 2), "text": data["text"].strip()}]
                return {"text": " ".join(s["text"] for s in segs).strip(), "segments": segs,
                        "language": data.get("language") or settings.whisper_language or None}
            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    wait = exc.headers.get("retry-after") if exc.headers else None
                    try:
                        wait = float(wait)
                    except (TypeError, ValueError):
                        wait = 20.0
                    self._pause(min(max(wait, 1.0), 120.0))
                elif exc.code in (401, 403):
                    self._pause(300.0)
                log.warning("Groq menolak (%s), pakai Whisper lokal", exc.code)
            except Exception as exc:  # noqa: BLE001 - jaringan, waktu habis, jawaban aneh: cadangan lokal
                log.warning("Groq gagal (%s), pakai Whisper lokal", type(exc).__name__)
        return self.local.transcribe(y, prompt, beam_size)


def use_cloud() -> bool:
    return settings.stt_provider in ("auto", "groq") and bool(settings.groq_api_key)


def with_cloud(local: Transcriber):
    if use_cloud():
        return GroqCloud(local, settings.groq_api_key)
    if settings.stt_provider == "groq":
        log.warning("ECHO_STT_PROVIDER=groq tetapi GROQ_API_KEY kosong; transkripsi lokal saja")
    return local


def note() -> str:
    return f"Groq {settings.groq_stt_model} + cadangan Whisper lokal" if use_cloud() else "Whisper lokal saja"


transcriber = with_cloud(Transcriber())
