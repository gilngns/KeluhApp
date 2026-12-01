"""Evaluasi perkiraan emosi: kata saja vs suara saja vs gabungan (app/affect.py).

    cd backend
    python -m scripts.affect_eval --n 12

Data: rekaman aktor Indonesian Emotional Speech (aktris "f" + aktor "m"), label emosi dari dataset:
netral, senang (happiness), sedih, cemas (fear), marah (anger). Transkrip dibuat Whisper (setelan aplikasi).

PERINGATAN KEBOCORAN: model suara dilatih juga dengan rekaman aktor ini (mode gabungan), jadi angka "suara saja"
dan "gabungan" di sini TERLALU OPTIMIS. Angka jujur model suara pada pembicara Indonesia yang belum pernah
didengar ada di backend/ml/README.md (24,5%, 7 kelas). "Kata saja" tidak bocor (kamus dibuat sebelum uji).
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np

from app import affect, audio
from app.emotion import emotion_model
from app.transcribe import transcriber

FOLDER = {"01": "netral", "02": "senang", "03": "sedih", "04": "cemas", "05": "marah"}


def f1_macro(y: list[str], p: list[str]) -> float:
    f1 = []
    for k in affect.KELAS:
        tp = sum(a == k and b == k for a, b in zip(y, p))
        fp = sum(a != k and b == k for a, b in zip(y, p))
        fn = sum(a == k and b != k for a, b in zip(y, p))
        f1.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return float(np.mean(f1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=12, help="klip per emosi per aktor")
    a = ap.parse_args()
    rows = []
    for aktor in ("f", "m"):
        for kode, label in FOLDER.items():
            for f in sorted(glob.glob(f"data/indo_actor/wav/Actor/{aktor}/{kode}/*.wav"))[: a.n]:
                y = audio.decode_bytes(Path(f).read_bytes())
                y = audio.peak_normalize(y[: 30 * 16000])
                teks = transcriber.transcribe(y)["text"]
                vok = emotion_model.analyze(y).to_dict()
                kata = affect.dari_kata(teks)
                suara = affect.dari_suara(vok["emotions"])
                gab = affect.perkirakan(teks, vok)
                rows.append({"file": Path(f).name, "label": label, "teks": teks,
                             "kata": max(kata, key=kata.get) if kata else "netral",
                             "suara": max(suara, key=suara.get), "gabungan": gab["label"], "pasti": gab["pasti"]})
                print(f"{label:7s} kata={rows[-1]['kata']:7s} suara={rows[-1]['suara']:7s} "
                      f"gab={gab['label']:7s}{'' if gab['pasti'] else '?'} | {teks[:70]}", flush=True)
    y = [r["label"] for r in rows]
    print(f"\n{len(rows)} klip, 5 kelas (acak = 20%)")
    for k in ("kata", "suara", "gabungan"):
        p = [r[k] for r in rows]
        print(f"  {k:9s} akurasi {np.mean([a == b for a, b in zip(y, p)]):.1%}  macro-F1 {f1_macro(y, p):.3f}")
    pasti = [r for r in rows if r["pasti"]]
    if pasti:
        print(f"  gabungan, hanya yang 'pasti' ({len(pasti)}/{len(rows)}): "
              f"akurasi {np.mean([r['label'] == r['gabungan'] for r in pasti]):.1%}")
    for k in affect.KELAS:
        sub = [r for r in rows if r["label"] == k]
        print(f"  {k:7s} n={len(sub):2d}  kata {np.mean([r['kata'] == k for r in sub]):5.0%}  "
              f"suara {np.mean([r['suara'] == k for r in sub]):5.0%}  gab {np.mean([r['gabungan'] == k for r in sub]):5.0%}")
    Path("data/stt/hasil_afek.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
