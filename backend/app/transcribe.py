"""Speech-to-text lokal dengan faster-whisper (CTranslate2, int8 di CPU)."""
from __future__ import annotations

import glob
import logging
import os
import threading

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


transcriber = Transcriber()
