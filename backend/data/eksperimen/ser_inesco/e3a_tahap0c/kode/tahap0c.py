"""E3-A tahap 0c: audit & perbaikan estimator statistik BatchNorm (INFERENSI SAJA, tanpa training).

Dari folder backend (python lab):
    python -I .../e3a_tahap0c/kode/tahap0c.py --bagian e2c --seed 42     (lalu 7, 2027)
    python -I .../e3a_tahap0c/kode/tahap0c.py --bagian e2a
    python -I .../e3a_tahap0c/kode/tahap0c.py --bagian e1b
    python -I .../e3a_tahap0c/kode/tahap0c.py --bagian gabung
Hanya membaca artefak E1-B/E2-A/E2-C/E3-A 0b; hanya menulis ke e3a_tahap0c/. Metode & kriteria dikunci di konfigurasi.json.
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
ap.add_argument("--bagian", required=True, choices=["e2c", "e2a", "e1b", "gabung"])
ap.add_argument("--seed", type=int)
ap.add_argument("--keluar", default=None, help="folder keluaran lain (uji determinisme)")
ap.add_argument("--hanya", default=None, help="batasi ke satu model, mis. B_fcim_g0 (uji determinisme)")
arg = ap.parse_args()
T0 = time.time()
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
E2C, E2A, E1B, T0B = EKS / "e2c_77505a7fea", EKS / "e2a_a58f4dcbd1", EKS / "e1b_a572ce1adc", EKS / "e3a_tahap0b"
OUT = Path(arg.keluar) if arg.keluar else EKS / "e3a_tahap0c"
(OUT / "prob").mkdir(parents=True, exist_ok=True)
KONF = json.loads((EKS / "e3a_tahap0c" / "konfigurasi.json").read_text(encoding="utf-8"))
PENUTUR, KELAS, K = ["fcim", "fyat", "mbaz", "mdpa"], ["angry", "happy", "sad"], 5
N_LIST, U_CAMPUR, U_SATU = [3, 5, 10, 20, 50], 10, 5
N_MELS, N_FFT, HOP, SR, CROP, BATCH_LAMA, BATCH_BARU = 64, 400, 160, 16000, 150, 64, 256
torch.set_num_threads(4)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
DILINDUNGI = [E1B, E2A, E2C, EKS / "e3a_tahap0", T0B]


def sidik_lindung() -> dict:
    return {f.name: hashlib.sha256(json.dumps({p.relative_to(f).as_posix(): sha(p) for p in sorted(f.rglob("*"))
                                               if p.is_file()}, sort_keys=True).encode()).hexdigest() for f in DILINDUNGI}


SIDIK_AWAL = sidik_lindung()
T0A = json.loads((EKS / "e3a_tahap0" / "provenans.json").read_text(encoding="utf-8"))["sha256_daftar_berkas_e2c"]
assert SIDIK_AWAL[E2C.name] == T0A, "folder E2-C berbeda dari saat tahap 0"

# ================================ data (sama dengan notebook, tahap 0, 0b) ================================
manifest = pd.read_csv(BACKEND / "data" / "inesco" / "manifest.csv")
df = manifest[manifest["status"] == "ok"].copy().reset_index(drop=True)
df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
df["y"] = df["label"].map({k: i for i, k in enumerate(KELAS)}).astype(np.int64)
z = np.load(EKS / f"cache_logmel{N_MELS}.npz", allow_pickle=False)
assert str(z["sidik"]) == hashlib.sha256(("|".join(df["sha256"]) + f"|{N_MELS}|{N_FFT}|{HOP}|opus=False|").encode()
                                         ).hexdigest()[:16]
flat, panjang = z["flat"], z["panjang"]
batas = np.concatenate([[0], np.cumsum(panjang)])
fitur = [flat[:, batas[i]:batas[i + 1]] for i in range(len(panjang))]
df["detik"] = panjang * HOP / SR
ms = pd.read_csv(E2C / "manifest_split.csv")
assert hashlib.sha256(ms[["path", "lipatan_kalimat", "lipatan_acak"]].to_csv(index=False).encode()).hexdigest()[:16] \
    == "7ed66e1ff60adcec"
df["lk"] = ms.set_index("path").loc[df["path"], "lipatan_kalimat"].to_numpy()
PEN, LK, Y = df["penutur"].to_numpy(), df["lk"].to_numpy(), df["y"].to_numpy()
POS = {p: i for i, p in enumerate(df["path"])}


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


def model_dari(state):
    m = SERKecil(3)
    m.load_state_dict(state)
    m.eval()
    return m


def cek_bobot(m, state):
    sd = m.state_dict()
    assert all(torch.equal(sd[k], v) for k, v in state.items() if "running" not in k and "num_batches" not in k), \
        "kalibrasi mengubah bobot"


@torch.no_grad()
def kalibrasi_lama(state, idx, win, bs=BATCH_LAMA, pooled=False):
    """hitung_ulang_bn (sel 37) persis. pooled=True: metode ablasi gabungan_satu_lintasan (jumlah gabungan masukan BN
    selama lintasan yang sama; BN tetap mode train sehingga lapis awal menormalkan per batch)."""
    m = model_dari(state)
    bn = [b for b in m.modules() if isinstance(b, nn.BatchNorm2d)]
    for b in bn:
        b.reset_running_stats()
        b.momentum = None
        b.train()
    acc = [[0.0, 0.0, 0] for _ in bn]
    kait = []
    if pooled:
        for j, b in enumerate(bn):
            def f(mod, inp, j=j):
                h = inp[0].double()
                acc[j][0] = acc[j][0] + h.sum((0, 2, 3))
                acc[j][1] = acc[j][1] + (h ** 2).sum((0, 2, 3))
                acc[j][2] += h.shape[0] * h.shape[2] * h.shape[3]
            kait.append(b.register_forward_pre_hook(f))
    antre = []
    for i in idx:
        antre += win[i]
        while len(antre) >= bs:
            m.badan(torch.from_numpy(np.stack(antre[:bs])[:, None]))
            antre = antre[bs:]
    if antre:
        m.badan(torch.from_numpy(np.stack(antre)[:, None]))
    for h in kait:
        h.remove()
    for j, b in enumerate(bn):
        b.momentum = 0.1
        if pooled:
            s, ss, n = acc[j]
            mu = s / n
            b.running_mean.copy_(mu.float())
            b.running_var.copy_(((ss / n - mu ** 2) * n / (n - 1)).float())
    m.eval()
    cek_bobot(m, state)
    return m


@torch.no_grad()
def kalibrasi_baru(state, idx, win, bs=BATCH_BARU):
    """gabungan_berlapis: lapis demi lapis, BN mode eval, statistik gabungan float64 seluruh jendela."""
    m = model_dari(state)
    bn = [m.badan[4 * l + 1] for l in range(4)]
    semua = [w for i in idx for w in win[i]]
    for l in range(4):
        s = ss = 0.0
        n = 0
        for a in range(0, len(semua), bs):
            h = m.badan[:4 * l + 1](torch.from_numpy(np.stack(semua[a:a + bs])[:, None])).double()
            s = s + h.sum((0, 2, 3))
            ss = ss + (h ** 2).sum((0, 2, 3))
            n += h.shape[0] * h.shape[2] * h.shape[3]
        mu = s / n
        bn[l].running_mean.copy_(mu.float())
        bn[l].running_var.copy_(((ss / n - mu ** 2) * n / (n - 1)).float())
        bn[l].num_batches_tracked.fill_(1)
    cek_bobot(m, state)
    return m


def siapkan_eval(idx, win):
    xb = torch.from_numpy(np.stack([w for i in idx for w in win[i]])[:, None])
    seg = np.concatenate([[j] * len(win[i]) for j, i in enumerate(idx)])
    return xb, seg, len(idx)


@torch.no_grad()
def prob_eval(m, ev):
    xb, seg, n = ev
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


def selesai_bagian(nama, baris, ekstra=None):
    pd.DataFrame(baris).to_csv(OUT / f"{nama}.csv", index=False)
    for k, v in (ekstra or {}).items():
        pd.DataFrame(v).to_csv(OUT / f"{k}.csv", index=False)
    assert sidik_lindung() == SIDIK_AWAL, "folder yang dilindungi berubah selama run"
    print(f"selesai {nama}: {len(baris)} baris, {time.time() - T0:.0f} dtk | folder lama utuh", flush=True)


# ===================================== bagian E2-C (per seed) =====================================
def bagian_e2c(seed):
    t0b = pd.read_csv(T0B / f"per_kalibrasi_{seed}.csv")
    hasil = pd.read_csv(E2C / "hasil.csv")
    baris, repro, urutan = [], [], []
    for pi, sp in enumerate(PENUTUR):
        for g in range(K):
            nama = f"B_{sp}_g{g}"
            if arg.hanya and nama != arg.hanya:
                continue
            t1 = time.time()
            ck = torch.load(E2C / "model" / f"model_{seed}_{nama}.pt", map_location="cpu", weights_only=False)
            assert ck["seed"] == seed and ck["model"] == nama
            state, stat = ck["state_dict_per_epoch"][20], (ck["stat_mean"].numpy(), ck["stat_std"].numpy())
            i_tr = np.flatnonzero((PEN != sp) & (LK != g))
            i_ev = np.flatnonzero((PEN == sp) & (LK == g))
            i_kum = np.flatnonzero((PEN == sp) & (LK != g))
            i_pen = np.flatnonzero(PEN == sp)
            win = {i: jendela(fitur[i], stat) for i in np.concatenate([i_tr, i_pen])}
            ev = {"kalimat_baru": siapkan_eval(i_ev, win), "kalimat_terlihat": siapkan_eval(i_kum, win)}
            yv = {"kalimat_baru": Y[i_ev], "kalimat_terlihat": Y[i_kum]}
            kd = {e: float(hasil.query("seed == @seed and model == @nama and lengan == 'snapshot_e20' and evaluasi == @e")
                           ["kontrol_durasi_ba"].iloc[0]) for e in ev}
            pz = np.load(E2C / "prob" / f"prob_{seed}_{nama}.npz")
            ref = {k: pd.DataFrame(pz[f"prob_{k}"], index=pz["path"]) for k in ("snapshot_e20", "snapshot_bn", "adabn_penutur")}
            umum = {"studi": "E2C", "seed": seed, "model": nama, "penutur": sp, "lipatan": g}
            simpan = {"path_baru": df.loc[i_ev, "path"].to_numpy().astype(str), "y_baru": Y[i_ev]}
            besar = {}
            for est, fungsi in (("lama", lambda ix: kalibrasi_lama(state, ix, win)),
                                ("baru", lambda ix: kalibrasi_baru(state, ix, win)),
                                ("ablasi", lambda ix: kalibrasi_lama(state, ix, win, pooled=True))):
                for kond, ix in (("snapshot_bn", i_tr), ("adabn_penutur", i_pen), ("adabn_kumpulan", i_kum)):
                    if est == "ablasi" and kond == "adabn_kumpulan":
                        continue
                    m = fungsi(ix)
                    for e in (ev if kond != "adabn_kumpulan" else ["kalimat_baru"]):
                        p = prob_eval(m, ev[e])
                        if est == "lama" and kond != "adabn_kumpulan":
                            r = float(np.abs(p - ref[kond].loc[df.loc[i_ev if e == "kalimat_baru" else i_kum, "path"]].to_numpy()).max())
                            repro.append({**umum, "kondisi": kond, "evaluasi": e, "selisih_maks": r})
                            assert r <= 1e-4, f"{seed}/{nama}/{kond}/{e}: lama tidak tereproduksi ({r})"
                        if e == "kalimat_baru":
                            simpan[f"prob_{est}_{kond}"] = p.astype(np.float32)
                            besar[(est, kond)] = p
                        baris.append({**umum, "estimator": est, "kondisi": kond, "evaluasi": e, "emosi_kalibrasi": "-",
                                      "N": len(ix), "undian": -1, **metrik(yv[e], p, kd[e])})
            for e in ev:   # snapshot EMA (tidak bergantung estimator)
                p = ref["snapshot_e20"].loc[df.loc[i_ev if e == "kalimat_baru" else i_kum, "path"]].to_numpy()
                baris.append({**umum, "estimator": "-", "kondisi": "snapshot", "evaluasi": e, "emosi_kalibrasi": "-",
                              "N": 0, "undian": -1, **metrik(yv[e], p, kd[e])})
            simpan["prob_snapshot"] = ref["snapshot_e20"].loc[simpan["path_baru"]].to_numpy().astype(np.float32)
            # ---- N kecil: subset IDENTIK tahap 0b (RNG diputar ulang dengan urutan panggilan sama) ----
            rng = np.random.default_rng([20261203, seed, pi, g])
            sub_uji = {}
            ref0b = t0b[t0b.model == nama].set_index(["kondisi", "emosi_kalibrasi", "N", "undian"])
            for N in N_LIST:
                undian = [("campuran", "campuran", u, np.sort(rng.choice(i_kum, size=N, replace=False))) for u in range(U_CAMPUR)]
                for e in range(3):
                    kum_e = i_kum[Y[i_kum] == e]
                    undian += [("satu_emosi", KELAS[e], u, np.sort(rng.choice(kum_e, size=N, replace=False))) for u in range(U_SATU)]
                for kond, emo, u, ix in undian:
                    r0 = ref0b.loc[(kond, emo, N, u)]
                    assert int(r0["n_jendela"]) == sum(len(win[i]) for i in ix) and \
                        abs(float(r0["detik_kalibrasi"]) - float(df.loc[ix, "detik"].sum())) < 1e-6, "subset ≠ tahap 0b"
                    if kond == "campuran":
                        assert r0["komposisi"] == "/".join(str(int((Y[ix] == k).sum())) for k in range(3))
                        if u == 0 and N in (20, 50):
                            sub_uji[f"campuran_N{N}"] = ix
                    p = prob_eval(kalibrasi_baru(state, ix, win), ev["kalimat_baru"])
                    baris.append({**umum, "estimator": "baru", "kondisi": kond, "evaluasi": "kalimat_baru",
                                  "emosi_kalibrasi": emo, "N": N, "undian": u, "n_jendela": int(r0["n_jendela"]),
                                  **metrik(yv["kalimat_baru"], p, kd["kalimat_baru"])})
            np.savez(OUT / "prob" / f"prob_e2c_{seed}_{nama}.npz", **simpan)
            # ---- uji ketergantungan urutan (lipatan g0 saja) ----
            if g == 0:
                rp = np.random.default_rng([20261204, seed, pi])
                for kond, ix in (("snapshot_bn", i_tr), ("adabn_penutur", i_pen), *sub_uji.items()):
                    perms = [rp.permutation(ix) for _ in range(3)]
                    for est in ("lama", "baru"):
                        dasar = besar.get((est, kond))
                        if dasar is None:
                            m = kalibrasi_lama(state, ix, win) if est == "lama" else kalibrasi_baru(state, ix, win)
                            dasar = prob_eval(m, ev["kalimat_baru"])
                        varian = [(f"permutasi_{r}", (kalibrasi_lama if est == "lama" else kalibrasi_baru)(state, pr, win))
                                  for r, pr in enumerate(perms)]
                        if est == "baru":
                            varian.append(("batch_17", kalibrasi_baru(state, ix, win, bs=17)))
                        ba0 = metrik(yv["kalimat_baru"], dasar, kd["kalimat_baru"])["ba"]
                        for vn, m in varian:
                            p = prob_eval(m, ev["kalimat_baru"])
                            urutan.append({**umum, "estimator": est, "kondisi": kond, "varian": vn,
                                           "selisih_prob_maks": float(np.abs(p - dasar).max()), "ba_asli": ba0,
                                           "ba_varian": metrik(yv["kalimat_baru"], p, kd["kalimat_baru"])["ba"]})
            print(f"{seed} {nama}: {time.time() - t1:.1f} dtk | total {time.time() - T0:.0f}", flush=True)
    selesai_bagian(f"e2c_{seed}" if not arg.hanya else f"e2c_{seed}_{arg.hanya}", baris,
                   {f"e2c_reproduksi_{seed}": repro, f"e2c_urutan_{seed}": urutan})


# ===================================== bagian E2-A dan E1-B (protokol LOSO) =====================================
def bagian_loso(studi):
    if studi == "e2a":
        seeds = {s: "pengembangan" for s in (42, 7, 2027, 11, 2026)} | {s: "konfirmasi" for s in (314, 2718)}
        folder, pola, hasil = E2A, "model_snapshot_{s}_{t}.pt", pd.read_csv(E2A / "hasil.csv")
    else:
        seeds = {s: "lama" for s in (42, 7, 2027)} | {s: "baru" for s in (11, 2026)}
        folder, pola, hasil = E1B, "model_swa_{s}_{t}.pt", pd.read_csv(E1B / "hasil.csv")
    baris, repro = [], []
    for seed, kel in seeds.items():
        for t in PENUTUR:
            t1 = time.time()
            ck = torch.load(folder / pola.format(s=seed, t=t), map_location="cpu", weights_only=False)
            assert ck["seed"] == seed and ck["test"] == t
            state, stat = ck["state_dict"], (ck["stat_mean"].numpy(), ck["stat_std"].numpy())
            i_tr, i_te = np.flatnonzero(PEN != t), np.flatnonzero(PEN == t)
            pz = np.load(folder / f"prob_{seed}_{t}.npz")
            assert list(pz["path"]) == list(df.loc[i_te, "path"]), "urutan file prob ≠ df"
            win = {i: jendela(fitur[i], stat) for i in range(len(df))}
            ev, y = siapkan_eval(i_te, win), Y[i_te]
            kd = float(hasil.query("seed == @seed and test == @t")["kontrol_durasi_ba"].iloc[0])
            umum = {"studi": studi.upper(), "seed": seed, "kelompok_seed": kel, "test": t}
            kondisi = [("swa", i_tr, "prob_swa")] if studi == "e1b" else \
                [("snapshot_bn", i_tr, "prob_snapshot_bn"), ("adabn_penutur", i_te, "prob_adabn_penutur")]
            kondisi = [(k, ix, kp, -1) for k, ix, kp in kondisi]
            if studi == "e2a":
                kondisi += [("adabn_n20", np.array([POS[p] for p in pz["sub20_path"][u]]), "prob_adabn_n20", u) for u in range(5)]
            for kond, ix, kp, u in kondisi:
                rp = pz[kp][u] if u >= 0 else pz[kp]
                for est in ("lama", "baru"):
                    m = kalibrasi_lama(state, ix, win) if est == "lama" else kalibrasi_baru(state, ix, win)
                    p = prob_eval(m, ev)
                    if est == "lama":
                        r = float(np.abs(p - rp).max())
                        repro.append({**umum, "kondisi": kond, "undian": u, "selisih_maks": r})
                        assert r <= 1e-4, f"{studi}/{seed}/{t}/{kond}/{u}: lama tidak tereproduksi ({r})"
                    baris.append({**umum, "estimator": est, "kondisi": kond, "undian": u, "N": len(ix), **metrik(y, p, kd)})
            baris.append({**umum, "estimator": "-", "kondisi": "snapshot", "undian": -1, "N": 0,
                          **metrik(y, pz["prob_snapshot"], kd)})
            print(f"{studi} {seed} {t}: {time.time() - t1:.1f} dtk | total {time.time() - T0:.0f}", flush=True)
    selesai_bagian(studi, baris, {f"{studi}_reproduksi": repro})


if arg.bagian == "e2c":
    bagian_e2c(arg.seed)
    sys.exit(0)
if arg.bagian in ("e2a", "e1b"):
    bagian_loso(arg.bagian)
    sys.exit(0)

# ============================================== GABUNG ==============================================
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)
C = pd.concat([pd.read_csv(OUT / f"e2c_{s}.csv") for s in (42, 7, 2027)], ignore_index=True)
A = pd.read_csv(OUT / "e2a.csv")
B = pd.read_csv(OUT / "e1b.csv")
U = pd.concat([pd.read_csv(OUT / f"e2c_urutan_{s}.csv") for s in (42, 7, 2027)], ignore_index=True)
RP = pd.concat([pd.read_csv(OUT / f"e2c_reproduksi_{s}.csv") for s in (42, 7, 2027)] +
               [pd.read_csv(OUT / "e2a_reproduksi.csv"), pd.read_csv(OUT / "e1b_reproduksi.csv")])
L0B = pd.concat([pd.read_csv(T0B / f"per_kalibrasi_{s}.csv") for s in (42, 7, 2027)], ignore_index=True)
L0B = L0B[L0B.kondisi.isin(["campuran", "satu_emosi"])].assign(estimator="lama", evaluasi="kalimat_baru",
                                                                 studi="E2C", tidak_layak=lambda d: d["tidak_layak"].astype(bool))
R = {"selesai": datetime.now().isoformat(timespec="seconds"), "reproduksi_lama_maks": float(RP["selisih_maks"].max()),
     "n_reproduksi": int(len(RP))}
REC = ["recall_angry", "recall_happy", "recall_sad"]

# ---- uji urutan ----
ur = U.groupby(["estimator", "kondisi"]).agg(selisih_prob_maks=("selisih_prob_maks", "max"),
                                             ba_beda_maks=("ba_varian", lambda s: 0.0),
                                             n=("varian", "size")).reset_index()
U["ba_beda"] = (U["ba_varian"] - U["ba_asli"]).abs()
ur["ba_beda_maks"] = U.groupby(["estimator", "kondisi"])["ba_beda"].max().to_numpy()
ur.to_csv(OUT / "ringkasan_urutan.csv", index=False)
R["urutan"] = {"baru_selisih_prob_maks": float(U[U.estimator == "baru"]["selisih_prob_maks"].max()),
               "baru_ba_beda_maks": float(U[U.estimator == "baru"]["ba_beda"].max()),
               "lama_selisih_prob_maks": float(U[U.estimator == "lama"]["selisih_prob_maks"].max()),
               "lama_ba_beda_maks": float(U[U.estimator == "lama"]["ba_beda"].max())}
R["urutan"]["baru_tidak_bergantung_urutan"] = R["urutan"]["baru_selisih_prob_maks"] <= 1e-5 and R["urutan"]["baru_ba_beda_maks"] == 0


def per_pen(d, kol="ba", kunci="penutur"):
    return d.groupby(["model", "seed", kunci])[kol].mean().groupby(kunci).mean().reindex(PENUTUR)


# ---- E2-C: lama vs baru (vs ablasi) per kondisi, kalimat_baru ----
tab = []
for kond in ("snapshot", "snapshot_bn", "adabn_penutur", "adabn_kumpulan"):
    for est in ("-", "lama", "ablasi", "baru"):
        d = C[(C.kondisi == kond) & (C.estimator == est) & (C.evaluasi == "kalimat_baru")]
        if d.empty:
            continue
        bp = per_pen(d)
        tab.append({"kondisi": kond, "estimator": est, **{p: bp[p] for p in PENUTUR}, "rata": bp.mean(),
                    **{r: d[r].mean() for r in REC}, "tidak_layak": int(d["tidak_layak"].sum()), "n": len(d)})
TC = pd.DataFrame(tab)
TC.to_csv(OUT / "e2c_lama_vs_baru.csv", index=False)


def berarti(lama, baru, n):
    dl = baru["rata"] - lama["rata"]
    return bool(abs(dl) >= 0.02 or max(abs(baru[p] - lama[p]) for p in PENUTUR) >= 0.05 or
                abs(baru["tidak_layak"] - lama["tidak_layak"]) >= (3 if n >= 60 else 2))


R["e2c_perubahan"] = {}
for kond in ("snapshot_bn", "adabn_penutur", "adabn_kumpulan"):
    lm = TC[(TC.kondisi == kond) & (TC.estimator == "lama")].iloc[0]
    br = TC[(TC.kondisi == kond) & (TC.estimator == "baru")].iloc[0]
    R["e2c_perubahan"][kond] = {"lama": round(lm["rata"], 4), "baru": round(br["rata"], 4),
                                "delta": round(br["rata"] - lm["rata"], 4), "tl_lama": int(lm["tidak_layak"]),
                                "tl_baru": int(br["tidak_layak"]), "berarti": berarti(lm, br, 60)}

# ---- E2-C kriteria 'AdaBN bertahan' (BA gabungan prediksi 5 lipatan per penutur, seperti 13i) ----
def pooled_e2c(est):
    out = {}
    for s in (42, 7, 2027):
        for p in PENUTUR:
            ys, pa, pb = [], [], []
            for g in range(K):
                z = np.load(OUT / "prob" / f"prob_e2c_{s}_B_{p}_g{g}.npz")
                ys.append(z["y_baru"])
                pa.append(z[f"prob_{est}_adabn_penutur"])
                pb.append(z[f"prob_{est}_snapshot_bn"])
            y = np.concatenate(ys)
            out[(s, p)] = (balanced_accuracy_score(y, np.concatenate(pa).argmax(1)),
                           balanced_accuracy_score(y, np.concatenate(pb).argmax(1)))
    d = {f"{s}/{p}": a - b for (s, p), (a, b) in out.items()}
    rata = float(np.mean(list(d.values())))
    naik = all(np.mean([d[f"{s}/{p}"] for s in (42, 7, 2027)]) > 0 for p in ("fcim", "mbaz"))
    return {"delta_rata": round(rata, 4), "fcim_mbaz_naik": bool(naik), "bertahan": bool(rata >= 0.03 and naik),
            "adabn_rata": round(float(np.mean([v[0] for v in out.values()])), 4),
            "snapshot_bn_rata": round(float(np.mean([v[1] for v in out.values()])), 4),
            "delta_per_penutur": {p: round(float(np.mean([d[f'{s}/{p}'] for s in (42, 7, 2027)])), 4) for p in PENUTUR}}


R["E2C_adabn_bertahan"] = {"lama": pooled_e2c("lama"), "baru": pooled_e2c("baru")}

# ---- E3-A 0b: kurva N lama vs baru + kriteria ----
small = pd.concat([L0B, C[C.kondisi.isin(["campuran", "satu_emosi"])]], ignore_index=True)


def kriteria_0b(est):
    ref_bn = per_pen(C[(C.kondisi == "snapshot_bn") & (C.estimator == est) & (C.evaluasi == "kalimat_baru")])
    ref_kum = per_pen(C[(C.kondisi == "adabn_kumpulan") & (C.estimator == est)]).mean()
    d = small[small.estimator == est]
    hasil, tabel = {}, []
    for (kond, emo, N), g in d.groupby(["kondisi", "emosi_kalibrasi", "N"]):
        pm = g.groupby(["seed", "model", "penutur"])["ba"].agg(["mean", "std"]).reset_index()
        bp = pm.groupby("penutur")["mean"].mean().reindex(PENUTUR)
        p10 = g.groupby("penutur")["ba"].quantile(0.10).reindex(PENUTUR)
        tabel.append({"estimator": est, "kondisi": kond, "emosi_kalibrasi": emo, "N": N, "rata": bp.mean(),
                      **{p: bp[p] for p in PENUTUR}, **{f"p10_{p}": p10[p] for p in PENUTUR},
                      "tl_porsi": g["tidak_layak"].mean(), "sd_undian": pm["std"].mean(), **{r: g[r].mean() for r in REC}})
    T = pd.DataFrame(tabel)
    c = T[T.kondisi == "campuran"].set_index("N")
    per_N = {}
    for N in N_LIST:
        r = c.loc[N]
        manfaat = r["rata"] >= ref_bn.mean() + 0.03 and r["fcim"] >= ref_bn["fcim"] + 0.05 and r["mbaz"] >= ref_bn["mbaz"] + 0.05
        st = (r["tl_porsi"] <= 0.05, r["sd_undian"] <= 0.03,
              r["p10_fyat"] >= ref_bn["fyat"] - 0.05 and r["p10_mdpa"] >= ref_bn["mdpa"] - 0.05)
        per_N[int(N)] = {"bermanfaat": bool(manfaat), "stabil_i": bool(st[0]), "stabil_ii": bool(st[1]),
                         "stabil_iii": bool(st[2]), "stabil": bool(all(st)), "mendekati_penuh": bool(r["rata"] >= ref_kum - 0.02)}
    lolos = [N for N in N_LIST if per_N[N]["bermanfaat"] and per_N[N]["stabil"]]
    nmin = next((N for N in N_LIST if all(N2 in lolos for N2 in N_LIST if N2 >= N)), None)
    satu = {}
    for _, r in T[T.kondisi == "satu_emosi"].iterrows():
        merusak = r["rata"] < ref_bn.mean() or r["tl_porsi"] > 0.20
        satu[f"{r['emosi_kalibrasi']}/N{int(r['N'])}"] = "merusak" if merusak else (
            "mengurangi manfaat" if r["rata"] < c.loc[r["N"], "rata"] - 0.03 else "setara campuran")
    return T, {"snapshot_bn_rata": round(float(ref_bn.mean()), 4), "adabn_kumpulan_rata": round(float(ref_kum), 4),
               "per_N": per_N, "N_minimum": nmin, "satu_emosi": satu}


T_lama, K_lama = kriteria_0b("lama")
T_baru, K_baru = kriteria_0b("baru")
pd.concat([T_lama, T_baru]).to_csv(OUT / "tahap0b_lama_vs_baru.csv", index=False)
R["E3A_0b"] = {"lama": K_lama, "baru": K_baru}


# ---- E2-A K1-K5 dan E1-B K1-K4 ----
def ringkas_loso(h):
    pl = h.groupby(["seed", "test"]).agg(ba=("ba", "mean"), tl=("tidak_layak", "mean"), runtuh=("runtuh", "mean")).reset_index()
    pp = pl.groupby("test")["ba"].agg(["mean", "std"])
    return {"tidak_layak": float(pl["tl"].sum()), "runtuh": float(pl["runtuh"].sum()), "rata": float(pp["mean"].mean()),
            "std_maks": float(pp["std"].max()), "per_penutur": pp["mean"].round(4).to_dict()}


def verdict_e2a(est):
    g = lambda kel, kond: ringkas_loso(A[(A.kelompok_seed == kel) & (A.kondisi == kond) &
                                         (A.estimator.isin([est, "-"]))])
    Ad, Bd, Ac, Bc = g("pengembangan", "adabn_penutur"), g("pengembangan", "snapshot_bn"), \
        g("konfirmasi", "adabn_penutur"), g("konfirmasi", "snapshot_bn")
    n20 = g("pengembangan", "adabn_n20")
    k = {"K1": Ad["tidak_layak"] <= 2,
         "K2": Ad["rata"] >= Bd["rata"] + 0.03 and all(Ad["per_penutur"][p] >= 0.65 for p in ("fcim", "mbaz")),
         "K3": all(Ad["per_penutur"][p] >= Bd["per_penutur"][p] - 0.02 for p in ("fyat", "mdpa")),
         "K4": Ac["tidak_layak"] <= Bc["tidak_layak"] and Ac["rata"] >= Bc["rata"],
         "K5": Ad["std_maks"] < 0.05}
    v = "berhasil" if all(k.values()) else ("sebagian" if Ad["tidak_layak"] < Bd["tidak_layak"] else "gagal")
    return {"kriteria": {a: bool(b) for a, b in k.items()}, "verdict": v, "adabn_dev": Ad, "snapshot_bn_dev": Bd,
            "adabn_konf": Ac, "snapshot_bn_konf": Bc, "adabn_n20_dev": n20,
            "margin_K3_fyat": round(Ad["per_penutur"]["fyat"] - (Bd["per_penutur"]["fyat"] - 0.02), 4)}


def verdict_e1b(est):
    g = lambda kel, kond, e: ringkas_loso(B[(B.kelompok_seed == kel) & (B.kondisi == kond) & (B.estimator == e)])
    Ls, Lsn, Bs, Bsn = g("lama", "swa", est), g("lama", "snapshot", "-"), g("baru", "swa", est), g("baru", "snapshot", "-")
    k = {"K1": Ls["tidak_layak"] <= 1, "K2": Ls["std_maks"] < 0.05, "K3": Ls["rata"] >= Lsn["rata"] - 0.02,
         "K4": Bs["runtuh"] <= Bsn["runtuh"]}
    v = "berhasil" if all(k.values()) else ("sebagian" if Ls["tidak_layak"] < Lsn["tidak_layak"] else "gagal")
    return {"kriteria": {a: bool(b) for a, b in k.items()}, "verdict": v, "swa_lama": Ls, "snapshot_lama": Lsn,
            "swa_baru": Bs, "snapshot_baru": Bsn}


R["E2A"] = {"lama": verdict_e2a("lama"), "baru": verdict_e2a("baru")}
R["E1B"] = {"lama": verdict_e1b("lama"), "baru": verdict_e1b("baru")}
for nama, d in (("e2a", A), ("e1b", B)):
    t = d.groupby(["kondisi", "estimator", "test"])[["ba", *REC]].mean().round(4)
    t.to_csv(OUT / f"{nama}_lama_vs_baru_per_penutur.csv")
(OUT / "ringkasan.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float), encoding="utf-8")

# ---- grafik ----
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEKS, TEKS2, GRID = "#191919", "#666666", "#e6e6e6"
WL, WB = "#257de0", "#f47230"   # slot 1 (lama), slot 2 (baru)
plt.rcParams.update({"font.size": 10, "text.color": TEKS, "axes.labelcolor": TEKS2, "xtick.color": TEKS2,
                     "ytick.color": TEKS2, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False})
fig, axs = plt.subplots(1, 3, figsize=(14, 4.2), sharey=True)
for ax, kond in zip(axs, ("snapshot_bn", "adabn_kumpulan", "adabn_penutur")):
    x = np.arange(5)
    for j, (est, w) in enumerate((("lama", WL), ("baru", WB))):
        r = TC[(TC.kondisi == kond) & (TC.estimator == est)].iloc[0]
        ax.bar(x + (j - 0.5) * 0.36, [r[p] for p in PENUTUR] + [r["rata"]], width=0.34, color=w, edgecolor="white",
               linewidth=2, label=f"estimator {est}")
    ax.set_xticks(x, PENUTUR + ["rata"])
    ax.set_title({"snapshot_bn": "snapshot_bn (data latih, tanpa data pengguna)", "adabn_kumpulan": "AdaBN ± 480 ucapan",
                  "adabn_penutur": "AdaBN ± 600 ucapan (E2-C)"}[kond], fontsize=10, color=TEKS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(0.3, 0.9)
axs[0].set_ylabel("balanced accuracy, kalimat baru (rata 15 model)")
axs[0].legend(frameon=False, loc="upper left")
fig.suptitle("E2-C: estimator BN lama vs baru", color=TEKS, x=0.01, ha="left")
fig.tight_layout()
fig.savefig(OUT / "e2c_lama_vs_baru.png", dpi=150, facecolor="white")

fig, axs = plt.subplots(1, 4, figsize=(15, 4.2), sharey=True)
xn = np.arange(len(N_LIST))
for ax, p in zip(axs, PENUTUR):
    for est, T_, w in (("lama", T_lama, WL), ("baru", T_baru, WB)):
        c = T_[T_.kondisi == "campuran"].set_index("N").loc[N_LIST]
        ax.plot(xn, c[p], color=w, linewidth=2, marker="o", markersize=5, label=f"campuran, estimator {est}")
        bnr = TC[(TC.kondisi == "snapshot_bn") & (TC.estimator == est)].iloc[0][p]
        ax.axhline(bnr, color=w, linewidth=1.2, linestyle="--", label=f"snapshot_bn, estimator {est}")
    ax.set_xticks(xn, [str(n) for n in N_LIST])
    ax.set_xlabel("jumlah ucapan kalibrasi (N)")
    ax.set_title(p, fontsize=11, color=TEKS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
axs[0].set_ylabel("balanced accuracy, kalimat baru")
fig.suptitle("Tahap 0b diulang dengan estimator baru (subset ucapan identik)", color=TEKS, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.1, 1, 1))
h, lab = axs[0].get_legend_handles_labels()
fig.legend(h, lab, frameon=False, loc="lower center", ncol=4)
fig.savefig(OUT / "tahap0b_lama_vs_baru.png", dpi=150, facecolor="white")

assert sidik_lindung() == SIDIK_AWAL, "folder yang dilindungi berubah"
prov = {"jenis": "E3-A tahap 0c (inferensi saja)", "selesai": R["selesai"], "sha256_skrip": sha(__file__),
        "sha256_konfigurasi": sha(OUT / "konfigurasi.json"), "sidik_folder_dilindungi": SIDIK_AWAL, "folder_lama_utuh": True,
        "versi": {"python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
                  "pandas": pd.__version__}, "perangkat": f"{platform.platform()} | cpu | 4 thread"}
(OUT / "provenans.json").write_text(json.dumps(prov, indent=1, ensure_ascii=False), encoding="utf-8")
print("reproduksi lama maks:", R["reproduksi_lama_maks"], "dari", R["n_reproduksi"])
print("\n== uji urutan ==\n", ur.round(6).to_string())
print("\n== E2-C lama vs baru (kalimat baru) ==\n", TC.round(3).to_string())
print("\n== tahap 0b campuran lama vs baru ==\n", pd.concat([T_lama, T_baru]).query("kondisi == 'campuran'")[
    ["estimator", "N", "rata", *PENUTUR, "tl_porsi", "sd_undian", "p10_fyat", "p10_mdpa"]].round(3).to_string())
print("\n== tahap 0b satu emosi lama vs baru ==\n", pd.concat([T_lama, T_baru]).query("kondisi == 'satu_emosi'")[
    ["estimator", "emosi_kalibrasi", "N", "rata", *PENUTUR, "tl_porsi", *REC]].round(3).to_string())
print("\n== verdict ==\n", json.dumps({k: R[k] for k in ("urutan", "e2c_perubahan", "E2C_adabn_bertahan")}, indent=1,
                                     ensure_ascii=False, default=float))
print(json.dumps({"E3A_0b": {e: {k: v for k, v in R["E3A_0b"][e].items()} for e in ("lama", "baru")}}, indent=1,
                 ensure_ascii=False, default=float))
print(json.dumps({s: {e: {"kriteria": R[s][e]["kriteria"], "verdict": R[s][e]["verdict"]} for e in ("lama", "baru")}
                  for s in ("E2A", "E1B")}, indent=1, ensure_ascii=False))
print(f"\nselesai {time.time() - T0:.0f} dtk | folder lama utuh")
