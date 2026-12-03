"""E3-D1 review protokol (READ-ONLY: tanpa model, tanpa inferensi, tanpa training).

Dari folder backend:  python -I data/eksperimen/ser_inesco/e3d_rencana/review_e3d1.py
Membaca: app.features (FEATURE_NAMES saja), data/fitur_cache.npz (fitur latih produksi; DATA, bukan model),
e3d_rencana/f0_produksi_per_ucapan.csv (F0 estimator produksi per ucapan INESCO, dari audit_f0.py).
TIDAK memuat models/emotion.joblib. Menulis hanya ke folder ini (menolak menimpa).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
sys.path.insert(0, str(BACKEND))
from app import features as app_features  # noqa: E402  (hanya konstanta/nama fitur)

OUT = BACKEND / "data" / "eksperimen" / "ser_inesco" / "e3d_rencana"
for f in ("r1_cache_per_penutur.csv", "r2_pergeseran_per_kondisi.csv", "r3_rentang_transformasi.csv", "review_e3d1.json"):
    assert not (OUT / f).exists(), f"{f} sudah ada: tidak ditimpa"
R = {}
FN = app_features.FEATURE_NAMES
IDX = {n: FN.index(n) for n in ("f0_mean", "f0_std", "f0_min", "f0_max", "f0_range", "voiced_ratio", "f0_jitter", "centroid_mean", "centroid_std")}
R["indeks_fitur"] = IDX
R["n_fitur"] = len(FN)
assert [IDX[n] for n in ("f0_mean", "f0_std", "f0_min", "f0_max", "f0_range")] == [93, 94, 95, 96, 97]

# ---------------- 3. acuan populasi dari fitur_cache.npz ----------------
z = np.load(BACKEND / "data" / "fitur_cache.npz", allow_pickle=False)
X, y, g, aug = z["X"], z["y"], z["g"], z["is_aug"]
R["cache"] = {"kunci": str(z["kunci"]), "baris": int(len(X)), "baris_aug": int(aug.sum()), "baris_non_aug": int((~aug).sum()),
              "penutur": int(len(np.unique(g))), "nan_atau_inf": int((~np.isfinite(X)).sum())}
Xn, gn, yn = X[~aug], g[~aug], y[~aug]
dup = pd.DataFrame(Xn).duplicated()
R["cache"]["duplikat_baris_non_aug"] = int(dup.sum())
f0m = Xn[:, IDX["f0_mean"]]
R["cache"]["non_aug_f0_mean_nol"] = int((f0m <= 0).sum())
R["cache"]["f0_mean_min_maks_voiced"] = [float(f0m[f0m > 0].min()), float(f0m[f0m > 0].max())]
R["cache"]["f0_max_maks"] = float(Xn[:, IDX["f0_max"]].max())
R["cache"]["f0_min_min_voiced"] = float(Xn[Xn[:, IDX["f0_min"]] > 0, IDX["f0_min"]].min())
korpus = pd.Series(gn).str.extract(r"^([a-z]+)")[0].fillna("lain").to_numpy()
C = pd.DataFrame({"g": gn, "korpus": korpus, "lf0": np.where(f0m > 0, np.log2(np.where(f0m > 0, f0m, 1.0)), np.nan)})
per = C.groupby("g").agg(korpus=("korpus", "first"), n_baris=("g", "size"), n_voiced=("lf0", "count"), med_lf0=("lf0", "median"))
per["med_hz"] = 2 ** per["med_lf0"]
per.to_csv(OUT / "r1_cache_per_penutur.csv")
R["cache"]["baris_per_penutur"] = per["n_baris"].describe().round(1).to_dict()
R["cache"]["per_korpus"] = per.groupby("korpus").agg(penutur=("n_baris", "size"), baris=("n_baris", "sum"),
                                                     med_hz=("med_hz", "median")).round(1).to_dict(orient="index")
ref_rata_penutur = float(per["med_lf0"].median())                  # bobot sama per penutur (USULAN acuan)
ref_semua_baris = float(np.nanmedian(C["lf0"]))                    # bobot per baris (pembanding)
R["acuan_populasi"] = {"rumus": "median_penutur( median_baris( log2 f0_mean ) ), baris non-aug, f0_mean > 0",
                       "log2": ref_rata_penutur, "hz": 2 ** ref_rata_penutur,
                       "pembanding_bobot_per_baris_hz": 2 ** ref_semua_baris,
                       "selisih_dua_definisi_st": 12 * (ref_rata_penutur - ref_semua_baris)}

# ---------------- 2. pergeseran per kondisi (INDIKATIF: F0 produksi per UCAPAN, bukan per potongan 3 dtk) ----------------
P = pd.read_csv(OUT / "f0_produksi_per_ucapan.csv")
P = P[P.f0_mean_prod > 0]
acuan = P.groupby("penutur")["f0_mean_prod"].apply(lambda s: float(np.median(np.log2(s))))
pen = list(acuan.index)
rows = []
perm_siklik = {p: pen[(i + 1) % 4] for i, p in enumerate(pen)}          # fcim->fyat->mbaz->mdpa->fcim (urut abjad)
perm_silang = {"fcim": "mdpa", "fyat": "mbaz", "mbaz": "fyat", "mdpa": "fcim"}
for p in pen:
    o = ref_rata_penutur - acuan[p]
    rows.append({"penutur": p, "acuan_penutur_hz": 2 ** acuan[p], "oracle_st": 12 * o,
                 "plasebo_siklik_st": 12 * (ref_rata_penutur - acuan[perm_siklik[p]]), "plasebo_siklik_ke": perm_siklik[p],
                 "plasebo_silang_gender_st": 12 * (ref_rata_penutur - acuan[perm_silang[p]]),
                 "plasebo_tanda_terbalik_st": -12 * o})
S = pd.DataFrame(rows).round(3)
S.to_csv(OUT / "r2_pergeseran_per_kondisi.csv", index=False)

# ---------------- 1. validitas transformasi (indikatif pada F0 per ucapan) ----------------
rr = []
for p in pen:
    q = P[P.penutur == p]
    for kond, st_ in (("oracle", S.set_index("penutur").loc[p, "oracle_st"]),
                      ("plasebo_tanda_terbalik", S.set_index("penutur").loc[p, "plasebo_tanda_terbalik_st"])):
        r = 2 ** (st_ / 12)
        m = q["f0_mean_prod"] * r
        rr.append({"penutur": p, "kondisi": kond, "faktor_r": r, "mean_hasil_min": m.min(), "mean_hasil_maks": m.max(),
                   "porsi_mean_di_luar_60_400": float(np.mean((m < 60) | (m > 400))),
                   "porsi_mean_di_luar_rentang_latih": float(np.mean((m < R["cache"]["f0_mean_min_maks_voiced"][0]) |
                                                                    (m > R["cache"]["f0_mean_min_maks_voiced"][1])))})
T3 = pd.DataFrame(rr).round(4)
T3.to_csv(OUT / "r3_rentang_transformasi.csv", index=False)
(OUT / "review_e3d1.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
pd.set_option("display.width", 220)
print(json.dumps(R, indent=1, ensure_ascii=False, default=float))
print(S.to_string())
print(T3.to_string())
print(per.sort_values("n_baris").tail(5).round(2).to_string())
