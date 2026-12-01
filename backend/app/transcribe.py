"""Speech-to-text lokal dengan faster-whisper (CTranslate2, int8 di CPU)."""
from __future__ import annotations

import logging
import threading

import numpy as np

from .config import settings

log = logging.getLogger("echomirror.stt")

# Prompt awal mengarahkan gaya & kosakata Whisper. Ditulis santai agar kata gaul ("gue", "nggak", "banget")
# tidak "dibakukan" atau salah tangkap. Jangan isi dengan kalimat uji tertentu (bisa memicu halusinasi).
PROMPT_BAKU = "Ini adalah curhatan sehari-hari dalam bahasa Indonesia."
PROMPT_GAUL = (
    "Jadi gini, aku lagi cerita aja ya. Gue tuh ngerasa nggak enak, kayaknya emang lagi susah sih. "
    "Kuliah, kerjaan, temen-temen, keluarga, semuanya kepikiran banget."
)
# Kandidat: PROMPT_GAUL + kosakata domain EchoMirror (stres & belanja impulsif). Belum dipakai sebelum
# terbukti lebih baik dengan scripts/stt_compare.py, termasuk pada rekaman netral (cek halusinasi kata).
PROMPT_DOMAIN = PROMPT_GAUL + (
    " Lagi stres, capek, deadline mepet, terus pengen jajan atau checkout belanja online, abis gajian malah nyesel."
)


class Transcriber:
    def __init__(self):
        self._model = None
        self._lock = threading.Lock()
        # CTranslate2 di CPU 2-core: satu transkripsi pada satu waktu lebih cepat
        self._run_lock = threading.Lock()

    def _get(self):
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel

                log.info("Memuat Whisper %s (%s)…", settings.whisper_model, settings.whisper_compute_type)
                self._model = WhisperModel(
                    settings.whisper_model,
                    device="cpu",
                    compute_type=settings.whisper_compute_type,
                    cpu_threads=settings.whisper_threads,
                )
            return self._model

    def warmup(self) -> None:
        self.transcribe(np.zeros(16_000, dtype=np.float32))

    def transcribe(self, y: np.ndarray, prompt: str = PROMPT_GAUL, beam_size: int | None = None) -> dict:
        model = self._get()
        with self._run_lock:
            segments, info = model.transcribe(
                y.astype(np.float32),
                language=settings.whisper_language or None,
                beam_size=beam_size or settings.whisper_beam,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 400},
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
