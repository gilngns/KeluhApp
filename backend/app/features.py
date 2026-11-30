"""Ekstraksi fitur akustik (MFCC + prosodi) yang ditulis sendiri dengan NumPy/SciPy.

Kenapa tidak pakai librosa? Lebih ringan di RAM VPS, tidak ada dependensi numba/llvmlite,
dan setiap langkah bisa dijelaskan ke juri. Hasilnya tetap MFCC standar:
pre-emphasis -> framing + Hamming -> |FFT|^2 -> mel filterbank -> log -> DCT-II.

Fungsi `extract(y)` menghasilkan satu vektor fitur berukuran tetap (lihat FEATURE_NAMES)
untuk satu potongan audio. Dipakai oleh training (ml/train_emotion.py) DAN inferensi.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.fft import dct, rfft, irfft

FEATURE_VERSION = "em-feat-v1"

SR = 16_000
N_FFT = 512
WIN = 400  # 25 ms
HOP = 160  # 10 ms
N_MELS = 40
N_MFCC = 20
PITCH_WIN = 640  # 40 ms agar lag 60 Hz muat
F0_MIN, F0_MAX = 60.0, 400.0


# --------------------------------------------------------------------------- utils
def _frames(y: np.ndarray, win: int, hop: int) -> np.ndarray:
    if y.size < win:
        y = np.pad(y, (0, win - y.size))
    n = 1 + (y.size - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    return y[idx]


def _hz_to_mel(f):
    return 2595.0 * np.log10(1.0 + np.asarray(f) / 700.0)


def _mel_to_hz(m):
    return 700.0 * (10 ** (np.asarray(m) / 2595.0) - 1.0)


@lru_cache(maxsize=4)
def mel_filterbank(sr: int = SR, n_fft: int = N_FFT, n_mels: int = N_MELS) -> np.ndarray:
    """Matriks segitiga mel (n_mels x n_fft//2+1)."""
    mels = np.linspace(_hz_to_mel(0.0), _hz_to_mel(sr / 2), n_mels + 2)
    hz = _mel_to_hz(mels)
    bins = np.fft.rfftfreq(n_fft, 1.0 / sr)
    fb = np.zeros((n_mels, bins.size), dtype=np.float64)
    for m in range(1, n_mels + 1):
        lo, c, hi = hz[m - 1], hz[m], hz[m + 1]
        up = (bins - lo) / (c - lo)
        down = (hi - bins) / (hi - c)
        fb[m - 1] = np.maximum(0.0, np.minimum(up, down))
    # normalisasi luas (Slaney-style) agar energi tiap band sebanding
    fb *= (2.0 / (hz[2:] - hz[:-2]))[:, None]
    return fb


def _stats(x: np.ndarray) -> tuple[float, float]:
    if x.size == 0:
        return 0.0, 0.0
    return float(np.mean(x)), float(np.std(x))


# ------------------------------------------------------------------ frame features
def spectral_frames(y: np.ndarray, sr: int = SR) -> dict[str, np.ndarray]:
    emph = np.append(y[0], y[1:] - 0.97 * y[:-1]) if y.size > 1 else y
    fr = _frames(emph, WIN, HOP) * np.hamming(WIN)[None, :]
    spec = np.abs(rfft(fr, n=N_FFT, axis=1)) ** 2  # (T, F)
    mel = spec @ mel_filterbank(sr).T
    logmel = np.log(mel + 1e-10)
    mfcc = dct(logmel, type=2, axis=1, norm="ortho")[:, :N_MFCC]
    delta = np.gradient(mfcc, axis=0) if mfcc.shape[0] > 1 else np.zeros_like(mfcc)

    freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
    power = spec.sum(axis=1) + 1e-12
    centroid = (spec @ freqs) / power
    bandwidth = np.sqrt(((freqs[None, :] - centroid[:, None]) ** 2 * spec).sum(axis=1) / power)
    cum = np.cumsum(spec, axis=1)
    rolloff = freqs[np.argmax(cum >= 0.85 * cum[:, -1:], axis=1)]
    flatness = np.exp(np.mean(np.log(spec + 1e-12), axis=1)) / (np.mean(spec, axis=1) + 1e-12)

    raw = _frames(y, WIN, HOP)
    rms = np.sqrt(np.mean(raw**2, axis=1))
    zcr = np.mean(np.abs(np.diff(np.sign(raw), axis=1)) > 0, axis=1)
    return {
        "mfcc": mfcc, "delta": delta, "rms": rms, "zcr": zcr,
        "centroid": centroid, "bandwidth": bandwidth, "rolloff": rolloff, "flatness": flatness,
    }


def pitch_track(y: np.ndarray, sr: int = SR) -> np.ndarray:
    """F0 per frame (Hz) via autokorelasi ternormalisasi; 0 = unvoiced."""
    fr = _frames(y, PITCH_WIN, HOP)
    fr = fr - fr.mean(axis=1, keepdims=True)
    energy = np.sqrt(np.mean(fr**2, axis=1))
    gate = max(1e-4, 0.1 * float(np.percentile(energy, 90))) if energy.size else 1e-4
    n = 2 * PITCH_WIN
    spec = rfft(fr * np.hanning(PITCH_WIN)[None, :], n=n, axis=1)
    ac = irfft(np.abs(spec) ** 2, n=n, axis=1)[:, :PITCH_WIN]
    ac = ac / (ac[:, :1] + 1e-12)
    lo, hi = int(sr / F0_MAX), int(sr / F0_MIN)
    seg = ac[:, lo:hi]
    lag = np.argmax(seg, axis=1) + lo
    peak = seg[np.arange(seg.shape[0]), lag - lo]
    f0 = np.where((peak > 0.45) & (energy > gate), sr / lag, 0.0)
    return f0


# ------------------------------------------------------------------ public API
def _names() -> list[str]:
    n = []
    n += [f"mfcc{i}_mean" for i in range(N_MFCC)] + [f"mfcc{i}_std" for i in range(N_MFCC)]
    n += [f"dmfcc{i}_mean" for i in range(N_MFCC)] + [f"dmfcc{i}_std" for i in range(N_MFCC)]
    n += ["rms_mean", "rms_std", "rms_max"]
    for k in ("zcr", "centroid", "bandwidth", "rolloff", "flatness"):
        n += [f"{k}_mean", f"{k}_std"]
    n += ["f0_mean", "f0_std", "f0_min", "f0_max", "f0_range", "voiced_ratio", "f0_jitter"]
    return n


FEATURE_NAMES: list[str] = _names()
N_FEATURES = len(FEATURE_NAMES)


def extract(y: np.ndarray, sr: int = SR) -> np.ndarray:
    """Satu vektor fitur (N_FEATURES,) float32 untuk potongan audio `y`."""
    if sr != SR:
        raise ValueError(f"features.extract mengharapkan {SR} Hz, dapat {sr}")
    y = np.asarray(y, dtype=np.float64)
    f = spectral_frames(y, sr)
    out: list[float] = []
    out += list(f["mfcc"].mean(0)) + list(f["mfcc"].std(0))
    out += list(f["delta"].mean(0)) + list(f["delta"].std(0))
    rms = f["rms"]
    out += [float(rms.mean()), float(rms.std()), float(rms.max())]
    for k in ("zcr", "centroid", "bandwidth", "rolloff", "flatness"):
        out += list(_stats(f[k]))

    f0 = pitch_track(y, sr)
    v = f0[f0 > 0]
    if v.size >= 2:
        jitter = float(np.mean(np.abs(np.diff(v))) / (np.mean(v) + 1e-9))
        out += [float(v.mean()), float(v.std()), float(v.min()), float(v.max()), float(v.max() - v.min())]
    else:
        jitter = 0.0
        out += [0.0, 0.0, 0.0, 0.0, 0.0]
    out += [float(v.size / max(1, f0.size)), jitter]
    vec = np.asarray(out, dtype=np.float32)
    assert vec.shape == (N_FEATURES,), vec.shape
    return np.nan_to_num(vec)


def segments(y: np.ndarray, sr: int = SR, seconds: float = 3.0, hop_ratio: float = 0.5):
    """Potong audio panjang menjadi jendela `seconds` (overlap 50%). Yield (t_mulai, potongan)."""
    win = int(seconds * sr)
    hop = max(1, int(win * hop_ratio))
    if y.size <= win:
        yield 0.0, y
        return
    start = 0
    while start + win <= y.size:
        yield start / sr, y[start : start + win]
        start += hop
    tail = y.size - start
    if tail > sr:  # sisa > 1 detik tetap dianalisis
        yield (y.size - win) / sr, y[-win:]
