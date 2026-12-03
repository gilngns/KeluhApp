"""TASK 09B: kurva belajar SER dengan validation speaker-independent (eksploratif).

Pertanyaan: apakah BA validation (penutur dan kalimat disjoint) memuncak lalu turun saat MLP baseline dilatih lebih
lama, dan apakah pemilihan epoch dari val menaikkan BA uji Inggris dibanding baseline TASK 07D?

Resep = baseline 07D (fitur em-feat-v1 dari fitur_v1.npz, split sama, MLP (256,128), alpha 1e-3, tanpa CMVN, tanpa
class weight, mode riset), dengan SATU perubahan: training memakai loop `partial_fit` per epoch pada SEMUA baris
latih (tanpa 10 % baris internal untuk early stopping), maksimal 100 epoch. State Adam dipertahankan antar-epoch.
Urutan batch (protokol v2): `random_state` diberikan sebagai instance RandomState (generator berlanjut), dan data
disajikan ke tiap panggilan `partial_fit` dalam URUTAN KUMULATIF. Alasannya (terverifikasi di investigasi G0): `fit`
mengacak indeks secara menumpuk (masukan shuffle epoch k = keluaran epoch k-1), sedangkan `partial_fit` mengacak
`arange` baru di tiap panggilan. Menyajikan X[cum] lalu cum = cum[permutasi yang dipakai] membuat keduanya identik.

Urutan --jalankan (berhenti keras pada gerbang pertama yang gagal; folder keluaran dibuat setelah G0 lolos):
  1. G1  : sidik kode, versi, cache, laporan rujukan, split, daftar file, hiperparameter, isi protokol
  2. G0  : loop partial_fit (urutan kumulatif) bit-identik dengan fit(early_stopping=False, max_iter=e) setelah
             tiap epoch e=1..5, untuk tiap seed (bobot, intersep, loss_curve_)
  3. Tahap 1: latih 100 epoch per seed, catat BA/macro-F1 latih dan val per epoch, tulis kurva.json + epoch terpilih.
             Baris split uji dan uji_indo TIDAK dapat diakses pada tahap ini (Data.baris menolak).
  4. Tahap 2: hanya sesudah kurva.json ada, buka uji pada epoch terpilih dan epoch kontrol.

Perintah (dari folder backend):
  python -m ml.kurva_belajar_ser --buat-protokol   # menulis protokol_kurva_v2.json (ditolak bila sudah ada)
  python -m ml.kurva_belajar_ser --periksa         # G1 saja: tanpa training dan tanpa inferensi
  python -m ml.kurva_belajar_ser --g0              # G1 + G0 saja (melatih 5 epoch); tidak menulis berkas apa pun
  python -m ml.kurva_belajar_ser --jalankan        # G0, tahap 1, tahap 2
Tidak ada berkas yang ditimpa. Cache, laporan 07D, dan hasil E1 hanya dibaca.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import sklearn.neural_network._multilayer_perceptron as _mlp
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

AKAR_BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR_BACKEND))
from ml import eval_ser as E  # noqa: E402
from ml import loso_ser as L  # noqa: E402
from ml import train_emotion as te  # noqa: E402

PROTOKOL = AKAR_BACKEND / "data" / "eksperimen" / "eval_ser" / "protokol_kurva_v2.json"
PROTOKOL_V1 = "protokol_kurva_v1.json"   # arsip, tidak pernah diubah
SEED_MODEL = (42, 7, 2027, 11, 123)
MAX_EPOCH = 100
JENDELA = 5
EPOCH_KANDIDAT = (3, 98)       # rentang tengah jendela 5 yang penuh di dalam 1..100
DELTA_MIN = 0.03
SEED_MIN = 4
# baseline berhenti setelah 16 epoch tanpa perbaikan: n_iter - 16 <= epoch bobot terbaik <= n_iter
SELISIH_N_ITER = 16
G0_EPOCH = 5
KELUARAN = "kurva_belajar_v2"
POLA_RUJUKAN = "run_norm_base_s{seed}"
CACHE_LAMA = "fitur_v1.npz"
LAPORAN_E1 = "e1_dalam_domain_v1/laporan.json"
BERKAS_KODE = ("ml/kurva_belajar_ser.py", "ml/loso_ser.py", "ml/eval_ser.py", "ml/train_emotion.py",
               "app/features.py", "app/audio.py", "app/config.py")
ATURAN_PILIH = {
    "metrik": "BA val bahasa Inggris (crema + ravdess), per file, mode riset, argmax probabilitas",
    "haluskan": f"rata-rata BA pada jendela {JENDELA} epoch berpusat di epoch kandidat",
    "kandidat": list(EPOCH_KANDIDAT),
    "seri": "epoch lebih awal menang",
    "utama": "per seed dari kurva val seed itu",
    "deskriptif": "epoch bersama dari rata-rata kurva val 5 seed (aturan sama)",
}
KRITERIA = {"delta_ba_uji_inggris_min": DELTA_MIN, "seed_min": SEED_MIN,
            "definisi": "BA uji bahasa Inggris pada epoch terpilih dikurangi BA baseline 07D seed yang sama (440 file)",
            "indonesia": "deskriptif saja; validation tidak mewakili penutur Indonesia"}
ATURAN_BACA = {
    "Q1_puncak_lalu_turun": "(maks kurva val halus pada epoch 1..100) - (rata-rata BA val epoch 91..100) >= 0.02 pada "
                            ">= 4 seed. Bila puncak halus jatuh di epoch >= 91: tercatat 'belum memuncak'.",
    "Q2_latih_naik_val_stagnan": "e95 = epoch pertama BA latih >= 0.95. Stagnan bila "
                                 "(maks val halus pada epoch >= e95) - (val halus di e95) < 0.03, pada >= 4 seed.",
    "Q3_dapat_dikendalikan_lewat_epoch": "kriteria utama (ΔBA >= 0.03 pada >= 4 dari 5 seed) terpenuhi",
    "Q4_latih_lebih_lama_tidak_membantu": "BA uji Inggris epoch 100 - BA uji Inggris epoch n_iter baseline < 0.03 "
                                          "pada >= 4 seed",
    "sifat": "indikasi deskriptif; tidak mengubah kriteria utama",
}
KETERBATASAN = [
    "Eksploratif. Uji sudah sering dilihat pada eksperimen lain; keputusan di sini hanya memakai val.",
    "Loop baru TIDAK identik dengan training baseline 07D: data latih 13.884 baris vs sekitar 12.495 (10 % baris "
    "acak disisihkan baseline untuk early stopping), urutan acak berbeda, dan kriteria berhenti berbeda. Ketiganya "
    "tidak bisa dipisahkan.",
    "G0 hanya membuktikan loop setara fit tanpa early stopping, bukan setara baseline.",
    "Urutan kumulatif memakai fungsi shuffle internal sklearn (dibungkus untuk mencatat permutasi). Kebenarannya "
    "dijaga G0 (5 epoch, 5 seed) dan pemeriksaan struktur di tiap epoch; kesetaraan bit untuk epoch > 5 tidak "
    "diuji langsung.",
    "Val Inggris hanya 18 penutur (440 file); pilihan epoch ikut terpengaruh derau. Jendela 5 epoch hanya meredam.",
    "Val Indonesia 1 penutur (24 file): tidak dipakai memilih epoch. Hasil Indonesia deskriptif.",
    "Maksimal 100 epoch; bila val masih naik di batas itu, pertanyaan 'memuncak lalu turun' tidak terjawab penuh.",
    "Epoch kontrol n_iter dan n_iter-16 mengapit epoch bobot terbaik baseline, tetapi tetap pada loop baru.",
    "Hanya mode riset, resep baseline tanpa normalisasi dan tanpa pembobotan; data akting.",
    "Hasil bergantung pada versi pustaka yang dikunci (lihat protokol).",
]


# ------------------------------------------------------------------ utilitas
def _wajib(syarat: bool, pesan: str) -> None:
    if not syarat:
        raise L.GerbangGagal(pesan)


def sha(p: Path) -> str:
    return L.sha(p)


def sidik_kode() -> dict:
    return {r: sha(AKAR_BACKEND / r) for r in BERKAS_KODE}


def hiperparameter() -> dict:
    p = te.candidates(0)["mlp"].steps[-1][1].get_params()
    p.pop("random_state")
    return json.loads(json.dumps(p))   # tuple -> list


def buat_mlp(seed: int, instance: bool = True, max_iter: int | None = None) -> MLPClassifier:
    """Hiperparameter diambil dari train_emotion.candidates (tidak ditulis ulang); hanya early_stopping dimatikan."""
    p = te.candidates(seed)["mlp"].steps[-1][1].get_params()
    p["early_stopping"] = False
    p["random_state"] = np.random.RandomState(seed) if instance else seed
    if max_iter is not None:
        p["max_iter"] = max_iter
    return MLPClassifier(**p)


# ------------------------------------------------------------------ pemilihan epoch dan aturan baca (fungsi murni)
def haluskan(v) -> np.ndarray:
    """Rata-rata jendela JENDELA berpusat; di tepi jendela dipotong (hanya untuk deskripsi, bukan pemilihan)."""
    v = np.asarray(v, float)
    r = JENDELA // 2
    return np.array([v[max(0, i - r): i + r + 1].mean() for i in range(len(v))])


def pilih_epoch(val_ba) -> int:
    """Epoch (1-indeks) dengan kurva halus tertinggi di rentang kandidat; seri -> epoch lebih awal."""
    s = haluskan(val_ba)
    lo, hi = EPOCH_KANDIDAT
    return int(lo + np.argmax(s[lo - 1: hi]))


def ba_dari_confusion(C) -> float:
    C = np.asarray(C, float)
    sup = C.sum(1)
    return float(np.mean([C[i, i] / sup[i] for i in range(len(C)) if sup[i]]))


def bobot_sama(a, b) -> list[str]:
    beda = []
    for nama in ("coefs_", "intercepts_"):
        for i, (x, y) in enumerate(zip(getattr(a, nama), getattr(b, nama))):
            if x.dtype != y.dtype or x.shape != y.shape or not np.array_equal(x, y):
                beda.append(f"{nama}[{i}]")
    if a.loss_curve_ != b.loss_curve_:
        beda.append("loss_curve_")
    return beda


def rangkum_kriteria(delta: list[float], aturan: dict = KRITERIA) -> dict:
    tol = 1e-12
    naik = [d >= aturan["delta_ba_uji_inggris_min"] - tol for d in delta]
    return {"delta_per_seed": [float(d) for d in delta], "seed_lulus": [bool(x) for x in naik],
            "n_seed_lulus": int(sum(naik)), "lulus": bool(sum(naik) >= aturan["seed_min"])}


def baca_kurva(kurva: dict, uji_en: dict) -> dict:
    """Q1, Q2, Q4 per seed (aturan di ATURAN_BACA). kurva[seed] = hasil tahap 1; uji_en[seed] = {epoch: BA}."""
    q1, q2, q4 = [], [], []
    for s, k in kurva.items():
        v = np.asarray(k["val_en_ba"])
        hal = haluskan(v)
        puncak = int(np.argmax(hal)) + 1
        turun = float(hal.max() - v[90:100].mean())
        q1.append({"seed": s, "epoch_puncak": puncak, "belum_memuncak": puncak >= 91, "turun": turun,
                   "ya": turun >= 0.02})
        lat = np.asarray(k["latih_ba"])
        ada = np.flatnonzero(lat >= 0.95)
        if len(ada):
            e95 = int(ada[0]) + 1
            gain = float(hal[e95 - 1:].max() - hal[e95 - 1])
            q2.append({"seed": s, "e95": e95, "gain_val_sesudah": gain, "ya": gain < 0.03})
        else:
            q2.append({"seed": s, "e95": None, "gain_val_sesudah": None, "ya": False})
        u = uji_en[s]
        d = u[MAX_EPOCH] - u[k["epoch_kontrol_stop"]]
        q4.append({"seed": s, "delta_epoch100_vs_n_iter": float(d), "ya": bool(d < DELTA_MIN)})

    def n_ya(q):
        return int(sum(x["ya"] for x in q))

    return {"Q1": {"per_seed": q1, "n_ya": n_ya(q1), "ya": n_ya(q1) >= SEED_MIN},
            "Q2": {"per_seed": q2, "n_ya": n_ya(q2), "ya": n_ya(q2) >= SEED_MIN},
            "Q4": {"per_seed": q4, "n_ya": n_ya(q4), "ya": n_ya(q4) >= SEED_MIN}}


# ------------------------------------------------------------------ data
class Data:
    """Fitur riset dari cache lama. Baris uji dan uji_indo terkunci sampai buka_uji() dipanggil, dan buka_uji
    menolak bila berkas kurva (berisi epoch terpilih) belum ada."""

    def __init__(self, X, fi, aug, aktif, kelas):
        self.X, self.fi, self.aug, self.aktif, self.kelas = X, fi, aug, aktif, kelas
        self.K = len(kelas)
        k_idx = {c: i for i, c in enumerate(kelas)}
        self.split_baris = np.array([aktif[i].split for i in fi])
        self.y_file = np.array([k_idx[r.target] for r in aktif], dtype=np.int64)
        self.ds_file = np.array([r.dataset for r in aktif])
        self.y_baris = self.y_file[fi]
        self._uji_terbuka = False

    def buka_uji(self, berkas_kurva: Path) -> None:
        _wajib(berkas_kurva.exists(), f"uji tidak boleh dibuka sebelum {berkas_kurva} ditulis")
        self._uji_terbuka = True

    def baris(self, split: str) -> np.ndarray:
        _wajib(self._uji_terbuka or split in ("latih", "val"), f"split '{split}' terkunci pada tahap 1")
        return np.flatnonzero((self.split_baris == split) & ~self.aug)

    def semua_baris_latih(self) -> np.ndarray:
        return np.flatnonzero(self.split_baris == "latih")   # asli + augmentasi, seperti baseline


class Gabung:
    """Scaler (fit hanya pada baris latih) + MLP, dengan antarmuka yang dipakai E.prob_per_file."""

    def __init__(self, scaler, mlp):
        self.scaler, self.mlp = scaler, mlp

    @property
    def classes_(self):
        return self.mlp.classes_

    def predict_proba(self, X):
        return self.mlp.predict_proba(self.scaler.transform(X))


def prediksi(data: Data, model, baris: np.ndarray):
    ids, P = E.prob_per_file(model, data.X, data.fi, baris, data.K)
    return ids, P.argmax(1)


def ringkas(y, pred, kelas) -> dict:
    m = L.ukur(y, pred, kelas)
    return {"ba": m["ba"], "macro_f1": m["macro_f1"]}


# ------------------------------------------------------------------ G0 dan tahap 1
class Latih:
    """Loop partial_fit satu epoch per panggilan dengan urutan data KUMULATIF, setara fit(early_stopping=False).

    fit() mengacak sample_idx secara menumpuk; partial_fit() mengacak arange baru di tiap panggilan. Maka epoch k
    diberi X[cum_{k-1}], dan permutasi p_k yang dipakai partial_fit ditangkap (fungsi shuffle sklearn dibungkus,
    hasilnya tetap dari fungsi aslinya) sehingga cum_k = cum_{k-1}[p_k]. Struktur tiap epoch diperiksa."""

    def __init__(self, mlp, n: int):
        _wajib(hasattr(_mlp, "shuffle"), "sklearn tidak punya _multilayer_perceptron.shuffle (versi berbeda)")
        self.mlp, self.n, self.cum = mlp, n, np.arange(n)

    def epoch(self, Xs: np.ndarray, y: np.ndarray, classes: np.ndarray) -> None:
        _wajib(len(y) == self.n and len(Xs) == self.n, "jumlah baris berubah")
        asli, rek = _mlp.shuffle, []

        def rekam(a, random_state=None, **kw):
            out = asli(a, random_state=random_state, **kw)
            rek.append((np.array_equal(a, np.arange(len(a))), np.array(out)))
            return out

        _mlp.shuffle = rekam
        try:
            self.mlp.partial_fit(Xs[self.cum], y[self.cum], classes=classes)
        finally:
            _mlp.shuffle = asli
        _wajib(len(rek) == 1 and rek[0][0], f"struktur shuffle tak terduga: {len(rek)} panggilan")
        p = rek[0][1]
        _wajib(p.shape == (self.n,) and np.array_equal(np.sort(p), np.arange(self.n)),
               "keluaran shuffle bukan permutasi")
        self.cum = self.cum[p]


def gerbang0(Xs: np.ndarray, y: np.ndarray, classes: np.ndarray, seeds, n: int = G0_EPOCH, pabrik=None) -> dict:
    """Untuk tiap seed dan tiap epoch e=1..n: bobot, intersep, dan loss_curve_ loop == fit(max_iter=e), bit-identik."""
    pabrik = pabrik or buat_mlp
    hasil = {}
    for s in seeds:
        loop, per = Latih(pabrik(s), len(y)), {}
        for e in range(1, n + 1):
            loop.epoch(Xs, y, classes)
            a = pabrik(s, instance=False, max_iter=e)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")      # fit(max_iter=e) memberi ConvergenceWarning; tidak relevan
                a.fit(Xs, y)
            beda = bobot_sama(a, loop.mlp)
            _wajib(not beda, f"G0 gagal seed {s} epoch {e}: loop tidak identik dengan fit(max_iter={e}); "
                           f"beda: {beda}")
            per[str(e)] = {"identik": True, "loss": float(a.loss_curve_[-1]),
                           "diperiksa": "coefs_, intercepts_, loss_curve_ (kesamaan bit)"}
        hasil[str(s)] = per
        print(f"  G0 seed {s}: epoch 1..{n} bit-identik dengan fit; loss akhir {per[str(n)]['loss']:.8f}", flush=True)
    return hasil


def tahap1(data: Data, scaler, seeds, n_epoch: int, pabrik=None) -> dict:
    """Hanya baris latih dan val. Mengembalikan kurva per seed dan snapshot bobot tiap epoch (di memori)."""
    pabrik = pabrik or buat_mlp
    b_latih, b_val = data.baris("latih"), data.baris("val")
    Xs = scaler.transform(data.X[data.semua_baris_latih()])
    y = data.y_baris[data.semua_baris_latih()]
    classes = np.arange(data.K)
    out = {}
    for s in seeds:
        t0 = time.time()
        mlp = pabrik(s)
        loop = Latih(mlp, len(y))
        model = Gabung(scaler, mlp)
        k = {m: [] for m in ("latih_ba", "latih_f1", "val_en_ba", "val_en_f1", "val_semua_ba", "val_semua_f1")}
        snap = []
        for e in range(1, n_epoch + 1):
            loop.epoch(Xs, y, classes)
            snap.append(([c.copy() for c in mlp.coefs_], [i.copy() for i in mlp.intercepts_]))
            ids, pred = prediksi(data, model, b_latih)
            m = ringkas(data.y_file[ids], pred, data.kelas)
            k["latih_ba"].append(m["ba"]); k["latih_f1"].append(m["macro_f1"])
            ids, pred = prediksi(data, model, b_val)
            yv, en = data.y_file[ids], ~np.isin(data.ds_file[ids], E.INDO_DATASETS)
            m = ringkas(yv[en], pred[en], data.kelas)
            k["val_en_ba"].append(m["ba"]); k["val_en_f1"].append(m["macro_f1"])
            m = ringkas(yv, pred, data.kelas)
            k["val_semua_ba"].append(m["ba"]); k["val_semua_f1"].append(m["macro_f1"])
        k["n_val_en_file"] = int(en.sum())
        out[s] = {"kurva": k, "snap": snap, "mlp": mlp, "model": model}
        print(f"Tahap 1 seed {s}: {n_epoch} epoch dalam {time.time() - t0:.0f} dtk; "
              f"BA latih akhir {k['latih_ba'][-1]:.3f}, BA val Inggris akhir {k['val_en_ba'][-1]:.3f}", flush=True)
    return out


def seleksi(t1: dict, n_iter: dict) -> dict:
    """Epoch terpilih dan kontrol. Murni dari kurva latih/val; tidak membaca uji."""
    rata = np.mean([t1[s]["kurva"]["val_en_ba"] for s in t1], axis=0)
    bersama = pilih_epoch(rata)
    out = {}
    for s, h in t1.items():
        v = h["kurva"]["val_en_ba"]
        out[str(s)] = {**{m: [float(x) for x in h["kurva"][m]] for m in h["kurva"] if m != "n_val_en_file"},
                       "val_en_ba_halus": [float(x) for x in haluskan(v)],
                       "n_val_en_file": h["kurva"]["n_val_en_file"], "epoch_terpilih": pilih_epoch(v),
                       "epoch_bersama": bersama, "n_iter_baseline": int(n_iter[str(s)]),
                       "epoch_kontrol_stop": int(n_iter[str(s)]),
                       "epoch_kontrol_n_iter_min_16": int(n_iter[str(s)]) - SELISIH_N_ITER,
                       "epoch_akhir": MAX_EPOCH}
    return out


# ------------------------------------------------------------------ tahap 2
def ukur_uji(data: Data, model) -> dict:
    hasil = {}
    ids, pred = prediksi(data, model, data.baris("uji"))
    y, ds = data.y_file[ids], data.ds_file[ids]
    en = ~np.isin(ds, E.INDO_DATASETS)
    hasil["uji"] = {"bahasa=en": L.ukur(y[en], pred[en], data.kelas), "semua": L.ukur(y, pred, data.kelas)}
    ids, pred = prediksi(data, model, data.baris("uji_indo"))
    y, ds = data.y_file[ids], data.ds_file[ids]
    h = {"semua": L.ukur(y, pred, data.kelas)}
    for d in sorted(set(ds.tolist())):
        h[f"dataset={d}"] = L.ukur(y[ds == d], pred[ds == d], data.kelas)
    hasil["uji_indo"] = h
    return hasil


def tahap2(data: Data, t1: dict, sel: dict) -> dict:
    out = {}
    for s, h in t1.items():
        c = sel[str(s)]
        label = {"terpilih": c["epoch_terpilih"], "bersama": c["epoch_bersama"],
                 "kontrol_stop": c["epoch_kontrol_stop"], "kontrol_n_iter_min_16": c["epoch_kontrol_n_iter_min_16"],
                 "akhir": c["epoch_akhir"]}
        per_epoch = {}
        for e in sorted(set(label.values())):
            coefs, inter = h["snap"][e - 1]
            h["mlp"].coefs_, h["mlp"].intercepts_ = coefs, inter
            per_epoch[str(e)] = ukur_uji(data, h["model"])
        out[str(s)] = {"epoch_label": label, "per_epoch": per_epoch}
        print(f"Tahap 2 seed {s}: uji dibuka pada epoch {sorted(set(label.values()))}", flush=True)
    return out


# ------------------------------------------------------------------ protokol dan G1
def baca_baseline(akar: Path, seeds, kelas) -> dict:
    out = {}
    for s in seeds:
        p = akar / POLA_RUJUKAN.format(seed=s) / "laporan.json"
        _wajib(p.exists(), f"laporan rujukan belum ada: {p}")
        lap = json.loads(p.read_text(encoding="utf-8"))
        _wajib(lap["seed_model"] == s and lap["normalisasi"]["mode"] == "tidak"
               and lap["bobot_kelas"]["mode"] == "tidak", f"{p}: bukan baseline seed {s}")
        _wajib(lap["konfigurasi"]["kelas"] == kelas, f"{p}: kelas berbeda")
        en = lap["mode"]["riset"]["hasil"]["uji"]["terkalibrasi"]["bahasa=en"]
        _wajib(en["confusion"]["label"] == kelas and en["n_file"] == 440, f"{p}: kelompok uji Inggris tidak dikenal")
        out[str(s)] = {"ba_uji_inggris": ba_dari_confusion(en["confusion"]["baris_benar_kolom_prediksi"]),
                       "sha256_laporan": sha(p), "sidik_split": lap["sidik_split"], "sidik_kode": lap["sidik_kode"]}
    return out


def baca_n_iter(akar: Path, seeds) -> dict:
    lap = json.loads((akar / LAPORAN_E1).read_text(encoding="utf-8"))
    return {str(s): int(lap["rujukan_latih"][str(s)]["model"]["n_iter"]) for s in seeds}


def isi_protokol(akar: Path) -> dict:
    args, recs, aktif, e1, kelas = L.muat_indeks()
    base = baca_baseline(akar, SEED_MODEL, kelas)
    split = E.sidik_split(recs)
    kini = L.sidik_kode()
    for s, b in base.items():
        _wajib(b["sidik_split"] == split, f"baseline s{s}: sidik split berbeda dari indeks sekarang")
        _wajib(all(kini[k] == v for k, v in b["sidik_kode"].items()), f"baseline s{s}: kode berbeda dari run rujukan")
    cache = akar / CACHE_LAMA
    with np.load(cache, allow_pickle=False) as z:
        _wajib(str(z["kunci"]) == L.kunci_cache(aktif, args.augment), "cache lama tidak cocok dengan daftar file")
        fi, aug = z["fi"], z["aug"]
    sp = np.array([aktif[i].split for i in fi])
    n_lat = int((sp == "latih").sum())
    n_n = math.ceil(0.1 * n_lat)
    n_iter = baca_n_iter(akar, SEED_MODEL)
    return {
        "nama": "protokol_kurva_v2",
        "status": "dikunci sebelum run; aturan dan ambang tidak boleh diubah setelah hasil terlihat",
        "revisi": {"dari": PROTOKOL_V1, "sha256_v1": sha(akar / PROTOKOL_V1),
                   "alasan": "G0 v1 gagal di seed 42 epoch 2: fit() mengacak indeks menumpuk, partial_fit() mengacak "
                             "arange baru tiap panggilan (investigasi: bit-identik pada epoch 1, berbeda sejak "
                             "epoch 2, kembali bit-identik dengan urutan data kumulatif)",
                   "yang_berubah": ["urutan data per epoch (kumulatif)", "G0: 5 epoch, dibandingkan tiap epoch",
                                    "folder keluaran kurva_belajar_v2"],
                   "tidak_berubah": ["fitur, cache, split, hiperparameter, seed, max_epoch",
                                     "metrik dan aturan pemilihan epoch",
                                     "kriteria, aturan baca, aturan pembukaan data uji"]},
        "dibuat": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sifat": "eksploratif",
        "pertanyaan": "apakah BA val speaker-independent memuncak lalu turun; apakah pemilihan epoch dari val "
                      "menaikkan BA uji Inggris dibanding baseline 07D",
        "resep": {"fitur": E.features.FEATURE_VERSION, "cache": CACHE_LAMA, "model": "train_emotion.candidates(seed)"
                  "['mlp'], early_stopping dimatikan", "hiperparameter": hiperparameter(), "normalisasi": "tidak",
                  "bobot_kelas": "tidak", "skema_label": "empat", "kelas": kelas, "mode": "riset",
                  "scaler": "StandardScaler fit hanya pada semua baris latih (asli + augmentasi), seperti baseline",
                  "pelatihan": "MLPClassifier.partial_fit per epoch, seluruh baris latih, "
                  "random_state=RandomState(seed), data disajikan dalam urutan kumulatif "
                  "(ml.kurva_belajar_ser.Latih)",
                  "prediksi_per_file": "eval_ser.prob_per_file; BA/F1 dari loso_ser.ukur (argmax)"},
        "seed_model": list(SEED_MODEL), "max_epoch": MAX_EPOCH,
        "aturan_pilih": ATURAN_PILIH, "kriteria": KRITERIA, "aturan_baca": ATURAN_BACA,
        "kontrol": {"epoch": "n_iter baseline (stop) dan n_iter - 16 (batas bawah epoch bobot terbaik baseline)",
                    "n_iter_baseline": n_iter, "sumber_n_iter": LAPORAN_E1},
        "baseline_uji_inggris": {s: b["ba_uji_inggris"] for s, b in base.items()},
        "data": {"n_baris_latih": n_lat, "n_baris_latih_baseline_early_stopping": n_lat - n_n,
                 "n_baris_val_internal_baseline": n_n,
                 "catatan": "baseline menyisihkan ceil(0.1*n) baris acak (rumus sklearn); loop baru memakai semua"},
        "gerbang": {"G1": "kode, versi, cache, laporan rujukan, split, daftar file, hiperparameter, isi protokol sama",
                    "G0": "loop partial_fit (urutan kumulatif) bit-identik dengan fit(early_stopping=False, "
                          f"max_iter=e) setelah tiap epoch e=1..{G0_EPOCH}, untuk tiap seed "
                          "(coefs_, intercepts_, loss_curve_)"},
        "urutan": ["G1", "G0", "folder keluaran dibuat", "tahap 1 (latih+val saja) -> kurva.json",
                   "tahap 2 (uji dibuka hanya setelah kurva.json ada)"],
        "keluaran": KELUARAN,
        "berkas": {"sha256_cache_lama": sha(cache), "sha256_laporan_rujukan": {s: b["sha256_laporan"]
                                                                                for s, b in base.items()},
                   "sha256_laporan_e1": sha(akar / LAPORAN_E1)},
        "sidik_split_rujukan": split, "file": {"n_aktif": len(aktif)},
        "sidik_kode": sidik_kode(), "versi": L.versi(), "keterbatasan": KETERBATASAN,
    }


def periksa(pro: dict, akar: Path):
    """G1. Tanpa training dan tanpa inferensi."""
    kini = sidik_kode()
    beda = [k for k, v in pro["sidik_kode"].items() if kini.get(k) != v]
    _wajib(not beda, f"kode berubah sejak protokol dikunci: {beda}")
    _wajib(pro["versi"] == L.versi(), f"versi pustaka berbeda: {L.versi()} vs {pro['versi']}")
    _wajib(pro["seed_model"] == list(SEED_MODEL) and pro["max_epoch"] == MAX_EPOCH
           and pro["aturan_pilih"] == ATURAN_PILIH and pro["kriteria"] == KRITERIA
           and pro["aturan_baca"] == ATURAN_BACA and pro["keterbatasan"] == KETERBATASAN,
           "isi protokol tidak sesuai kode")
    _wajib(pro["resep"]["hiperparameter"] == hiperparameter(), "hiperparameter MLP berbeda dari protokol")
    _wajib(MLPClassifier._parameter_constraints["random_state"] == ["random_state"],
           "validasi random_state sklearn berubah")
    _wajib(sha(akar / PROTOKOL_V1) == pro["revisi"]["sha256_v1"], "arsip protokol v1 berubah")
    b = pro["berkas"]
    _wajib(sha(akar / CACHE_LAMA) == b["sha256_cache_lama"], "cache lama berubah")
    _wajib(sha(akar / LAPORAN_E1) == b["sha256_laporan_e1"], "laporan E1 berubah")
    args, recs, aktif, e1, kelas = L.muat_indeks()
    _wajib(kelas == pro["resep"]["kelas"], "daftar kelas berbeda")
    base = baca_baseline(akar, SEED_MODEL, kelas)
    split = E.sidik_split(recs)
    _wajib(split == pro["sidik_split_rujukan"], "sidik split berbeda dari protokol")
    for s, bs in base.items():
        _wajib(bs["sha256_laporan"] == b["sha256_laporan_rujukan"][s], f"laporan rujukan s{s} berubah")
        _wajib(bs["sidik_split"] == split, f"split baseline s{s} berbeda")
        _wajib(abs(bs["ba_uji_inggris"] - pro["baseline_uji_inggris"][s]) < 1e-12, f"BA baseline s{s} berbeda")
    _wajib(baca_n_iter(akar, SEED_MODEL) == pro["kontrol"]["n_iter_baseline"], "n_iter baseline berbeda")
    _wajib(all(1 <= n - SELISIH_N_ITER and n <= MAX_EPOCH for n in pro["kontrol"]["n_iter_baseline"].values()),
           "epoch kontrol di luar 1..max_epoch")
    _wajib(len(aktif) == pro["file"]["n_aktif"], "jumlah file aktif berbeda")
    with np.load(akar / CACHE_LAMA, allow_pickle=False) as z:
        _wajib(str(z["kunci"]) == L.kunci_cache(aktif, args.augment), "cache lama tidak cocok dengan daftar file")
        sp = np.array([aktif[i].split for i in z["fi"]])
    _wajib(int((sp == "latih").sum()) == pro["data"]["n_baris_latih"], "jumlah baris latih berbeda")
    _wajib(not (akar / pro["keluaran"]).exists(), f"keluaran {akar / pro['keluaran']} sudah ada (tidak ditimpa)")
    return args, aktif, kelas


# ------------------------------------------------------------------ laporan
def tulis_md(lap: dict, path: Path) -> None:
    def f(x):
        return f"{x:.3f}"

    k = lap["kriteria"]
    L_ = ["# TASK 09B: kurva belajar dengan validation speaker-independent", "",
          f"Protokol SHA-256: `{lap['sha256_protokol']}`. Eksploratif. G0: {lap['G0_ringkas']}.", "",
          f"**Kriteria utama (ΔBA uji Inggris ≥ {DELTA_MIN} pada ≥ {SEED_MIN} dari 5 seed): "
          f"{'LULUS' if k['lulus'] else 'TIDAK LULUS'}** ({k['n_seed_lulus']}/5 seed).", "",
          "| seed | epoch terpilih | BA val Inggris (halus) | BA latih | BA uji Inggris | baseline 07D | Δ | lulus |",
          "|---|---|---|---|---|---|---|---|"]
    for s, r in lap["per_seed"].items():
        L_.append(f"| {s} | {r['epoch_terpilih']} | {f(r['val_halus_terpilih'])} | {f(r['latih_ba_terpilih'])} | "
                  f"{f(r['uji_inggris_terpilih'])} | {f(r['baseline'])} | {r['delta']:+.3f} | "
                  f"{'ya' if r['lulus'] else 'tidak'} |")
    L_ += ["", "## BA uji Inggris pada epoch kontrol (deskriptif)", "",
           "| seed | n_iter-16 | n_iter | terpilih | bersama | 100 | baseline |", "|---|---|---|---|---|---|---|"]
    for s, r in lap["per_seed"].items():
        u = r["uji_inggris_per_label"]
        L_.append(f"| {s} | {f(u['kontrol_n_iter_min_16'])} | {f(u['kontrol_stop'])} | {f(u['terpilih'])} | "
                  f"{f(u['bersama'])} | {f(u['akhir'])} | {f(r['baseline'])} |")
    L_ += ["", "## Pertanyaan 1-4 (indikasi deskriptif)", ""]
    for q, h in lap["baca"].items():
        L_.append(f"- **{q}**: {'ya' if h['ya'] else 'tidak'} ({h['n_ya']}/5 seed). {h.get('catatan', '')}")
    L_ += ["", "## Indonesia (deskriptif, BA per dataset pada epoch terpilih, rata-rata ± sd 5 seed)", "",
           "| dataset | BA pada epoch terpilih | BA pada epoch n_iter baseline |", "|---|---|---|"]
    for d, r in lap["indonesia"].items():
        L_.append(f"| {d} | {r['terpilih'][0]:.3f} ± {r['terpilih'][1]:.3f} | {r['kontrol_stop'][0]:.3f} ± "
                  f"{r['kontrol_stop'][1]:.3f} |")
    L_ += ["", "Kurva lengkap per epoch ada di `kurva.json`.", "", "## Keterbatasan", ""]
    L_ += [f"- {x}" for x in lap["keterbatasan"]]
    path.write_text("\n".join(L_) + "\n", encoding="utf-8")


def gambar(sel: dict, out: Path) -> str | None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:   # matplotlib opsional
        return None
    fig, ax = plt.subplots(1, len(sel), figsize=(3.2 * len(sel), 3.2), sharey=True)
    for a, (s, c) in zip(np.atleast_1d(ax), sel.items()):
        e = np.arange(1, MAX_EPOCH + 1)
        a.plot(e, c["latih_ba"], label="latih", lw=1)
        a.plot(e, c["val_en_ba"], label="val Inggris", lw=0.6, alpha=0.5)
        a.plot(e, c["val_en_ba_halus"], label="val halus", lw=1.4)
        a.axvline(c["epoch_terpilih"], color="k", ls="--", lw=0.8)
        a.set_title(f"seed {s}", fontsize=9)
        a.set_xlabel("epoch")
    np.atleast_1d(ax)[0].set_ylabel("BA")
    np.atleast_1d(ax)[0].legend(fontsize=7)
    fig.tight_layout()
    p = out / "kurva.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p.name


def rangkum(sel: dict, t2: dict, pro: dict, g0: dict, sha_protokol: str) -> dict:
    per, uji_en, delta = {}, {}, []
    for s, c in sel.items():
        r = t2[s]
        u = {lab: r["per_epoch"][str(e)]["uji"]["bahasa=en"]["ba"] for lab, e in r["epoch_label"].items()}
        uji_en[s] = {e: r["per_epoch"][str(e)]["uji"]["bahasa=en"]["ba"] for e in r["epoch_label"].values()}
        e = c["epoch_terpilih"]
        d = u["terpilih"] - pro["baseline_uji_inggris"][s]
        delta.append(d)
        per[s] = {"epoch_terpilih": e, "val_halus_terpilih": c["val_en_ba_halus"][e - 1],
                  "latih_ba_terpilih": c["latih_ba"][e - 1], "uji_inggris_terpilih": u["terpilih"],
                  "baseline": pro["baseline_uji_inggris"][s], "delta": d, "lulus": d >= DELTA_MIN - 1e-12,
                  "uji_inggris_per_label": u}
    baca = baca_kurva(sel, uji_en)
    baca["Q3"] = {"ya": rangkum_kriteria(delta)["lulus"], "n_ya": rangkum_kriteria(delta)["n_seed_lulus"]}
    baca = {k: baca[k] for k in ("Q1", "Q2", "Q3", "Q4")}
    ind = {}
    for d in ("dataset=inesco", "dataset=indowave", "dataset=indo_actor"):
        ind[d] = {}
        for lab in ("terpilih", "kontrol_stop"):
            v = [t2[s]["per_epoch"][str(t2[s]["epoch_label"][lab])]["uji_indo"][d]["ba"] for s in sel]
            ind[d][lab] = [float(np.mean(v)), float(np.std(v, ddof=1))]
    return {"waktu": time.strftime("%Y%m%d_%H%M%S"), "sha256_protokol": sha_protokol,
            "G0": g0, "G0_ringkas": f"lolos ({len(g0)} seed, {G0_EPOCH} epoch bit-identik)",
            "kriteria": rangkum_kriteria(delta), "per_seed": per, "baca": baca, "indonesia": ind,
            "keterbatasan": pro["keterbatasan"], "versi": L.versi(), "sidik_kode": sidik_kode()}


def persiapan(pro: dict, akar: Path):
    args, aktif, kelas = periksa(pro, akar)                                    # G1
    cache = akar / CACHE_LAMA
    _wajib(cache.exists(), f"cache lama tidak ada: {cache}")                   # jangan sampai mengekstrak ulang
    X, fi, aug, _ = E.ekstrak(aktif, args.augment, args.jobs, cache)
    data = Data(X, fi, aug, aktif, kelas)
    lat = data.semua_baris_latih()
    return data, lat, StandardScaler().fit(X[lat])


def g0_saja(pro: dict, akar: Path) -> dict:
    """G1 + G0. Hanya baris latih; tidak ada folder atau berkas yang dibuat."""
    data, lat, scaler = persiapan(pro, akar)
    print("G0: loop partial_fit (urutan kumulatif) vs fit…", flush=True)
    return gerbang0(scaler.transform(data.X[lat]), data.y_baris[lat], np.arange(data.K), SEED_MODEL)


def jalankan(pro: dict, akar: Path, sha_protokol: str) -> dict:
    t0 = time.time()
    data, lat, scaler = persiapan(pro, akar)                                   # G1
    print("G0: loop partial_fit (urutan kumulatif) vs fit…", flush=True)
    g0 = gerbang0(scaler.transform(data.X[lat]), data.y_baris[lat], np.arange(data.K), SEED_MODEL)   # G0
    out = akar / pro["keluaran"]
    out.mkdir(parents=False, exist_ok=False)
    t1 = tahap1(data, scaler, SEED_MODEL, pro["max_epoch"])
    sel = seleksi(t1, pro["kontrol"]["n_iter_baseline"])
    berkas_kurva = out / "kurva.json"
    berkas_kurva.write_text(json.dumps({"sha256_protokol": sha_protokol, "G0": g0, "seleksi": sel},
                                       indent=1, ensure_ascii=False), encoding="utf-8")
    print("Epoch terpilih (dari val):", {s: c["epoch_terpilih"] for s, c in sel.items()}, flush=True)
    data.buka_uji(berkas_kurva)
    sel_baca = json.loads(berkas_kurva.read_text(encoding="utf-8"))["seleksi"]      # pilihan dibaca dari disk
    t2 = tahap2(data, t1, sel_baca)
    lap = rangkum(sel_baca, t2, pro, g0, sha_protokol)
    lap["grafik"] = gambar(sel_baca, out)
    lap["hasil_uji"] = t2
    lap["durasi_jalan_dtk"] = round(time.time() - t0, 1)
    (out / "laporan.json").write_text(json.dumps(E._js(lap), indent=2, ensure_ascii=False), encoding="utf-8")
    tulis_md(lap, out / "laporan.md")
    k = lap["kriteria"]
    print(f"Kriteria utama: {'LULUS' if k['lulus'] else 'TIDAK LULUS'} ({k['n_seed_lulus']}/5 seed), "
          f"delta per seed {[round(d, 3) for d in k['delta_per_seed']]}\nLaporan: {out}")
    return lap


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    aksi = ap.add_mutually_exclusive_group(required=True)
    aksi.add_argument("--buat-protokol", action="store_true", dest="buat")
    aksi.add_argument("--periksa", action="store_true")
    aksi.add_argument("--g0", action="store_true", help="G1 + G0 saja; tidak menulis berkas")
    aksi.add_argument("--jalankan", action="store_true")
    ap.add_argument("--protokol", type=Path, default=PROTOKOL, help="folder protokol = folder cache, rujukan, keluaran")
    args = ap.parse_args(argv)
    protokol = args.protokol.resolve()
    os.chdir(AKAR_BACKEND)   # path dataset relatif, sama persis dengan run TASK 07D
    akar = protokol.parent
    try:
        if args.buat:
            _wajib(not protokol.exists(), f"{protokol} sudah ada (tidak ditimpa)")
            _wajib(not (akar / KELUARAN).exists(), "folder keluaran sudah ada: protokol harus dibuat sebelum run")
            isi = isi_protokol(akar)
            with open(protokol, "x", encoding="utf-8") as fh:
                json.dump(isi, fh, indent=2, ensure_ascii=False)
            print(f"Protokol ditulis: {protokol}\nSHA-256: {sha(protokol)}")
            return None
        pro = json.loads(protokol.read_text(encoding="utf-8"))
        if args.periksa:
            periksa(pro, akar)
            print("PERIKSA (G1) LULUS: kode, versi, cache, laporan rujukan, split, hiperparameter, "
                  "dan isi protokol sesuai.")
            return None
        if args.g0:
            g0_saja(pro, akar)
            print(f"G1 DAN G0 LULUS: {G0_EPOCH} epoch x {len(SEED_MODEL)} seed bit-identik dengan fit.")
            return None
        return jalankan(pro, akar, sha(protokol))
    except (L.GerbangGagal, E.KebocoranData) as exc:
        raise SystemExit(f"DIHENTIKAN: {exc}")


if __name__ == "__main__":
    main()
