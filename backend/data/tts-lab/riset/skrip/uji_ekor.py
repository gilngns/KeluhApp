"""Uji 'ruang ekor': durasi = perkiraan F5 + EKOR detik. Ukur berapa kalimat yang ujungnya terpotong."""
import sys

sys.path.insert(0, r"c:/Users/NITRO 5/Downloads/echomirror/echomirror/backend/data/tts-lab")
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from f5_tts.infer.utils_infer import preprocess_ref_audio_text  # noqa: E402

import personality_engine as pe  # noqa: E402

eng = pe.PersonalityEngine()
kalimat = [k for n in pe.DEMO.values() for k in pe.parse_naskah(n)]


def perkiraan(e: pe.Emosi, teks: str) -> float:
    ref_wav, ref_teks, _ = eng._ref[e.suara]
    path, rt = preprocess_ref_audio_text(ref_wav, ref_teks, show_info=lambda *_: None)
    r = sf.info(path).duration
    return r + r / len(rt.encode("utf-8")) * len(teks.encode("utf-8")) / e.speed


def ujung_db(y: np.ndarray, sr: int) -> float:
    ekor = y[-int(0.05 * sr):]
    return 20 * np.log10(np.sqrt(np.mean(ekor ** 2)) / (np.abs(y).max() + 1e-9) + 1e-9)


for ekor in (0.0, 0.2, 0.35, 0.5):
    potong, cocok_total, tempo = 0, [], []
    for k in kalimat:
        e = pe.EMOSI[k.emosi]
        ref_wav, ref_teks, _ = eng._ref[e.suara]
        wav, sr, _ = eng.tts.infer(ref_file=ref_wav, ref_text=ref_teks, gen_text=k.teks, nfe_step=pe.NFE_STEP,
                                   cfg_strength=e.cfg, fix_duration=perkiraan(e, k.teks) + ekor, seed=pe.SEED,
                                   remove_silence=False, show_info=lambda *_: None)
        y = np.asarray(wav, dtype=np.float32)
        potong += ujung_db(y, sr) > -24
        rapi = pe._rapikan(y, sr)
        tempo.append(len(k.teks) / (len(rapi) / sr))
        cocok_total.append(eng.pemeriksa.kecocokan(rapi, sr, k.teks)[0])
    print(f"ekor {ekor:.2f} dtk: terpotong {potong}/{len(kalimat)}, cocok rata {np.mean(cocok_total):.2f}, "
          f"tempo bicara {np.mean(tempo):.1f} huruf/dtk", flush=True)
