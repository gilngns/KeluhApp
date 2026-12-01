"""Buat audio uji STT dari naskah (F5, pemeriksa Whisper DIMATIKAN agar tidak bias ke Whisper).

    cd backend/data/tts-lab
    .venv\\Scripts\\python.exe riset\\skrip\\buat_audio_stt.py

Keluaran: backend/data/stt/sintetis/<nama>_<varian>.wav + <nama>.txt (naskah = rujukan).
Varian: normal, pelan (−20 dB + derau −50 dBFS), cepat (1,2×, kata lebih tersambung).
CATATAN: suara sintetis, bukan rekaman manusia. Angka WER dari sini hanya untuk membandingkan setelan
satu sama lain, bukan klaim akurasi pada pengguna sungguhan.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]           # folder proyek
sys.path.insert(0, str(ROOT / "tts"))
os.environ.setdefault("ECHO_TTS_MODEL_DIR", str(ROOT / "backend/data/tts-lab/model"))

import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

import engine as eng  # noqa: E402

eng.VERIFIKASI = False
OUT = ROOT / "backend/data/stt/sintetis"
NASKAH = {**{p.stem: p.read_text(encoding="utf-8").strip() for p in (ROOT / "backend/data/stt").glob("naskah*.txt")},
          "naskah4_lisan": "Eee, jadi gini. Hmm, aku tuh sebenernya capek banget, kayak, nggak tau lagi harus gimana. "
                           "Udah, udah dicoba semua, tapi ya gitu deh."}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    e = eng.PersonalityEngine()
    rng = np.random.default_rng(7)
    for nama, teks in NASKAH.items():
        (OUT / f"{nama}.txt").write_text(teks, encoding="utf-8")
        y, sr = e.bacakan(f"[netral] {teks}")
        y16 = librosa.resample(y, orig_sr=sr, target_sr=16000)
        varian = {
            "normal": y16,
            "pelan": y16 * 10 ** (-20 / 20) + rng.normal(0, 10 ** (-50 / 20), len(y16)).astype(np.float32),
            "cepat": librosa.effects.time_stretch(y16, rate=1.2),
        }
        for v, a in varian.items():
            sf.write(OUT / f"{nama}_{v}.wav", a.astype(np.float32), 16000)
        print(nama, f"{len(y16) / 16000:.1f} dtk", flush=True)


if __name__ == "__main__":
    main()
