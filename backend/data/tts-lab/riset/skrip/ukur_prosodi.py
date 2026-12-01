"""Bandingkan prosodi (intonasi & ritme) file TTS dengan rekaman manusia.
Pakai: python ukur_prosodi.py <label>=<glob> [<label>=<glob> ...]"""
import glob
import sys

import librosa
import numpy as np
import soundfile as sf


def ukur(path: str) -> dict:
    y, sr = sf.read(path, dtype="float32")
    if y.ndim > 1:
        y = y.mean(1)
    y = librosa.resample(y, orig_sr=sr, target_sr=16000)
    sr = 16000
    hop = 160  # 10 ms
    f0, vflag, prob = librosa.pyin(y, fmin=120, fmax=500, sr=sr, frame_length=1024, hop_length=hop)
    st = 12 * np.log2(f0 / 100.0)  # semiton
    v = vflag & np.isfinite(st) & (prob > 0.5)
    if v.sum() < 20:
        return {}
    sv = st[v]
    # lompatan nada antar frame bersuara berurutan (> 3 semiton dalam 10 ms = patah/glitch)
    cons = v[1:] & v[:-1]
    d = np.abs(np.diff(st))[cons]
    # segmen bersuara: berapa banyak per detik & panjang rata-rata (ucapan terputus-putus = banyak segmen pendek)
    seg, n = [], 0
    for b in v:
        if b:
            n += 1
        elif n:
            seg.append(n)
            n = 0
    if n:
        seg.append(n)
    seg = np.array(seg) * 0.01
    dur = len(y) / sr
    # kecepatan perubahan nada (semiton/dtk), median — ucapan monoton ≈ kecil, robotik/meloncat ≈ besar
    lereng = np.median(d) / 0.01 if d.size else 0
    return {
        "rentang_st": np.percentile(sv, 90) - np.percentile(sv, 10),
        "sd_st": sv.std(),
        "median_hz": float(np.median(f0[v])),
        "patah_per_dtk": (d > 3).sum() / dur,
        "lereng_st_dtk": lereng,
        "seg_per_dtk": len(seg) / dur,
        "seg_pendek%": 100 * (seg < 0.06).mean(),
        "seg_rata_dtk": seg.mean(),
    }


def main() -> None:
    kolom = None
    for arg in sys.argv[1:]:
        label, pola = arg.split("=", 1)
        hasil = [r for f in sorted(glob.glob(pola)) if (r := ukur(f))]
        if not hasil:
            print(label, "kosong")
            continue
        kolom = kolom or list(hasil[0])
        rata = {k: np.mean([h[k] for h in hasil]) for k in kolom}
        print(f"{label:14s} n={len(hasil):2d} " + "  ".join(f"{k}={rata[k]:.2f}" for k in kolom))


main()
