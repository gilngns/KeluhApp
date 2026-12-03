"""Audit independen E3-B A1 (READ-ONLY). Dijalankan dari folder backend; tidak menulis apa pun ke repo."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon
from sklearn.metrics import balanced_accuracy_score, f1_score, roc_auc_score

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250)
EKS = Path("data/eksperimen/ser_inesco")
A1, T0C, E2C = EKS / "e3b_a1", EKS / "e3a_tahap0c", EKS / "e2c_77505a7fea"
SEEDS, PEN = [42, 7, 2027], ["fcim", "fyat", "mbaz", "mdpa"]
hasil = {}


def tl_rule(y, p, kd):
    yhat = p.argmax(1)
    rec = np.array([np.mean(yhat[y == i] == i) for i in range(3)])
    porsi = np.bincount(yhat, minlength=3) / len(yhat)
    ba = balanced_accuracy_score(y, yhat)
    runtuh = bool((rec < 0.10).any() or porsi.max() > 0.80)
    return ba, bool(runtuh or ba < 1 / 3 + 0.05 or ba <= kd), runtuh


# ---------- 1. hitung ulang metrik per model langsung dari prob npz ----------
h2c = pd.read_csv(E2C / "hasil.csv")
rows = []
for s in SEEDS:
    ha = pd.read_csv(A1 / f"hasil_a1_{s}.csv")
    hb = pd.read_csv(T0C / f"e2c_{s}.csv")
    for p in PEN:
        for g in range(5):
            m = f"B_{p}_g{g}"
            za = np.load(A1 / "prob" / f"prob_{s}_{m}.npz")
            zb = np.load(T0C / "prob" / f"prob_e2c_{s}_{m}.npz")
            # pairing: himpunan evaluasi identik (path & label, urutan sama)
            same_eval = bool(np.array_equal(za["path_kalimat_baru"], zb["path_baru"]) and np.array_equal(za["y_kalimat_baru"], zb["y_baru"]))
            # pairing: indeks latih identik (sha daftar path latih A1 vs E2-C)
            lsa = ha[ha.model == m]["latih_sha"].unique()
            lsb = h2c[(h2c.seed == s) & (h2c.model == m)]["latih_sha"].unique()
            kd = float(h2c.query("seed == @s and model == @m and lengan == 'snapshot_e20' and evaluasi == 'kalimat_baru'")["kontrol_durasi_ba"].iloc[0])
            y = za["y_kalimat_baru"]
            ba_a, tl_a, ru_a = tl_rule(y, za["prob_snapshot_bn_kalimat_baru"], kd)
            ba_b, tl_b, ru_b = tl_rule(zb["y_baru"], zb["prob_baru_snapshot_bn"], kd)
            ra = ha[(ha.model == m) & (ha.kondisi == "snapshot_bn") & (ha.evaluasi == "kalimat_baru")].iloc[0]
            rb = hb[(hb.model == m) & (hb.kondisi == "snapshot_bn") & (hb.estimator == "baru") & (hb.evaluasi == "kalimat_baru")].iloc[0]
            rows.append({"seed": s, "model": m, "penutur": p, "lipatan": g, "eval_sama": same_eval,
                         "latih_sha_sama": bool(len(lsa) == 1 and len(lsb) == 1 and lsa[0] == lsb[0]),
                         "n_eval": len(y), "ba_a1": ba_a, "ba_base": ba_b, "tl_a1": tl_a, "tl_base": tl_b, "runtuh_a1": ru_a,
                         "runtuh_base": ru_b,
                         "csv_ba_a1_cocok": abs(ba_a - ra["ba"]) < 1e-12, "csv_ba_base_cocok": abs(ba_b - rb["ba"]) < 1e-12,
                         "csv_tl_a1_cocok": tl_a == bool(ra["tidak_layak"]), "csv_tl_base_cocok": tl_b == bool(rb["tidak_layak"]),
                         "csv_f1_a1_cocok": abs(f1_score(y, za["prob_snapshot_bn_kalimat_baru"].argmax(1), average="macro") - ra["macro_f1"]) < 1e-12,
                         "kd_a1_csv_sama_e2c": abs(ra["kontrol_durasi_ba"] - kd) < 1e-12})
M = pd.DataFrame(rows)
hasil["n_model"] = len(M)
for c in ["eval_sama", "latih_sha_sama", "csv_ba_a1_cocok", "csv_ba_base_cocok", "csv_tl_a1_cocok", "csv_tl_base_cocok", "csv_f1_a1_cocok", "kd_a1_csv_sama_e2c"]:
    hasil[c] = f"{int(M[c].sum())}/{len(M)}"

# ---------- 2. K1-K5 dari nol ----------
pp = M.groupby("penutur")["ba_a1"]
hasil["K"] = {"TL_a1": int(M.tl_a1.sum()), "runtuh_a1": int(M.runtuh_a1.sum()), "TL_base": int(M.tl_base.sum()),
              "BA_a1": M.groupby("penutur").ba_a1.mean().mean(), "BA_base": M.groupby("penutur").ba_base.mean().mean(),
              "per_penutur_a1": pp.mean().to_dict(), "n_per_penutur": pp.size().to_dict(),
              "sd_ddof1": pp.std(ddof=1).to_dict(), "sd_ddof0": pp.std(ddof=0).to_dict(),
              "sd_base_ddof1": M.groupby("penutur").ba_base.std(ddof=1).to_dict(),
              "fcim_15": sorted(M[M.penutur == "fcim"].ba_a1.round(4).tolist()),
              "fcim_per_seed_n": M[M.penutur == "fcim"].groupby("seed").size().to_dict(),
              "fcim_sd_numpy_ddof1": float(np.std(M[M.penutur == "fcim"].ba_a1.to_numpy(), ddof=1))}
# BA rata alternatif: rata 60 model langsung (tanpa rata per penutur dulu) -> sama karena seimbang
hasil["K"]["BA_a1_rata60"] = M.ba_a1.mean()

# ---------- 3. statistik berpasangan ----------
d = M.ba_a1 - M.ba_base
hasil["pasangan"] = {"naik": int((d > 0).sum()), "turun": int((d < 0).sum()), "sama": int((d == 0).sum()), "delta": d.mean(),
                     "p_tanda": binomtest(int((d > 0).sum()), int((d != 0).sum())).pvalue,
                     "p_wilcoxon_wilcox": wilcoxon(d, zero_method="wilcox").pvalue,
                     "p_wilcoxon_pratt": wilcoxon(d, zero_method="pratt").pvalue,
                     "pasangan_sama_persis": M.loc[d == 0, ["seed", "model", "ba_a1", "ba_base"]].to_dict(orient="records")}
M["d"] = d
kl = [g.d.to_numpy() for _, g in M.groupby(["seed", "penutur"])]
rng = np.random.default_rng(20261202)
boot = [np.concatenate([kl[i] for i in rng.integers(0, len(kl), len(kl))]).mean() for _ in range(10000)]
rng2 = np.random.default_rng(1)
boot2 = [np.concatenate([kl[i] for i in rng2.integers(0, len(kl), len(kl))]).mean() for _ in range(10000)]
rng3 = np.random.default_rng(1)
boot_model = [rng3.choice(d.to_numpy(), len(d)).mean() for _ in range(10000)]
# bootstrap klaster per penutur saja (4 klaster), lebih konservatif
klp = [g.d.to_numpy() for _, g in M.groupby("penutur")]
rng4 = np.random.default_rng(1)
boot_pen = [np.concatenate([klp[i] for i in rng4.integers(0, 4, 4)]).mean() for _ in range(10000)]
hasil["bootstrap"] = {"klaster_seed_x_penutur_rng20261202": np.percentile(boot, [2.5, 97.5]).tolist(),
                      "klaster_seed_x_penutur_rng1": np.percentile(boot2, [2.5, 97.5]).tolist(),
                      "per_model_rng1": np.percentile(boot_model, [2.5, 97.5]).tolist(),
                      "klaster_penutur_saja_rng1": np.percentile(boot_pen, [2.5, 97.5]).tolist(),
                      "delta_per_klaster_seed_x_penutur": {f"{a}/{b}": v for (a, b), v in M.groupby(["seed", "penutur"]).d.mean().round(4).items()}}


# ---------- 4. P1 dari nol, + sensitivitas EMA ----------
def pooled(s, p, e, k):
    ys, ps = [], []
    for g in range(5):
        z = np.load(A1 / "prob" / f"prob_{s}_B_{p}_g{g}.npz")
        ys.append(z[f"y_{e}"]); ps.append(z[f"prob_{k}_{e}"])
    return balanced_accuracy_score(np.concatenate(ys), np.concatenate(ps).argmax(1))


for k in ("snapshot_bn", "snapshot"):
    dd = np.array([pooled(s, p, "kalimat_terlihat", k) - pooled(s, p, "kalimat_baru", k) for s in SEEDS for p in PEN])
    hasil[f"P1_{k}"] = {"d_rata": float(dd.mean()), "positif": int((dd > 0).sum()), "negatif": int((dd < 0).sum()),
                        "pasang_ge_005": int((dd >= 0.05).sum()), "maks": float(dd.max()),
                        "berarti": bool(dd.mean() >= 0.05 and max((dd > 0).sum(), (dd < 0).sum()) >= 10)}
# terlihat: tiap file dinilai 4x? (cek ukuran)
z = np.load(A1 / "prob" / "prob_42_B_fcim_g0.npz")
hasil["ukuran_eval_contoh"] = {"baru": len(z["y_kalimat_baru"]), "terlihat": len(z["y_kalimat_terlihat"])}

# ---------- 5. konsistensi dengan verdict_60.json & CSV ----------
V = json.loads((A1 / "verdict_60.json").read_text(encoding="utf-8"))
R60 = pd.read_csv(A1 / "ringkasan_60.csv")
a = R60[(R60.evaluasi == "kalimat_baru") & (R60.kondisi == "snapshot_bn") & (R60.lengan == "a1_cmvn_pita")].iloc[0]
hasil["konsistensi"] = {
    "K5_json_vs_audit": [V["kriteria"]["K5"]["nilai"]["fcim"], hasil["K"]["sd_ddof1"]["fcim"]],
    "K2_json_vs_audit": [V["kriteria"]["K2"]["nilai"], hasil["K"]["BA_a1"]],
    "K1_json_vs_audit": [V["kriteria"]["K1"]["nilai"], hasil["K"]["TL_a1"]],
    "csv_sd_fcim": float(a["sd_fcim"]), "csv_tl": int(a["tidak_layak"]), "csv_ba": float(a["ba_rata"]),
    "berpasangan_json": {k: V["berpasangan_snapshot_bn"][k] for k in ("delta_rata", "naik", "turun", "sama", "ci95_bootstrap_klaster_seed_x_penutur", "p_uji_tanda", "p_wilcoxon")},
    "verdict_json": V["verdict"], "lolos_json": V["lolos"]}
B60 = pd.read_csv(A1 / "berpasangan_60.csv")
bs = B60[B60.kondisi == "snapshot_bn"]
hasil["berpasangan_csv"] = {"n": len(bs), "nan": int(bs[["a1_cmvn_pita", "baseline_e2c"]].isna().sum().sum()),
                            "dtype_seed": str(B60.seed.dtype)}
# tipe kolom tidak_layak (filter boolean di verdict_60.py)
hasil["dtype_tidak_layak"] = {f.name: str(pd.read_csv(f)["tidak_layak"].dtype) for f in [A1 / "hasil_a1_7.csv", T0C / "e2c_7.csv"]}
# baseline: estimator 'baru' di e2c_{seed}.csv memang gabungan_berlapis; jumlah baris per model
hb = pd.concat([pd.read_csv(T0C / f"e2c_{s}.csv") for s in SEEDS])
hasil["baseline_baris_snapshot_bn_baru_kalimat_baru"] = int(((hb.kondisi == "snapshot_bn") & (hb.estimator == "baru") & (hb.evaluasi == "kalimat_baru")).sum())

# ---------- 6. verdict dari aturan konfigurasi ----------
K = hasil["K"]
lol = {"K1": K["TL_a1"] <= 6, "K2": K["BA_a1"] >= 0.6793,
       "K3": K["per_penutur_a1"]["fcim"] >= 0.5411 and K["per_penutur_a1"]["mbaz"] >= 0.6284,
       "K4": K["per_penutur_a1"]["fyat"] >= 0.7035 and K["per_penutur_a1"]["mdpa"] >= 0.7644,
       "K5_ddof1": max(K["sd_ddof1"].values()) < 0.07, "K5_ddof0": max(K["sd_ddof0"].values()) < 0.07,
       "P1": not hasil["P1_snapshot_bn"]["berarti"]}
hasil["lolos_audit"] = lol
print(json.dumps(hasil, indent=1, ensure_ascii=False, default=float))
