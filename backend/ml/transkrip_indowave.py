"""TASK 10A-L3: transkripsi IndoWave HANYA untuk audit isi ucapan (kebocoran naskah antarpenutur).

Transkrip tidak dipakai sebagai fitur model dan tidak mengubah label. Whisper lokal (cache), CPU int8, bahasa dikunci
"id", tanpa initial prompt, tanpa konteks antar-file. Hasil ditambahkan per file ke JSONL (resume: file yang sudah ada
dilewati). Audio dibaca seperti pipeline eksperimen: decode_file -> trim_silence -> peak_normalize.

  python -m ml.transkrip_indowave --model small --maks-detik 540   # ulangi sampai "SEMUA SELESAI"
  python -m ml.transkrip_indowave --model small --analisis          # hanya analisis, tanpa inferensi
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
os.chdir(AKAR)
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from app import audio as A  # noqa: E402
from app import features  # noqa: E402
from ml import train_emotion as te  # noqa: E402

DIR = AKAR / "data" / "eksperimen" / "eval_ser" / "l3_rencana_v1"
OPSI = {"language": "id", "beam_size": 5, "temperature": 0.0, "condition_on_previous_text": False,
        "vad_filter": False, "without_timestamps": True}


def daftar() -> list[dict]:
    out = []
    for p, lab, spk in te.index_indowave(Path("data/indowave")):
        a, e, it, rep = p.stem.split("-")
        out.append({"path": p.as_posix(), "penutur": a, "emosi": e, "intensitas": it, "ulangan": rep, "label": lab})
    return sorted(out, key=lambda r: r["path"])


def jsonl(model: str) -> Path:
    return DIR / f"transkrip_indowave_{model}.jsonl"


def baca(model: str) -> dict[str, dict]:
    p = jsonl(model)
    if not p.exists():
        return {}
    return {r["path"]: r for r in (json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip())}


def transkrip(model: str, maks: float) -> None:
    from faster_whisper import WhisperModel
    sudah = baca(model)
    sisa = [r for r in daftar() if r["path"] not in sudah]
    if not sisa:
        print("SEMUA SELESAI")
        return
    m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=6, local_files_only=True)
    t0 = time.time()
    with open(jsonl(model), "a", encoding="utf-8") as fh:
        for n, r in enumerate(sisa, 1):
            y = A.peak_normalize(A.trim_silence(A.decode_file(Path(r["path"]), features.SR)))
            segs, _ = m.transcribe(y, **OPSI)
            segs = list(segs)
            teks = " ".join(s.text.strip() for s in segs).strip()
            lp = float(np.mean([s.avg_logprob for s in segs])) if segs else None
            fh.write(json.dumps({**r, "teks": teks, "avg_logprob": lp, "durasi": round(len(y) / features.SR, 2),
                                 "model": model}, ensure_ascii=False) + "\n")
            fh.flush()
            if n % 20 == 0:
                print(f"  {n}/{len(sisa)} ({time.time() - t0:.0f} dtk)", flush=True)
            if time.time() - t0 > maks:
                print(f"Berhenti terencana: {n} file diproses, sisa {len(sisa) - n}. Jalankan lagi untuk melanjutkan.")
                return
    print("SEMUA SELESAI")


# ------------------------------------------------------------------ analisis (tanpa inferensi)
def norm(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t.lower())).strip()


def mirip(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def analisis(model: str, ambang: float = 0.8) -> dict:
    rr = sorted(baca(model).values(), key=lambda r: r["path"])
    n = len(rr)
    t = [norm(r["teks"]) for r in rr]
    S = np.array([[mirip(a, b) if i < j else 0.0 for j, b in enumerate(t)] for i, a in enumerate(t)])
    S = S + S.T
    spk = np.array([r["penutur"] for r in rr])
    emo = np.array([r["emosi"] for r in rr])
    ints = np.array([r["intensitas"] for r in rr])
    rep = np.array([r["ulangan"] for r in rr])
    lintas = (spk[:, None] != spk[None]) & np.triu(np.ones((n, n), bool), 1)
    se = emo[:, None] == emo[None]
    kode = se & (ints[:, None] == ints[None]) & (rep[:, None] == rep[None])
    grup = {"lintas penutur, kode lengkap sama (emosi+intensitas+ulangan)": lintas & kode,
            "lintas penutur, emosi sama, kode lain": lintas & se & ~kode,
            "lintas penutur, emosi beda": lintas & ~se}
    hasil = {"model": model, "n_file": n, "opsi": OPSI, "ambang_mirip": ambang,
             "kosong": int(sum(not x for x in t)), "teks_unik": len(set(t)),
             "panjang_kata_median": float(np.median([len(x.split()) for x in t]))}
    hasil["pasangan"] = {k: {"n": int(m.sum()), "kemiripan_rata": float(S[m].mean()), "median": float(np.median(S[m])),
                             "porsi_>=ambang": float((S[m] >= ambang).mean()), "porsi_identik": float((S[m] >= 0.999).mean())}
                         for k, m in grup.items()}
    # kalimat dominan: kelompokkan teks yang mirip (penautan ke wakil pertama)
    wakil, kel = [], np.zeros(n, int)
    for i in range(n):
        for k, w in enumerate(wakil):
            if S[i, w] >= ambang:
                kel[i] = k
                break
        else:
            wakil.append(i)
            kel[i] = len(wakil) - 1
    urut = Counter(kel.tolist()).most_common()
    hasil["n_kelompok_teks"] = len(wakil)
    hasil["kelompok_terbesar"] = [
        {"wakil": rr[wakil[k]]["teks"], "n_file": c, "n_penutur": len({spk[i] for i in np.flatnonzero(kel == k)}),
         "emosi": dict(Counter(emo[kel == k].tolist())), "ulangan": dict(Counter(rep[kel == k].tolist())),
         "intensitas": dict(Counter(ints[kel == k].tolist()))} for k, c in urut[:15]]
    besar = [k for k, c in urut if len({spk[i] for i in np.flatnonzero(kel == k)}) >= 8]
    hasil["cakupan_kelompok_dipakai_>=8_penutur"] = {"n_kelompok": len(besar), "porsi_file": float(np.isin(kel, besar).mean())}
    per = defaultdict(dict)
    for s in sorted(set(spk.tolist())):
        for e in sorted(set(emo.tolist())):
            m = (spk == s) & (emo == e)
            per[s][e] = len(set(kel[m].tolist()))
    hasil["kelompok_berbeda_per_penutur_per_emosi"] = per
    for nama, kolom in (("emosi", emo), ("ulangan", rep), ("intensitas", ints)):
        # seberapa baik kelompok teks menentukan faktor (kemurnian berbobot)
        hasil[f"kemurnian_kelompok_terhadap_{nama}"] = float(sum(Counter(kolom[kel == k].tolist()).most_common(1)[0][1]
                                                                 for k, _ in urut) / n)
    contoh = []
    idx = np.argwhere(grup["lintas penutur, kode lengkap sama (emosi+intensitas+ulangan)"])
    rng = np.random.default_rng(0)
    for i, j in idx[rng.choice(len(idx), 8, replace=False)]:
        contoh.append({"a": f"{rr[i]['penutur']}-{rr[i]['emosi']}-{rr[i]['intensitas']}-{rr[i]['ulangan']}: {rr[i]['teks']}",
                       "b": f"{rr[j]['penutur']}-{rr[j]['emosi']}-{rr[j]['intensitas']}-{rr[j]['ulangan']}: {rr[j]['teks']}",
                       "kemiripan": round(float(S[i, j]), 2)})
    hasil["contoh_pasangan_kode_sama"] = contoh
    hasil["contoh_per_emosi"] = {e: [rr[i]["teks"] for i in np.flatnonzero(emo == e)[::9][:6]] for e in sorted(set(emo))}
    (DIR / f"transkrip_analisis_{model}.json").write_text(json.dumps(hasil, indent=1, ensure_ascii=False), encoding="utf-8")
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="small", choices=["small", "base"])
    ap.add_argument("--maks-detik", type=float, default=540, dest="maks")
    ap.add_argument("--analisis", action="store_true")
    a = ap.parse_args(argv)
    DIR.mkdir(parents=True, exist_ok=True)
    if a.analisis:
        print(json.dumps(analisis(a.model), indent=1, ensure_ascii=False))
    else:
        transkrip(a.model, a.maks)


if __name__ == "__main__":
    main()
