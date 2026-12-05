"""Buat rekaman balasan Nuvo yang belum ada (frontend/public/suara/) lewat ElevenLabs, lalu periksa dengan Whisper.

Jalankan dari backend/:  python -m dotenv -f .env run python -m scripts.buat_suara  (pakai python dari .venv)
Hanya teks baku di app/sahut.py yang dikirim. Rekaman yang salinannya jauh dari teksnya dicoba ulang sekali.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps

from app import sahut, voice
from app.config import settings
from app.transcribe import transcriber

TUJUAN = Path(__file__).resolve().parents[2] / "frontend" / "public" / "suara"
POTONG = "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.25,areverse"


def minta(teks: str) -> bytes:
    req = urllib.request.Request(
        voice.ELEVENLABS_URL.format(voice=settings.elevenlabs_voice_id).replace("pcm_24000", "mp3_44100_64"),
        data=json.dumps({"text": teks + " [pause]", "model_id": settings.elevenlabs_model,
                         "voice_settings": {"stability": 0.5}, "language_code": "id"}).encode(),
        headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (URL tetap)
        return r.read()


def baca(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def pangkas(path: Path) -> None:
    """Eleven v3 kadang menambah desah atau bunyi sesudah kalimat selesai: potong sesudah ucapan terakhir.
    Bunyi yang muncul sesudah jeda lebih dari 1,2 detik dianggap bukan bagian kalimatnya."""
    y = baca(path)
    bagian = get_speech_timestamps(y, VadOptions(threshold=0.4, min_silence_duration_ms=250, speech_pad_ms=60))
    if not bagian:
        return
    akhir = bagian[0]["end"]
    for b in bagian[1:]:
        if b["start"] - akhir > 1.2 * 16_000:
            break
        akhir = b["end"]
    batas = akhir / 16_000 + 0.3
    if len(y) / 16_000 - batas < 0.2:
        return
    hasil = path.with_suffix(".pangkas.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-af",
                    f"atrim=0:{batas:.2f},afade=t=out:st={batas - 0.15:.2f}:d=0.15", "-ac", "1", "-b:a", "64k",
                    str(hasil)], check=True)
    hasil.replace(path)


def mirip(path: Path, teks: str) -> float:
    salinan = transcriber.transcribe(baca(path))["text"]
    rapi = lambda t: re.sub(r"[^a-z]", "", t.lower())  # noqa: E731
    return difflib.SequenceMatcher(None, rapi(teks), rapi(salinan)).ratio()


def main() -> None:
    for nama, teks in sahut.semua_rekaman():
        path = TUJUAN / f"{nama}.mp3"
        if path.exists():
            continue
        hasil = []
        for coba in range(2):
            calon = TUJUAN / f"{nama}.{coba}.tmp.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "pipe:0", "-af", POTONG, "-ac", "1", "-b:a", "64k",
                            str(calon)], input=minta(teks), check=True)
            pangkas(calon)
            hasil.append((mirip(calon, teks), calon))
            if hasil[-1][0] >= 0.9:
                break
        nilai, terbaik = max(hasil)
        terbaik.replace(path)
        for _, sisa in hasil:
            sisa.unlink(missing_ok=True)
        print(f"{nama:14} {nilai:.2f}{'  PERIKSA' if nilai < 0.85 else ''}  {teks}", flush=True)


if __name__ == "__main__":
    main()
