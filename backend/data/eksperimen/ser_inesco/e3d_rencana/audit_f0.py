"""E3-D: audit kelayakan normalisasi F0 per penutur (READ-ONLY: tanpa model, tanpa training, tanpa inferensi model).

Dari folder backend (venv lab):  python -I data/eksperimen/ser_inesco/e3d_rencana/audit_f0.py
Membaca: audio INESCO (2.398 valid), manifest, e3c_audit_kanal/hasil_per_ucapan.csv (F0 pyin E3-C).
Memakai apa adanya: app.audio (decode_bytes, trim_silence, peak_normalize) dan app.features.pitch_track (estimator F0
PRODUKSI, em-feat-v1). Tidak memuat models/emotion.joblib maupun checkpoint apa pun. Menulis hanya ke folder ini.

Bagian:
 1. estimator F0 produksi (autokorelasi 60-400 Hz) vs pyin E3-C (60-600 Hz): kesepakatan, frame >= batas, kegagalan.
 2. stabilitas statistik acuan penutur (median log-F0) dari N ucapan kalibrasi: campuran vs satu emosi (bootstrap).
 3. informasi emosi di F0: eta2 emosi mentah vs dinormalkan (acuan oracle / acuan satu emosi).
 4. estimasi adaptif bertahap (median berjalan) tanpa menyimpan audio: konvergensi vs jumlah ucapan.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "features.py").exists(), "jalankan dari folder backend"
sys.path.insert(0, str(BACKEND))
from app import audio as app_audio  # noqa: E402
from app import features as app_features  # noqa: E402

EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
OUT = EKS / "e3d_rencana"
KELUARAN = ["f0_produksi_per_ucapan.csv", "t1_estimator_f0.csv", "t2_kalibrasi_n.csv", "t3_informasi_emosi.csv",
            "t4_adaptif.csv", "ringkasan_audit_f0.json"]
for f in KELUARAN:
    assert not (OUT / f).exists(), f"{f} sudah ada: tidak ditimpa"
PENUTUR, KELAS = ["fcim", "fyat", "mbaz", "mdpa"], ["angry", "happy", "sad"]
st = lambda hz: 12 * np.log2(np.asarray(hz, float) / 100.0)          # semiton relatif 100 Hz
R = {"feature_version_produksi": app_features.FEATURE_VERSION,
     "pitch_track": {"F0_MIN": app_features.F0_MIN, "F0_MAX": app_features.F0_MAX, "PITCH_WIN": app_features.PITCH_WIN,
                     "HOP": app_features.HOP}}

H = pd.read_csv(EKS / "e3c_audit_kanal" / "hasil_per_ucapan.csv")
assert len(H) == 2398

# ---------- 1. estimator F0 produksi pada jalur preprocessing produksi (training em-feat-v1) ----------
t0, rows = time.time(), []
for i, r in H.iterrows():
    y = app_audio.peak_normalize(app_audio.trim_silence(app_audio.decode_bytes((BACKEND / "data" / "inesco" / r["path"]).read_bytes())))
    f0 = app_features.pitch_track(y.astype(np.float64))
    v = f0[f0 > 0]
    rows.append({"path": r["path"], "penutur": r["penutur"], "label": r["label"], "n_frame": len(f0),
                 "voiced_ratio_prod": float(v.size / max(1, f0.size)),
                 "f0_mean_prod": float(v.mean()) if v.size else np.nan, "f0_median_prod": float(np.median(v)) if v.size else np.nan,
                 "porsi_frame_di_batas_atas": float(np.mean(v >= app_features.F0_MAX * 0.97)) if v.size else np.nan})
    if (i + 1) % 400 == 0:
        print(f"  {i + 1}/{len(H)} ucapan, {time.time() - t0:.0f} dtk", flush=True)
P = pd.DataFrame(rows).merge(H[["path", "f0_median_hz", "porsi_voiced"]], on="path", validate="one_to_one")
P.to_csv(OUT / "f0_produksi_per_ucapan.csv", index=False)
P["beda_st"] = st(P["f0_median_prod"]) - st(P["f0_median_hz"])
P["pyin_di_atas_400"] = P["f0_median_hz"] > app_features.F0_MAX
t1 = P.groupby(["penutur", "label"]).agg(
    n=("path", "size"), f0_pyin_median=("f0_median_hz", "median"), f0_prod_median=("f0_median_prod", "median"),
    beda_st_median=("beda_st", "median"), beda_abs_gt_1st=("beda_st", lambda s: float(np.mean(np.abs(s) > 1))),
    oktaf_salah=("beda_st", lambda s: float(np.mean(np.abs(s) > 9))), pyin_median_gt_400=("pyin_di_atas_400", "mean"),
    frame_di_batas_atas=("porsi_frame_di_batas_atas", "mean"), tanpa_f0_prod=("f0_median_prod", lambda s: int(s.isna().sum())),
    tanpa_f0_pyin=("f0_median_hz", lambda s: int(s.isna().sum())), voiced_prod=("voiced_ratio_prod", "median"),
    voiced_pyin=("porsi_voiced", "median")).round(3)
t1.to_csv(OUT / "t1_estimator_f0.csv")
R["estimator"] = {"korelasi_spearman_st": float(P[["f0_median_prod", "f0_median_hz"]].corr(method="spearman").iloc[0, 1]),
                  "beda_abs_gt_1st_semua": float(np.mean(np.abs(P["beda_st"].dropna()) > 1)),
                  "oktaf_salah_semua": float(np.mean(np.abs(P["beda_st"].dropna()) > 9)),
                  "pyin_median_gt_400": int(P["pyin_di_atas_400"].sum())}

# ---------- 2. stabilitas acuan penutur dari N ucapan kalibrasi ----------
H["lf0"] = st(H["f0_median_hz"])
ref = H.groupby("penutur")["lf0"].median()                         # acuan oracle (semua ucapan penutur)
rng = np.random.default_rng(20261203)
N_LIST, B = [1, 3, 5, 10, 20, 50], 500
t2 = []
for p in PENUTUR:
    hp = H[(H.penutur == p) & H.lf0.notna()]
    for komp in ["campuran", *KELAS]:
        pool = hp["lf0"].to_numpy() if komp == "campuran" else hp.loc[hp.label == komp, "lf0"].to_numpy()
        for N in N_LIST:
            est = np.array([np.median(rng.choice(pool, N, replace=False)) for _ in range(B)])
            err = est - ref[p]
            t2.append({"penutur": p, "kalibrasi": komp, "N": N, "bias_st": float(err.mean()), "mae_st": float(np.abs(err).mean()),
                       "p90_abs_st": float(np.percentile(np.abs(err), 90)), "porsi_dalam_1st": float(np.mean(np.abs(err) <= 1))})
T2 = pd.DataFrame(t2).round(3)
T2.to_csv(OUT / "t2_kalibrasi_n.csv", index=False)


# ---------- 3. informasi emosi pada F0: mentah vs dinormalkan ----------
def eta2(v, g):
    ok = np.isfinite(v)
    v, g = v[ok], g[ok]
    m = v.mean()
    return float(sum(((v[g == k].mean() - m) ** 2) * (g == k).sum() for k in np.unique(g)) / ((v - m) ** 2).sum())


lab, pen = H["label"].to_numpy(), H["penutur"].to_numpy()
t3 = [{"varian": "mentah (semiton)", "eta2_emosi": eta2(H["lf0"].to_numpy(), lab), "eta2_penutur": eta2(H["lf0"].to_numpy(), pen)}]
norm = (H["lf0"] - H["penutur"].map(ref)).to_numpy()
t3.append({"varian": "dikurangi median penutur (oracle, semua emosi)", "eta2_emosi": eta2(norm, lab), "eta2_penutur": eta2(norm, pen)})
for k in KELAS:                                                      # acuan dari satu emosi saja (median kelas k penutur itu)
    refk = H[H.label == k].groupby("penutur")["lf0"].median()
    nk = (H["lf0"] - H["penutur"].map(refk)).to_numpy()
    t3.append({"varian": f"dikurangi median penutur dari kalibrasi '{k}' saja", "eta2_emosi": eta2(nk, lab), "eta2_penutur": eta2(nk, pen)})
T3 = pd.DataFrame(t3).round(3)
# rata F0 ternormalisasi per (penutur, emosi): apakah urutan emosi konsisten antarpenutur setelah normalisasi oracle?
H["lf0_norm"] = norm
urut = H.groupby(["penutur", "label"])["lf0_norm"].median().unstack().round(2)
T3.to_csv(OUT / "t3_informasi_emosi.csv", index=False)
urut.to_csv(OUT / "t3b_f0_norm_per_penutur_emosi.csv")

# ---------- 4. estimasi adaptif bertahap (median berjalan atas statistik ringkas, tanpa audio) ----------
t4 = []
for p in PENUTUR:
    v = H.loc[(H.penutur == p) & H.lf0.notna(), "lf0"].to_numpy()
    for u in range(200):
        urutan = rng.permutation(v)[:60]
        for n in (1, 3, 5, 10, 20, 40, 60):
            t4.append({"penutur": p, "urutan": u, "n_ucapan": n, "abs_err_st": abs(float(np.median(urutan[:n])) - ref[p])})
T4 = pd.DataFrame(t4).groupby(["penutur", "n_ucapan"])["abs_err_st"].agg(["mean", lambda s: np.percentile(s, 90)]).round(3)
T4.columns = ["mae_st", "p90_st"]
T4.to_csv(OUT / "t4_adaptif.csv")
R["acuan_oracle_st"] = ref.round(3).to_dict()
R["acuan_oracle_hz"] = (100 * 2 ** (ref / 12)).round(1).to_dict()
(OUT / "ringkasan_audit_f0.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
pd.set_option("display.width", 250)
print(t1.to_string())
print(json.dumps(R, indent=1, default=float))
print(T2[T2.N.isin([3, 5, 10, 20])].pivot_table(index=["penutur", "kalibrasi"], columns="N", values="mae_st").round(2).to_string())
print(T2[T2.N == 10].pivot_table(index="penutur", columns="kalibrasi", values="bias_st").round(2).to_string())
print(T3.to_string())
print(urut.to_string())
print(T4.unstack(0).round(2).to_string())
