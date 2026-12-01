import sys, types
sys.modules["torch"] = types.ModuleType("torch"); sys.modules["torchaudio"] = types.ModuleType("torchaudio")
api = types.ModuleType("f5_tts.api"); api.F5TTS = object; sys.modules["f5_tts"] = types.ModuleType("f5_tts"); sys.modules["f5_tts.api"] = api
sys.path.insert(0, ".")
import personality_engine as pe
for n, t in pe.DEMO.items():
    print(n)
    for k in pe.parse_naskah(t):
        print(f"   [{k.emosi:6}] {k.teks!r} pelan={k.pelan}")
for t in ["[netral] Perasaanmu wajar, kok.", "[hangat] Malam ini istirahat yang cukup, ya. Kamu pantas.",
          "[netral] Iya, aku ngerti kok.", "[sedih] Ya ampun... berat banget, sih."]:
    print(t, "->", [k.teks for k in pe.parse_naskah(t)])
