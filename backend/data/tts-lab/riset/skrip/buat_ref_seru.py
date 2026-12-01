"""Referensi suara "seru" untuk seruan ("Wah!", "Asik!"): dua klip senang aktris f yang diawali "Wah".

    cd backend/data/tts-lab
    .venv\\Scripts\\python.exe riset\\skrip\\buat_ref_seru.py

Kenapa: referensi senang yang dipakai versi D (f_48 + f_14) adalah senang yang KALEM (rentang nada ±4–5 semiton),
sehingga "Wah, selamat!" terdengar datar. f_35 dan f_45 diawali "Wah" dengan rentang nada 10,3 dan 8,6 semiton
(log/ref_02.txt). F5 meniru prosodi referensi, jadi seruan diharapkan ikut hidup.
Sumber: Indonesian Emotional Speech (Amalia dkk., 2026), CC BY 4.0.
"""
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[5]
SRC = ROOT / "backend/data/indo_actor/wav/Actor/f/02"
KLIP = [  # teks dikoreksi manual dari transkrip Whisper (log/ref_02.txt)
    ("f_35_happiness.wav", "Wah, akhirnya ada kafe baru yang estetik banget dekat sini."),
    ("f_45_happiness.wav", "Wah, cuacanya cerah banget, pas banget buat kita pergi piknik."),
]
SR = 24000


def main() -> None:
    bagian, teks = [], []
    for nama, t in KLIP:
        y, sr = sf.read(SRC / nama, dtype="float32")
        y = y.mean(1) if y.ndim > 1 else y
        y = librosa.resample(y, orig_sr=sr, target_sr=SR)
        y, _ = librosa.effects.trim(y, top_db=35)
        bagian += [y, np.zeros(int(0.35 * SR), np.float32)]
        teks.append(t)
    y = np.concatenate(bagian[:-1])
    y = y / (np.abs(y).max() + 1e-6) * 0.95
    for tujuan in (ROOT / "tts/suara",):
        sf.write(tujuan / "seru.wav", y, SR)
        (tujuan / "seru.txt").write_text(" ".join(teks) + "\n", encoding="utf-8")
    print(f"seru.wav {len(y) / SR:.1f} dtk: {' '.join(teks)}")


if __name__ == "__main__":
    main()
