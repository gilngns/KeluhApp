"""Agregasi multi-seed eksperimen normalisasi SER dan penilaian K1-K5, TANPA inferensi: hanya membaca laporan.json.

Semua ambang, seed, nama folder run, laporan rujukan, sidik split, dan sidik kode dibaca dari protokol yang dikunci
SEBELUM run (data/eksperimen/eval_ser/protokol_norm_v1.json). Skrip berhenti keras bila ada run yang hilang atau
tidak setara; tidak ada verdict parsial. Δ = lengan - baseline pada seed model yang sama. Semua metrik verdict
dihitung dari confusion matrix (argmax) mode riset, jadi tidak bergantung pada pembulatan laporan.

Contoh (dari folder backend):
  python -m ml.agregat_ser --cek-kontrol      # run baseline seed 42 (kode baru) harus identik dengan rujukan
  python -m ml.agregat_ser                    # setelah 10 run lengkap: menulis agregat_norm_v1.{json,md}
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from ml.banding_ser import TidakSetara, periksa_setara, perlakuan

AKAR_BACKEND = Path(__file__).resolve().parent.parent
PROTOKOL = AKAR_BACKEND / "data" / "eksperimen" / "eval_ser" / "protokol_norm_v1.json"
TOL = 1e-12
# kunci yang boleh HANYA ada / berbeda pada run kontrol dibanding laporan rujukan (kode lama)
KUNCI_BARU = ("bobot_kelas", "sidik_split", "normalisasi", "seed_model", "sidik_kode")
KONFIG_BARU = ("bobot_kelas", "normalisasi", "seed_model")


def _wajib(syarat: bool, pesan: str) -> None:
    if not syarat:
        raise TidakSetara(pesan)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def muat(folder: Path) -> dict:
    p = folder / "laporan.json"
    _wajib(p.exists(), f"laporan belum ada: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ kontrol baseline
def beda_daun(a, b, jalur: str = "") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{jalur}/{k} (hanya di salah satu)")
            else:
                out += beda_daun(a[k], b[k], f"{jalur}/{k}")
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in beda_daun(x, y, f"{jalur}[{i}]")]
    return [] if a == b else [f"{jalur}: {a!r} != {b!r}"]


def cek_kontrol(rujukan: dict, kontrol: dict) -> list[str]:
    """Semua isi laporan kontrol harus sama dengan rujukan, kecuali waktu, folder keluaran, dan kunci catatan baru."""
    def bersih(lap: dict) -> dict:
        x = {k: v for k, v in lap.items() if k not in KUNCI_BARU + ("waktu",)}
        x["konfigurasi"] = {k: v for k, v in lap["konfigurasi"].items() if k not in KONFIG_BARU + ("out",)}
        return x

    return beda_daun(bersih(rujukan), bersih(kontrol))


# ------------------------------------------------------------------ metrik dari confusion
def metrik_kelompok(lap: dict, split: str, grup: str, mode: str = "riset") -> dict:
    m = lap["mode"][mode]["hasil"][split]["terkalibrasi"][grup]
    kelas = m["confusion"]["label"]
    C = np.asarray(m["confusion"]["baris_benar_kolom_prediksi"], dtype=float)
    sup = C.sum(1)
    recall = {k: float(C[i, i] / sup[i]) for i, k in enumerate(kelas) if sup[i]}
    return {"ba": float(np.mean(list(recall.values()))), "recall": recall,
            "porsi_negatif_aktif": float(C[:, kelas.index("negatif_aktif")].sum() / C.sum()),
            "ece": m["ece"], "nll": m["nll"], "n_file": m["n_file"]}


def deret(runs: dict, seeds: list[int], ambil) -> tuple[np.ndarray, np.ndarray]:
    b = np.array([ambil(runs["baseline"][s]) for s in seeds], dtype=float)
    a = np.array([ambil(runs["lengan"][s]) for s in seeds], dtype=float)
    return b, a


def ringkas(b: np.ndarray, a: np.ndarray) -> dict:
    d = a - b
    return {"baseline_rata": float(b.mean()), "baseline_sd": float(b.std(ddof=1)),
            "lengan_rata": float(a.mean()), "lengan_sd": float(a.std(ddof=1)),
            "delta_rata": float(d.mean()), "delta_per_seed": [float(x) for x in d],
            "n_seed_naik": int((d > TOL).sum())}


# ------------------------------------------------------------------ kriteria
def nilai_kriteria(runs: dict, pro: dict) -> dict:
    seeds, k = pro["seed_model"], pro["kriteria"]
    indo = k["dataset_indonesia"]
    ref = runs["baseline"][seeds[0]]

    def seri(split, grup, ambil, mode="riset"):
        return ringkas(*deret(runs, seeds, lambda lap: ambil(metrik_kelompok(lap, split, grup, mode))))

    ada = {ds: metrik_kelompok(ref, "uji_indo", f"dataset={ds}")["recall"] for ds in indo}

    k1 = {}
    for ds in indo:
        r = seri("uji_indo", f"dataset={ds}", lambda m: m["ba"])
        r["ambang_delta"] = max(k["K1"]["delta_min"], k["K1"]["faktor_sd_baseline"] * r["baseline_sd"])
        r["lulus"] = bool(r["delta_rata"] >= r["ambang_delta"] - TOL and r["n_seed_naik"] >= k["K1"]["seed_naik_min"])
        k1[ds] = r

    r = seri("uji_indo", f"dataset={k['K2']['dataset']}", lambda m: m["porsi_negatif_aktif"])
    r["lulus"] = bool(r["delta_rata"] <= -k["K2"]["turun_min"] + TOL)
    k2 = r

    k3 = {"gabungan": {}, "per_dataset": {}}
    for c in k["K3"]["kelas"]:
        r = seri("uji_indo", "semua", lambda m, c=c: m["recall"][c])
        r["lulus"] = bool(r["delta_rata"] >= k["K3"]["naik_min_gabungan"] - TOL)
        k3["gabungan"][c] = r
        for ds in indo:
            if c in ada[ds]:
                r = seri("uji_indo", f"dataset={ds}", lambda m, c=c: m["recall"][c])
                r["lulus"] = bool(r["delta_rata"] >= -k["K3"]["turun_maks_per_dataset"] - TOL)
                k3["per_dataset"][f"{ds}/{c}"] = r

    k4 = {}
    for ds in indo:
        for c in k["K4"]["kelas"]:
            if c in ada[ds]:
                r = seri("uji_indo", f"dataset={ds}", lambda m, c=c: m["recall"][c])
                r["lulus"] = bool(r["delta_rata"] >= -k["K4"]["turun_maks"] - TOL)
                k4[f"{ds}/{c}"] = r

    k5 = seri(k["K5"]["split"], k["K5"]["kelompok"], lambda m: m["ba"])
    k5["lulus"] = bool(k5["delta_rata"] >= -k["K5"]["turun_maks"] - TOL)

    lulus = {"K1": all(v["lulus"] for v in k1.values()), "K2": k2["lulus"],
             "K3": all(v["lulus"] for g in k3.values() for v in g.values()),
             "K4": all(v["lulus"] for v in k4.values()), "K5": k5["lulus"]}
    n_k1 = sum(v["lulus"] for v in k1.values())
    if all(lulus.values()):
        verdict = "berhasil"
    elif all(lulus[x] for x in ("K2", "K3", "K4", "K5")) and n_k1 == k["sebagian_n_dataset_k1"]:
        verdict = "sebagian"
    else:
        verdict = "gagal"

    deskriptif = {}
    for mode in ("riset", "produksi"):
        for ds in indo:
            for nama in ("ba", "porsi_negatif_aktif", "ece", "nll"):
                deskriptif[f"{mode}/{ds}/{nama}"] = seri("uji_indo", f"dataset={ds}", lambda m, n=nama: m[n], mode)
    return {"verdict": verdict, "lulus": lulus, "n_dataset_k1_lulus": n_k1,
            "K1": k1, "K2": k2, "K3": k3, "K4": k4, "K5": k5, "deskriptif": deskriptif}


# ------------------------------------------------------------------ pemuatan + pemeriksaan
def muat_semua(pro: dict, akar: Path) -> dict:
    rujukan = muat(akar / pro["rujukan"]["folder"])
    _wajib(sha(akar / pro["rujukan"]["folder"] / "laporan.json") == pro["rujukan"]["sha256_laporan"],
           "laporan rujukan berubah sejak protokol dikunci")
    runs: dict[str, dict] = {"baseline": {}, "lengan": {}}
    for lengan, pola in (("baseline", pro["folder"]["baseline"]), ("lengan", pro["folder"]["lengan"])):
        for s in pro["seed_model"]:
            nama = pola.format(seed=s)
            lap = muat(akar / nama)
            periksa_setara(rujukan, lap)      # konfigurasi, split, jumlah, durasi, label benar per kelompok
            p = perlakuan(lap)
            harap = {"bobot_kelas": "tidak", "seed_model": s,
                     "normalisasi": "tidak" if lengan == "baseline" else pro["normalisasi"]["mode"]}
            _wajib(p == harap, f"{nama}: perlakuan {p} tidak sesuai protokol {harap}")
            _wajib(lap["normalisasi"]["mode"] == harap["normalisasi"] and lap["seed_model"] == s
                   and lap["bobot_kelas"]["mode"] == "tidak", f"{nama}: catatan perlakuan di laporan tidak konsisten")
            _wajib(lap["sidik_split"] == pro["sidik_split"], f"{nama}: sidik split berbeda dari protokol")
            _wajib(lap["sidik_kode"] == pro["sidik_kode"]["run"], f"{nama}: kode berbeda dari yang dikunci")
            runs[lengan][s] = lap
    s0 = pro["seed_kontrol"]
    beda = cek_kontrol(rujukan, runs["baseline"][s0])
    _wajib(not beda, f"baseline seed {s0} tidak identik dengan rujukan: {beda[:5]}")
    return runs


# ------------------------------------------------------------------ markdown
def tulis_md(h: dict, path: Path) -> None:
    L = ["# Agregat multi-seed normalisasi SER", "", f"Protokol SHA-256: `{h['sha256_protokol']}`. Eksploratif.", "",
         f"**Verdict: {h['verdict']}**. " + ", ".join(f"{k} {'lulus' if v else 'TIDAK lulus'}"
                                                      for k, v in h["lulus"].items()), "",
         "Δ = lengan - baseline per seed model (mode riset). sd = antar-seed (ddof=1), bukan antar-penutur.", "",
         "| kriteria | butir | baseline rata (sd) | lengan rata (sd) | Δ rata | seed naik | lulus |",
         "|---|---|---|---|---|---|---|"]

    def baris(kode, butir, r):
        L.append(f"| {kode} | {butir} | {r['baseline_rata']:.3f} ({r['baseline_sd']:.3f}) | "
                 f"{r['lengan_rata']:.3f} ({r['lengan_sd']:.3f}) | {r['delta_rata']:+.3f} | "
                 f"{r['n_seed_naik']}/{len(r['delta_per_seed'])} | {'ya' if r['lulus'] else 'tidak'} |")

    for ds, r in h["K1"].items():
        baris("K1", f"BA {ds} (ambang Δ ≥ {r['ambang_delta']:.3f})", r)
    baris("K2", "porsi prediksi negatif_aktif, aktor Indonesia", h["K2"])
    for c, r in h["K3"]["gabungan"].items():
        baris("K3", f"recall {c}, gabungan Indonesia", r)
    for n, r in h["K3"]["per_dataset"].items():
        baris("K3", f"recall {n}", r)
    for n, r in h["K4"].items():
        baris("K4", f"recall {n}", r)
    baris("K5", "BA uji bahasa Inggris", h["K5"])
    L += ["", "## Deskriptif (tidak ikut verdict)", "",
          "| mode/dataset/metrik | baseline rata (sd) | lengan rata (sd) | Δ rata |", "|---|---|---|---|"]
    L += [f"| {n} | {r['baseline_rata']:.3f} ({r['baseline_sd']:.3f}) | {r['lengan_rata']:.3f} "
          f"({r['lengan_sd']:.3f}) | {r['delta_rata']:+.3f} |" for n, r in h["deskriptif"].items()]
    L += ["", "## Keterbatasan", ""] + [f"- {x}" for x in h["keterbatasan"]]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> dict | None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--protokol", type=Path, default=PROTOKOL)
    ap.add_argument("--akar", type=Path, help="folder berisi run (default: folder protokol)")
    ap.add_argument("--cek-kontrol", action="store_true", dest="cek_kontrol",
                    help="hanya bandingkan run baseline seed kontrol dengan laporan rujukan")
    args = ap.parse_args(argv)
    pro = json.loads(args.protokol.read_text(encoding="utf-8"))
    akar = args.akar or args.protokol.resolve().parent
    try:
        for nama, harap in pro["sidik_kode"]["agregasi"].items():
            _wajib(sha(AKAR_BACKEND / nama) == harap, f"{nama} berubah sejak protokol dikunci")
        if args.cek_kontrol:
            rujukan = muat(akar / pro["rujukan"]["folder"])
            kontrol = muat(akar / pro["folder"]["baseline"].format(seed=pro["seed_kontrol"]))
            beda = cek_kontrol(rujukan, kontrol)
            _wajib(not beda, f"{len(beda)} perbedaan, contoh: {beda[:10]}")
            _wajib(kontrol["sidik_split"] == pro["sidik_split"], "sidik split kontrol berbeda dari protokol")
            _wajib(kontrol["sidik_kode"] == pro["sidik_kode"]["run"], "kode run kontrol berbeda dari yang dikunci")
            print("KONTROL LULUS: identik dengan rujukan (kecuali waktu, folder keluaran, kunci catatan baru); "
                  "sidik split dan sidik kode sesuai protokol.")
            return None
        tujuan = [akar / f"{pro['keluaran_agregat']}.{e}" for e in ("json", "md")]
        for p in tujuan:
            _wajib(not p.exists(), f"{p} sudah ada (tidak ditimpa)")
        runs = muat_semua(pro, akar)
    except TidakSetara as exc:
        raise SystemExit(f"DIHENTIKAN: {exc}")
    h = {"sha256_protokol": sha(args.protokol), **nilai_kriteria(runs, pro), "keterbatasan": pro["keterbatasan"]}
    tujuan[0].write_text(json.dumps(h, indent=2, ensure_ascii=False), encoding="utf-8")
    tulis_md(h, tujuan[1])
    print(f"Verdict: {h['verdict']}  {h['lulus']}\nAgregat: {tujuan[1]}")
    return h


if __name__ == "__main__":
    main()
