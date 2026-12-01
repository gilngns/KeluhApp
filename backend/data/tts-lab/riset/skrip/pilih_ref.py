"""Pilih klip referensi berdasarkan data: laju bicara, rentang nada (robust), kejelasan (Whisper).
Pakai: python pilih_ref.py <folder> <pola>"""
import glob
import os
import sys

import librosa
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

folder, pola = sys.argv[1], sys.argv[2]
m = WhisperModel("small", device="cpu", compute_type="int8")
rows = []
for f in sorted(glob.glob(os.path.join(folder, pola))):
    y, sr = sf.read(f, dtype="float32")
    if y.ndim > 1:
        y = y.mean(1)
    y = librosa.resample(y, orig_sr=sr, target_sr=16000)
    seg, _ = m.transcribe(y, language="id", word_timestamps=True, beam_size=5)
    ws = [w for s in seg for w in s.words]
    if not ws:
        continue
    teks = "".join(w.word for w in ws).strip()
    a, b = ws[0].start, ws[-1].end
    dur = b - a
    yy = y[int(a * 16000):int(b * 16000)]
    f0, v, prob = librosa.pyin(yy, fmin=120, fmax=500, sr=16000, frame_length=1024, hop_length=160)
    ok = v & np.isfinite(f0) & (prob > 0.5)          # hanya frame yang yakin → buang salah deteksi oktaf
    if ok.sum() < 30:
        continue
    st = 12 * np.log2(f0[ok] / 100)
    med = np.median(st)
    okt = np.mean(np.abs(st - med) > 9) * 100         # % frame yang kemungkinan loncat oktaf
    rentang = np.percentile(st, 90) - np.percentile(st, 10)
    rows.append((rentang, len(teks) / dur, dur, okt, os.path.basename(f), teks))
print(f"{'rentang':>7s} {'ch/s':>5s} {'dtk':>4s} {'okt%':>5s}")
for r in sorted(rows, reverse=True):
    print(f"{r[0]:7.1f} {r[1]:5.1f} {r[2]:4.1f} {r[3]:5.1f} {r[4]:22s} {r[5]}")
print("median rentang:", round(float(np.median([r[0] for r in rows])), 1))
