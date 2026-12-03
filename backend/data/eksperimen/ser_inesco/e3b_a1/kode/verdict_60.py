"""E3-B A1: gabungan 60 model (seed 42, 7, 2027) dan verdict K1-K5 + P1 sesuai konfigurasi.json yang dikunci.

ANALISIS SAJA (tanpa training). Membaca hasil_a1_{seed}.csv, prob A1, e3a_tahap0c (baseline), konfigurasi.json.
Menulis hanya berkas baru *_60.* di e3b_a1/ (menolak menimpa). Dari folder backend:
    python -I data/eksperimen/ser_inesco/e3b_a1/kode/verdict_60.py
"""
import hashlib
import json
import platform
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, roc_auc_score

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
OUT, T0C = EKS / "e3b_a1", EKS / "e3a_tahap0c"
SEEDS, PENUTUR, KELAS = [42, 7, 2027], ["fcim", "fyat", "mbaz", "mdpa"], ["angry", "happy", "sad"]
KONF = json.loads((OUT / "konfigurasi.json").read_text(encoding="utf-8"))
BARU = ["verdict_60.json", "ringkasan_60.csv", "per_seed_60.csv", "berpasangan_60.csv", "hafalan_60.csv",
        "tidak_layak_60.csv", "confusion_60.csv", "a1_vs_baseline_60.png"]
for b in BARU:
    assert not (OUT / b).exists(), f"{b} sudah ada: tidak menimpa"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

# ---------------- integritas ----------------
def sidik(f: Path) -> str:
    return hashlib.sha256(json.dumps({p.relative_to(f).as_posix(): sha(p) for p in sorted(f.rglob("*")) if p.is_file()},
                                     sort_keys=True).encode()).hexdigest()


ref = json.loads((OUT / "a1_42.json").read_text(encoding="utf-8"))
integ = {"folder_lama_sama": {n: sidik(EKS / n) == v for n, v in ref["sidik_folder_dilindungi"].items()},
         "sha256_skrip_a1_saat_ini": sha(OUT / "kode" / "e3b_a1.py"),
         "sha256_skrip_per_run": {s: json.loads((OUT / f"a1_{s}.json").read_text(encoding="utf-8"))["sha256_skrip"]
                                  for s in SEEDS},
         "run": {s: {k: json.loads((OUT / f"a1_{s}.json").read_text(encoding="utf-8"))[k]
                     for k in ("n_baris", "selesai", "detik_total", "folder_lama_utuh")} for s in SEEDS},
         "sha256_konfigurasi": sha(OUT / "konfigurasi.json"), "sha256_pengaman": sha(OUT / "PENGAMAN_METODOLOGIS.md")}
integ["skrip_sama_semua_seed"] = len(set(integ["sha256_skrip_per_run"].values())) == 1 and \
    integ["sha256_skrip_a1_saat_ini"] in integ["sha256_skrip_per_run"].values()
integ["n_checkpoint"] = {s: len(list((OUT / "model").glob(f"model_{s}_B_*.pt"))) for s in SEEDS}
integ["n_prob"] = {s: len(list((OUT / "prob").glob(f"prob_{s}_B_*.npz"))) for s in SEEDS}

# ---------------- data ----------------
A = pd.concat([pd.read_csv(OUT / f"hasil_a1_{s}.csv") for s in SEEDS], ignore_index=True).assign(lengan="a1_cmvn_pita")
assert len(A) == 240 and A.groupby("seed").size().eq(80).all(), "A1 belum lengkap"
B = []
for s in SEEDS:
    b = pd.read_csv(T0C / f"e2c_{s}.csv")
    B.append(b[((b.kondisi == "snapshot") & (b.estimator == "-")) | ((b.kondisi == "snapshot_bn") & (b.estimator == "baru"))])
B = pd.concat(B, ignore_index=True).assign(lengan="baseline_e2c")
assert len(B) == 240
# AUC baseline kalimat_baru dari prob tahap 0c
auc = {}
for s in SEEDS:
    for p in PENUTUR:
        for g in range(5):
            z = np.load(T0C / "prob" / f"prob_e2c_{s}_B_{p}_g{g}.npz")
            for k, kk in (("snapshot", "prob_snapshot"), ("snapshot_bn", "prob_baru_snapshot_bn")):
                auc[(s, f"B_{p}_g{g}", k)] = roc_auc_score(z["y_baru"], z[kk], multi_class="ovr", average="macro")
B["auc_makro"] = [auc[(s, m, k)] if e == "kalimat_baru" else np.nan for s, m, k, e in zip(B.seed, B.model, B.kondisi, B.evaluasi)]
kol = ["lengan", "seed", "model", "penutur", "lipatan", "kondisi", "evaluasi", "ba", "macro_f1", *[f"recall_{k}" for k in KELAS],
       *[f"porsi_{k}" for k in KELAS], "tidak_layak", "runtuh", "alasan", "auc_makro"]
D = pd.concat([B[kol], A[kol]], ignore_index=True)


def ringkas(d: pd.DataFrame) -> dict:
    pp = d.groupby("penutur")["ba"].agg(["mean", "std"]).reindex(PENUTUR)
    return {"ba_rata": pp["mean"].mean(), **{p: pp.loc[p, "mean"] for p in PENUTUR},
            **{f"sd_{p}": pp.loc[p, "std"] for p in PENUTUR}, "sd_maks": pp["std"].max(), "macro_f1": d["macro_f1"].mean(),
            **{f"recall_{k}": d[f"recall_{k}"].mean() for k in KELAS}, **{f"porsi_{k}": d[f"porsi_{k}"].mean() for k in KELAS},
            "auc_makro": d["auc_makro"].mean(), "tidak_layak": int(d["tidak_layak"].sum()), "runtuh": int(d["runtuh"].sum()),
            "n": len(d)}


RT, PS = [], []
for e in ("kalimat_baru", "kalimat_terlihat"):
    for k in ("snapshot_bn", "snapshot"):
        for lg in ("baseline_e2c", "a1_cmvn_pita"):
            d = D[(D.evaluasi == e) & (D.kondisi == k) & (D.lengan == lg)]
            RT.append({"evaluasi": e, "kondisi": k, "lengan": lg, **ringkas(d)})
            for s in SEEDS:
                PS.append({"evaluasi": e, "kondisi": k, "lengan": lg, "seed": s, **ringkas(d[d.seed == s])})
RT, PS = pd.DataFrame(RT), pd.DataFrame(PS)
a = RT[(RT.evaluasi == "kalimat_baru") & (RT.kondisi == "snapshot_bn") & (RT.lengan == "a1_cmvn_pita")].iloc[0]
b = RT[(RT.evaluasi == "kalimat_baru") & (RT.kondisi == "snapshot_bn") & (RT.lengan == "baseline_e2c")].iloc[0]
assert abs(b["ba_rata"] - 0.6493) < 5e-5 and b["tidak_layak"] == 12, "baseline tidak cocok dengan konfigurasi"

# ---------------- berpasangan ----------------
pas = D[D.evaluasi == "kalimat_baru"].pivot_table(index=["seed", "model", "penutur", "kondisi"], columns="lengan",
                                                  values="ba").reset_index()
pas["delta"] = pas["a1_cmvn_pita"] - pas["baseline_e2c"]
sp = pas[pas.kondisi == "snapshot_bn"]
rng = np.random.default_rng(20261202)
klaster = [g["delta"].to_numpy() for _, g in sp.groupby(["seed", "penutur"])]
boot = [np.concatenate([klaster[i] for i in rng.integers(0, len(klaster), len(klaster))]).mean() for _ in range(10000)]
berpas = {"delta_rata": float(sp["delta"].mean()), "naik": int((sp["delta"] > 0).sum()), "turun": int((sp["delta"] < 0).sum()),
          "sama": int((sp["delta"] == 0).sum()), "ci95_bootstrap_klaster_seed_x_penutur": np.percentile(boot, [2.5, 97.5]).tolist(),
          "p_uji_tanda": float(binomtest(int((sp["delta"] > 0).sum()), int((sp["delta"] != 0).sum())).pvalue),
          "p_wilcoxon": float(wilcoxon(sp["delta"]).pvalue),
          "per_penutur": sp.groupby("penutur")["delta"].mean().to_dict(), "per_seed": sp.groupby("seed")["delta"].mean().to_dict(),
          "snapshot_ema_delta_rata": float(pas[pas.kondisi == "snapshot"]["delta"].mean())}

# ---------------- P1: delta hafalan (aturan E2-C: BA gabungan prediksi 5 lipatan per (seed, penutur)) ----------------
def ba_gab(lg, s, p, e, k="snapshot_bn"):
    ys, ps = [], []
    for g in range(5):
        if lg == "a1_cmvn_pita":
            z = np.load(OUT / "prob" / f"prob_{s}_B_{p}_g{g}.npz")
            ys.append(z[f"y_{e}"]); ps.append(z[f"prob_{k}_{e}"])
        else:
            z = np.load(T0C / "prob" / f"prob_e2c_{s}_B_{p}_g{g}.npz")
            ys.append(z["y_baru"]); ps.append(z["prob_baru_snapshot_bn" if k == "snapshot_bn" else "prob_snapshot"])
    return balanced_accuracy_score(np.concatenate(ys), np.concatenate(ps).argmax(1)), np.concatenate(ys), np.concatenate(ps)


H = []
for s in SEEDS:
    for p in PENUTUR:
        tb = ba_gab("a1_cmvn_pita", s, p, "kalimat_terlihat")[0]
        bb = ba_gab("a1_cmvn_pita", s, p, "kalimat_baru")[0]
        d = D[(D.lengan == "a1_cmvn_pita") & (D.kondisi == "snapshot_bn") & (D.seed == s) & (D.penutur == p)]
        dm = d[d.evaluasi == "kalimat_terlihat"]["ba"].mean() - d[d.evaluasi == "kalimat_baru"]["ba"].mean()
        H.append({"seed": s, "penutur": p, "ba_terlihat_gabungan": tb, "ba_baru_gabungan": bb, "delta_gabungan": tb - bb,
                  "delta_rata_per_model": dm})
H = pd.DataFrame(H)
d_rata, n_pos = float(H["delta_gabungan"].mean()), int((H["delta_gabungan"] > 0).sum())
tanda_sama = max(n_pos, int((H["delta_gabungan"] < 0).sum()))
P1_berarti = bool(d_rata >= 0.05 and tanda_sama >= 10)
p1 = {"delta_rata_12_pasang": d_rata, "positif": n_pos, "pasang_ge_0_05": int((H["delta_gabungan"] >= 0.05).sum()),
      "kategori_pasang": {"tidak_berarti(|d|<0,02)": int((H["delta_gabungan"].abs() < 0.02).sum()),
                          "kecil(0,02-0,05)": int(((H["delta_gabungan"] >= 0.02) & (H["delta_gabungan"] < 0.05)).sum()),
                          ">=0,05": int((H["delta_gabungan"] >= 0.05).sum())},
      "berarti": P1_berarti, "lolos": not P1_berarti,
      "konvensi_pendamping_rata_per_model": float(H["delta_rata_per_model"].mean())}

# ---------------- K1-K5 (ambang dari konfigurasi; angka di sini = salinan ambang konfigurasi.json) ----------------
K = {"K1": {"nilai": int(a["tidak_layak"]), "syarat": "<= 6", "lolos": bool(a["tidak_layak"] <= 6)},
     "K2": {"nilai": float(a["ba_rata"]), "syarat": ">= 0,6793", "lolos": bool(a["ba_rata"] >= 0.6793)},
     "K3": {"nilai": {"fcim": float(a["fcim"]), "mbaz": float(a["mbaz"])}, "syarat": "fcim >= 0,5411 DAN mbaz >= 0,6284",
            "lolos": bool(a["fcim"] >= 0.5411 and a["mbaz"] >= 0.6284)},
     "K4": {"nilai": {"fyat": float(a["fyat"]), "mdpa": float(a["mdpa"])}, "syarat": "fyat >= 0,7035 DAN mdpa >= 0,7644",
            "lolos": bool(a["fyat"] >= 0.7035 and a["mdpa"] >= 0.7644)},
     "K5": {"nilai": {p: float(a[f"sd_{p}"]) for p in PENUTUR}, "maks": float(a["sd_maks"]), "syarat": "maks < 0,07",
            "lolos": bool(a["sd_maks"] < 0.07)},
     "P1": {**p1, "syarat": "tidak berarti (d >= 0,05 DAN tanda sama >= 10/12)"}}
for k, teks in (("K1", "TIDAK LAYAK <= 6/60"), ("K2", "BA rata >= 0,6793"), ("K3", "fcim >= 0,5411 DAN mbaz >= 0,6284"),
                ("K4", "fyat >= 0,7035 DAN mdpa >= 0,7644"), ("K5", "maks < 0,07")):
    assert teks.split()[-1] in KONF["kriteria"][k], f"ambang {k} berbeda dari konfigurasi"
lolos = {k: K[k]["lolos"] for k in K}
if not K["P1"]["lolos"]:
    verdict = "tidak_sah"
elif all(lolos.values()):
    verdict = "berhasil"
elif lolos["K1"] and lolos["K4"] and not (lolos["K2"] and lolos["K3"]):
    verdict = "sebagian"
else:
    verdict = "gagal"

# ---------------- pola collapse & confusion ----------------
TL = D[(D.evaluasi == "kalimat_baru") & D.tidak_layak][["lengan", "kondisi", "seed", "model", "ba", *[f"recall_{k}" for k in KELAS],
                                                         *[f"porsi_{k}" for k in KELAS], "alasan"]]
CM = []
for lg in ("baseline_e2c", "a1_cmvn_pita"):
    for p in PENUTUR:
        tot = np.zeros((3, 3), int)
        for s in SEEDS:
            _, y, pr = ba_gab(lg, s, p, "kalimat_baru")
            tot += confusion_matrix(y, pr.argmax(1), labels=[0, 1, 2])
        for i, k in enumerate(KELAS):
            CM.append({"lengan": lg, "penutur": p, "label": k, **{f"pred_{kk}": int(tot[i, j]) for j, kk in enumerate(KELAS)},
                       "recall": tot[i, i] / tot[i].sum()})
CM = pd.DataFrame(CM)

R = {"jenis": "E3-B A1 verdict 60 model (analisis saja)", "dibuat": datetime.now().isoformat(timespec="seconds"),
     "integritas": integ, "verdict": verdict, "kriteria": K, "lolos": lolos,
     "a1_snapshot_bn": {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in a.items()},
     "baseline_snapshot_bn": {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in b.items()},
     "berpasangan_snapshot_bn": berpas, "sha256_skrip_verdict": sha(Path(__file__)),
     "versi": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__}}
assert all(integ["folder_lama_sama"].values()), "folder lama berubah!"
RT.to_csv(OUT / "ringkasan_60.csv", index=False)
PS.to_csv(OUT / "per_seed_60.csv", index=False)
pas.to_csv(OUT / "berpasangan_60.csv", index=False)
H.to_csv(OUT / "hafalan_60.csv", index=False)
TL.to_csv(OUT / "tidak_layak_60.csv", index=False)
CM.to_csv(OUT / "confusion_60.csv", index=False)
(OUT / "verdict_60.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float), encoding="utf-8")

# ---------------- grafik ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
TEKS, TEKS2, GRID, WB, WA = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
plt.rcParams.update({"font.size": 10, "text.color": TEKS, "axes.labelcolor": TEKS2, "xtick.color": TEKS2, "ytick.color": TEKS2,
                     "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False})
fig, axs = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [5, 3]})
x = np.arange(5)
for j, (r, w, lab) in enumerate(((b, WB, "baseline E2-C (CMN)"), (a, WA, "A1 CMVN per pita"))):
    axs[0].bar(x + (j - 0.5) * 0.36, [r[p] for p in PENUTUR] + [r["ba_rata"]], width=0.34, color=w, edgecolor="white",
               linewidth=2, label=lab)
for xi, (lo, hi) in enumerate([(0.5411, None), (0.7035, None), (0.6284, None), (0.7644, None), (0.6793, None)]):
    axs[0].hlines(lo, xi - 0.4, xi + 0.4, colors=TEKS2, linestyles="--", linewidth=1.2, label="ambang K2-K4" if xi == 0 else None)
axs[0].set_xticks(x, PENUTUR + ["rata"])
axs[0].set_ylim(0.3, 0.9)
axs[0].set_ylabel("balanced accuracy, kalimat baru")
axs[0].set_title("snapshot_bn, 60 model (rata 15 model per penutur)", fontsize=10, color=TEKS)
axs[0].legend(frameon=False, loc="upper left", fontsize=9)
for ax in axs:
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
for j, (lg, w, lab) in enumerate((("baseline_e2c", WB, "baseline"), ("a1_cmvn_pita", WA, "A1"))):
    v = [RT[(RT.evaluasi == "kalimat_baru") & (RT.kondisi == "snapshot_bn") & (RT.lengan == lg)].iloc[0][f"sd_{p}"] for p in PENUTUR]
    axs[1].bar(np.arange(4) + (j - 0.5) * 0.36, v, width=0.34, color=w, edgecolor="white", linewidth=2, label=lab)
axs[1].axhline(0.07, color=TEKS2, linestyle="--", linewidth=1.2, label="ambang K5 (< 0,07)")
axs[1].set_xticks(np.arange(4), PENUTUR)
axs[1].set_title("sd BA antar 15 model per penutur", fontsize=10, color=TEKS)
axs[1].legend(frameon=False, fontsize=9)
fig.suptitle(f"E3-B A1 vs baseline E2-C, 3 seed (verdict: {verdict})", color=TEKS, x=0.01, ha="left")
fig.tight_layout()
fig.savefig(OUT / "a1_vs_baseline_60.png", dpi=150, facecolor="white")

pd.set_option("display.width", 250)
print(RT[RT.evaluasi == "kalimat_baru"].round(3).to_string())
print(PS[(PS.evaluasi == "kalimat_baru") & (PS.kondisi == "snapshot_bn")][["lengan", "seed", "ba_rata", *PENUTUR, "sd_maks",
                                                                             "tidak_layak", "macro_f1"]].round(3).to_string())
print(json.dumps({"verdict": verdict, "lolos": lolos, "K": K, "berpasangan": berpas, "integritas": integ}, indent=1,
                 ensure_ascii=False, default=float))
print(TL.round(3).to_string())
