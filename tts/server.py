"""Layanan suara EchoMirror (F5-TTS) — proses terpisah dari backend utama.

Kenapa terpisah: butuh torch + CUDA (Python 3.12), sedangkan backend utama ringan (Python 3.14, tanpa torch).
Backend memanggil layanan ini lewat HTTP lokal; bila layanan mati, pesan tetap tampil sebagai teks.

    .venv\\Scripts\\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8100 --no-access-log

  GET  /health                  -> {"ok": true, "ready": bool, "device", "error", "cached": n}
  POST /parse  {naskah, gabung} -> {"kalimat": [{"emosi", "teks", "pelan"}]}   (untuk melihat pemotongan)
  POST /speak  {naskah, tetap}  -> audio/wav (mono 24 kHz, 16-bit): satu kalimat bertag ("[sedih] …") + jedanya

tetap=true HANYA untuk kalimat baku milik aplikasi (pembuka/penutup/cadangan, bukan isi curhatan): hasilnya disimpan
di memori proses ini supaya tidak dibuat ulang tiap sesi. Kalimat lain tidak pernah disimpan.

Privasi: hanya mendengar di 127.0.0.1, tidak ada log isi teks (access log dimatikan, stdout F5 dibungkam),
audio dibuat di memori dan langsung dikirim, tidak ditulis ke disk.
"""
from __future__ import annotations

import io
import logging
import os
import threading
import time

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # vocoder Vocos sudah di cache (unduh_model.py); jangan hubungi internet

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from fastapi import FastAPI, HTTPException, Response  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

import engine as eng  # noqa: E402

log = logging.getLogger("echomirror.tts")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

MAKS_KARAKTER = 400  # satu kalimat; parse_naskah memotong kalimat > 110 karakter, ini hanya pagar
MAKS_CACHE = 64


class _Status:
    engine: eng.PersonalityEngine | None = None
    error: str | None = None


status = _Status()
_gpu = threading.Lock()                       # satu kalimat pada satu waktu (GPU laptop 4 GB)
_cache: dict[tuple[str, str, float], np.ndarray] = {}  # kalimat baku saja (lihat docstring)


def _muat() -> None:
    t0 = time.time()
    try:
        status.engine = eng.PersonalityEngine()
        log.info("Model suara siap di %s (%.1f dtk)", status.engine.device, time.time() - t0)
    except Exception as exc:  # pragma: no cover - tergantung GPU/model
        status.error = f"{type(exc).__name__}: {exc}"
        log.error("Model suara gagal dimuat: %s", status.error)


app = FastAPI(title="EchoMirror TTS", docs_url=None, redoc_url=None, openapi_url=None)


@app.on_event("startup")
def _startup() -> None:
    threading.Thread(target=_muat, daemon=True).start()


class ParseIn(BaseModel):
    naskah: str = Field(max_length=3000)
    gabung: bool = True


class SpeakIn(BaseModel):
    naskah: str = Field(min_length=1, max_length=MAKS_KARAKTER)
    tetap: bool = False


@app.get("/health")
def health():
    e = status.engine
    return {"ok": True, "ready": e is not None, "device": e.device if e else None, "error": status.error,
            "cached": len(_cache)}


@app.post("/parse")
def parse(body: ParseIn):
    return {"kalimat": [{"emosi": k.emosi, "teks": k.teks, "pelan": k.pelan}
                        for k in eng.parse_naskah(body.naskah, gabung=body.gabung)]}


def _potongan(k: eng.Kalimat, tetap: bool) -> tuple[np.ndarray, int]:
    kunci = (k.emosi, k.teks, k.pelan)
    if tetap and kunci in _cache:
        return _cache[kunci], 24000
    with _gpu:
        wav, sr = status.engine.potongan(k)
        status.engine.log.clear()  # berisi teks yang didengar Whisper: jangan disimpan
    if tetap and len(_cache) < MAKS_CACHE:
        _cache[kunci] = wav
    return wav, sr


class KalimatIn(BaseModel):
    emosi: str
    teks: str = Field(min_length=1, max_length=MAKS_KARAKTER)
    tetap: bool = False


class EkspresifIn(BaseModel):
    kalimat: list[KalimatIn] = Field(min_length=1, max_length=12)
    afek: dict | None = None


@app.post("/speak_ekspresif")
def speak_ekspresif(body: EkspresifIn):
    """Eksperimen E: seluruh pesan sekaligus lewat pengendali ekspresi (pengelompokan, jeda, seruan)."""
    if status.engine is None:
        raise HTTPException(503, "Model suara belum siap")
    import ekspresi

    segmen = ekspresi.rencanakan([k.model_dump() for k in body.kalimat], body.afek)
    bagian, sr = [], 24000
    for s in segmen:
        wav, sr = _potongan(eng.Kalimat(s.gaya, s.teks, pelan=s.pelan), s.tetap)
        bagian += [wav[: len(wav) - int(eng.EMOSI[s.gaya].jeda * sr)], np.zeros(int(s.jeda * sr), np.float32)]
    buf = io.BytesIO()
    sf.write(buf, np.concatenate(bagian), sr, format="WAV", subtype="PCM_16")
    return Response(buf.getvalue(), media_type="audio/wav", headers={"Cache-Control": "no-store"})


@app.post("/speak")
def speak(body: SpeakIn):
    if status.engine is None:
        raise HTTPException(503, "Model suara belum siap")
    # tanpa penggabungan: satu kalimat = satu potongan (kalimat panjang tetap dipotong di koma)
    bagian = [_potongan(k, body.tetap) for k in eng.parse_naskah(body.naskah, gabung=False)]
    if not bagian:
        raise HTTPException(422, "Naskah kosong")
    buf = io.BytesIO()
    sf.write(buf, np.concatenate([w for w, _ in bagian]), bagian[0][1], format="WAV", subtype="PCM_16")
    return Response(buf.getvalue(), media_type="audio/wav", headers={"Cache-Control": "no-store"})
