"""Cari setelan suara senang yang konsisten mengucapkan 'sidang' (6 seed per setelan)."""
import sys

sys.path.insert(0, r"c:/Users/NITRO 5/Downloads/echomirror/echomirror/backend/data/tts-lab")
import numpy as np  # noqa: E402

import personality_engine as pe  # noqa: E402

eng = pe.PersonalityEngine()
teks = pe.parse_naskah("[senang] Wah, selamat ya! Akhirnya kamu lulus sidang!")[0].teks
ref_wav, ref_teks, _ = eng._ref["senang"]
for speed in (0.70, 0.80, 0.90):
    for cfg in (2.0, 2.5, 3.0):
        benar, contoh = 0, []
        for seed in range(7, 13):
            wav, sr, _ = eng.tts.infer(ref_file=ref_wav, ref_text=ref_teks, gen_text=teks, nfe_step=pe.NFE_STEP,
                                       cfg_strength=cfg, speed=speed, seed=seed, remove_silence=False,
                                       show_info=lambda *_: None)
            rapi = pe._rapikan(np.asarray(wav, dtype=np.float32), sr)
            cocok, bocor, dengar = eng.pemeriksa.kecocokan(rapi, sr, teks)
            ok = "sidang" in pe._kata(dengar) and cocok >= 0.99
            benar += ok
            contoh.append(dengar)
        print(f"speed {speed:.2f} cfg {cfg:.1f}: benar {benar}/6 | {contoh[0]} | {contoh[1]}", flush=True)
