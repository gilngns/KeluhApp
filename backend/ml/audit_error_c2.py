"""TASK 12: analisis kesalahan model kandidat C2. HANYA-BACA: tanpa training, tanpa mengubah model atau artefak L1/L3.

Sumber: probabilitas per file L3 (l3_hasil_v2/prediksi, model yang sama dengan kandidat; kesetaraan diperiksa),
model kandidat diterapkan pada embedding L1 untuk himpunan latih/val, tabel unit L1, cache fitur, audio sumber
(hanya dibaca untuk durasi dan tingkat sinyal), laporan L3 dan L2.

  python -m ml.audit_error_c2        # menulis data/eksperimen/audit_error_c2_v1/ (ditolak bila sudah ada)
"""
from __future__ import annotations

import csv
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from sklearn.metrics import roc_auc_score

from app import audio as A
from app import features
from ml import eval_ser as E
from ml.ser_whisper_kandidat import inti

AKAR = Path(__file__).resolve().parent.parent
EV = AKAR / "data" / "eksperimen" / "eval_ser"
MODEL = AKAR / "data" / "eksperimen" / "ser_kandidat_whisper_v1" / "C2"
OUT = AKAR / "data" / "eksperimen" / "audit_error_c2_v1"
K = list(inti.KELAS)
POS, AKT, NET = K.index("positif"), K.index("negatif_aktif"), K.index("netral")
UJI = {"r0_indowave_uji": "IndoWave uji", "uji_inggris": "Inggris uji", "uji_aktor_f": "Aktor P",
       "uji_aktor_m": "Aktor L", "uji_inesco": "INESCO"}


def jk(spk: str) -> str:
    if spk.startswith("indowave_"):
        return "L" if int(spk[-2:]) % 2 else "P"
    if spk.startswith("indo_actor_"):
        return "P" if spk.endswith("_f") else "L"
    if spk.startswith("inesco_"):
        return "P" if spk[7] == "f" else "L"          # awalan nama: f*, m* (folder Female/fyat terkonfirmasi)
    if spk.startswith("ravdess_"):
        return "L" if int(spk[-2:]) % 2 else "P"
    return "?"


def stat_audio(path: str) -> dict:
    y = A.decode_file(AKAR / path, features.SR)
    s, e = A.voiced_bounds(y)
    n = int(0.025 * features.SR)
    m = len(y) // n
    db = 10 * np.log10(np.mean(y[: m * n].reshape(m, n).astype(np.float64) ** 2, 1) + 1e-12) if m else np.array([-120.0])
    return {"dur_mentah": len(y) / features.SR, "dur_trim": (e - s) / features.SR, "puncak": float(np.abs(y).max()),
            "lantai_db": float(np.percentile(db, 10)), "puncak_frame_db": float(np.percentile(db, 95))}


def q(v) -> dict:
    v = np.asarray(v, float)
    if not len(v):
        return {"n": 0}
    return {"n": int(len(v)), "p25": float(np.percentile(v, 25)), "median": float(np.median(v)),
            "p75": float(np.percentile(v, 75)), "rata": float(v.mean())}


def auc(y_bin, skor):
    y_bin = np.asarray(y_bin)
    if y_bin.sum() == 0 or y_bin.sum() == len(y_bin):
        return None
    return float(roc_auc_score(y_bin, skor))


def main() -> int:
    if OUT.exists():
        print(f"{OUT} sudah ada (tidak ditimpa)")
        return 1
    t0 = time.time()
    model, meta = inti.muat_model(MODEL)
    sha_model = inti.sha_berkas(MODEL / "model.npz")
    with np.load(EV / "emb_whisper_base_v1" / "emb_whisper_base_v1.npz") as z:
        emb = np.hstack([z["mean"], z["std"]])
        fi, nv, baris = z["fi"], z["n_valid"], z["baris_cache"]
    tab = dict(np.load(EV / "emb_whisper_base_v1" / "tabel_unit.npz"))
    with np.load(EV / "fitur_v1.npz") as z:
        Xh = z["X"][baris]
    rms = Xh[:, E.RMS_IDX].astype(np.float64)
    pro = json.loads((EV / "l3_rencana_v1" / "protokol_l3_v2.json").read_text(encoding="utf-8"))
    unit = dict(np.load(EV / "l3_rencana_v1" / pro["berkas_unit"]))
    acuan = dict(np.load(EV / "l3_hasil_v2" / "prediksi" / f"{meta['set_l3']}__W_mean_std__1e-03.npz"))
    evaluasi = json.loads(sorted(MODEL.glob("evaluasi_*.json"))[-1].read_text(encoding="utf-8"))

    P_unit = model.predict_proba(emb)
    info = {}
    for f in np.unique(fi):
        u = np.flatnonzero(fi == f)
        p = inti.agregasi(P_unit[u], rms[u])
        info[int(f)] = {"u": u, "P": p, "path": str(tab["path"][u[0]]), "ds": str(tab["dataset"][u[0]]),
                        "spk": str(tab["pembicara"][u[0]]), "y": K.index(str(tab["target"][u[0]]))}
    grup = {g: [int(i) for i in np.unique(fi[unit[g]])] for g in UJI}
    train_u = np.concatenate([unit["latih_inggris"], unit["set_" + meta["set_l3"]]])
    tf = [int(i) for i in np.unique(fi[train_u])]
    for ds in ("crema", "ravdess", "indowave"):
        grup[f"latih_{ds}"] = [f for f in tf if info[f]["ds"] == ds]
    grup["val_inggris"] = [int(i) for i in np.unique(fi[unit["val_inggris"]])]
    grup["r0_indowave_val"] = [int(i) for i in np.unique(fi[unit["r0_indowave_val"]])]

    # kesetaraan model kandidat dengan prediksi L3 pada himpunan uji
    maks = 0.0
    for g in UJI:
        ids = acuan[g + "__ids"].tolist()
        assert ids == grup[g]
        P = np.stack([info[f]["P"] for f in ids])
        maks = max(maks, float(np.abs(P - acuan[g + "__P"]).max()))
        c = np.zeros((4, 4), int)
        for f, p in zip(ids, P):
            c[info[f]["y"], p.argmax()] += 1
        assert c.tolist() == evaluasi["hasil"][g]["confusion"], g
    assert maks < 1e-5

    semua = sorted({f for v in grup.values() for f in v})
    print(f"Membaca statistik audio {len(semua)} file…", flush=True)
    st = Parallel(n_jobs=8)(delayed(stat_audio)(info[f]["path"]) for f in semua)
    for f, s in zip(semua, st):
        info[f] |= s
        u = info[f]["u"]
        info[f]["n_unit"] = int(len(u))
        info[f]["frame_valid"] = int(nv[u].sum())
        info[f]["maks6"] = bool(info[f]["dur_trim"] > 6 and len(u) == 6)

    R = {"model": {"nama": meta["nama"], "set": meta["set_l3"], "sha256_model_npz": sha_model,
                   "evaluasi": sorted(MODEL.glob("evaluasi_*.json"))[-1].name, "selisih_maks_vs_L3": maks},
         "kelas": K, "grup": {}}

    def arr(g):
        ids = grup[g]
        return (ids, np.array([info[f]["y"] for f in ids]), np.stack([info[f]["P"] for f in ids]),
                np.array([info[f]["spk"] for f in ids]))

    for g in grup:
        ids, y, P, spk = arr(g)
        pred = P.argmax(1)
        c = np.zeros((4, 4), int)
        np.add.at(c, (y, pred), 1)
        ada = [i for i in range(4) if c[i].sum()]
        h = {"n": len(ids), "n_penutur": len(set(spk.tolist())), "confusion": c.tolist(),
             "ba": float(np.mean([c[i, i] / c[i].sum() for i in ada])),
             "recall": {K[i]: float(c[i, i] / c[i].sum()) for i in ada},
             "presisi": {K[i]: (float(c[i, i] / c[:, i].sum()) if c[:, i].sum() else None) for i in range(4)},
             "porsi_benar": {K[i]: float(c[i].sum() / c.sum()) for i in range(4)},
             "porsi_prediksi": {K[i]: float(c[:, i].sum() / c.sum()) for i in range(4)},
             "porsi_kesalahan_ke_negatif_aktif": float((pred[(pred != y)] == AKT).mean()) if (pred != y).any() else None}
        kel = {"positif_benar": (y == POS) & (pred == POS), "positif_salah": (y == POS) & (pred != POS),
               "negatif_aktif_salah": (y == AKT) & (pred != AKT), "netral_salah": (y == NET) & (pred != NET)}
        h["probabilitas"] = {}
        for nama, m in kel.items():
            if not m.any():
                h["probabilitas"][nama] = {"n": 0}
                continue
            sub = P[m]
            urut = (sub > sub[np.arange(m.sum()), y[m]][:, None]).sum(1) + 1
            h["probabilitas"][nama] = {
                "n": int(m.sum()), "diprediksi": {K[i]: int((pred[m] == i).sum()) for i in range(4)},
                "p_kelas_benar": q(sub[np.arange(m.sum()), y[m]]), "p_prediksi": q(sub.max(1)),
                "median_p": {K[i]: float(np.median(sub[:, i])) for i in range(4)},
                "peringkat_kelas_benar": {str(r): int((urut == r).sum()) for r in (1, 2, 3, 4)},
                "porsi_p_benar_di_bawah_0.1": float((sub[np.arange(m.sum()), y[m]] < 0.1).mean())}
        h["auc_satu_vs_sisa"] = {K[i]: auc(y == i, P[:, i]) for i in range(4)}
        pa = (y == POS) | (y == AKT)
        h["auc_positif_vs_negatif_aktif"] = auc(y[pa] == POS, np.log(P[pa, POS] + 1e-12) - np.log(P[pa, AKT] + 1e-12))
        pn = (y == POS) | (y == NET)
        h["auc_positif_vs_netral"] = auc(y[pn] == POS, np.log(P[pn, POS] + 1e-12) - np.log(P[pn, NET] + 1e-12)) \
            if (y[pn] == NET).any() else None
        per = {}
        for s in sorted(set(spk.tolist())):
            m = spk == s
            cc = np.zeros((4, 4), int)
            np.add.at(cc, (y[m], pred[m]), 1)
            ms = m & ((y == POS) | (y == AKT))
            per[s] = {"jk": jk(s), "n": int(m.sum()),
                      "ba": float(np.mean([cc[i, i] / cc[i].sum() for i in range(4) if cc[i].sum()])),
                      "recall": {K[i]: float(cc[i, i] / cc[i].sum()) for i in range(4) if cc[i].sum()},
                      "porsi_prediksi_negatif_aktif": float(cc[:, AKT].sum() / cc.sum()),
                      "porsi_benar_negatif_aktif": float(cc[AKT].sum() / cc.sum()),
                      "auc_positif_vs_negatif_aktif": auc(y[ms] == POS, np.log(P[ms, POS] + 1e-12) - np.log(P[ms, AKT] + 1e-12))}
        h["per_penutur"] = per
        # durasi, segmen, sinyal
        col = lambda k: np.array([info[f][k] for f in ids], float)  # noqa: E731
        d_t, nu = col("dur_trim"), col("n_unit")
        h["audio"] = {"dur_mentah": q(col("dur_mentah")), "dur_trim": q(d_t), "puncak": q(col("puncak")),
                      "lantai_db": q(col("lantai_db")), "rentang_db": q(col("puncak_frame_db") - col("lantai_db")),
                      "porsi_dipotong_trim": float(np.mean(1 - d_t / np.maximum(col("dur_mentah"), 1e-9))),
                      "n_unit": {str(int(k)): int(v) for k, v in sorted(Counter(nu.tolist()).items())},
                      "file_terpotong_batas_6": int(sum(info[f]["maks6"] for f in ids))}
        per_k = {}
        for i in ada:
            m = y == i
            x = {"dur_trim_median": float(np.median(d_t[m])), "lantai_db_median": float(np.median(col("lantai_db")[m])),
                 "n_unit_rata": float(nu[m].mean())}
            if m.sum() >= 15:
                t = np.quantile(d_t[m], [0, 1 / 3, 2 / 3, 1])
                x["recall_per_tertil_durasi"] = [
                    {"dur": [round(float(t[j]), 2), round(float(t[j + 1]), 2)],
                     "n": int((m & (d_t >= t[j]) & (d_t <= t[j + 1])).sum()),
                     "recall": float((pred[m & (d_t >= t[j]) & (d_t <= t[j + 1])] == i).mean())} for j in range(3)]
            per_k[K[i]] = x
        h["per_kelas_audio"] = per_k
        multi = nu > 1
        if multi.any():
            h["multi_potongan"] = {"n_file": int(multi.sum()),
                                   "akurasi_multi": float((pred[multi] == y[multi]).mean()),
                                   "akurasi_tunggal": float((pred[~multi] == y[~multi]).mean()) if (~multi).any() else None}
            mp = [f for f, m_, yy in zip(ids, multi, y) if m_ and yy == POS]
            if mp:
                seg = [P_unit[info[f]["u"]].argmax(1) for f in mp]
                h["multi_potongan"]["positif_multi"] = {
                    "n_file": len(mp), "n_potongan": int(sum(len(s) for s in seg)),
                    "porsi_potongan_diprediksi_positif": float(np.mean(np.concatenate(seg) == POS)),
                    "file_dengan_>=1_potongan_positif": int(sum((s == POS).any() for s in seg))}
        h["label_asli"] = {}
        R["grup"][g] = h

    # tetangga terdekat di data latih (ruang embedding terstandar oleh scaler model)
    Z = ((emb - model.mean) / model.scale).astype(np.float32)
    tr_y = np.array([K.index(str(t)) for t in tab["target"][train_u]])
    tr_ds = tab["dataset"][train_u]
    C = Z[train_u]
    cn = (C ** 2).sum(1)
    nnr = {}
    for g in list(UJI) + ["val_inggris"]:
        ids, y, _, _ = arr(g)
        for kelas in (POS, AKT):
            us = np.concatenate([info[f]["u"] for f, yy in zip(ids, y) if yy == kelas])
            lab, ds_ = [], []
            for s in range(0, len(us), 500):
                Q = Z[us[s:s + 500]]
                dist = (Q ** 2).sum(1)[:, None] + cn[None] - 2 * Q @ C.T
                idx = np.argpartition(dist, 10, axis=1)[:, :10]
                lab.append(tr_y[idx])
                ds_.append(tr_ds[idx])
            lab, ds_ = np.concatenate(lab), np.concatenate(ds_)
            nnr[f"{g}|{K[kelas]}"] = {"n_unit": int(len(us)),
                                      "kelas_10nn": {K[i]: float((lab == i).mean()) for i in range(4)},
                                      "dataset_10nn": {str(d): float((ds_ == d).mean()) for d in ("crema", "ravdess", "indowave")}}
    R["tetangga_latih"] = {"komposisi_latih": {K[i]: float((tr_y == i).mean()) for i in range(4)},
                           "komposisi_dataset": {str(d): float((tr_ds == d).mean()) for d in ("crema", "ravdess", "indowave")},
                           "hasil": nnr}

    # kontras akustik positif - negatif_aktif per korpus (fitur buatan pada cache, rata-rata per file)
    fitur = ["f0_mean", "f0_std", "f0_range", "rms_std", "centroid_mean", "rolloff_mean", "voiced_ratio", "mfcc1_mean", "mfcc2_mean"]
    fitur = [f for f in fitur if f in features.FEATURE_NAMES]
    Xf = {f: Xh[info[f]["u"]].mean(0) for f in semua}
    kontras = {}
    korpus = {"latih CREMA-D": grup["latih_crema"], "latih RAVDESS": grup["latih_ravdess"],
              "latih IndoWave": grup["latih_indowave"], "IndoWave uji": grup["r0_indowave_uji"],
              "Aktor P": grup["uji_aktor_f"], "Aktor L": grup["uji_aktor_m"], "INESCO": grup["uji_inesco"]}
    for nama, ids in korpus.items():
        y = np.array([info[f]["y"] for f in ids])
        M = np.stack([Xf[f] for f in ids])
        a, b = M[y == POS], M[y == AKT]
        sd = np.sqrt((a.var(0, ddof=1) * (len(a) - 1) + b.var(0, ddof=1) * (len(b) - 1)) / (len(a) + len(b) - 2)) + 1e-12
        d = (a.mean(0) - b.mean(0)) / sd
        du = np.array([info[f]["dur_trim"] for f in ids])
        kontras[nama] = {n: float(d[features.FEATURE_NAMES.index(n)]) for n in fitur}
        kontras[nama]["durasi_trim"] = float((du[y == POS].mean() - du[y == AKT].mean()) /
                                             (np.sqrt((du[y == POS].var() + du[y == AKT].var()) / 2) + 1e-12))
    R["kontras_positif_minus_negatif_aktif_d"] = kontras

    # model L3 lain: apakah kegagalan positif khusus model ini? (dibaca dari laporan L3)
    lap = json.loads((EV / "l3_hasil_v2" / "laporan.json").read_text(encoding="utf-8"))
    lintas = defaultdict(list)
    for x in lap["hasil_per_model"]:
        if x["himpunan"] in ("uji_indowave", "uji_inggris", "uji_aktor_f", "uji_aktor_m", "uji_inesco") and "positif" in x["recall"]:
            lintas[(x["himpunan"], x["sel"], x["k"], x["lengan"])].append(x["recall"]["positif"])
    R["recall_positif_semua_model_L3"] = [
        {"himpunan": h, "sel": s, "k": k, "lengan": a, "n_model": len(v), "rata": float(np.mean(v)),
         "min": float(np.min(v)), "maks": float(np.max(v))} for (h, s, k, a), v in sorted(lintas.items())]
    t3 = json.loads((EV / "l2_audit_whisper_base_v1" / "tahap3c.json").read_text(encoding="utf-8"))
    R["dalam_domain_L2"] = {k: {"ba": v["ba"], "recall": v["recall"]} for k, v in t3.items()}
    ak = Counter()
    for f in semua:
        stem = Path(info[f]["path"]).stem
        if info[f]["ds"] == "indo_actor" and info[f]["y"] == AKT:
            ak[stem.split("_")[2]] += 1
    R["komposisi_negatif_aktif_aktor"] = dict(ak)

    OUT.mkdir(parents=True)
    (OUT / "error_analysis.json").write_text(json.dumps(E._js(R), indent=1, ensure_ascii=False), encoding="utf-8")
    with open(OUT / "prediksi_per_file.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["grup", "path", "dataset", "penutur", "jk", "label", "prediksi"] + [f"p_{k}" for k in K]
                   + ["dur_mentah", "dur_trim", "n_potongan", "frame_valid", "puncak", "lantai_db"])
        for g, ids in grup.items():
            for f in ids:
                i = info[f]
                w.writerow([g, i["path"], i["ds"], i["spk"], jk(i["spk"]), K[i["y"]], K[int(i["P"].argmax())]]
                           + [f"{v:.5f}" for v in i["P"]]
                           + [f"{i['dur_mentah']:.3f}", f"{i['dur_trim']:.3f}", i["n_unit"], i["frame_valid"],
                              f"{i['puncak']:.4f}", f"{i['lantai_db']:.1f}"])
    print(f"Selesai dalam {time.time() - t0:.0f} dtk. Keluaran: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
