"""E3-A tahap 0b: kebutuhan jumlah ucapan untuk kalibrasi AdaBN (INFERENSI SAJA, tanpa training).

Jalankan dari folder backend (python lab):
    python -I .../e3a_tahap0b/kode/tahap0b.py --seed 42 [--keluar per_kalibrasi_42.csv]
    python -I .../e3a_tahap0b/kode/tahap0b.py --gabung
Hanya membaca checkpoint/prob/hasil.csv/manifest_split E2-C, cache_logmel64.npz, manifest INESCO. Hanya menulis ke
e3a_tahap0b/. Rancangan & kriteria dikunci di e3a_tahap0b/konfigurasi.json sebelum run.
"""
import argparse
import hashlib
import json
import math
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import balanced_accuracy_score, f1_score

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int)
ap.add_argument("--keluar")
ap.add_argument("--gabung", action="store_true")
arg = ap.parse_args()
T0 = time.time()
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
E2C = EKS / "e2c_77505a7fea"
OUT = EKS / "e3a_tahap0b"
KONF = json.loads((OUT / "konfigurasi.json").read_text(encoding="utf-8"))
PENUTUR, KELAS, K = ["fcim", "fyat", "mbaz", "mdpa"], ["angry", "happy", "sad"], 5
N_LIST = KONF["kondisi"]["campuran"]["N"]
U_CAMPUR, U_SATU = KONF["kondisi"]["campuran"]["undian"], KONF["kondisi"]["satu_emosi"]["undian"]
N_MELS, N_FFT, HOP, SR, CROP, BATCH_BN = 64, 400, 160, 16000, 150, 64
torch.set_num_threads(4)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sidik_e2c() -> str:
    d = {p.relative_to(E2C).as_posix(): sha(p) for p in sorted(E2C.rglob("*")) if p.is_file()}
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


SIDIK_E2C_TAHAP0 = json.loads((EKS / "e3a_tahap0" / "provenans.json").read_text(encoding="utf-8"))["sha256_daftar_berkas_e2c"]
sidik_awal = sidik_e2c()
assert sidik_awal == SIDIK_E2C_TAHAP0, "folder E2-C berbeda dari saat tahap 0"

# ================================ data (sama dengan notebook & tahap 0) ================================
manifest = pd.read_csv(BACKEND / "data" / "inesco" / "manifest.csv")
df = manifest[manifest["status"] == "ok"].copy().reset_index(drop=True)
df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
df["y"] = df["label"].map({k: i for i, k in enumerate(KELAS)}).astype(np.int64)
z = np.load(EKS / f"cache_logmel{N_MELS}.npz", allow_pickle=False)
assert str(z["sidik"]) == hashlib.sha256(("|".join(df["sha256"]) + f"|{N_MELS}|{N_FFT}|{HOP}|opus=False|").encode()
                                         ).hexdigest()[:16], "cache tidak cocok"
flat, panjang = z["flat"], z["panjang"]
batas = np.concatenate([[0], np.cumsum(panjang)])
fitur = [flat[:, batas[i]:batas[i + 1]] for i in range(len(panjang))]
df["detik"] = panjang * HOP / SR
ms = pd.read_csv(E2C / "manifest_split.csv")
assert hashlib.sha256(ms[["path", "lipatan_kalimat", "lipatan_acak"]].to_csv(index=False).encode()).hexdigest()[:16] \
    == "7ed66e1ff60adcec"
s_ = ms.set_index("path").loc[df["path"]]
assert (s_["label"].to_numpy() == df["label"].to_numpy()).all() and (s_["penutur"].to_numpy() == df["penutur"].to_numpy()).all()
df["lk"] = s_["lipatan_kalimat"].to_numpy()
PEN, LK, Y = df["penutur"].to_numpy(), df["lk"].to_numpy(), df["y"].to_numpy()
HASIL_E2C = pd.read_csv(E2C / "hasil.csv")


class SERKecil(nn.Module):  # salinan persis notebook sel 14
    def __init__(self, n_kelas: int = 3, dropout: float = 0.3, kanal=(16, 32, 64, 64)):
        super().__init__()
        lapis, c_in = [], 1
        for c in kanal:
            lapis += [nn.Conv2d(c_in, c, 3, padding=1), nn.BatchNorm2d(c), nn.ReLU(), nn.MaxPool2d(2)]
            c_in = c
        self.badan = nn.Sequential(*lapis)
        self.dropout = nn.Dropout(dropout)
        self.kepala = nn.Linear(2 * c_in, n_kelas)

    def forward(self, x):
        h = self.badan(x).mean(dim=2)
        h = torch.cat([h.mean(dim=2), h.amax(dim=2)], dim=1)
        return self.kepala(self.dropout(h))


def jendela(x, stat):
    x = ((x - x.mean(axis=1, keepdims=True)) - stat[0]) / stat[1]
    if x.shape[1] < CROP:
        x = np.tile(x, (1, math.ceil(CROP / x.shape[1])))
    mulai = list(range(0, x.shape[1] - CROP + 1, max(1, CROP // 2)))
    if mulai[-1] != x.shape[1] - CROP:
        mulai.append(x.shape[1] - CROP)
    return [x[:, a:a + CROP].astype(np.float32) for a in mulai]


@torch.no_grad()
def kalibrasi(state, idx, win):
    """Salinan hitung_ulang_bn (sel 37): BN di-reset, momentum None, hanya BN mode train, batch 64 jendela berurutan."""
    m = SERKecil(3)
    m.load_state_dict(state)
    bn = [b for b in m.modules() if isinstance(b, nn.BatchNorm2d)]
    m.eval()
    for b in bn:
        b.reset_running_stats()
        b.momentum = None
        b.train()
    antre, n_batch = [], 0
    for i in idx:
        antre += win[i]
        while len(antre) >= BATCH_BN:
            m.badan(torch.from_numpy(np.stack(antre[:BATCH_BN])[:, None]))
            antre, n_batch = antre[BATCH_BN:], n_batch + 1
    if antre:
        m.badan(torch.from_numpy(np.stack(antre)[:, None]))
        n_batch += 1
    for b in bn:
        b.momentum = 0.1
    m.eval()
    sd = m.state_dict()
    assert all(torch.equal(sd[k], v) for k, v in state.items() if "running" not in k and "num_batches" not in k), \
        "kalibrasi mengubah bobot"
    assert all(int(b.num_batches_tracked) == n_batch and torch.isfinite(b.running_var).all() for b in bn)
    return m


@torch.no_grad()
def prob_eval(m, xb, seg, n):
    p = F.softmax(m(xb), dim=1).numpy()
    return np.stack([p[seg == j].mean(0) for j in range(n)])


def metrik(y, p, kd):
    yhat = p.argmax(1)
    rec = [float(np.mean(yhat[y == i] == i)) for i in range(3)]
    porsi = np.bincount(yhat, minlength=3) / len(yhat)
    ba = float(balanced_accuracy_score(y, yhat))
    alasan = [f"recall {KELAS[i]} < 10%" for i in range(3) if rec[i] < 0.10]
    if porsi.max() > 0.80:
        alasan.append(f"{porsi.max():.0%} prediksi {KELAS[int(porsi.argmax())]}")
    runtuh = bool(alasan)
    if ba < 1 / 3 + 0.05:
        alasan.append("BA < acak + 5%")
    if ba <= kd:
        alasan.append("BA <= durasi")
    return {"ba": ba, "macro_f1": float(f1_score(y, yhat, average="macro", labels=[0, 1, 2], zero_division=0)),
            **{f"recall_{k}": rec[i] for i, k in enumerate(KELAS)}, **{f"porsi_{k}": float(porsi[i]) for i, k in enumerate(KELAS)},
            "tidak_layak": bool(alasan), "runtuh": runtuh, "alasan": " | ".join(alasan)}


def jalankan_seed(seed: int) -> pd.DataFrame:
    baris, repro = [], []
    for pi, sp in enumerate(PENUTUR):
        for g in range(K):
            t1 = time.time()
            nama = f"B_{sp}_g{g}"
            ck = torch.load(E2C / "model" / f"model_{seed}_{nama}.pt", map_location="cpu", weights_only=False)
            assert ck["seed"] == seed and ck["model"] == nama
            state = ck["state_dict_per_epoch"][20]
            stat = (ck["stat_mean"].numpy(), ck["stat_std"].numpy())
            i_tr = np.flatnonzero((PEN != sp) & (LK != g))
            i_ev = np.flatnonzero((PEN == sp) & (LK == g))
            i_kum = np.flatnonzero((PEN == sp) & (LK != g))
            i_pen = np.flatnonzero(PEN == sp)
            assert not set(i_ev) & set(i_kum)
            win = {i: jendela(fitur[i], stat) for i in np.concatenate([i_tr, i_pen])}
            xb = torch.from_numpy(np.stack([w for i in i_ev for w in win[i]])[:, None])
            seg = np.concatenate([[j] * len(win[i]) for j, i in enumerate(i_ev)])
            y = Y[i_ev]
            kd = float(HASIL_E2C.query("seed == @seed and model == @nama and lengan == 'snapshot_e20' and "
                                       "evaluasi == 'kalimat_baru'")["kontrol_durasi_ba"].iloc[0])
            pz = np.load(E2C / "prob" / f"prob_{seed}_{nama}.npz")
            ref = {k: pd.DataFrame(pz[f"prob_{k}"], index=pz["path"]).loc[df.loc[i_ev, "path"].to_numpy()].to_numpy()
                   for k in ("snapshot_e20", "snapshot_bn", "adabn_penutur")}
            umum = {"seed": seed, "model": nama, "penutur": sp, "lipatan": g, "n_eval": len(i_ev)}
            # ---- pembanding + uji reproduksi ----
            p_bn = prob_eval(kalibrasi(state, i_tr, win), xb, seg, len(i_ev))
            p_pen = prob_eval(kalibrasi(state, i_pen, win), xb, seg, len(i_ev))
            p_kum = prob_eval(kalibrasi(state, i_kum, win), xb, seg, len(i_ev))
            r_bn, r_pen = float(np.abs(p_bn - ref["snapshot_bn"]).max()), float(np.abs(p_pen - ref["adabn_penutur"]).max())
            repro.append({**umum, "selisih_snapshot_bn": r_bn, "selisih_adabn_penutur": r_pen})
            assert r_bn <= 1e-4 and r_pen <= 1e-4, f"{seed}/{nama}: tidak tereproduksi ({r_bn}, {r_pen})"
            for kond, p, n_, idx in (("snapshot", ref["snapshot_e20"], 0, []), ("snapshot_bn", p_bn, len(i_tr), i_tr),
                                     ("adabn_kumpulan", p_kum, len(i_kum), i_kum),
                                     ("adabn_penutur_e2c", p_pen, len(i_pen), i_pen)):
                baris.append({**umum, "kondisi": kond, "emosi_kalibrasi": "-", "N": n_, "undian": -1,
                              "detik_kalibrasi": float(df.loc[idx, "detik"].sum()) if len(idx) else 0.0,
                              "n_jendela": int(sum(len(win[i]) for i in idx)), **metrik(y, p, kd)})
            # ---- undian kalibrasi (label HANYA untuk menyusun subset satu emosi) ----
            rng = np.random.default_rng([20261203, seed, pi, g])
            for N in N_LIST:
                for u in range(U_CAMPUR):
                    idx = np.sort(rng.choice(i_kum, size=N, replace=False))
                    p = prob_eval(kalibrasi(state, idx, win), xb, seg, len(i_ev))
                    baris.append({**umum, "kondisi": "campuran", "emosi_kalibrasi": "campuran", "N": N, "undian": u,
                                  "detik_kalibrasi": float(df.loc[idx, "detik"].sum()),
                                  "n_jendela": int(sum(len(win[i]) for i in idx)),
                                  "komposisi": "/".join(str(int((Y[idx] == e).sum())) for e in range(3)), **metrik(y, p, kd)})
                for e in range(3):
                    kum_e = i_kum[Y[i_kum] == e]
                    for u in range(U_SATU):
                        idx = np.sort(rng.choice(kum_e, size=N, replace=False))
                        p = prob_eval(kalibrasi(state, idx, win), xb, seg, len(i_ev))
                        baris.append({**umum, "kondisi": "satu_emosi", "emosi_kalibrasi": KELAS[e], "N": N, "undian": u,
                                      "detik_kalibrasi": float(df.loc[idx, "detik"].sum()),
                                      "n_jendela": int(sum(len(win[i]) for i in idx)), **metrik(y, p, kd)})
            print(f"{seed} {nama}: repro {max(r_bn, r_pen):.1e} | {time.time() - t1:.1f} dtk | total {time.time() - T0:.0f}",
                  flush=True)
    pd.DataFrame(repro).to_csv(OUT / f"uji_reproduksi_{seed}.csv", index=False)
    return pd.DataFrame(baris)


if not arg.gabung:
    hasil = jalankan_seed(arg.seed)
    hasil.to_csv(OUT / (arg.keluar or f"per_kalibrasi_{arg.seed}.csv"), index=False)
    assert sidik_e2c() == sidik_awal, "folder E2-C berubah selama run"
    print(f"selesai seed {arg.seed}: {len(hasil)} baris, {time.time() - T0:.0f} dtk | E2-C utuh")
    sys.exit(0)

# ================================ gabung 3 seed + kriteria ================================
H = pd.concat([pd.read_csv(OUT / f"per_kalibrasi_{s}.csv") for s in (42, 7, 2027)], ignore_index=True)
assert H.groupby("seed")["model"].nunique().eq(20).all()
R = pd.concat([pd.read_csv(OUT / f"uji_reproduksi_{s}.csv") for s in (42, 7, 2027)])
per_model = H.groupby(["kondisi", "emosi_kalibrasi", "N", "seed", "model", "penutur"]).agg(
    ba=("ba", "mean"), sd_undian=("ba", "std"), tl=("tidak_layak", "mean")).reset_index()


def per_penutur(q):
    t = per_model.query(q).groupby("penutur")["ba"].mean()
    return t.reindex(PENUTUR)


ref = {k: per_penutur(f"kondisi == '{k}'") for k in ("snapshot", "snapshot_bn", "adabn_kumpulan", "adabn_penutur_e2c")}
tab_ref = pd.DataFrame(ref).T
tab_ref["rata"] = tab_ref.mean(axis=1)
bn = ref["snapshot_bn"]

rows = []
for (kond, emo, N), g in H[H.kondisi.isin(["campuran", "satu_emosi"])].groupby(["kondisi", "emosi_kalibrasi", "N"]):
    pm = per_model[(per_model.kondisi == kond) & (per_model.emosi_kalibrasi == emo) & (per_model.N == N)]
    bp = pm.groupby("penutur")["ba"].mean().reindex(PENUTUR)
    p10 = g.groupby("penutur")["ba"].quantile(0.10).reindex(PENUTUR)
    r = {"kondisi": kond, "emosi_kalibrasi": emo, "N": N, "n_kalibrasi": len(g), "ba_rata": float(bp.mean()),
         **{f"ba_{p}": float(bp[p]) for p in PENUTUR}, **{f"p10_{p}": float(p10[p]) for p in PENUTUR},
         "tl_porsi": float(g["tidak_layak"].mean()), "sd_undian_rata": float(pm["sd_undian"].mean()),
         "detik_median": float(g["detik_kalibrasi"].median()), "jendela_median": float(g["n_jendela"].median()),
         **{f"recall_{k}": float(g[f"recall_{k}"].mean()) for k in KELAS},
         **{f"porsi_{k}": float(g[f"porsi_{k}"].mean()) for k in KELAS}}
    rows.append(r)
T = pd.DataFrame(rows)
T.to_csv(OUT / "ringkasan_per_N.csv", index=False)
C = T[T.kondisi == "campuran"].set_index("N")

bn_rata = float(bn.mean())
kum_rata = float(ref["adabn_kumpulan"].mean())
krit = {}
for N in N_LIST:
    c = C.loc[N]
    manfaat = c["ba_rata"] >= bn_rata + 0.03 and c["ba_fcim"] >= bn["fcim"] + 0.05 and c["ba_mbaz"] >= bn["mbaz"] + 0.05
    stabil_i, stabil_ii = c["tl_porsi"] <= 0.05, c["sd_undian_rata"] <= 0.03
    stabil_iii = c["p10_fyat"] >= bn["fyat"] - 0.05 and c["p10_mdpa"] >= bn["mdpa"] - 0.05
    krit[N] = {"bermanfaat": bool(manfaat), "stabil_i_tl": bool(stabil_i), "stabil_ii_sd": bool(stabil_ii),
               "stabil_iii_tidak_merugikan": bool(stabil_iii), "stabil": bool(stabil_i and stabil_ii and stabil_iii),
               "mendekati_penuh": bool(c["ba_rata"] >= kum_rata - 0.02)}
lolos = [N for N in N_LIST if krit[N]["bermanfaat"] and krit[N]["stabil"]]
n_min = next((N for N in N_LIST if all(N2 in lolos for N2 in N_LIST if N2 >= N)), None)
satu = {}
for _, r in T[T.kondisi == "satu_emosi"].iterrows():
    camp = C.loc[r["N"], "ba_rata"]
    merusak = r["ba_rata"] < bn_rata or r["tl_porsi"] > 0.20
    satu[f"{r['emosi_kalibrasi']}/N{int(r['N'])}"] = {
        "ba_rata": round(r["ba_rata"], 4), "tl_porsi": round(r["tl_porsi"], 4), "selisih_vs_campuran": round(r["ba_rata"] - camp, 4),
        "verdict": "merusak" if merusak else ("mengurangi manfaat" if r["ba_rata"] < camp - 0.03 else "setara campuran")}

ringkasan = {"selesai": datetime.now().isoformat(timespec="seconds"), "n_baris": len(H), "n_model": int(H.groupby(["seed", "model"]).ngroups),
             "uji_reproduksi_maks": float(R[["selisih_snapshot_bn", "selisih_adabn_penutur"]].max().max()),
             "pembanding_per_penutur": tab_ref.round(4).to_dict(orient="index"),
             "kriteria_campuran_per_N": krit, "N_minimum": n_min, "satu_emosi": satu}
(OUT / "ringkasan.json").write_text(json.dumps(ringkasan, indent=1, ensure_ascii=False, default=float), encoding="utf-8")

# ---------------- grafik (palet default tervalidasi; urutan slot tetap) ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEKS, TEKS2, GRID = "#191919", "#666666", "#e6e6e6"
WARNA = {"campuran": "#257de0", "angry": "#f47230", "happy": "#00b894", "sad": "#f2a600"}
plt.rcParams.update({"font.size": 10, "text.color": TEKS, "axes.labelcolor": TEKS2, "xtick.color": TEKS2,
                     "ytick.color": TEKS2, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False})
fig, axs = plt.subplots(1, 4, figsize=(15, 4.4), sharey=True)
x = np.arange(len(N_LIST))
for ax, p in zip(axs, PENUTUR):
    camp = C.loc[N_LIST]
    q = H[H.kondisi == "campuran"].groupby("N")["ba"]
    sub = H[(H.kondisi == "campuran") & (H.penutur == p)].groupby("N")["ba"]
    ax.fill_between(x, sub.quantile(0.10).loc[N_LIST], sub.quantile(0.90).loc[N_LIST], color=WARNA["campuran"], alpha=0.15,
                    linewidth=0)
    ax.plot(x, camp[f"ba_{p}"], color=WARNA["campuran"], linewidth=2, marker="o", markersize=5, label="campuran (p10–p90 diarsir)")
    for e in KELAS:
        s1 = T[(T.kondisi == "satu_emosi") & (T.emosi_kalibrasi == e)].set_index("N").loc[N_LIST]
        ax.plot(x, s1[f"ba_{p}"], color=WARNA[e], linewidth=2, marker="o", markersize=4, label=f"hanya {e}")
    ax.axhline(bn[p], color="#666666", linewidth=1.2, linestyle="--", label="snapshot_bn (tanpa data pengguna)")
    ax.axhline(ref["adabn_kumpulan"][p], color="#191919", linewidth=1.2, linestyle=":", label="AdaBN ± 480 ucapan")
    ax.set_xticks(x, [str(n) for n in N_LIST])
    ax.set_xlabel("jumlah ucapan kalibrasi (N)")
    ax.set_title(p, fontsize=11, color=TEKS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
axs[0].set_ylabel("balanced accuracy, kalimat baru (rata 15 model)")
fig.suptitle("Kalibrasi AdaBN dengan sedikit ucapan: per penutur", color=TEKS, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.1, 1, 1))
h, lab = axs[0].get_legend_handles_labels()
fig.legend(h, lab, frameon=False, loc="lower center", ncol=6)
fig.savefig(OUT / "ba_per_N_per_penutur.png", dpi=150, facecolor="white")

fig, ax = plt.subplots(figsize=(7.5, 4))
ax.plot(x, C.loc[N_LIST, "tl_porsi"] * 100, color=WARNA["campuran"], linewidth=2, marker="o", label="campuran")
for e in KELAS:
    s1 = T[(T.kondisi == "satu_emosi") & (T.emosi_kalibrasi == e)].set_index("N").loc[N_LIST]
    ax.plot(x, s1["tl_porsi"] * 100, color=WARNA[e], linewidth=2, marker="o", label=f"hanya {e}")
tl_bn = per_model[per_model.kondisi == "snapshot_bn"]["tl"].mean() * 100
ax.axhline(tl_bn, color="#666666", linewidth=1.2, linestyle="--", label="snapshot_bn")
ax.set_xticks(x, [str(n) for n in N_LIST])
ax.set_xlabel("jumlah ucapan kalibrasi (N)")
ax.set_ylabel("% kalibrasi TIDAK LAYAK")
ax.grid(axis="y", color=GRID, linewidth=0.8)
ax.set_axisbelow(True)
ax.legend(frameon=False)
ax.set_title("Seberapa sering kalibrasi menghasilkan model runtuh/tidak layak", color=TEKS, loc="left", fontsize=11)
fig.tight_layout()
fig.savefig(OUT / "tidak_layak_per_N.png", dpi=150, facecolor="white")

assert sidik_e2c() == SIDIK_E2C_TAHAP0, "folder E2-C berubah"
prov = {"jenis": "E3-A tahap 0b (inferensi saja)", "selesai": ringkasan["selesai"], "sha256_skrip": sha(__file__),
        "sha256_konfigurasi": sha(OUT / "konfigurasi.json"), "e2c_utuh": True, "sha256_daftar_berkas_e2c": SIDIK_E2C_TAHAP0,
        "sha256_per_kalibrasi": {s: sha(OUT / f"per_kalibrasi_{s}.csv") for s in (42, 7, 2027)},
        "versi": {"python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
                  "pandas": pd.__version__}, "perangkat": f"{platform.platform()} | cpu | 4 thread"}
(OUT / "provenans.json").write_text(json.dumps(prov, indent=1, ensure_ascii=False), encoding="utf-8")
pd.set_option("display.width", 250)
print("uji reproduksi maks:", ringkasan["uji_reproduksi_maks"])
print("\n== pembanding (rata per model, per penutur) ==\n", tab_ref.round(3))
print("\n== campuran ==\n", C[["ba_rata", "ba_fcim", "ba_fyat", "ba_mbaz", "ba_mdpa", "p10_fyat", "p10_mdpa", "tl_porsi",
                              "sd_undian_rata", "detik_median"]].round(3))
print("\n== satu emosi ==\n", T[T.kondisi == "satu_emosi"].set_index(["emosi_kalibrasi", "N"])[
    ["ba_rata", "ba_fcim", "ba_fyat", "ba_mbaz", "ba_mdpa", "tl_porsi", "recall_angry", "recall_happy", "recall_sad",
     "porsi_angry", "porsi_happy", "porsi_sad"]].round(3))
print("\n== kriteria ==\n", json.dumps({"per_N": krit, "N_minimum": n_min}, indent=1))
print(json.dumps(satu, indent=1, ensure_ascii=False))
