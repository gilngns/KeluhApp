"""Decode audio apa pun (webm/opus dari browser, wav, mp3) menjadi float32 mono 16 kHz.

Semua decoding lewat ffmpeg via pipe stdin/stdout, jadi audio pengguna tidak pernah
ditulis ke disk. Fungsi yang sama dipakai saat training agar fitur train == fitur serve.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from .config import settings


class AudioError(ValueError):
    pass


def _run_ffmpeg(args: list[str], data: bytes | None) -> bytes:
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", *args]
    try:
        proc = subprocess.run(cmd, input=data, capture_output=True, timeout=60, check=False)
    except FileNotFoundError as exc:  # pragma: no cover - lingkungan tanpa ffmpeg
        raise AudioError("ffmpeg tidak ditemukan di server. Pasang ffmpeg dan pastikan ada di PATH.") from exc
    except subprocess.TimeoutExpired as exc:
        raise AudioError("Decoding audio terlalu lama") from exc
    if proc.returncode != 0:
        raise AudioError("Format audio tidak bisa dibaca")
    return proc.stdout


_OUT = ["-ac", "1", "-ar", "{sr}", "-f", "f32le", "pipe:1"]


def _out_args(sr: int) -> list[str]:
    return [a.format(sr=sr) for a in _OUT]


def decode_bytes(data: bytes, sr: int = settings.sample_rate) -> np.ndarray:
    """Decode bytes audio dari memori -> np.float32 [-1, 1].

    Jalur utama: pipe stdin (tidak menyentuh disk). Beberapa file MP4/M4A dari Safari
    menaruh metadata `moov` di akhir file sehingga butuh input yang bisa di-seek; untuk
    kasus itu kita tulis sementara ke RAM disk (/dev/shm di Linux) lalu langsung dihapus.
    """
    if not data:
        raise AudioError("Audio kosong")
    try:
        raw = _run_ffmpeg(["-i", "pipe:0", *_out_args(sr)], data)
        if raw:
            return _finish(np.frombuffer(raw, dtype=np.float32))
    except AudioError as exc:
        if "ffmpeg tidak ditemukan" in str(exc):
            raise
    return _decode_via_tempfile(data, sr)


def _decode_via_tempfile(data: bytes, sr: int) -> np.ndarray:
    fd, path = tempfile.mkstemp(prefix="echo-", dir=settings.tmp_dir)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        raw = _run_ffmpeg(["-i", path, *_out_args(sr)], None)
        return _finish(np.frombuffer(raw, dtype=np.float32))
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def decode_file(path: str | Path, sr: int = settings.sample_rate) -> np.ndarray:
    raw = _run_ffmpeg(["-i", str(path), *_out_args(sr)], None)
    return _finish(np.frombuffer(raw, dtype=np.float32))


def _finish(y: np.ndarray) -> np.ndarray:
    y = np.nan_to_num(y.astype(np.float32, copy=True))
    if y.size == 0:
        raise AudioError("Audio tidak berisi suara")
    return np.clip(y, -1.0, 1.0)


def voiced_bounds(y: np.ndarray, sr: int = settings.sample_rate, top_db: float = 35.0) -> tuple[int, int]:
    """Indeks sampel [awal, akhir) bagian bersuara, berdasarkan energi frame 25 ms."""
    frame = int(0.025 * sr)
    if y.size < frame:
        return 0, y.size
    n = y.size // frame
    rms = np.sqrt(np.mean(y[: n * frame].reshape(n, frame) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms / (rms.max() + 1e-12) + 1e-12)
    voiced = np.where(db > -top_db)[0]
    if voiced.size == 0:
        return 0, 0
    return int(voiced[0] * frame), int((voiced[-1] + 1) * frame)


def trim_silence(y: np.ndarray, sr: int = settings.sample_rate, top_db: float = 35.0) -> np.ndarray:
    """Buang hening di awal/akhir. Dipakai training & serving (fungsi yang sama)."""
    start, end = voiced_bounds(y, sr, top_db)
    return y[start:end]


def peak_normalize(y: np.ndarray, target: float = 0.95) -> np.ndarray:
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    if peak < 1e-6:
        return y
    return (y * (target / peak)).astype(np.float32)


def duration(y: np.ndarray, sr: int = settings.sample_rate) -> float:
    return float(y.size) / sr
