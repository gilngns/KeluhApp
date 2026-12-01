import sys
sys.path.insert(0, r"c:/Users/NITRO 5/Downloads/echomirror/echomirror/backend/data/tts-lab")
import numpy as np
import personality_engine as pe
eng = pe.PersonalityEngine()
ref_wav, ref_teks, _ = eng._ref["netral"]
ekor = " Mungkin kasih jeda dulu, sebelum ngobrol lagi sama mereka. Kamu nggak sendirian."
for awal in ["Perasaanmu wajar kok.", "Perasaan kamu wajar kok.", "Wajar kok kamu ngerasa gitu."]:
    benar = 0
    for seed in range(7, 13):
        wav, sr, _ = eng.tts.infer(ref_file=ref_wav, ref_text=ref_teks, gen_text=awal + ekor, nfe_step=pe.NFE_STEP,
                                   cfg_strength=2.0, speed=1.0, seed=seed, remove_silence=False, show_info=lambda *_: None)
        rapi = pe._rapikan(np.asarray(wav, dtype=np.float32), sr)
        c, b, d = eng.pemeriksa.kecocokan(rapi, sr, awal + ekor)
        benar += "wajar" in pe._kata(d)
        if seed < 9: print("   ", seed, f"{c:.2f}", d[:45], flush=True)
    print(f"{awal}: 'wajar' terdengar {benar}/6", flush=True)
