"""TASK 10A-L3: kurva kebutuhan data Indonesia pada embedding Whisper Base (eksploratif).

Protokol final menerapkan R1-R9 atas rancangan yang disetujui. Kepala = StandardScaler + LogisticRegression dengan
bobot sampel EKSPLISIT (class_weight=None). Semua pilihan (C per rotasi, lengan Whisper utama per rotasi) memakai
HANYA val; baris uji terkunci sampai seleksi.json tertulis.

  python -m ml.kurva_data_indonesia_ser --kunci               # menulis protokol_l3_v2.json (ditolak bila sudah ada)
  python -m ml.kurva_data_indonesia_ser --periksa             # G1 (sidik) + G3 (kebocoran); tanpa training
  python -m ml.kurva_data_indonesia_ser --jalankan            # eksperimen penuh
  python -m ml.kurva_data_indonesia_ser --jalankan --lanjutkan  # melanjutkan run yang terputus

Urutan --jalankan: G1, G3, G2a (reproduksi VAL L2), folder keluaran, tahap 1 (fit + val, uji terkunci),
seleksi.json, buka uji, G2b (reproduksi uji L2), tahap 2 (fit ulang konfigurasi terpilih + prediksi uji),
tahap 3 (rangkuman H1-H4, R8, keputusan). Berhenti keras pada kegagalan; tidak ada berkas hasil yang dihapus.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import shutil
import sys
import time
import warnings
from collections import defaultdict
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "6")

import numpy as np  # noqa: E402
import scipy  # noqa: E402
import sklearn  # noqa: E402
from sklearn.exceptions import ConvergenceWarning  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
os.chdir(AKAR)
from ml import audit_emb_whisper as W  # noqa: E402
from ml import eval_ser as E  # noqa: E402
from ml import loso_ser as L  # noqa: E402
from ml import protokol_l3 as P  # noqa: E402

EVAL = AKAR / "data" / "eksperimen" / "eval_ser"
DIR = EVAL / "l3_rencana_v1"
PROTOKOL = DIR / "protokol_l3_v2.json"
KELUARAN = EVAL / "l3_hasil_v2"
BERKAS_UNIT = "unit_l3_v2.npz"
L2 = EVAL / "l2_audit_whisper_base_v1"
LENGAN = ("W_mean", "W_mean_std", "fitur_lama_100")
WHISPER = ("W_mean", "W_mean_std")
GRID = {"W_mean": [1e-5, 3e-5, 1e-4, 3e-4, 1e-3], "W_mean_std": [1e-5, 3e-5, 1e-4, 3e-4, 1e-3],
        "fitur_lama_100": [1e-3, 1e-2, 1e-1, 1.0, 10.0]}
# perluasan satu langkah bila nilai tepi terpilih pada >= separuh kombinasi lengan itu (dinilai dari val saja)
PERLUASAN = {"W_mean": {"bawah": [3e-6, 1e-6]}, "W_mean_std": {"bawah": [3e-6, 1e-6]},
             "fitur_lama_100": {"bawah": [3e-4, 1e-4], "atas": [30.0, 100.0]}}
PANGSA_ID_C1 = 0.12
MAX_ITER = 5000
TOL = 1e-12
KOLOM_FITUR = 81                 # sama dengan audit_emb_whisper.hybrid / Kepala
BOOT, BOOT_SEED = 2000, 42
AMBANG = {"H1": 0.05, "H2": 0.10, "H3": 0.05, "H4": 0.03, "rotasi_min": 4, "penutur_min": 8}
KRITERIA = {
    "metrik_utama": "BA 4 kelas pada 96 file penutur IndoWave uji rotasi itu; BA(rotasi,k) = rata-rata atas subset, "
                    "tiap subset = rata-rata atas draw; lengan = lengan Whisper utama (sel, rotasi)",
    "H1": "sel C1: rata atas rotasi [BA(k=3) - BA(k=1)] >= +0.05 DAN positif pada >= 4/5 rotasi DAN (R8) positif pada "
          ">= 8/10 penutur",
    "H2": "sel C2: rata atas rotasi [BA(k=3) - BA(k=0)] >= +0.10 DAN positif pada >= 4/5 rotasi DAN (R8) positif pada "
          ">= 8/10 penutur",
    "H3": "pada sel hipotesis yang relevan, k=3: lengan Whisper utama - fitur_lama_100: rata >= +0.05 DAN positif pada "
          ">= 4/5 rotasi",
    "H4": "pada sel hipotesis yang relevan, lengan Whisper utama: rata atas rotasi [BA uji Inggris k=3 - k=0] >= -0.03",
    "R8_penutur": "nilai penutur = rata-rata selisih BA-nya pada dua rotasi saat ia menjadi uji; "
                  "positif = > 0 (tol 1e-12)",
    "keputusan": "berhasil: ada sel h in {H1->C1, H2->C2} dengan H lolos, H3(sel) lolos, H4(sel) lolos; "
                 "sebagian: tidak berhasil tetapi ada sel dengan H lolos dan H4(sel) lolos (H3 gagal); "
                 "selain itu gagal",
    "klaim": "R9: hanya 'penutur baru, kalimat yang sama' (satu kalimat menurut ASR, belum diverifikasi lewat "
             "pendengaran manusia). Aktor f/m, INESCO (4 dan 3 kelas): evaluasi tambahan deskriptif, tanpa ambang",
}
SELEKSI = {
    "skor": "0.5 x BA val Inggris + 0.5 x BA val IndoWave rotasi itu; dirata-ratakan atas semua set (subset dan draw) "
            "pada (rotasi, sel, k)",
    "R1": "C dipilih per (rotasi, sel, k, lengan) hanya dari val rotasi itu; k=0 per (rotasi, lengan)",
    "seri": "C terkecil",
    "R3": "lengan Whisper utama per (rotasi, sel) = rata-rata skor terbaik atas k=1..3 tertinggi; seri: W_mean. "
          "Per rotasi (bukan lintas rotasi) karena penutur val satu rotasi adalah penutur uji di rotasi lain",
    "perluasan": "per lengan, atas 35 kombinasi: bila nilai tepi yang punya perluasan terpilih pada >= 18, nilai "
                 "perluasan ditambahkan SATU kali untuk seluruh lengan itu, lalu seleksi diulang (val saja)",
}


class Gagal(RuntimeError):
    pass


def wajib(ok: bool, pesan: str) -> None:
    if not ok:
        raise Gagal(pesan)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def kunci_c(C: float) -> str:
    return format(float(C), ".0e")


def versi() -> dict:
    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "scikit-learn": sklearn.__version__}


KODE = ("ml/kurva_data_indonesia_ser.py", "ml/protokol_l3.py", "ml/audit_emb_whisper.py", "ml/eval_ser.py",
        "ml/loso_ser.py", "ml/train_emotion.py", "app/features.py", "app/audio.py", "app/config.py")
ARTEFAK = P.ARTEFAK + ("data/eksperimen/eval_ser/l2_audit_whisper_base_v1/seleksi.json",
                       "data/eksperimen/eval_ser/l2_audit_whisper_base_v1/tahap4.json",
                       "data/eksperimen/eval_ser/l3_rencana_v1/protokol_l3_draf.json",
                       "data/eksperimen/eval_ser/l3_rencana_v1/verifikasi_enam_file.json",
                       "data/eksperimen/eval_ser/l3_rencana_v1/protokol_l3_v1.json")


# ------------------------------------------------------------------ bobot, kepala
def bobot(y: np.ndarray, adalah_id: np.ndarray, sel: str, K: int) -> np.ndarray:
    """Bobot sampel eksplisit; tiap kelas mendapat total N/K (rata-rata bobot 1). C1: di dalam tiap kelas, unit
    Indonesia mendapat tepat PANGSA_ID_C1. Sel lain: sama dengan class_weight='balanced'."""
    N = len(y)
    w = np.zeros(N)
    for c in range(K):
        m = y == c
        wajib(bool(m.any()), f"kelas {c} tidak ada di latih")
        total = N / K
        if sel == "C1":
            a, b = m & adalah_id, m & ~adalah_id
            wajib(bool(a.any()) and bool(b.any()), f"C1: kelas {c} butuh unit Indonesia dan non-Indonesia")
            w[a] = PANGSA_ID_C1 * total / a.sum()
            w[b] = (1 - PANGSA_ID_C1) * total / b.sum()
        else:
            w[m] = total / m.sum()
    return w


class Model:
    """Antarmuka untuk eval_ser.prob_per_file, yang memberi matriks HIBRIDA (audit_emb_whisper.hybrid): kolom
    0..KOLOM_FITUR-1 hanya bantu (kolom RMS untuk bobot energi), fitur model mulai kolom KOLOM_FITUR."""

    def __init__(self, scaler, lr):
        self.scaler, self.lr = scaler, lr

    @property
    def classes_(self):
        return self.lr.classes_

    def predict_proba(self, Xh):
        n = self.scaler.n_features_in_
        wajib(Xh.shape[1] == KOLOM_FITUR + n, f"matriks hibrida {Xh.shape[1]} kolom, diharapkan {KOLOM_FITUR} + {n}")
        return self.lr.predict_proba(self.scaler.transform(Xh[:, KOLOM_FITUR:]))


def latih(X: np.ndarray, y: np.ndarray, w: np.ndarray, C: float) -> tuple[Model, dict]:
    sc = StandardScaler().fit(X)                                   # tanpa bobot, hanya baris latih
    lr = LogisticRegression(C=C, max_iter=MAX_ITER)
    with warnings.catch_warnings(record=True) as pesan:
        warnings.simplefilter("always")
        lr.fit(sc.transform(X), y, sample_weight=w)
    return Model(sc, lr), {"n_iter": int(np.max(getattr(lr, "n_iter_", [0]))),
                           "konvergen": not any(issubclass(p.category, ConvergenceWarning) for p in pesan)}


# ------------------------------------------------------------------ data dengan kunci uji
class Data:
    def __init__(self, c, unit: dict, pro: dict):
        self.c, self.unit, self.pro = c, unit, pro
        self.K = c.K
        self.fitur = {"W_mean": c.mean, "W_mean_std": c.both, "fitur_lama_100": c.hand}
        self.hibrida = {a: W.hybrid(c, f) for a, f in self.fitur.items()}
        self.id_unit = np.isin(c.ds, E.INDO_DATASETS)
        self._terbuka = False

    def buka_uji(self, seleksi: Path) -> None:
        wajib(seleksi.exists(), f"uji tidak boleh dibuka sebelum {seleksi.name} ditulis")
        self._terbuka = True

    def grup(self, nama: str) -> np.ndarray:
        wajib(self._terbuka or "uji" not in nama, f"himpunan '{nama}' terkunci sebelum seleksi disimpan")
        return self.unit[nama]

    def latih_set(self, s: dict) -> np.ndarray:
        return np.concatenate([self.unit["latih_inggris"], self.unit["set_" + s["id"]]]).astype(np.int64)

    def fit(self, s: dict, lengan: str, C: float):
        tr = self.latih_set(s)
        y = self.c.y[tr]
        w = bobot(y, self.id_unit[tr], s["sel"], self.K)
        model, info = latih(self.fitur[lengan][tr], y, w, C)
        return model, info, tr

    def prediksi(self, model, lengan: str, units: np.ndarray):
        return E.prob_per_file(model, self.hibrida[lengan], self.c.fi, units, self.K)

    def y_file(self, ids) -> np.ndarray:
        return np.array([self.c.k_idx[self.c.aktif[int(i)].target] for i in ids])

    def spk_file(self, ids) -> np.ndarray:
        return np.array([self.c.aktif[int(i)].pembicara for i in ids])

    def ba(self, model, lengan: str, units: np.ndarray) -> float:
        ids, Pr = self.prediksi(model, lengan, units)
        return float(E._ba(self.y_file(ids), Pr.argmax(1)))


# ------------------------------------------------------------------ gerbang
def g1(pro: dict, dir_: Path) -> None:
    for k, v in pro["sidik_kode"].items():
        wajib(sha(AKAR / k) == v, f"G1: kode berubah sejak protokol dikunci: {k}")
    for k, v in pro["sidik_artefak"].items():
        wajib(sha(AKAR / k) == v, f"G1: artefak berubah: {k}")
    wajib(pro["versi"] == versi(), f"G1: versi pustaka berbeda {versi()} vs {pro['versi']}")
    wajib(sha(dir_ / pro["berkas_unit"]) == pro["sha_berkas_unit"], "G1: berkas unit berubah")
    wajib(pro["grid"] == GRID and pro["perluasan"] == PERLUASAN and pro["kriteria"] == KRITERIA
          and pro["seleksi"] == SELEKSI and pro["ambang"] == AMBANG and pro["pangsa_id_c1"] == PANGSA_ID_C1
          and pro["max_iter"] == MAX_ITER, "G1: isi protokol tidak sama dengan kode")


def g3(pro: dict, d: Data) -> dict:
    c, u = d.c, d.unit
    spk = lambda idx: set(c.spk[idx].tolist())  # noqa: E731
    fil = lambda idx: set(c.fi[idx].tolist())  # noqa: E731
    en_tr, en_va, en_te = u["latih_inggris"], u["val_inggris"], u["uji_inggris"]
    tambahan = np.concatenate([u["uji_aktor_f"], u["uji_aktor_m"], u["uji_inesco"]])
    wajib(not (spk(en_tr) & spk(en_va) or spk(en_tr) & spk(en_te) or spk(en_va) & spk(en_te)),
          "G3: penutur Inggris bocor")
    wajib(not fil(en_tr) & (fil(en_va) | fil(en_te) | fil(tambahan)), "G3: file Inggris bocor")
    kal = lambda idx: set(c.kal[idx].tolist()) - {""}  # noqa: E731
    wajib(not kal(en_tr) & (kal(en_va) | kal(en_te)), "G3: kalimat latih Inggris muncul di val/uji")
    wajib(not np.isin(u["dibuang_konflik_label"], en_tr).any(), "G3: unit konflik masih di latih")
    jadi = defaultdict(lambda: defaultdict(int))
    for R in pro["rotasi"]:
        r = R["rotasi"]
        g = {p: u[f"r{r}_indowave_{p}"] for p in ("uji", "val", "pool")}
        wajib(not (spk(g["uji"]) & spk(g["val"]) or spk(g["uji"]) & spk(g["pool"]) or spk(g["val"]) & spk(g["pool"])),
              f"G3: penutur IndoWave rotasi {r} beririsan")
        for p in g:
            wajib(spk(g[p]) == {f"indowave_{s}" for s in R[p]}, f"G3: unit rotasi {r}/{p} tidak sesuai daftar penutur")
            for s in R[p]:
                jadi[s][p] += 1
    wajib(len(jadi) == 10 and all(v == {"uji": 2, "pool": 2, "val": 1} for v in jadi.values()),
          "G3: rotasi tidak seimbang")
    n = defaultdict(int)
    for s in pro["sets"]:
        n[s["sel"]] += 1
        if s["sel"] == "dasar":
            wajib(len(u["set_k0"]) == 0, "G3: k0 tidak kosong")
            continue
        r, idx = s["rotasi"], u["set_" + s["id"]]
        wajib(set(idx.tolist()) <= set(u[f"r{r}_indowave_pool"].tolist()), f"G3: {s['id']} memakai unit di luar pool")
        wajib(spk(idx) == {f"indowave_{x}" for x in s["subset"]}, f"G3: {s['id']} penutur salah")
        wajib(not fil(idx) & (fil(u[f"r{r}_indowave_uji"]) | fil(u[f"r{r}_indowave_val"]) | fil(tambahan)),
              f"G3: {s['id']} file bocor")
        wajib(not any(c.ds[i] in ("inesco", "indo_actor") for i in idx), f"G3: {s['id']} memuat aktor/INESCO")
    wajib(dict(n) == {"dasar": 1, "C1": 270, "C2": 70}, f"G3: jumlah set {dict(n)}")
    per = defaultdict(set)
    for s in pro["sets"]:
        if s["sel"] == "C1" and s["k"] > 1:
            per[(s["rotasi"], tuple(s["subset"]))].add(s["draw"])
    wajib(len(per) == 50 and all(v == {0, 1, 2, 3, 4} for v in per.values()), "G3: draw C1 tidak lengkap")
    return {"set": dict(n), "penutur_per_peran": "uji 2x, pool 2x, val 1x", "lolos": True}


def g2a(d: Data) -> dict:
    """Reproduksi angka VAL L2 (tidak menyentuh uji): latih penuh L2, W_mean_std, C=1e-3, balanced."""
    c = d.c
    ref = json.loads((L2 / "seleksi.json").read_text(encoding="utf-8"))["grid_val"]["emb_mean_std|lr"]
    ref = next(r["val_ba_inggris"] for r in ref if r["C"] == 0.001 and r["class_weight"] == "balanced")
    lat = c.idx["latih"]
    pipe = W.latih_kepala("lr", 1e-3, "balanced", c.both[lat], c.y[lat])
    b = W.bagian(c, W.Kepala(pipe), d.hibrida["W_mean_std"], ("val",))["val"]
    ulang = float(W.ba_en(b))
    wajib(abs(ulang - ref) < 1e-9, f"G2a gagal: BA val Inggris L2 {ref} vs ulang {ulang}")
    return {"ref": ref, "ulang": ulang}


def g2b(d: Data) -> dict:
    """Reproduksi angka UJI L2 'tanpa data Indonesia'; dijalankan setelah seleksi disimpan."""
    wajib(d._terbuka, "G2b sebelum uji dibuka")
    c = d.c
    ref = json.loads((L2 / "tahap4.json").read_text(encoding="utf-8"))["tanpa_data_indonesia|emb_mean_std"]
    lat = c.idx["latih"]
    lat = lat[~np.isin(c.ds[lat], E.INDO_DATASETS)]
    pipe = W.latih_kepala("lr", 1e-3, "balanced", c.both[lat], c.y[lat])
    b = W.bagian(c, W.Kepala(pipe), d.hibrida["W_mean_std"], ("uji", "uji_indo"))
    u, i = b["uji"], b["uji_indo"]
    en = ~np.isin(u.dataset, E.INDO_DATASETS)
    ulang = {"uji_inggris_ba": float(E._ba(u.y[en], u.P[en].argmax(1))),
             "inesco_ba": float(E._ba(i.y[i.dataset == "inesco"], i.P[i.dataset == "inesco"].argmax(1))),
             "aktor_ba": float(E._ba(i.y[i.dataset == "indo_actor"], i.P[i.dataset == "indo_actor"].argmax(1)))}
    for k, v in ulang.items():
        wajib(abs(v - ref[k]) <= 6e-5, f"G2b gagal: {k} L2 {ref[k]} vs ulang {v}")
    return {"ref": {k: ref[k] for k in ulang}, "ulang": ulang}


# ------------------------------------------------------------------ tahap 1: fit + val
def baca_jsonl(p: Path) -> dict:
    """Membaca hasil fit; baris terakhir yang terpotong dibuang (berkas ditulis ulang secara atomik)."""
    if not p.exists():
        return {}
    baris, baik = p.read_text(encoding="utf-8").split("\n"), []
    hasil = {}
    for i, x in enumerate(baris):
        if not x:
            continue
        try:
            r = json.loads(x)
        except json.JSONDecodeError:
            wajib(all(not y for y in baris[i + 1:]), f"{p.name}: baris rusak di tengah berkas")
            break
        baik.append(x)
        hasil[(r["set"], r["lengan"], r["C"])] = r
    isi = "".join(x + "\n" for x in baik)
    if isi != p.read_text(encoding="utf-8"):
        tmp = p.with_suffix(".tmp")
        tmp.write_text(isi, encoding="utf-8")
        os.replace(tmp, p)
    return hasil


def nilai_val(d: Data, model, lengan: str, s: dict) -> dict:
    out = {"val_en": d.ba(model, lengan, d.grup("val_inggris"))}
    rots = [R["rotasi"] for R in d.pro["rotasi"]] if s["sel"] == "dasar" else [s["rotasi"]]
    out["val_iw"] = {str(r): d.ba(model, lengan, d.grup(f"r{r}_indowave_val")) for r in rots}
    return out


def tahap1(d: Data, out: Path, grid: dict, hasil: dict) -> dict:
    kerja = [(s, a, kunci_c(C), C) for a in LENGAN for s in d.pro["sets"] for C in grid[a]]
    sisa = [k for k in kerja if (k[0]["id"], k[1], k[2]) not in hasil]
    print(f"Tahap 1: {len(kerja)} fit, {len(kerja) - len(sisa)} sudah ada, {len(sisa)} dikerjakan (uji terkunci)",
          flush=True)
    t0 = time.time()
    with open(out / "fit.jsonl", "a", encoding="utf-8") as fh:
        for n, (s, a, kc, C) in enumerate(sisa, 1):
            t = time.time()
            model, info, _ = d.fit(s, a, C)
            r = {"set": s["id"], "lengan": a, "C": kc, **nilai_val(d, model, a, s), **info,
                 "detik": round(time.time() - t, 2)}
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            hasil[(s["id"], a, kc)] = r
            if n % 100 == 0 or n == len(sisa):
                lalu = time.time() - t0
                print(f"  {n}/{len(sisa)} fit, {lalu / 60:.1f} mnt berlalu, perkiraan sisa "
                      f"{lalu / n * (len(sisa) - n) / 60:.1f} mnt", flush=True)
    return hasil


# ------------------------------------------------------------------ seleksi (fungsi murni; hanya val)
def kombinasi(pro: dict) -> dict:
    """(rotasi, sel, k) -> daftar id set; k0 muncul di tiap rotasi sebagai ('dasar', 0)."""
    out = defaultdict(list)
    for s in pro["sets"]:
        if s["sel"] == "dasar":
            for R in pro["rotasi"]:
                out[(R["rotasi"], "dasar", 0)].append(s["id"])
        else:
            out[(s["rotasi"], s["sel"], s["k"])].append(s["id"])
    return out


def skor(hasil: dict, sets: list, lengan: str, kc: str, r: int) -> float:
    return float(np.mean([0.5 * hasil[(i, lengan, kc)]["val_en"] + 0.5 * hasil[(i, lengan, kc)]["val_iw"][str(r)]
                          for i in sets]))


def pilih_c(hasil: dict, pro: dict, lengan: str, grid: list) -> dict:
    out = {}
    for (r, sel, k), sets in sorted(kombinasi(pro).items()):
        terbaik = None
        for C in sorted(grid):
            v = skor(hasil, sets, lengan, kunci_c(C), r)
            if terbaik is None or v > terbaik[0] + TOL:
                terbaik = (v, C)
        out[f"{r}|{sel}|{k}"] = {"C": terbaik[1], "skor_val": terbaik[0]}
    return out


def perlu_perluasan(pilihan: dict, grid: list, aturan: dict) -> list:
    n = len(pilihan)
    tambah = []
    for sisi, nilai in aturan.items():
        tepi = min(grid) if sisi == "bawah" else max(grid)
        if sum(p["C"] == tepi for p in pilihan.values()) >= math.ceil(n / 2):
            tambah += nilai
    return tambah


def lengan_utama(pil: dict, rotasi: list) -> dict:
    out = {}
    for r in rotasi:
        for sel in ("C1", "C2"):
            v = {a: float(np.mean([pil[a][f"{r}|{sel}|{k}"]["skor_val"] for k in (1, 2, 3)])) for a in WHISPER}
            out[f"{r}|{sel}"] = {"lengan": "W_mean_std" if v["W_mean_std"] > v["W_mean"] + TOL else "W_mean", "skor": v}
    return out


def seleksi(d: Data, out: Path) -> dict:
    hasil = baca_jsonl(out / "fit.jsonl")
    grid = {a: list(GRID[a]) for a in LENGAN}
    hasil = tahap1(d, out, grid, hasil)
    perluasan = {}
    for a in LENGAN:
        tambah = perlu_perluasan(pilih_c(hasil, d.pro, a, grid[a]), grid[a], PERLUASAN[a])
        if tambah:
            perluasan[a] = tambah
            grid[a] = sorted(grid[a] + tambah)
            print(f"Perluasan grid {a}: {tambah} (nilai tepi terpilih pada >= separuh kombinasi)", flush=True)
    if perluasan:
        hasil = tahap1(d, out, grid, hasil)
    pil = {a: pilih_c(hasil, d.pro, a, grid[a]) for a in LENGAN}
    rots = [R["rotasi"] for R in d.pro["rotasi"]]
    return {"grid_akhir": grid, "perluasan": perluasan, "C": pil, "lengan_utama": lengan_utama(pil, rots),
            "tidak_konvergen": int(sum(not r["konvergen"] for r in hasil.values())), "n_fit": len(hasil)}


# ------------------------------------------------------------------ tahap 2: fit ulang terpilih + prediksi uji
def daftar_evaluasi(pro: dict, sel: dict) -> list:
    """Satu baris per (set, lengan, rotasi evaluasi) dengan C terpilih."""
    out = []
    for s in pro["sets"]:
        rots = [R["rotasi"] for R in pro["rotasi"]] if s["sel"] == "dasar" else [s["rotasi"]]
        for a in LENGAN:
            for r in rots:
                C = sel["C"][a][f"{r}|{s['sel']}|{s['k']}"]["C"]
                out.append((s, a, r, C))
    return out


GRUP_TAMBAHAN = ("uji_inggris", "uji_aktor_f", "uji_aktor_m", "uji_inesco")


def tahap2(d: Data, out: Path, sel: dict, fit_val: dict) -> None:
    pred = out / "prediksi"
    pred.mkdir(exist_ok=True)
    per_model = defaultdict(list)
    for s, a, r, C in daftar_evaluasi(d.pro, sel):
        per_model[(s["id"], a, C)].append(r)
    sets = {s["id"]: s for s in d.pro["sets"]}
    t0, n = time.time(), 0
    print(f"Tahap 2: {len(per_model)} model terpilih dilatih ulang dan diprediksi pada uji", flush=True)
    for (sid, a, C), rots in sorted(per_model.items()):
        n += 1
        tujuan = pred / f"{sid}__{a}__{kunci_c(C)}.npz"
        if tujuan.exists():
            continue
        s = sets[sid]
        model, info, tr = d.fit(s, a, C)
        lama = fit_val[(sid, a, kunci_c(C))]
        kini = nilai_val(d, model, a, s)
        wajib(abs(kini["val_en"] - lama["val_en"]) < 1e-9
              and all(abs(kini["val_iw"][k] - lama["val_iw"][k]) < 1e-9 for k in kini["val_iw"]),
              f"reproduksi gagal: {sid}/{a}/C={C}: val saat fit ulang berbeda dari tahap 1")
        isi = {}
        for g in GRUP_TAMBAHAN + tuple(f"r{r}_indowave_uji" for r in rots):
            ids, Pr = d.prediksi(model, a, d.grup(g))
            isi[g + "__ids"], isi[g + "__P"] = ids, Pr.astype(np.float64)
        ids, Pr = d.prediksi(model, a, tr)
        isi["latih_ba"] = np.array(E._ba(d.y_file(ids), Pr.argmax(1)))
        tmp = tujuan.with_name(tujuan.stem + ".tmp.npz")
        np.savez_compressed(tmp, **isi)
        os.replace(tmp, tujuan)
        if n % 100 == 0 or n == len(per_model):
            print(f"  {n}/{len(per_model)} model, {(time.time() - t0) / 60:.1f} mnt", flush=True)


# ------------------------------------------------------------------ tahap 3: rangkuman dan kriteria
def metrik_pred(y, pred, kelas) -> dict:
    m = L.ukur(y, pred, kelas)
    C = np.array(m["confusion"]["baris_benar_kolom_prediksi"])
    return {"ba": m["ba"], "macro_f1": m["macro_f1"], "akurasi": float(np.trace(C) / C.sum()), "recall": m["recall"],
            "confusion": C}


def kumpulkan(d: Data, out: Path, sel: dict) -> list:
    """Baris hasil per (set, lengan, rotasi evaluasi, himpunan uji)."""
    baris = []
    kelas = d.c.kelas
    netral = kelas.index("netral")
    for s, a, r, C in daftar_evaluasi(d.pro, sel):
        with np.load(out / "prediksi" / f"{s['id']}__{a}__{kunci_c(C)}.npz") as z:
            dasar = {"set": s["id"], "sel": s["sel"], "k": s["k"], "draw": s["draw"], "subset": "-".join(s["subset"]),
                     "rotasi": r, "lengan": a, "C": C, "latih_ba": float(z["latih_ba"])}
            for g in GRUP_TAMBAHAN + (f"r{r}_indowave_uji",):
                ids, Pr = z[g + "__ids"], z[g + "__P"]
                nama = "uji_indowave" if g.endswith("indowave_uji") else g
                y, pred = d.y_file(ids), Pr.argmax(1)
                x = {**dasar, "himpunan": nama, **metrik_pred(y, pred, kelas)}
                spk = d.spk_file(ids)
                x["per_penutur"] = {p: float(E._ba(y[spk == p], pred[spk == p])) for p in sorted(set(spk.tolist()))}
                baris.append(x)
                if nama == "uji_inesco":
                    P3 = Pr.copy()
                    P3[:, netral] = -1.0
                    p3 = P3.argmax(1)
                    x3 = {**dasar, "himpunan": "uji_inesco_3kelas", **metrik_pred(y, p3, kelas)}
                    x3["per_penutur"] = {p: float(E._ba(y[spk == p], p3[spk == p])) for p in sorted(set(spk.tolist()))}
                    baris.append(x3)
    return baris


def ba_rotasi(baris: list, himpunan: str, sel: str, k: int, lengan: str, r: int, penutur: str | None = None) -> float:
    """Rata-rata atas subset, tiap subset rata-rata atas draw. k=0 memakai sel 'dasar'."""
    s = "dasar" if k == 0 else sel
    per = defaultdict(list)
    for x in baris:
        if (x["himpunan"], x["sel"], x["k"], x["lengan"], x["rotasi"]) == (himpunan, s, k, lengan, r):
            per[x["subset"]].append(x["ba"] if penutur is None else x["per_penutur"][penutur])
    wajib(bool(per), f"tidak ada hasil {himpunan}/{s}/k{k}/{lengan}/r{r}")
    return float(np.mean([np.mean(v) for v in per.values()]))


def bootstrap_penutur(nilai: dict) -> list:
    v = np.array([nilai[p] for p in sorted(nilai)])
    rng = np.random.default_rng(BOOT_SEED)
    m = v[rng.integers(0, len(v), (BOOT, len(v)))].mean(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def uji_selisih(per_rotasi: list, per_penutur: dict | None, ambang: float, pakai_penutur: bool) -> dict:
    rata = float(np.mean(per_rotasi))
    n_rot = int(sum(v > TOL for v in per_rotasi))
    out = {"rata": rata, "per_rotasi": [float(v) for v in per_rotasi], "rotasi_positif": n_rot}
    lolos = rata >= ambang - TOL and n_rot >= AMBANG["rotasi_min"]
    if per_penutur is not None:
        n_spk = int(sum(v > TOL for v in per_penutur.values()))
        out |= {"per_penutur": per_penutur, "penutur_positif": n_spk,
                "ci95_bootstrap_penutur": bootstrap_penutur(per_penutur)}
        if pakai_penutur:
            lolos = lolos and n_spk >= AMBANG["penutur_min"]
    out["lolos"] = bool(lolos)
    return out


def nilai_kriteria(fungsi_ba, pro: dict, utama: dict) -> dict:
    """fungsi_ba(himpunan, sel, k, lengan, rotasi, penutur=None). Murni: dapat diuji dengan data sintetis."""
    rots = [R["rotasi"] for R in pro["rotasi"]]
    arm = lambda r, sel: utama[f"{r}|{sel}"]["lengan"]  # noqa: E731

    def delta(sel, a_k, b_k, himpunan="uji_indowave", lawan=None):
        per_rot, per_spk = [], defaultdict(list)
        for R in pro["rotasi"]:
            r = R["rotasi"]
            a = arm(r, sel)
            b = lawan or a
            per_rot.append(fungsi_ba(himpunan, sel, a_k, a, r) - fungsi_ba(himpunan, sel, b_k, b, r))
            if himpunan == "uji_indowave":
                for s in R["uji"]:
                    p = f"indowave_{s}"
                    per_spk[p].append(fungsi_ba(himpunan, sel, a_k, a, r, p) - fungsi_ba(himpunan, sel, b_k, b, r, p))
        spk = {p: float(np.mean(v)) for p, v in sorted(per_spk.items())} or None
        if spk is not None:
            wajib(len(spk) == 10 and all(len(v) == 2 for v in per_spk.values()), "tiap penutur harus diuji dua kali")
        return per_rot, spk

    h = {"H1": uji_selisih(*delta("C1", 3, 1), AMBANG["H1"], True),
         "H2": uji_selisih(*delta("C2", 3, 0), AMBANG["H2"], True)}
    for sel in ("C1", "C2"):
        h[f"H3_{sel}"] = uji_selisih(*delta(sel, 3, 3, lawan="fitur_lama_100"), AMBANG["H3"], False)
        per_rot, _ = delta(sel, 3, 0, himpunan="uji_inggris")
        rata = float(np.mean(per_rot))
        h[f"H4_{sel}"] = {"rata": rata, "per_rotasi": per_rot, "lolos": bool(rata >= -AMBANG["H4"] - TOL)}
    pasangan = (("H1", "C1"), ("H2", "C2"))
    berhasil = [x for x, s in pasangan if h[x]["lolos"] and h[f"H3_{s}"]["lolos"] and h[f"H4_{s}"]["lolos"]]
    sebagian = [x for x, s in pasangan if h[x]["lolos"] and h[f"H4_{s}"]["lolos"]]
    h["keputusan"] = "berhasil" if berhasil else ("sebagian" if sebagian else "gagal")
    h["rotasi"] = rots
    return h


def rangkum(baris: list, pro: dict, sel: dict) -> list:
    kel = defaultdict(list)
    for x in baris:
        kel[(x["himpunan"], x["sel"], x["k"], x["lengan"])].append(x)
    out = []
    for (h, s, k, a), xs in sorted(kel.items()):
        rot = defaultdict(lambda: defaultdict(list))
        for x in xs:
            rot[x["rotasi"]][x["subset"]].append(x)

        def agg(f):
            per_r = {r: float(np.mean([np.mean([f(x) for x in v]) for v in sub.values()])) for r, sub in rot.items()}
            return per_r, float(np.mean(list(per_r.values())))

        per_r, rata = agg(lambda x: x["ba"])
        sd_sub = [np.std([np.mean([x["ba"] for x in v]) for v in sub.values()], ddof=1)
                  for sub in rot.values() if len(sub) > 1]
        sd_draw = [np.std([x["ba"] for x in v], ddof=1) for sub in rot.values() for v in sub.values() if len(v) > 1]
        spk = defaultdict(list)
        for x in xs:
            for p, v in x["per_penutur"].items():
                spk[p].append(v)
        kelas_ada = xs[0]["recall"].keys()
        out.append({"himpunan": h, "sel": s, "k": k, "lengan": a, "n_model": len(xs), "ba": rata,
                    "ba_per_rotasi": per_r, "sd_antar_rotasi": float(np.std(list(per_r.values()), ddof=1)),
                    "sd_antar_subset_rata": float(np.mean(sd_sub)) if sd_sub else 0.0,
                    "sd_antar_draw_rata": float(np.mean(sd_draw)) if sd_draw else 0.0,
                    "macro_f1": agg(lambda x: x["macro_f1"])[1], "akurasi": agg(lambda x: x["akurasi"])[1],
                    "recall": {c: agg(lambda x, c=c: x["recall"][c])[1] for c in kelas_ada},
                    "ba_per_penutur": {p: float(np.mean(v)) for p, v in sorted(spk.items())},
                    "confusion_jumlah": np.sum([x["confusion"] for x in xs], 0),
                    "latih_ba": agg(lambda x: x["latih_ba"])[1]})
    return out


def tulis_md(lap: dict, path: Path) -> None:
    K = lap["kelas"]
    h = lap["kriteria"]
    T = ["# TASK 10A-L3: kurva kebutuhan data Indonesia", "",
         f"Protokol SHA-256: `{lap['sha_protokol']}`. Eksploratif.", "", f"**Keputusan: {h['keputusan']}**", "",
         "Klaim dibatasi pada penutur baru, kalimat yang sama (satu kalimat menurut ASR, belum diverifikasi lewat "
         "pendengaran manusia).", "", "| kriteria | rata | rotasi positif | penutur positif | CI95 penutur | lolos |",
         "|---|---|---|---|---|---|"]
    for k in ("H1", "H2", "H3_C1", "H3_C2", "H4_C1", "H4_C2"):
        x = h[k]
        ci = x.get("ci95_bootstrap_penutur")
        T.append(f"| {k} | {x['rata']:+.3f} | {x.get('rotasi_positif', '-')} | {x.get('penutur_positif', '-')} | "
                 f"{'-' if not ci else f'[{ci[0]:+.3f}, {ci[1]:+.3f}]'} | {'ya' if x['lolos'] else 'tidak'} |")
    T += ["", "## Lengan Whisper utama (dipilih dari val per rotasi)", ""]
    T += [f"- rotasi|sel {k}: {v['lengan']}" for k, v in lap["seleksi"]["lengan_utama"].items()]
    T += ["", f"Perluasan grid: {lap['seleksi']['perluasan'] or 'tidak ada'}. Fit tidak konvergen: "
              f"{lap['seleksi']['tidak_konvergen']} dari {lap['seleksi']['n_fit']}."]
    for hp in ("uji_indowave", "uji_inggris", "uji_aktor_f", "uji_aktor_m", "uji_inesco", "uji_inesco_3kelas"):
        ket = "" if hp in ("uji_indowave", "uji_inggris") else " (evaluasi tambahan, deskriptif)"
        T += ["", f"## {hp}{ket}", "",
              "| sel | k | lengan | BA | sd rotasi | sd subset | sd draw | macro-F1 | akurasi | " +
              " | ".join(f"recall {c}" for c in K) + " | BA latih |", "|---" * (10 + len(K)) + "|"]
        for r in lap["ringkasan"]:
            if r["himpunan"] == hp:
                rec = " | ".join(f"{r['recall'][c]:.2f}" if c in r["recall"] else "-" for c in K)
                T.append(f"| {r['sel']} | {r['k']} | {r['lengan']} | {r['ba']:.3f} | {r['sd_antar_rotasi']:.3f} | "
                         f"{r['sd_antar_subset_rata']:.3f} | {r['sd_antar_draw_rata']:.3f} | {r['macro_f1']:.3f} | "
                         f"{r['akurasi']:.3f} | {rec} | {r['latih_ba']:.3f} |")
    T += ["", "## BA per penutur IndoWave (lengan x sel x k)", "", "| sel | k | lengan | " +
          " | ".join(f"{i:02d}" for i in range(1, 11)) + " |", "|---" * 13 + "|"]
    for r in lap["ringkasan"]:
        if r["himpunan"] == "uji_indowave":
            T.append(f"| {r['sel']} | {r['k']} | {r['lengan']} | " +
                     " | ".join(f"{r['ba_per_penutur'][f'indowave_{i:02d}']:.2f}" for i in range(1, 11)) + " |")
    T += ["", "Confusion matrix (jumlah atas semua model per baris ringkasan), hasil per rotasi, dan prediksi per file "
              "ada di `laporan.json` dan folder `prediksi/`.", "", "## Keterbatasan", ""]
    T += [f"- {x}" for x in lap["keterbatasan"]]
    path.write_text("\n".join(T) + "\n", encoding="utf-8")


KETERBATASAN = [
    "IndoWave satu kalimat menurut ASR (belum diverifikasi lewat pendengaran manusia): klaim hanya 'penutur baru, "
    "kalimat yang sama'.",
    "Aktor f/m: 2 penutur dengan naskah yang kemungkinan sama antar keduanya. INESCO: 4 penutur, isi terikat emosi, "
    "tanpa netral. Keduanya deskriptif.",
    "Rotasi berbagi penutur (pool dan uji tumpang tindih): 5 rotasi bukan 5 ulangan bebas.",
    "Daya rendah: hanya efek sedang-besar yang berpeluang terdeteksi; tidak lolos bukan bukti tidak ada manfaat.",
    "Seleksi memakai val kecil (440 file Inggris, 48 file IndoWave per rotasi).",
    "Satu model encoder (Whisper Base), kepala linear, data akting. Uji Inggris dan INESCO sudah sering dilihat.",
    "Komposisi negatif_aktif berbeda antar korpus (IndoWave: jijik saja; INESCO: marah saja).",
]


# ------------------------------------------------------------------ orkestrasi
def muat(pro: dict, dir_: Path) -> Data:
    c = W.muat()
    with np.load(dir_ / pro["berkas_unit"]) as z:
        unit = {k: z[k] for k in z.files}
    wajib(P.sha_unit(unit) == pro["sha_unit"], "isi berkas unit berbeda dari protokol")
    return Data(c, unit, pro)


def periksa(pro: dict, dir_: Path) -> Data:
    g1(pro, dir_)
    d = muat(pro, dir_)
    g3(pro, d)
    return d


def jalankan(pro: dict, dir_: Path, keluaran: Path, sha_pro: str, lanjutkan: bool, lewati_g2: bool = False) -> dict:
    t0 = time.time()
    if keluaran.exists():
        wajib(lanjutkan, f"{keluaran} sudah ada. Gunakan --lanjutkan untuk meneruskan run yang sama.")
        wajib((keluaran / "run.json").exists(), "folder keluaran tanpa run.json; tidak dilanjutkan")
        wajib(json.loads((keluaran / "run.json").read_text(encoding="utf-8"))["sha_protokol"] == sha_pro,
              "folder keluaran berasal dari protokol lain")
        wajib(not (keluaran / "laporan.json").exists(), "run ini sudah selesai (laporan.json ada)")
    print("G1 (sidik) dan G3 (kebocoran)…", flush=True)
    d = periksa(pro, dir_)
    gerbang = {"G1": "lolos", "G3": "lolos"}
    if not lewati_g2:
        print("G2a: reproduksi val L2…", flush=True)
        gerbang["G2a"] = g2a(d)
    if not keluaran.exists():
        keluaran.mkdir(parents=False)
        (keluaran / "run.json").write_text(json.dumps({"sha_protokol": sha_pro, "mulai": time.strftime("%F %T"),
                                                       "gerbang_awal": gerbang}, indent=1), encoding="utf-8")
    berkas_sel = keluaran / "seleksi.json"
    if not berkas_sel.exists():
        sel = seleksi(d, keluaran)
        with open(berkas_sel, "x", encoding="utf-8") as fh:
            json.dump(sel, fh, indent=1)
        print("Seleksi disimpan (hanya dari val). Perluasan:", sel["perluasan"] or "tidak ada", flush=True)
    sel = json.loads(berkas_sel.read_text(encoding="utf-8"))
    d.buka_uji(berkas_sel)
    if not lewati_g2:
        print("G2b: reproduksi uji L2…", flush=True)
        gerbang["G2b"] = g2b(d)
    tahap2(d, keluaran, sel, baca_jsonl(keluaran / "fit.jsonl"))
    print("Tahap 3: rangkuman…", flush=True)
    baris = kumpulkan(d, keluaran, sel)
    h = nilai_kriteria(lambda hp, s, k, a, r, p=None: ba_rotasi(baris, hp, s, k, a, r, p), pro, sel["lengan_utama"])
    lap = {"sha_protokol": sha_pro, "waktu_selesai": time.strftime("%F %T"), "kelas": d.c.kelas, "gerbang": gerbang,
           "seleksi": sel, "kriteria": h, "ringkasan": rangkum(baris, pro, sel), "hasil_per_model": baris,
           "versi": versi(), "keterbatasan": KETERBATASAN, "durasi_sesi_terakhir_dtk": round(time.time() - t0, 1)}
    (keluaran / "laporan.json").write_text(json.dumps(E._js(_array(lap)), ensure_ascii=False), encoding="utf-8")
    tulis_md(lap, keluaran / "laporan.md")
    print(f"SELESAI. Keputusan: {h['keputusan']}. Laporan: {keluaran / 'laporan.md'}", flush=True)
    return lap


def _array(o):
    if isinstance(o, dict):
        return {k: _array(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_array(v) for v in o]
    return o.tolist() if isinstance(o, np.ndarray) else o


def kunci(dir_: Path) -> dict:
    tujuan, unit_v1 = dir_ / PROTOKOL.name, dir_ / BERKAS_UNIT
    wajib(not tujuan.exists() and not unit_v1.exists(), "protokol final sudah ada (tidak ditimpa)")
    draf = json.loads((DIR / P.F_PRO).read_text(encoding="utf-8"))
    baru, unit = P.bangun()
    with np.load(DIR / P.F_UNIT) as z:
        wajib(P.sha_unit({k: z[k] for k in z.files}) == draf["sha_unit"] == P.sha_unit(unit),
              "unit draf tidak tereproduksi")
    shutil.copyfile(DIR / P.F_UNIT, unit_v1)
    sets = [{k: v for k, v in s.items() if k != "status"} for s in baru["sets"]]
    pro = {"nama": "protokol_l3_v2", "status": "dikunci sebelum run; R1-R9 disetujui; ambang H1-H4 tidak diubah",
           "revisi_v2": "perbaikan bug implementasi: Model.predict_proba kini membuang 81 kolom bantu matriks hibrida. "
                        "Run v1 berhenti pada fit pertama sebelum menghasilkan skor apa pun (fit.jsonl 0 byte, uji "
                        "tidak dibuka). Metode, set, grid, seleksi, dan kriteria tidak berubah",
           "dibuat": time.strftime("%F %T"), "sifat": "eksploratif",
           "revisi_diterapkan": {f"R{i}": True for i in range(1, 10)},
           "lengan": list(LENGAN), "grid": GRID, "perluasan": PERLUASAN, "max_iter": MAX_ITER,
           "kepala": "StandardScaler (tanpa bobot, baris latih set) + LogisticRegression(lbfgs, class_weight=None, "
                     "sample_weight eksplisit)",
           "bobot": "tiap kelas total N/4; C1: di tiap kelas Indonesia tepat 12%; C2 dan k0: seimbang murni",
           "pangsa_id_c1": PANGSA_ID_C1, "seleksi": SELEKSI, "ambang": AMBANG, "kriteria": KRITERIA,
           "gerbang": ["G1 sidik kode/artefak/versi/unit/isi protokol", "G3 kebocoran penutur, file, kalimat Inggris, "
                       "set, draw", "G2a reproduksi val L2 (sebelum tahap 1)",
                       "G2b reproduksi uji L2 'tanpa data Indonesia' (setelah seleksi disimpan)",
                       "fit ulang tahap 2 harus mereproduksi val tahap 1 persis"],
           "rotasi": baru["rotasi"], "sampling": baru["sampling"], "sets": sets,
           "jumlah_set": {"dasar": 1, "C1": 270, "C2": 70}, "ringkas_unit": baru["ringkas_unit"],
           "berkas_unit": unit_v1.name, "sha_berkas_unit": sha(unit_v1), "sha_unit": draf["sha_unit"],
           "keluaran": "data/eksperimen/eval_ser/l3_hasil_v2", "keterbatasan": KETERBATASAN,
           "bootstrap": {"n": BOOT, "seed": BOOT_SEED, "klaster": "penutur"},
           "thread_blas": os.environ["OMP_NUM_THREADS"], "versi": versi(),
           "sidik_kode": {k: sha(AKAR / k) for k in KODE}, "sidik_artefak": {k: sha(AKAR / k) for k in ARTEFAK}}
    with open(tujuan, "x", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=1, ensure_ascii=False)
    print(f"Protokol dikunci: {tujuan}\nSHA-256: {sha(tujuan)}")
    return pro


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    aksi = ap.add_mutually_exclusive_group(required=True)
    aksi.add_argument("--kunci", action="store_true")
    aksi.add_argument("--periksa", action="store_true")
    aksi.add_argument("--jalankan", action="store_true")
    ap.add_argument("--lanjutkan", action="store_true")
    ap.add_argument("--protokol", type=Path, default=PROTOKOL)
    a = ap.parse_args(argv)
    try:
        if a.kunci:
            kunci(a.protokol.resolve().parent)
            return 0
        pro = json.loads(a.protokol.read_text(encoding="utf-8"))
        dir_ = a.protokol.resolve().parent
        if a.periksa:
            d = periksa(pro, dir_)
            wajib(not KELUARAN.exists(), f"catatan: {KELUARAN} sudah ada")
            n = sum(len(GRID[x]) for x in LENGAN) * len(pro["sets"])
            print(f"PERIKSA LULUS (G1, G3). Set: {len(pro['sets'])}; fit tahap 1 (tanpa perluasan): {n}; "
                  f"baris unit: {len(d.c.y)}. Tidak ada training.")
            return 0
        jalankan(pro, dir_, KELUARAN, sha(a.protokol), a.lanjutkan)
        return 0
    except (Gagal, L.GerbangGagal, E.KebocoranData) as exc:
        print(f"DIHENTIKAN: {exc}", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
