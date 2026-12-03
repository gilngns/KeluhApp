"""E3-A tahap 0: variasi aktivasi karena penutur vs emosi pada checkpoint E2-C (INFERENSI SAJA, tanpa training).

Jalankan dari folder backend:
    data/tts-lab/.venv/Scripts/python.exe -I data/eksperimen/ser_inesco/e3a_tahap0/kode/tahap0.py
Hanya membaca: data/inesco/manifest.csv, data/eksperimen/ser_inesco/cache_logmel64.npz, e2c_77505a7fea/{manifest_split.csv,
model/*.pt, prob/*.npz}. Hanya menulis ke e3a_tahap0/. Aturan tafsir dikunci di e3a_tahap0/konfigurasi.json sebelum run.
"""
import hashlib
import json
import math
import platform
import sys
import time
from datetime import datetime
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
E2C = EKS / "e2c_77505a7fea"
OUT = EKS / "e3a_tahap0"
KONF = json.loads((OUT / "konfigurasi.json").read_text(encoding="utf-8"))
SEEDS, PENUTUR, K = [42, 7, 2027], ["fcim", "fyat", "mbaz", "mdpa"], 5
KELAS = ["angry", "happy", "sad"]
N_MELS, N_FFT, HOP, CROP = 64, 400, 160, 150
torch.set_num_threads(4)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sidik_folder(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


sidik_e2c_awal = sidik_folder(E2C)

# ---------------- data: sama persis dengan notebook sel 5, 9, 11 dan baca_split_e2c ----------------
manifest = pd.read_csv(BACKEND / "data" / "inesco" / "manifest.csv")
df = manifest[manifest["status"] == "ok"].copy().reset_index(drop=True)
df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
assert df["label"].notna().all()
df["y"] = df["label"].map({k: i for i, k in enumerate(KELAS)}).astype(np.int64)
cache = EKS / f"cache_logmel{N_MELS}.npz"
sidik_cache = hashlib.sha256(("|".join(df["sha256"]) + f"|{N_MELS}|{N_FFT}|{HOP}|opus=False|").encode()).hexdigest()[:16]
z = np.load(cache, allow_pickle=False)
assert str(z["sidik"]) == sidik_cache, "cache fitur tidak cocok dengan manifest"
flat, panjang = z["flat"], z["panjang"]              # dibaca SEKALI (seperti notebook sel 11)
batas = np.concatenate([[0], np.cumsum(panjang)])
fitur = [flat[:, batas[i]:batas[i + 1]] for i in range(len(panjang))]
assert len(fitur) == len(df) == 2398
ms = pd.read_csv(E2C / "manifest_split.csv")
assert hashlib.sha256(ms[["path", "lipatan_kalimat", "lipatan_acak"]].to_csv(index=False).encode()).hexdigest()[:16] \
    == "7ed66e1ff60adcec", "split E2-C berubah"
s = ms.set_index("path").loc[df["path"]]
assert (s["sha256"].to_numpy() == df["sha256"].to_numpy()).all() and (s["label"].to_numpy() == df["label"].to_numpy()).all()
assert (s["penutur"].to_numpy() == df["penutur"].to_numpy()).all()
df["lk"] = s["lipatan_kalimat"].to_numpy()
df["kalimat_no"] = s["kalimat_no"].to_numpy()


# ---------------- model & preprocessing: salinan persis notebook sel 14 / sel 37 ----------------
class SERKecil(nn.Module):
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


def normalisasi(x, stat):
    return ((x - x.mean(axis=1, keepdims=True)) - stat[0]) / stat[1]


def jendela(x):
    if x.shape[1] < CROP:
        x = np.tile(x, (1, math.ceil(CROP / x.shape[1])))
    mulai = list(range(0, x.shape[1] - CROP + 1, max(1, CROP // 2)))
    if mulai[-1] != x.shape[1] - CROP:
        mulai.append(x.shape[1] - CROP)
    return np.stack([x[:, a:a + CROP] for a in mulai])[:, None].astype(np.float32)


EPS = 1e-5  # eps bawaan GroupNorm


def stat_grup(m, q, G):
    """m, q: (W, C) rata & momen kedua per kanal per jendela. Kembalikan mean grup, log-std grup, rata kanal ternormal."""
    W, C = m.shape
    mg, qg = m.reshape(W, G, C // G).mean(-1), q.reshape(W, G, C // G).mean(-1)
    var = np.maximum(qg - mg ** 2, 0.0)
    norm = (m - np.repeat(mg, C // G, axis=1)) / np.sqrt(np.repeat(var, C // G, axis=1) + EPS)
    return mg, 0.5 * np.log(var + EPS), norm


@torch.no_grad()
def jalankan(model, idx, stat):
    """Per ucapan: prob (rata softmax jendela) dan fitur aktivasi (rata atas jendela) per blok."""
    tangkap = {}
    convs = [m for m in model.badan if isinstance(m, nn.Conv2d)]
    kait = [c.register_forward_hook(lambda mod, inp, out, b=b: tangkap.__setitem__(b, out)) for b, c in enumerate(convs, 1)]
    prob, fam = [], {b: {k: [] for k in ("kanal", "g4_mean", "g4_logstd", "g1_mean", "g1_logstd", "norm_g4", "norm_g1")}
                     for b in range(1, 5)}
    for i in idx:
        x = torch.from_numpy(jendela(normalisasi(fitur[i], stat)))
        prob.append(F.softmax(model(x), dim=1).mean(0).numpy())
        for b in range(1, 5):
            o = tangkap[b].double()
            m, q = o.mean(dim=(2, 3)).numpy(), (o ** 2).mean(dim=(2, 3)).numpy()
            g4m, g4s, n4 = stat_grup(m, q, 4)
            g1m, g1s, n1 = stat_grup(m, q, 1)
            for k, v in (("kanal", m), ("g4_mean", g4m), ("g4_logstd", g4s), ("g1_mean", g1m), ("g1_logstd", g1s),
                         ("norm_g4", n4), ("norm_g1", n1)):
                fam[b][k].append(v.mean(0))
    for h in kait:
        h.remove()
    return np.stack(prob), {b: {k: np.stack(v) for k, v in d.items()} for b, d in fam.items()}


def eta2(X, spk, emo):
    """Rata antar fitur dari eta² (penutur, emosi, interaksi, residual). Fitur konstan diabaikan."""
    mu = X.mean(0)
    sst = ((X - mu) ** 2).sum(0)
    ss = {"penutur": 0, "emosi": 0, "sel": 0}
    for nama, lab in (("penutur", spk), ("emosi", emo), ("sel", np.char.add(spk.astype(str), emo.astype(str)))):
        for u in np.unique(lab):
            w = lab == u
            ss[nama] = ss[nama] + w.sum() * (X[w].mean(0) - mu) ** 2
    ok = sst > 1e-12
    e = {k: (ss[k][ok] / sst[ok]) for k in ss}
    return {"eta2_penutur": float(e["penutur"].mean()), "eta2_emosi": float(e["emosi"].mean()),
            "eta2_interaksi": float((e["sel"] - e["penutur"] - e["emosi"]).mean()),
            "eta2_residual": float((1 - e["sel"]).mean()), "n_fitur": int(ok.sum())}


def pergeseran(X, spk, emo, s):
    """Pergeseran penutur tidak terlihat s vs 3 penutur latih, dalam sd dalam-sel penutur latih (per kanal)."""
    tr, te = spk != s, spk == s
    Xt, st, et = X[tr], spk[tr], emo[tr]
    res = np.zeros_like(Xt)
    for a in np.unique(st):
        for e in range(3):
            w = (st == a) & (et == e)
            res[w] = Xt[w] - Xt[w].mean(0)
    sd = np.sqrt((res ** 2).sum(0) / (len(Xt) - 3 * len(np.unique(st)))) + 1e-12
    d = (X[te].mean(0) - Xt.mean(0)) / sd
    d_e = [(X[te & (emo == e)].mean(0) - Xt[et == e].mean(0)) / sd for e in range(3)]
    cen = [Xt[et == e].mean(0) for e in range(3)]
    efek = np.mean([np.abs(cen[a] - cen[b]) / sd for a, b in combinations(range(3), 2)], axis=0)
    antar = np.mean([np.abs((Xt[st == a].mean(0) - Xt[st != a].mean(0)) / sd) for a in np.unique(st)], axis=0)
    arah = [(cen[e] - Xt.mean(0)) / sd for e in range(3)]
    cos = lambda u, v: float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-12))
    return {"geser": float(np.abs(d).mean()), **{f"geser_{KELAS[e]}": float(np.abs(d_e[e]).mean()) for e in range(3)},
            "efek_emosi": float(efek.mean()), "jarak_antar_latih": float(antar.mean()),
            "konsistensi": float(np.mean([np.corrcoef(d_e[a], d_e[b])[0, 1] for a, b in combinations(range(3), 2)])),
            **{f"arah_{KELAS[e]}": cos(d, arah[e]) for e in range(3)}}


# ---------------- loop 60 model ----------------
baris_eta, baris_geser, repro = [], [], []
for seed in SEEDS:
    for sp in PENUTUR:
        for g in range(K):
            nama = f"B_{sp}_g{g}"
            ck = torch.load(E2C / "model" / f"model_{seed}_{nama}.pt", map_location="cpu", weights_only=False)
            assert ck["seed"] == seed and ck["model"] == nama
            model = SERKecil(3)
            model.load_state_dict(ck["state_dict_per_epoch"][20])
            model.eval()
            stat = (ck["stat_mean"].numpy(), ck["stat_std"].numpy())
            idx = df.index[df["lk"] == g].to_numpy()          # lipatan g, keempat penutur: kalimat tak pernah dilatih
            prob, fam = jalankan(model, idx, stat)
            # uji reproduksi terhadap prob E2-C (kalimat_baru penutur s)
            pz = np.load(E2C / "prob" / f"prob_{seed}_{nama}.npz")
            ref = pd.DataFrame(pz["prob_snapshot_e20"], index=pz["path"])[pz["kelompok"] == "kalimat_baru"]
            mine = pd.DataFrame(prob, index=df.loc[idx, "path"].to_numpy()).loc[ref.index]
            selisih = float(np.abs(mine.to_numpy() - ref.to_numpy()).max())
            repro.append({"seed": seed, "model": nama, "n": len(ref), "selisih_maks": selisih})
            assert selisih <= 1e-4, f"{seed}/{nama}: probabilitas tidak tereproduksi ({selisih})"
            spk, emo = df.loc[idx, "penutur"].to_numpy(), df.loc[idx, "y"].to_numpy()
            assert set(np.unique(spk)) == set(PENUTUR)
            for b in range(1, 5):
                for k, X in fam[b].items():
                    baris_eta.append({"seed": seed, "model": nama, "penutur_test": sp, "blok": b, "fitur": k,
                                      "n_ucapan": len(idx), **eta2(X, spk, emo)})
                baris_geser.append({"seed": seed, "model": nama, "penutur_test": sp, "blok": b,
                                    **pergeseran(fam[b]["kanal"], spk, emo, sp)})
            print(f"{seed} {nama}: {len(idx)} ucapan, repro selisih {selisih:.1e} | {time.time() - T0:.0f} dtk", flush=True)

E = pd.DataFrame(baris_eta)
G = pd.DataFrame(baris_geser)
R = pd.DataFrame(repro)
E.to_csv(OUT / "eta2_per_model.csv", index=False)
G.to_csv(OUT / "pergeseran_per_model.csv", index=False)
R.to_csv(OUT / "uji_reproduksi.csv", index=False)

# ---------------- ringkasan ----------------
kol = ["eta2_penutur", "eta2_emosi", "eta2_interaksi", "eta2_residual"]
eta_blok = E.groupby(["fitur", "blok"])[kol].mean().round(4)
eta_blok.to_csv(OUT / "eta2_per_blok.csv")
eta_seed = E.groupby(["fitur", "blok", "seed"])[["eta2_penutur", "eta2_emosi"]].mean().round(4)
gk = ["geser", "geser_angry", "geser_happy", "geser_sad", "efek_emosi", "jarak_antar_latih", "konsistensi",
      "arah_angry", "arah_happy", "arah_sad"]
geser_pen = G.groupby(["blok", "penutur_test"])[gk].agg(["mean", "median"]).round(4)
geser_pen.to_csv(OUT / "pergeseran_per_penutur.csv")
geser_seed = G.groupby(["blok", "penutur_test", "seed"])[["geser", "efek_emosi", "konsistensi"]].mean().round(4)
geser_seed.to_csv(OUT / "pergeseran_per_seed.csv")

# ---------------- aturan tafsir (dari konfigurasi.json, dikunci sebelum run) ----------------
dalam = KONF["blok_dalam"]
gm = G.groupby(["blok", "penutur_test"])[["geser", "efek_emosi"]].mean()
gmed = G.groupby(["blok", "penutur_test"])["konsistensi"].median()
h1a = all(gm.loc[(b, a), "geser"] > gm.loc[(b, c), "geser"] for b in dalam for a in ("fcim", "mbaz") for c in ("fyat", "mdpa"))
h1b = all(gm.loc[(b, a), "geser"] >= gm.loc[(b, a), "efek_emosi"] for b in dalam for a in ("fcim", "mbaz"))
h1c = all(gmed.loc[(b, a)] >= 0.7 for b in dalam for a in ("fcim", "mbaz"))
h1 = "didukung" if h1a and h1b and h1c else ("sebagian" if h1a else "tidak didukung")


def eb(f, b, k):
    return float(E[(E.fitur == f) & (E.blok == b)][k].mean())


h2a_detail = {b: {"penutur": (eb("g4_mean", b, "eta2_penutur") + eb("g4_logstd", b, "eta2_penutur")) / 2,
                  "emosi": (eb("g4_mean", b, "eta2_emosi") + eb("g4_logstd", b, "eta2_emosi")) / 2} for b in dalam}
h2a = all(v["penutur"] > v["emosi"] for v in h2a_detail.values())
h2b_detail, h2c_detail = {}, {}
for b in dalam:
    rp = eb("norm_g4", b, "eta2_penutur") / eb("kanal", b, "eta2_penutur")
    re = eb("norm_g4", b, "eta2_emosi") / eb("kanal", b, "eta2_emosi")
    h2b_detail[b] = {"rasio_penutur_sesudah_sebelum": rp, "rasio_emosi_sesudah_sebelum": re, "rasio_relatif": re / rp}
    h2c_detail[b] = re
h2b = all(v["rasio_relatif"] >= 1.5 for v in h2b_detail.values())
h2c = all(v >= 0.5 for v in h2c_detail.values())
h2 = "didukung" if h2a and h2b and h2c else ("sebagian" if h2c and (h2a or h2b) else "tidak didukung")
g1_detail = {b: {"rasio_penutur": eb("norm_g1", b, "eta2_penutur") / eb("kanal", b, "eta2_penutur"),
                 "rasio_emosi": eb("norm_g1", b, "eta2_emosi") / eb("kanal", b, "eta2_emosi")} for b in dalam}

ringkasan = {
    "selesai": datetime.now().isoformat(timespec="seconds"), "detik": round(time.time() - T0, 1),
    "n_model": int(R.shape[0]), "uji_reproduksi_selisih_maks": float(R["selisih_maks"].max()),
    "H1": {"verdict": h1, "a": h1a, "b": h1b, "c": h1c,
           "geser_rata": {f"{b}/{a}": round(float(gm.loc[(b, a), "geser"]), 4) for b in dalam for a in PENUTUR},
           "efek_emosi_rata": {f"{b}/{a}": round(float(gm.loc[(b, a), "efek_emosi"]), 4) for b in dalam for a in PENUTUR},
           "konsistensi_median": {f"{b}/{a}": round(float(gmed.loc[(b, a)]), 4) for b in dalam for a in PENUTUR}},
    "H2": {"verdict": h2, "a": h2a, "b": h2b, "c": h2c, "a_detail": h2a_detail, "b_detail": h2b_detail,
           "c_rasio_emosi": h2c_detail, "pembanding_G1": g1_detail},
    "eta2_rata_kanal": {f"blok{b}": {k: float(eta_blok.loc[("kanal", b), k]) for k in kol} for b in range(1, 5)},
}
(OUT / "ringkasan.json").write_text(json.dumps(ringkasan, indent=1, ensure_ascii=False, default=float), encoding="utf-8")

# ---------------- grafik (palet default tervalidasi, slot 1-3 + abu residual) ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WARNA = {"penutur": "#257de0", "emosi": "#f47230", "interaksi": "#00b894", "residual": "#c8c8c8"}
TEKS, TEKS2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "text.color": TEKS, "axes.labelcolor": TEKS2, "xtick.color": TEKS2,
                     "ytick.color": TEKS2, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False})

fig, axs = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
for ax, (f, judul) in zip(axs, [("kanal", "rata tiap kanal\n(dikoreksi AdaBN)"),
                                ("g4_mean", "mean grup G=4\n(dihapus GroupNorm)"),
                                ("norm_g4", "rata kanal SETELAH\nnormalisasi gaya GN(4)")]):
    bawah = np.zeros(4)
    for k in kol:
        v = np.array([eta_blok.loc[(f, b), k] for b in range(1, 5)])
        lab = k.replace("eta2_", "")
        ax.bar(range(1, 5), v, bottom=bawah, width=0.6, color=WARNA[lab], edgecolor="white", linewidth=2, label=lab)
        bawah += v
    ax.set_title(judul, fontsize=10, color=TEKS)
    ax.set_xticks(range(1, 5), [f"blok {b}" for b in range(1, 5)])
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
axs[0].set_ylabel("porsi variansi (eta², rata 60 model)")
fig.suptitle("Dari mana variasi aktivasi berasal: penutur vs emosi", color=TEKS, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.08, 1, 1))
h, lab = axs[0].get_legend_handles_labels()
fig.legend(h, lab, frameon=False, loc="lower center", ncol=4)
fig.savefig(OUT / "eta2_per_blok.png", dpi=150, facecolor="white")

fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, b in zip(axs, dalam):
    x = np.arange(4)
    ax.bar(x - 0.17, [gm.loc[(b, a), "geser"] for a in PENUTUR], width=0.32, color=WARNA["penutur"],
           edgecolor="white", linewidth=2, label="pergeseran penutur tak terlihat")
    ax.bar(x + 0.17, [gm.loc[(b, a), "efek_emosi"] for a in PENUTUR], width=0.32, color=WARNA["emosi"],
           edgecolor="white", linewidth=2, label="beda antar emosi (penutur latih)")
    ax.set_xticks(x, PENUTUR)
    ax.set_title(f"blok {b}", fontsize=10, color=TEKS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
axs[0].set_ylabel("rata |d| per kanal (satuan sd dalam-sel)")
axs[0].legend(frameon=False, loc="upper left")
fig.suptitle("Seberapa jauh penutur baru bergeser, dibanding beda antar emosi (rata 15 model per penutur)", color=TEKS,
             x=0.01, ha="left")
fig.tight_layout()
fig.savefig(OUT / "pergeseran_vs_emosi.png", dpi=150, facecolor="white")

# ---------------- provenans + integritas E2-C ----------------
sidik_e2c_akhir = sidik_folder(E2C)
assert sidik_e2c_akhir == sidik_e2c_awal, "folder E2-C berubah selama analisis"
prov = {"jenis": "E3-A tahap 0 (inferensi saja)", "selesai": ringkasan["selesai"], "detik": ringkasan["detik"],
        "sha256_skrip": sha(__file__), "sha256_konfigurasi": sha(OUT / "konfigurasi.json"),
        "sidik_cache": sidik_cache, "sidik_isi_split_e2c": "7ed66e1ff60adcec",
        "manifest_sha256": sha(BACKEND / "data" / "inesco" / "manifest.csv"),
        "e2c_utuh": True, "n_berkas_e2c_dicek": len(sidik_e2c_awal),
        "sha256_daftar_berkas_e2c": hashlib.sha256(json.dumps(sidik_e2c_awal, sort_keys=True).encode()).hexdigest(),
        "versi": {"python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
                  "pandas": pd.__version__}, "perangkat": f"{platform.platform()} | cpu | 4 thread"}
(OUT / "provenans.json").write_text(json.dumps(prov, indent=1, ensure_ascii=False), encoding="utf-8")

pd.set_option("display.width", 220)
print("\n== uji reproduksi: selisih maks", R["selisih_maks"].max())
print("\n== eta² per blok ==\n", eta_blok)
print("\n== eta² per seed (penutur/emosi) ==\n", eta_seed.unstack("seed"))
print("\n== pergeseran per penutur (rata) ==\n", G.groupby(["blok", "penutur_test"])[gk].mean().round(3))
print("\n== pergeseran per seed ==\n", geser_seed.unstack("seed"))
print("\n== verdict ==\n", json.dumps({k: ringkasan[k] for k in ("H1", "H2")}, indent=1, ensure_ascii=False, default=float))
print(f"\nselesai {time.time() - T0:.0f} dtk | E2-C utuh ({len(sidik_e2c_awal)} berkas)")
