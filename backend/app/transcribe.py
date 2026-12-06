"""Speech-to-text: faster-whisper lokal (CTranslate2), atau Whisper di Groq dengan cadangan lokal (AwanGroq)."""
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

# Prompt awal mengarahkan gaya & kosakata Whisper. Ditulis santai agar kata gaul ("gue", "nggak", "banget")
# tidak "dibakukan" atau salah tangkap. Jangan isi dengan kalimat uji tertentu (bisa memicu halusinasi).
PROMPT_GAUL = (
    "Jadi gini, aku lagi cerita aja ya. Gue tuh ngerasa nggak enak, kayaknya emang lagi susah sih. "
    "Kuliah, kerjaan, temen-temen, keluarga, semuanya kepikiran banget."
)
# Gaya lisan: memuat filler ("eee", "hmm") dan pengulangan agar Whisper menuliskannya, bukan membuangnya.
# Whisper dilatih pada transkrip yang "dirapikan"; contoh di prompt menggeser gayanya ke verbatim.
PROMPT_LISAN = (
    "Hmm, gimana ya. Eee, aku tuh, aku tuh bingung. Terus, eh, ya udah gue diem aja, kayak males ngomong. "
    "Kuliah, kerjaan, temen-temen, keluarga, semuanya kepikiran."
)
PROMPTS = {"gaul": None, "lisan": PROMPT_LISAN}  # None → PROMPT_GAUL (lihat di bawah)


def _siapkan_cuda() -> None:
    """Windows: faster-whisper butuh cublas64_12.dll. Ollama sudah membawanya, jadi tidak perlu memasang paket baru."""
    if os.name != "nt":
        return
    for d in glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\lib\ollama\cuda_v1*")):
        if glob.glob(os.path.join(d, "cublas64_12.dll")) and d not in os.environ["PATH"]:
            os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]


class Transcriber:
    def __init__(self, nama: str = settings.whisper_model, perangkat: str = "cpu", nama_cpu: str | None = None):
        self.nama = nama
        self.nama_cpu = nama_cpu  # model pengganti bila GPU tidak bisa dipakai
        self.perangkat = perangkat  # "auto": coba GPU, bila gagal pakai CPU
        self._model = None
        self._lock = threading.Lock()
        # CTranslate2 di CPU 2-core: satu transkripsi pada satu waktu lebih cepat
        self._run_lock = threading.Lock()

    def _get(self):
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel

                if self.perangkat != "cpu":
                    try:
                        _siapkan_cuda()
                        m = WhisperModel(self.nama, device="cuda", compute_type="int8_float16")
                        list(m.transcribe(np.zeros(16_000, dtype=np.float32), language="id")[0])  # pastikan benar jalan
                        log.info("Whisper %s berjalan di GPU", self.nama)
                        self._model = m
                        return m
                    except Exception as exc:  # noqa: BLE001 - tanpa GPU / DLL / memori: pakai CPU
                        log.info("Whisper %s tidak bisa di GPU (%s), pakai CPU", self.nama, type(exc).__name__)

                if self.perangkat != "cpu" and self.nama_cpu:
                    self.nama = self.nama_cpu
                log.info("Memuat Whisper %s (%s)…", self.nama, settings.whisper_compute_type)
                self._model = WhisperModel(
                    self.nama,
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
            prompt = PROMPTS.get(settings.whisper_prompt) or PROMPT_GAUL
        with self._run_lock:
            segments, info = model.transcribe(
                y.astype(np.float32),
                language=settings.whisper_language or None,
                beam_size=beam_size or settings.whisper_beam,
                vad_filter=True,
                # threshold: Silero VAD bawaan 0,5. Lebih rendah = ucapan pelan tidak dibuang (lihat scripts/stt_bench.py)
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


class AwanGroq:
    """Whisper di Groq, dengan Whisper lokal sebagai cadangan otomatis.

    Antarmukanya sama dengan Transcriber. Audio dikirim sebagai WAV dari memori (tidak ditulis ke disk). Groq dilewati
    dan langsung memakai Whisper lokal bila jatah per menit hampir habis, sesudah Groq menolak karena kuota (429),
    atau bila Groq gagal/lambat. Isi audio & teks tidak pernah dicatat di log; hanya jenis kesalahannya."""

    URL = "https://api.groq.com/openai/v1/audio/transcriptions"
    # Jatah Groq berlaku per akun, jadi dibagi semua penyalin (giliran obrolan & rekaman penuh)
    _waktu: collections.deque[float] = collections.deque()  # waktu permintaan dalam 60 dtk terakhir
    _lock = threading.Lock()
    _rehat_sampai = 0.0  # sesudah ditolak karena kuota/kunci: jangan coba Groq dulu

    def __init__(self, lokal: Transcriber, kunci: str):
        self.lokal = lokal
        self._kunci = kunci

    @classmethod
    def _rehat(cls, detik: float) -> None:
        cls._rehat_sampai = time.monotonic() + detik

    @property
    def nama(self) -> str:
        return f"groq:{settings.groq_stt_model}"

    def warmup(self) -> None:
        self.lokal.warmup()  # cadangan siap sejak awal, jadi pindah ke lokal tidak menunggu model dimuat

    def _boleh(self) -> bool:
        with self._lock:
            kini = time.monotonic()
            while self._waktu and kini - self._waktu[0] >= 60:
                self._waktu.popleft()
            if kini < self._rehat_sampai or len(self._waktu) >= settings.groq_stt_rpm:
                return False
            self._waktu.append(kini)
            return True

    def _kirim(self, y: np.ndarray, prompt: str) -> dict:
        wav = io.BytesIO()
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(settings.sample_rate)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
        batas = "----keluh" + uuid.uuid4().hex
        bagian = [("model", settings.groq_stt_model), ("response_format", "verbose_json"), ("temperature", "0"),
                  ("prompt", prompt)]
        if settings.whisper_language:
            bagian.append(("language", settings.whisper_language))
        isi = b"".join(f'--{batas}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in bagian)
        isi += (f'--{batas}\r\nContent-Disposition: form-data; name="file"; filename="giliran.wav"\r\n'
                f"Content-Type: audio/wav\r\n\r\n").encode() + wav.getvalue() + f"\r\n--{batas}--\r\n".encode()
        req = urllib.request.Request(self.URL, data=isi, method="POST", headers={
            "Authorization": f"Bearer {self._kunci}", "Content-Type": f"multipart/form-data; boundary={batas}",
            "User-Agent": "keluh-app"})
        with urllib.request.urlopen(req, timeout=settings.groq_timeout) as r:  # noqa: S310 (URL tetap)
            return json.loads(r.read().decode())

    def transcribe(self, y: np.ndarray, prompt: str | None = None, beam_size: int | None = None) -> dict:
        if prompt is None:
            prompt = PROMPTS.get(settings.whisper_prompt) or PROMPT_GAUL
        if self._boleh():
            try:
                data = self._kirim(y.astype(np.float32), prompt)
                segs = [{"start": round(float(s.get("start", 0)), 2), "end": round(float(s.get("end", 0)), 2),
                         "text": str(s.get("text", "")).strip()}
                        for s in data.get("segments") or [] if str(s.get("text", "")).strip()]
                if not segs and str(data.get("text", "")).strip():
                    segs = [{"start": 0.0, "end": round(len(y) / settings.sample_rate, 2), "text": data["text"].strip()}]
                return {"text": " ".join(s["text"] for s in segs).strip(), "segments": segs,
                        "language": data.get("language") or settings.whisper_language or None}
            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    tunggu = exc.headers.get("retry-after") if exc.headers else None
                    try:
                        tunggu = float(tunggu)
                    except (TypeError, ValueError):
                        tunggu = 20.0
                    self._rehat(min(max(tunggu, 1.0), 120.0))
                elif exc.code in (401, 403):  # kunci salah/dicabut: jangan buang waktu tiap giliran
                    self._rehat(300.0)
                log.warning("Groq menolak (%s), pakai Whisper lokal", exc.code)
            except Exception as exc:  # noqa: BLE001 - jaringan, waktu habis, jawaban aneh: cadangan lokal
                log.warning("Groq gagal (%s), pakai Whisper lokal", type(exc).__name__)
        return self.lokal.transcribe(y, prompt, beam_size)


def pakai_awan() -> bool:
    """Groq dipakai bila ada kunci dan penyedia tidak dipaksa lokal."""
    return settings.stt_provider in ("auto", "groq") and bool(settings.groq_api_key)


def dengan_awan(lokal: Transcriber):
    """Transcriber yang dipakai aplikasi: Groq + cadangan lokal bila dikonfigurasi, selain itu lokal saja."""
    if pakai_awan():
        return AwanGroq(lokal, settings.groq_api_key)
    if settings.stt_provider == "groq":
        log.warning("ECHO_STT_PROVIDER=groq tetapi GROQ_API_KEY kosong; transkripsi lokal saja")
    return lokal


def keterangan() -> str:
    return f"Groq {settings.groq_stt_model} + cadangan Whisper lokal" if pakai_awan() else "Whisper lokal saja"


transcriber = dengan_awan(Transcriber())
