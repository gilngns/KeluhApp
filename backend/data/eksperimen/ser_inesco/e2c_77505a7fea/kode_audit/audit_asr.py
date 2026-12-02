"""Uji petik: apakah audio nomor kalimat yang sama berisi teks yang sama di 4 penutur? Whisper small lokal (cache), CPU, offline."""
import os, sys, difflib, re, csv
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
from faster_whisper import WhisperModel
sys.path.insert(0, ".")
from app import audio
S = sys.argv[1]
j = list(csv.DictReader(open(f"{S}/manifest_gabung.csv", encoding="utf-8")))
kal = list(csv.DictReader(open(f"{S}/kalimat.csv", encoding="utf-8")))
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", str(s).lower())).strip()
semua = [(int(k["no"]), norm(k["teks"])) for k in kal]
rng = np.random.default_rng(2027)
pilih = []
for tp in ["Happiness", "Anger", "Sadness"]:
    nos = sorted({int(r["kalimat_no"]) for r in j if r["tipe"] == tp}); pilih += [int(x) for x in rng.choice(nos, 4, replace=False)]
pilih += [228, 368]
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=6)
out = []
for no in pilih:
    for r in sorted([r for r in j if int(r["kalimat_no"]) == no], key=lambda r: r["penutur"]):
        y = audio.decode_bytes(open(f"data/inesco/{r['path']}", "rb").read())
        seg, _ = m.transcribe(y, language="id", beam_size=5, vad_filter=False)
        hyp = norm(" ".join(s.text for s in seg))
        best = max((difflib.SequenceMatcher(None, t, hyp).ratio(), n) for n, t in semua)
        cocok = best[1] == no or (no in (228, 368) and best[1] in (228, 368))
        out.append({"no": no, "tipe": r["tipe"], "penutur": r["penutur"], "teks": r["teks"], "asr": hyp,
                    "rasio_ke_teksnya": round(difflib.SequenceMatcher(None, norm(r["teks"]), hyp).ratio(), 2),
                    "no_terbaik": best[1], "cocok_teks_sendiri": cocok})
        print(f"{no:3d} {r['tipe'][:3]} {r['penutur']} r={out[-1]['rasio_ke_teksnya']:.2f} terbaik={best[1]:3d} {'OK ' if cocok else 'BEDA'} | {r['teks'][:40]!r} | {hyp[:40]!r}", flush=True)
with open(f"{S}/uji_petik_asr.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print("\nfile:", len(out), "| ASR paling mirip ke teks kalimatnya sendiri (dari 600):", sum(o["cocok_teks_sendiri"] for o in out),
      "| rasio median:", float(np.median([o["rasio_ke_teksnya"] for o in out])))
