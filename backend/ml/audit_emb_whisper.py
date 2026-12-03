"""TASK 10A-L2: audit kualitas embedding Whisper Base (diagnostik; bukan training model produksi).

Tahap 1: validasi artefak L1 + pemetaan unit -> file, penutur, label, split (diturunkan ulang dari nama file).
Tahap 2: distribusi embedding, variasi antarpenutur vs antaremosi, PCA, tetangga terdekat, outlier, duplikat.
Tahap 3: probe linear (LR, LinearSVC) pada split manifest, pembanding 100 fitur buatan dan kontrol durasi.
Tahap 3b: probe dalam-domain (lipatan E1) sebagai diagnostik tambahan.

Disiplin data: hiperparameter dipilih HANYA dari val Inggris (sama dengan 09B); split uji dan uji_indo dibuka setelah
seleksi disimpan ke seleksi.json. Scaler di-fit hanya pada split latih. Artefak L1 hanya dibaca.

  python -m ml.audit_emb_whisper --out <folder baru> --tahap 1 2 3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
import warnings
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
os.chdir(AKAR)
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from sklearn.decomposition import PCA  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

from app import audio as A  # noqa: E402
from app import features  # noqa: E402
from ml import eval_ser as E  # noqa: E402
from ml import loso_ser as L  # noqa: E402
from ml import train_emotion as te  # noqa: E402

D_EMB = AKAR / "data" / "eksperimen" / "eval_ser" / "emb_whisper_base_v1"
EVAL = AKAR / "data" / "eksperimen" / "eval_ser"
CACHE = EVAL / "fitur_v1.npz"
SEEDS = (42, 7, 2027, 11, 123)
GRID_C_LR = (1e-3, 1e-2, 1e-1, 1.0, 10.0)
GRID_C_SVM = (1e-4, 1e-3, 1e-2, 1e-1, 1.0)
GRID_CW = (None, "balanced")
BOOT = 1000


def _j(o):
    return E._js(o)


def tulis(out: Path, nama: str, obj) -> None:
    with open(out / nama, "x", encoding="utf-8") as fh:
        json.dump(_j(obj), fh, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ konteks
class Ctx:
    pass


def muat() -> Ctx:
    c = Ctx()
    args, recs, aktif, e1, kelas = L.muat_indeks()
    c.args, c.recs, c.aktif, c.e1, c.kelas = args, recs, aktif, e1, kelas
    c.k_idx = {k: i for i, k in enumerate(kelas)}
    c.K = len(kelas)
    c.man = json.loads((D_EMB / "manifest.json").read_text(encoding="utf-8"))
    c.tab = {k: v for k, v in np.load(D_EMB / "tabel_unit.npz", allow_pickle=False).items()}
    with np.load(D_EMB / "emb_whisper_base_v1.npz", allow_pickle=False) as z:
        c.emb = {k: z[k] for k in z.files}
    with np.load(CACHE, allow_pickle=False) as z:
        c.X, c.fi_c, c.aug = z["X"], z["fi"], z["aug"]
    c.n = len(c.emb["unit_id"])
    c.fi = c.emb["fi"]
    c.split = c.tab["split"]
    c.ds = c.tab["dataset"]
    c.spk = c.tab["pembicara"]
    c.tgt = c.tab["target"]
    c.y = np.array([c.k_idx[t] for t in c.tgt], dtype=np.int64)
    c.kal = np.array([aktif[i].kalimat for i in c.fi])
    c.rms = c.X[c.emb["baris_cache"], E.RMS_IDX].astype(np.float64)
    c.mean, c.std = c.emb["mean"], c.emb["std"]
    c.both = np.hstack([c.mean, c.std])
    c.hand = c.X[c.emb["baris_cache"]]
    c.nv = c.emb["n_valid"].astype(np.float64)
    c.idx = {s: np.flatnonzero(c.split == s) for s in E.SEMUA_SPLIT}
    return c


# ------------------------------------------------------------------ tahap 1
def label_dari_nama(path: str) -> tuple[str, str, str] | None:
    """Turunan INDEPENDEN dari nama file (tanpa memakai SKEMA eval_ser): (dataset, penutur, target) atau None."""
    p = Path(path)
    s, ds = p.stem, None
    if "inesco" in p.parts:
        t = s.split("_")
        return "inesco", f"inesco_{t[0]}", {"h": "positif", "a": "negatif_aktif", "s": "negatif_pasif"}[t[1][0]]
    if "crema" in p.parts:
        t = s.split("_")
        return "crema", f"crema_{t[0]}", {"ANG": "negatif_aktif", "DIS": "negatif_aktif", "FEA": "negatif_aktif",
                                           "HAP": "positif", "SAD": "negatif_pasif", "NEU": "netral"}[t[2]]
    if "ravdess" in p.parts:
        t = s.split("-")
        return "ravdess", f"ravdess_{t[6]}", {"01": "netral", "02": "netral", "03": "positif", "04": "negatif_pasif",
                                              "05": "negatif_aktif", "06": "negatif_aktif", "07": "negatif_aktif"}[t[2]]
    if "indowave" in p.parts:
        t = s.split("-")
        return "indowave", f"indowave_{t[0]}", {"01": "netral", "02": "positif", "04": "negatif_aktif",
                                                "05": "negatif_pasif"}[t[1]]
    if "indo_actor" in p.parts:
        t = s.split("_")
        return "indo_actor", f"indo_actor_{t[0]}", {"neutral": "netral", "happiness": "positif", "sadness": "negatif_pasif",
                                                    "fear": "negatif_aktif", "anger": "negatif_aktif",
                                                    "disgust": "negatif_aktif"}[t[2]]
    return None


def tahap1(c: Ctx, out: Path) -> dict:
    r = {}
    # (a) artefak L1
    ring = sorted(D_EMB.glob("ringkasan_*.json"))
    rl = json.loads(ring[-1].read_text(encoding="utf-8"))
    r["ringkasan_l1"] = {"berkas": ring[-1].name, "status": rl["status"], "durasi_dtk": rl["durasi_total_dtk"],
                         "cpu_rata_persen": rl["cpu_sistem_rata_persen"], "blok_baru": rl["blok_baru_selesai"]}
    r["manifest"] = {"n_unit": c.man["n_unit"], "n_blok": c.man["n_blok"], "konfig": c.man["konfig"],
                     "versi": c.man["versi"]}
    kini = {k: hashlib.sha256((AKAR / k).read_bytes()).hexdigest() for k in c.man["sidik_kode"]}
    r["kode_sama_dengan_manifest"] = {k: kini[k] == v for k, v in c.man["sidik_kode"].items()}
    r["sha_cache_sama"] = hashlib.sha256(CACHE.read_bytes()).hexdigest() == c.man["sha256_cache"]
    # (b) 40 blok valid dan sama dengan berkas gabungan
    from ml import embed_whisper_ser as W
    ok_blok, mean_b, std_b = 0, np.zeros_like(c.mean), np.zeros_like(c.std)
    for b, u0, u1 in c.man["bloks"]:
        ok, _ = W.validasi_blok(W.nama_blok(D_EMB, b), b, u0, u1, 512)
        ok_blok += int(ok)
        with np.load(W.nama_blok(D_EMB, b)) as z:
            mean_b[u0:u1], std_b[u0:u1] = z["mean"], z["std"]
    r["blok_valid"] = f"{ok_blok}/{c.man['n_blok']}"
    r["gabungan_sama_dengan_blok"] = bool(np.array_equal(mean_b, c.mean) and np.array_equal(std_b, c.std))
    r["checksum_gabungan"] = str(c.emb["sha"]) == W.sha_array(c.mean, c.std, c.emb["n_valid"])
    r["nan_inf"] = int((~np.isfinite(c.both)).sum())
    # (c) indeks vs cache fitur dan vs daftar file
    orig = np.flatnonzero(~c.aug)
    r["unit_id_berurutan"] = bool(np.array_equal(c.emb["unit_id"], np.arange(c.n)))
    r["fi_sama_dengan_cache"] = bool(np.array_equal(c.fi, c.fi_c[orig]) and np.array_equal(c.emb["baris_cache"], orig))
    r["tabel_fi_sama_dengan_embedding"] = bool(np.array_equal(c.tab["fi"], c.fi))
    # (d) pemetaan file/penutur/label/split diturunkan ulang
    salah = Counter()
    for u in range(c.n):
        rec = c.aktif[int(c.fi[u])]
        if rec.path.as_posix() != str(c.tab["path"][u]):
            salah["path"] += 1
        if rec.split != c.split[u]:
            salah["split_vs_aktif"] += 1
        if rec.target != c.tgt[u] or rec.pembicara != c.spk[u] or rec.dataset != c.ds[u]:
            salah["tabel_vs_aktif"] += 1
    r["tabel_vs_daftar_file_salah"] = dict(salah)
    der = Counter()
    for f in sorted(set(c.fi.tolist())):
        rec = c.aktif[f]
        d = label_dari_nama(rec.path.as_posix())
        if d is None or d != (rec.dataset, rec.pembicara, rec.target):
            der["tak_cocok"] += 1
        else:
            der["cocok"] += 1
    r["label_penutur_dataset_vs_nama_file"] = dict(der)
    spl_sidik = {}
    for s in E.SEMUA_SPLIT:
        baris = sorted((rec.path.as_posix(), rec.dataset, rec.pembicara, rec.split, rec.target)
                       for rec in c.recs if rec.split == s)
        spl_sidik[s] = hashlib.sha256(json.dumps(baris).encode()).hexdigest()
    base = json.loads((EVAL / "run_norm_base_s42" / "laporan.json").read_text(encoding="utf-8"))["sidik_split"]
    r["sidik_split_sama_dengan_07D"] = {s: spl_sidik[s] == base[s]["sha256"] for s in E.SEMUA_SPLIT}
    r["unit_per_split"] = {s: int(len(c.idx[s])) for s in E.SEMUA_SPLIT}
    r["file_per_split"] = {s: int(len(set(c.fi[c.idx[s]].tolist()))) for s in E.SEMUA_SPLIT}
    r["unit_per_split_dataset"] = {f"{s}/{d}": int(((c.split == s) & (c.ds == d)).sum())
                                   for s in E.SEMUA_SPLIT for d in sorted(set(c.ds.tolist())) if ((c.split == s) & (c.ds == d)).any()}
    # (e) kebocoran: penutur dan kalimat antar-split, duplikat unit/file
    spk = {s: set(c.spk[c.idx[s]].tolist()) for s in E.SEMUA_SPLIT}
    r["irisan_penutur"] = {f"{a}~{b}": sorted(spk[a] & spk[b]) for i, a in enumerate(E.SEMUA_SPLIT)
                           for b in E.SEMUA_SPLIT[i + 1:] if spk[a] & spk[b]}
    kal = {s: set(c.kal[c.idx[s]].tolist()) - {""} for s in E.SEMUA_SPLIT}
    r["irisan_kalimat"] = {f"{a}~{b}": len(kal[a] & kal[b]) for i, a in enumerate(E.SEMUA_SPLIT)
                           for b in E.SEMUA_SPLIT[i + 1:]}
    r["unit_tanpa_id_kalimat_per_dataset"] = {d: int(((c.kal == "") & (c.ds == d)).sum()) for d in sorted(set(c.ds.tolist()))}
    f2s = defaultdict(set)
    for u in range(c.n):
        f2s[int(c.fi[u])].add(str(c.split[u]))
    r["file_dengan_lebih_dari_satu_split"] = int(sum(len(v) > 1 for v in f2s.values()))
    ids = [(int(c.fi[u]), int(c.tab["chunk"][u])) for u in range(c.n)]
    r["pasangan_file_chunk_duplikat"] = int(len(ids) - len(set(ids)))
    h = defaultdict(list)
    for u in range(c.n):
        h[hashlib.sha1(c.both[u].tobytes()).hexdigest()].append(u)
    ganda = [v for v in h.values() if len(v) > 1]
    r["embedding_identik_persis"] = {"kelompok": len(ganda), "unit": int(sum(len(v) for v in ganda)),
                                     "lintas_split": int(sum(len({str(c.split[u]) for u in v}) > 1 for v in ganda)),
                                     "contoh": [[str(c.tab["path"][u]) for u in v[:3]] for v in ganda[:3]]}
    # (f) pooling: rentang n_valid dan std; encode ulang sampel dengan jalur pooling independen
    r["n_valid"] = {"min": int(c.nv.min()), "p01": float(np.percentile(c.nv, 1)), "median": float(np.median(c.nv)),
                    "maks": int(c.nv.max()), "unit_di_bawah_25_frame": int((c.nv < 25).sum())}
    r["std_min"] = float(c.std.min())
    from faster_whisper import WhisperModel
    from faster_whisper.audio import pad_or_trim
    m = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    rng = np.random.default_rng(3)
    pilih = sorted(rng.choice(c.n, 30, replace=False).tolist())
    cek = {"n": len(pilih), "n_valid_sama": 0, "mean_dekat": 0, "std_dekat": 0, "maks_selisih_mean": 0.0, "maks_selisih_std": 0.0,
           "selisih_F_vs_panjang": []}
    cache = {}
    for u in pilih:
        f = int(c.fi[u])
        if f not in cache:
            y = A.peak_normalize(A.trim_silence(A.decode_file(Path(str(c.tab["path"][u])), features.SR)))
            cache = {f: te.chunks(y)}
        seg = cache[f][int(c.tab["chunk"][u])]
        mel = m.feature_extractor(seg)
        F = mel.shape[-1]
        nv = min(1500, math.ceil(F / 2))
        enc = np.array(m.encode(pad_or_trim(mel)))[0]
        x = enc[:nv].astype(np.float32)                       # jalur pooling lain: float32, dua lintasan
        mu = x.sum(0) / nv
        sd = np.sqrt(((x - mu) ** 2).sum(0) / nv)
        cek["n_valid_sama"] += int(nv == int(c.emb["n_valid"][u]))
        dm, ds_ = float(np.abs(mu - c.mean[u]).max()), float(np.abs(sd - c.std[u]).max())
        cek["maks_selisih_mean"] = max(cek["maks_selisih_mean"], dm)
        cek["maks_selisih_std"] = max(cek["maks_selisih_std"], ds_)
        cek["mean_dekat"] += int(dm < 1e-4)
        cek["std_dekat"] += int(ds_ < 1e-4)
        cek["selisih_F_vs_panjang"].append(int(F - len(seg) // 160))
    cek["selisih_F_vs_panjang"] = {"min": min(cek["selisih_F_vs_panjang"]), "maks": max(cek["selisih_F_vs_panjang"])}
    r["pooling_independen_30_unit"] = cek
    tulis(out, "tahap1.json", r)
    return r


# ------------------------------------------------------------------ tahap 2
def omega2(Z: np.ndarray, g: np.ndarray) -> np.ndarray:
    G, inv = np.unique(g, return_inverse=True)
    n = len(Z)
    if len(G) < 2 or len(G) >= n:
        return np.zeros(Z.shape[1])
    cnt = np.bincount(inv)
    order = np.argsort(inv, kind="stable")
    sums = np.add.reduceat(Z[order].astype(np.float64), np.r_[0, np.cumsum(cnt)[:-1]], axis=0)
    gm = Z.mean(0, dtype=np.float64)
    ssb = (cnt[:, None] * (sums / cnt[:, None] - gm) ** 2).sum(0)
    sst = ((Z - gm) ** 2).sum(0, dtype=np.float64)
    msw = (sst - ssb) / (n - len(G))
    return np.clip((ssb - (len(G) - 1) * msw) / (sst + msw + 1e-30), 0, None)


def ringkas_om(Z, faktor: dict) -> dict:
    o = {k: omega2(Z, g) for k, g in faktor.items() if g is not None}
    return {k: float(v.mean()) for k, v in o.items()}, o


def nn_analisis(Z, c: Ctx, mask, label: dict, other_speaker=False, n_q=1500, seed=0) -> dict:
    idx = np.flatnonzero(mask)
    rng = np.random.default_rng(seed)
    q = np.sort(rng.choice(idx, min(n_q, len(idx)), replace=False))
    C = Z[idx].astype(np.float32)
    cn = (C ** 2).sum(1)
    hasil = {k: [] for k in label}
    chance = {k: [] for k in label}
    for s in range(0, len(q), 400):
        qq = q[s:s + 400]
        Q = Z[qq].astype(np.float32)
        d = (Q ** 2).sum(1)[:, None] + cn[None] - 2 * Q @ C.T
        valid = c.fi[qq][:, None] != c.fi[idx][None]
        if other_speaker:
            valid &= c.spk[qq][:, None] != c.spk[idx][None]
        d = np.where(valid, d, np.inf)
        nn = d.argmin(1)
        for k, lab in label.items():
            ok = lab[idx][nn] == lab[qq]
            eligible = lab[qq] != ""
            hasil[k] += ok[eligible].tolist()
            same = (lab[qq][:, None] == lab[idx][None]) & valid
            chance[k] += (same.sum(1) / np.maximum(valid.sum(1), 1))[eligible].tolist()
    return {k: {"nn": float(np.mean(v)), "acak": float(np.mean(chance[k])), "n": len(v)} for k, v in hasil.items() if v}


def tahap2(c: Ctx, out: Path) -> dict:
    r = {}
    lat = c.idx["latih"]
    sc = StandardScaler().fit(c.both[lat])
    Zb = sc.transform(c.both)
    var = c.both.var(0)
    top = np.argsort(-var)[:10]
    r["nilai"] = {"mean_blok": {"rata": float(c.mean.mean()), "sd_global": float(c.mean.std()), "min": float(c.mean.min()),
                                "maks": float(c.mean.max())},
                  "std_blok": {"rata": float(c.std.mean()), "sd_global": float(c.std.std()), "min": float(c.std.min()),
                               "maks": float(c.std.max())},
                  "varians_dimensi": {"median": float(np.median(var)), "maks": float(var.max()), "rasio_maks_median": float(var.max() / np.median(var)),
                                      "porsi_varians_top1": float(var.max() / var.sum()), "porsi_varians_top10": float(var[top].sum() / var.sum()),
                                      "top10_dim": [int(i) for i in top]},
                  "varians_blok_mean_vs_std": {"mean": float(c.mean.var(0).sum()), "std": float(c.std.var(0).sum())}}
    # per dataset dan kelas
    per = {}
    for d in sorted(set(c.ds.tolist())):
        m = c.ds == d
        per[d] = {"n": int(m.sum()), "n_valid_median": float(np.median(c.nv[m])), "norma_mean_rata": float(np.linalg.norm(c.mean[m], axis=1).mean()),
                  "std_rata": float(c.std[m].mean()),
                  "kelas": {k: {"n": int((m & (c.tgt == k)).sum()), "n_valid_median": float(np.median(c.nv[m & (c.tgt == k)])),
                                "norma_mean": float(np.linalg.norm(c.mean[m & (c.tgt == k)], axis=1).mean())}
                            for k in c.kelas if (m & (c.tgt == k)).any()}}
    r["per_dataset"] = per
    # omega^2: penutur vs emosi (embedding vs 100 fitur buatan), per dataset dan gabungan
    Zh = StandardScaler().fit(c.hand[lat]).transform(c.hand)
    Zm, Zs = Zb[:, :512], Zb[:, 512:]
    om = {}
    for d in sorted(set(c.ds.tolist())) + ["SEMUA"]:
        m = np.ones(c.n, bool) if d == "SEMUA" else c.ds == d
        fak = {"penutur": c.spk[m], "emosi": c.tgt[m]}
        if d == "SEMUA":
            fak["dataset"] = c.ds[m]
        if d in ("inesco", "crema"):
            fak["kalimat"] = c.kal[m]
        om[d] = {}
        for nama, Z in (("mean", Zm), ("std", Zs), ("mean+std", Zb), ("fitur_buatan_100", Zh)):
            ring, o = ringkas_om(Z[m], fak)
            ring["dim_penutur_gt_emosi"] = int((o["penutur"] > o["emosi"]).sum())
            ring["n_dim"] = Z.shape[1]
            om[d][nama] = ring
    r["omega2"] = om
    # PCA (fit pada latih)
    pca = PCA(n_components=50, svd_solver="full").fit(Zb[lat])
    ev = pca.explained_variance_ratio_
    P = pca.transform(Zb)
    cs = np.cumsum(ev)
    r["pca"] = {"var_pc1": float(ev[0]), "var_pc1_5": float(ev[:5].sum()), "var_pc1_10": float(ev[:10].sum()),
                "pc_untuk_90": int(np.searchsorted(cs, 0.9) + 1) if cs[-1] >= 0.9 else None,
                "kumulatif_50_pc": float(cs[-1]),
                "omega2_pc1_10": {f: [float(omega2(P[:, [i]], g)[0]) for i in range(10)]
                                  for f, g in (("dataset", c.ds), ("penutur", c.spk), ("emosi", c.tgt))}}
    # tetangga terdekat (standardisasi dengan statistik latih): penutur / emosi / kalimat
    nn = {}
    for d in ("crema", "ravdess", "indowave", "indo_actor", "inesco"):
        m = c.ds == d
        lab = {"penutur": c.spk, "emosi": c.tgt, "kalimat": c.kal}
        nn[d] = {"embedding": nn_analisis(Zb, c, m, lab), "fitur_buatan_100": nn_analisis(Zh, c, m, lab)}
    m = c.ds == "inesco"
    nn["inesco_penutur_lain"] = {"embedding": nn_analisis(Zb, c, m, {"emosi": c.tgt, "kalimat": c.kal}, other_speaker=True),
                                 "fitur_buatan_100": nn_analisis(Zh, c, m, {"emosi": c.tgt, "kalimat": c.kal}, other_speaker=True)}
    nn["semua_dataset_gabungan"] = {"embedding": nn_analisis(Zb, c, np.ones(c.n, bool), {"dataset": c.ds, "penutur": c.spk, "emosi": c.tgt}, n_q=2500),
                                    "fitur_buatan_100": nn_analisis(Zh, c, np.ones(c.n, bool), {"dataset": c.ds, "penutur": c.spk, "emosi": c.tgt}, n_q=2500)}
    r["tetangga_terdekat"] = nn
    # outlier: norma terstandar per dataset, n_valid pendek
    out_ = {}
    nr = np.linalg.norm(Zb, axis=1)
    for d in sorted(set(c.ds.tolist())):
        m = c.ds == d
        med = np.median(nr[m])
        mad = np.median(np.abs(nr[m] - med)) * 1.4826 + 1e-12
        z = (nr[m] - med) / mad
        out_[d] = {"norma_median": float(med), "unit_|z|>4": int((np.abs(z) > 4).sum()), "unit_|z|>6": int((np.abs(z) > 6).sum()),
                   "n_valid_<25": int((c.nv[m] < 25).sum()), "n": int(m.sum())}
    r["outlier"] = out_
    r["unit_n_valid_terpendek"] = [{"unit": int(u), "n_valid": int(c.nv[u]), "dataset": str(c.ds[u]), "split": str(c.split[u])}
                                   for u in np.argsort(c.nv)[:8]]
    # gambar
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2, 2, figsize=(12, 10))
        rng = np.random.default_rng(0)
        sub = rng.choice(c.n, 5000, replace=False)
        for d in sorted(set(c.ds.tolist())):
            s_ = sub[c.ds[sub] == d]
            ax[0, 0].scatter(P[s_, 0], P[s_, 1], s=4, alpha=0.5, label=d)
        ax[0, 0].set_title("PCA (fit latih): warna = dataset")
        ax[0, 0].legend(markerscale=3, fontsize=8)
        for k in c.kelas:
            s_ = sub[(c.tgt[sub] == k)]
            ax[0, 1].scatter(P[s_, 0], P[s_, 1], s=4, alpha=0.5, label=k)
        ax[0, 1].set_title("PCA: warna = emosi (semua dataset)")
        ax[0, 1].legend(markerscale=3, fontsize=8)
        mi = np.flatnonzero(c.ds == "inesco")
        Pi = PCA(n_components=2).fit_transform(Zb[mi])
        for k in sorted(set(c.tgt[mi].tolist())):
            q = c.tgt[mi] == k
            ax[1, 0].scatter(Pi[q, 0], Pi[q, 1], s=5, alpha=0.5, label=k)
        ax[1, 0].set_title("INESCO, PCA lokal: warna = emosi")
        ax[1, 0].legend(markerscale=3, fontsize=8)
        for sp in sorted(set(c.spk[mi].tolist())):
            q = c.spk[mi] == sp
            ax[1, 1].scatter(Pi[q, 0], Pi[q, 1], s=5, alpha=0.5, label=sp)
        ax[1, 1].set_title("INESCO, PCA lokal: warna = penutur")
        ax[1, 1].legend(markerscale=3, fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "pca.png", dpi=110)
        plt.close(fig)
        r["gambar"] = "pca.png"
    except Exception as exc:   # matplotlib opsional
        r["gambar"] = f"gagal: {exc}"
    tulis(out, "tahap2.json", r)
    return r


# ------------------------------------------------------------------ tahap 3
class Kepala:
    """Antarmuka untuk E.prob_per_file: kolom 0..80 diabaikan (kolom 80 = RMS untuk bobot energi), fitur mulai kolom 81."""

    def __init__(self, pipe, svm=False):
        self.pipe, self.svm = pipe, svm

    @property
    def classes_(self):
        return self.pipe.classes_

    def predict_proba(self, Xc):
        F = Xc[:, 81:]
        if not self.svm:
            return self.pipe.predict_proba(F)
        z = self.pipe.decision_function(F)
        if z.ndim == 1:
            z = np.stack([-z, z], 1)
        z = z - z.max(1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(1, keepdims=True)


def hybrid(c: Ctx, feat: np.ndarray) -> np.ndarray:
    Xc = np.zeros((c.n, 81 + feat.shape[1]), np.float32)
    Xc[:, E.RMS_IDX] = c.rms
    Xc[:, 81:] = feat
    return Xc


def bagian(c: Ctx, model, Xc, splits) -> dict:
    baris = {s: (c.idx[s] if s in splits else np.array([], np.int64)) for s in E.EVAL_SPLITS}
    return E.bangun_bagian(model, Xc, c.fi, baris, c.aktif, c.k_idx, c.K)


def ba_en(b) -> float:
    en = ~np.isin(b.dataset, E.INDO_DATASETS)
    return E._ba(b.y[en], b.P[en].argmax(1))


def latih_kepala(clf: str, C: float, cw, Xtr, ytr):
    from sklearn.pipeline import make_pipeline
    if clf == "lr":
        est = LogisticRegression(C=C, class_weight=cw, max_iter=5000)
    else:
        est = LinearSVC(C=C, class_weight=cw, max_iter=20000, dual="auto", random_state=0)
    pipe = make_pipeline(StandardScaler(), est)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pipe.fit(Xtr, ytr)
    return pipe


def akurasi(conf) -> float:
    C = np.asarray(conf)
    return float(np.trace(C) / C.sum())


def tahap3a(c: Ctx, out: Path) -> dict:
    """Seleksi hiperparameter hanya dari val Inggris; hasil seleksi disimpan SEBELUM split uji dibuka."""
    arms = {"emb_mean": c.mean, "emb_std": c.std, "emb_mean_std": c.both, "fitur_buatan_100": c.hand,
            "kontrol_n_valid": np.log(c.nv)[:, None]}
    clf_arm = [(a, "lr") for a in arms] + [(a, "svm") for a in ("emb_mean", "emb_std", "emb_mean_std")]
    lat = c.idx["latih"]
    sel, model_simpan, val_tabel = {}, {}, {}
    for arm, clf in clf_arm:
        feat = arms[arm]
        Xc = hybrid(c, feat)
        grid = [(C, cw) for cw in GRID_CW for C in (GRID_C_LR if clf == "lr" else GRID_C_SVM)]
        best, tab = None, []
        for C, cw in grid:
            t0 = time.time()
            pipe = latih_kepala(clf, C, cw, feat[lat], c.y[lat])
            b = bagian(c, Kepala(pipe, clf == "svm"), Xc, ("val",))["val"]
            ba = ba_en(b)
            ba_all = E._ba(b.y, b.P.argmax(1))
            tab.append({"C": C, "class_weight": cw, "val_ba_inggris": ba, "val_ba_semua": ba_all, "detik": round(time.time() - t0, 1)})
            model_simpan[(arm, clf, C, cw)] = pipe
            if best is None or ba > best[0] + 1e-12:
                best = (ba, C, cw)
        sel[f"{arm}|{clf}"] = {"C": best[1], "class_weight": best[2], "val_ba_inggris": best[0]}
        val_tabel[f"{arm}|{clf}"] = tab
        print(f"  seleksi {arm}/{clf}: C={best[1]} cw={best[2]} val BA Inggris {best[0]:.4f}", flush=True)
    tulis(out, "seleksi.json", {"aturan": "val bahasa=en BA per file (mode riset); seri -> grid lebih awal (C kecil dulu, tanpa bobot dulu)",
                                "dipilih": sel, "grid_val": val_tabel})
    c._model_simpan = model_simpan
    c._arms = arms
    return sel


def metrik_grup(b, kelas, seed) -> dict:
    out = {}
    for g, m in E.per_kelompok(b):
        if m.sum() == 0:
            continue
        sub = E.ambil(b, m)
        mt = E.metrik(sub, kelas, None, BOOT, seed + zlib.crc32(g.encode()) % 1000)
        out[g] = {"n_file": mt["n_file"], "n_pembicara": mt["n_pembicara"], "ba": mt["ba"], "ba_ci95": mt["ba_ci95_per_pembicara"],
                  "ba_peluang": mt["ba_peluang"], "macro_f1": mt["macro_f1"], "akurasi": akurasi(mt["confusion"]["baris_benar_kolom_prediksi"]),
                  "recall": mt["recall_per_kelas"], "confusion": mt["confusion"]["baris_benar_kolom_prediksi"],
                  "distribusi": mt["distribusi_kelas"]}
    return out


def tahap3b(c: Ctx, out: Path, sel: dict) -> dict:
    """Split uji dan uji_indo dibuka di sini, memakai hasil seleksi yang sudah tersimpan."""
    sel_disk = json.loads((out / "seleksi.json").read_text(encoding="utf-8"))["dipilih"]
    assert sel_disk == _j(sel), "seleksi di disk berbeda dari memori"
    hasil = {}
    for kunci, s in sel_disk.items():
        arm, clf = kunci.split("|")
        pipe = c._model_simpan[(arm, clf, s["C"], s["class_weight"])]
        Xc = hybrid(c, c._arms[arm])
        b = bagian(c, Kepala(pipe, clf == "svm"), Xc, ("val", "uji", "uji_indo"))
        hasil[kunci] = {"hiperparameter": s, "val": metrik_grup(b["val"], c.kelas, 1),
                        "uji": metrik_grup(b["uji"], c.kelas, 2), "uji_indo": metrik_grup(b["uji_indo"], c.kelas, 3)}
        # BA latih per file asli (deskriptif, bukan generalisasi)
        ids, P = E.prob_per_file(Kepala(pipe, clf == "svm"), Xc, c.fi, c.idx["latih"], c.K)
        yl = np.array([c.k_idx[c.aktif[i].target] for i in ids])
        hasil[kunci]["latih_ba"] = float(E._ba(yl, P.argmax(1)))
        print(f"  {kunci}: uji EN BA {hasil[kunci]['uji']['bahasa=en']['ba']:.3f} | INESCO {hasil[kunci]['uji_indo']['dataset=inesco']['ba']:.3f} "
              f"IndoWave {hasil[kunci]['uji_indo']['dataset=indowave']['ba']:.3f} aktor {hasil[kunci]['uji_indo']['dataset=indo_actor']['ba']:.3f}", flush=True)
    # baseline 07D (MLP 100 fitur + augmentasi), 5 seed, grup yang sama
    base = {}
    for s in SEEDS:
        lap = json.loads((EVAL / f"run_norm_base_s{s}" / "laporan.json").read_text(encoding="utf-8"))["mode"]["riset"]["hasil"]
        for sp, grup in (("uji", "bahasa=en"), ("uji_indo", "dataset=inesco"), ("uji_indo", "dataset=indowave"),
                         ("uji_indo", "dataset=indo_actor"), ("uji_indo", "semua")):
            conf = np.asarray(lap[sp]["terkalibrasi"][grup]["confusion"]["baris_benar_kolom_prediksi"], float)
            sup = conf.sum(1)
            rec = np.array([conf[i, i] / sup[i] for i in range(len(conf)) if sup[i]])
            f1 = np.array([2 * conf[i, i] / (sup[i] + conf[:, i].sum()) for i in range(len(conf)) if sup[i]])
            base.setdefault(f"{sp}/{grup}", []).append({"ba": float(rec.mean()), "macro_f1": float(f1.mean()), "akurasi": float(np.trace(conf) / conf.sum())})
    hasil["baseline_07D_mlp_100fitur_augmentasi"] = {k: {m: {"rata": float(np.mean([x[m] for x in v])), "sd": float(np.std([x[m] for x in v], ddof=1))}
                                                       for m in ("ba", "macro_f1", "akurasi")} for k, v in base.items()}
    tulis(out, "tahap3.json", hasil)
    return hasil


def tahap3c(c: Ctx, out: Path) -> dict:
    """Diagnostik dalam-domain (lipatan E1: penutur dan kalimat disjoint) dengan hiperparameter dari seleksi cross-domain."""
    sel = json.loads((out / "seleksi.json").read_text(encoding="utf-8"))["dipilih"]
    pos = {c.aktif[i].path.as_posix(): i for i in range(len(c.aktif))}
    lip = L.lipatan(c.e1)
    arms = {"emb_mean_std": c.both, "fitur_buatan_100": c.hand, "kontrol_n_valid": np.log(c.nv)[:, None]}
    hasil = {}
    for arm, feat in arms.items():
        s = sel[f"{arm}|lr"]
        Xc = hybrid(c, feat)
        for ds, folds in lip.items():
            Y, P_all, SP, F_all = [], [], [], []
            for l in folds:
                tr_f = {pos[c.e1[i].path.as_posix()] for i in l["latih"]}
                te_f = {pos[c.e1[i].path.as_posix()] for i in l["uji"]}
                tr = np.flatnonzero(np.isin(c.fi, list(tr_f)))
                tu = np.flatnonzero(np.isin(c.fi, list(te_f)))
                assert not tr_f & te_f
                pipe = latih_kepala("lr", s["C"], s["class_weight"], feat[tr], c.y[tr])
                ids, P = E.prob_per_file(Kepala(pipe), Xc, c.fi, tu, c.K)
                for i, p in zip(ids, P):
                    Y.append(c.k_idx[c.aktif[i].target]); P_all.append(p); SP.append(c.aktif[i].pembicara); F_all.append(i)
            Y, P_all, SP = np.array(Y), np.array(P_all), np.array(SP)
            pred = P_all.argmax(1)
            m = L.ukur(Y, pred, c.kelas)
            per = {sp: L.ukur(Y[SP == sp], pred[SP == sp], c.kelas)["ba"] for sp in sorted(set(SP.tolist()))}
            hasil[f"{arm}|{ds}"] = {"n_file": len(Y), "ba": m["ba"], "macro_f1": m["macro_f1"], "akurasi": akurasi(m["confusion"]["baris_benar_kolom_prediksi"]),
                                    "recall": m["recall"], "confusion": m["confusion"]["baris_benar_kolom_prediksi"], "ba_per_penutur": per,
                                    "peluang": m["ba_peluang"], "hiperparameter": s}
            print(f"  dalam-domain {arm}/{ds}: BA {m['ba']:.3f} F1 {m['macro_f1']:.3f}", flush=True)
    tulis(out, "tahap3c.json", hasil)
    return hasil


def tahap4(c: Ctx, out: Path) -> dict:
    """Diagnostik PASCA-SELEKSI (deskriptif; hiperparameter dari seleksi.json, tidak ada seleksi baru):
    (a) latih tanpa data Indonesia sama sekali, (b) BA INESCO dengan kelas netral dimatikan (INESCO tidak punya netral)."""
    sel = json.loads((out / "seleksi.json").read_text(encoding="utf-8"))["dipilih"]
    lat = c.idx["latih"]
    tanpa_id = lat[~np.isin(c.ds[lat], E.INDO_DATASETS)]
    arms = {"emb_mean": c.mean, "emb_mean_std": c.both, "fitur_buatan_100": c.hand, "kontrol_n_valid": np.log(c.nv)[:, None]}
    hasil = {"n_unit_latih": {"penuh": int(len(lat)), "tanpa_indonesia": int(len(tanpa_id))},
             "dataset_latih_tanpa_indonesia": sorted(set(c.ds[tanpa_id].tolist())),
             "catatan": "hiperparameter dari seleksi dengan data Indonesia ikut dilatih; tidak dipilih ulang"}
    ne = c.k_idx["netral"]
    for varian, tr in (("latih_penuh", lat), ("tanpa_data_indonesia", tanpa_id)):
        for arm, feat in arms.items():
            s = sel[f"{arm}|lr"]
            pipe = latih_kepala("lr", s["C"], s["class_weight"], feat[tr], c.y[tr])
            b = bagian(c, Kepala(pipe), hybrid(c, feat), ("uji", "uji_indo"))
            ui = b["uji_indo"]
            mu, mi = metrik_grup(b["uji"], c.kelas, 2), metrik_grup(ui, c.kelas, 3)
            ine = ui.dataset == "inesco"
            P3 = ui.P[ine].copy()
            P3[:, ne] = -1.0
            pred3 = P3.argmax(1)
            hasil[f"{varian}|{arm}"] = {
                "uji_inggris_ba": mu["bahasa=en"]["ba"], "inesco_ba": mi["dataset=inesco"]["ba"],
                "inesco_ba_tanpa_netral": float(E._ba(ui.y[ine], pred3)),
                "inesco_recall_tanpa_netral": {c.kelas[k]: float(np.mean(pred3[ui.y[ine] == k] == k)) for k in np.unique(ui.y[ine])},
                "inesco_porsi_prediksi_netral": float((ui.P[ine].argmax(1) == ne).mean()),
                "indowave_ba": mi["dataset=indowave"]["ba"], "indowave_ci": mi["dataset=indowave"]["ba_ci95"],
                "aktor_ba": mi["dataset=indo_actor"]["ba"], "uji_indo_semua_ba": mi["semua"]["ba"]}
            print(f"  {varian}/{arm}: EN {hasil[f'{varian}|{arm}']['uji_inggris_ba']:.3f} INESCO {hasil[f'{varian}|{arm}']['inesco_ba']:.3f} "
                  f"(3 kelas {hasil[f'{varian}|{arm}']['inesco_ba_tanpa_netral']:.3f}) IndoWave {hasil[f'{varian}|{arm}']['indowave_ba']:.3f} "
                  f"aktor {hasil[f'{varian}|{arm}']['aktor_ba']:.3f}", flush=True)
    tulis(out, "tahap4.json", hasil)
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tahap", nargs="+", type=int, default=[1, 2, 3])
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    c = muat()
    print(f"Konteks dimuat: {c.n} unit ({time.time() - t0:.0f} dtk)", flush=True)
    if 1 in a.tahap:
        print("Tahap 1…", flush=True)
        tahap1(c, a.out)
    if 2 in a.tahap:
        print("Tahap 2…", flush=True)
        tahap2(c, a.out)
    if 3 in a.tahap:
        print("Tahap 3a (seleksi dari val)…", flush=True)
        sel = tahap3a(c, a.out)
        print("Tahap 3b (uji dibuka setelah seleksi tersimpan)…", flush=True)
        tahap3b(c, a.out, sel)
        print("Tahap 3c (dalam-domain)…", flush=True)
        tahap3c(c, a.out)
    if 4 in a.tahap:
        print("Tahap 4 (diagnostik pasca-seleksi)…", flush=True)
        tahap4(c, a.out)
    print(f"Selesai dalam {time.time() - t0:.0f} dtk. Keluaran: {a.out}")


if __name__ == "__main__":
    main()
