"""Ukur laju bicara (huruf/dtk) tiap klip emosi aktris f. Pakai: python ukur_klip.py <folder> <pola>"""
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
    dur = ws[-1].end - ws[0].start
    rms = 20 * np.log10(np.sqrt(np.mean(y**2)) + 1e-9)
    rows.append((len(teks) / max(dur, 0.1), dur, rms, os.path.basename(f), teks))
for r in sorted(rows):
    print(f"{r[0]:5.1f} ch/s {r[1]:4.1f}s {r[2]:6.1f}dB {r[3]:22s} {r[4]}")
