import sys, io, contextlib
sys.path.insert(0, r"c:/Users/NITRO 5/Downloads/echomirror/echomirror/backend/data/tts-lab")
import numpy as np
import personality_engine as pe
eng = pe.PersonalityEngine()
for nama in ("keluarga", "presentasi", "kabar_baik"):
    for k in pe.parse_naskah(pe.DEMO[nama]):
        with contextlib.redirect_stdout(io.StringIO()):
            y, sr = eng._kalimat(k)
        print(f"{nama:10s} {k.emosi:6s} puncak {np.abs(y).max():.2f} rms {20*np.log10(np.sqrt(np.mean(y**2))):.1f} dB", flush=True)
