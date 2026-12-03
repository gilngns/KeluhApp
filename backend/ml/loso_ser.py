"""E1: batas atas dalam-domain SER (leave-one-speaker-out) dengan resep baseline apa adanya.

Pertanyaan: seberapa tinggi BA yang bisa dicapai fitur em-feat-v1 + MLP baseline bila latih dan uji berasal dari
dataset yang sama (penutur tetap disjoint), dibandingkan model lintas-domain TASK 07D pada FILE UJI YANG SAMA?
Eksploratif. Tidak menyentuh model produksi, tidak mengubah eval_ser/agregat_ser/banding_ser (hanya mengimpor).

  E1-A INESCO   : 4 penutur uji x 5 lipatan kalimat = 20 model per seed. Latih = 3 penutur lain DAN 4 lipatan
                  kalimat lain, sehingga uji disjoint penutur sekaligus kalimat. Tiap file diuji tepat sekali.
  E1-B IndoWave : leave-one-speaker-out, 10 model per seed. Identitas kalimat tidak tersedia.
  E1-C aktor    : dilewati (hanya 2 penutur).
  Rujukan       : model lintas-domain TASK 07D dilatih ulang dari cache lama untuk 5 seed.
  Kontrol       : peluang, dan regresi logistik pada satu fitur (durasi setelah trim) dengan lipatan yang sama.

Urutan --jalankan (berhenti keras pada gerbang pertama yang gagal):
  1. protokol, sidik kode, cache lama, laporan rujukan, daftar file, lipatan
  2. GERBANG 1: confusion matrix model rujukan identik dengan run_norm_base_s{seed}/laporan.json (5 seed)
  3. ekstraksi cache E1 baru (INESCO + IndoWave, dengan augmentasi)
  4. GERBANG 2: baris fitur asli cache E1 identik bit per bit dengan cache lama
  5. baru kemudian folder keluaran dibuat dan model dalam-domain dilatih

Perintah (dari folder backend):
  python -m ml.loso_ser --buat-protokol   # menulis protokol_e1_v1.json (ditolak bila sudah ada)
  python -m ml.loso_ser --periksa         # statis: tanpa decode, ekstraksi, training, atau inferensi
  python -m ml.loso_ser --jalankan        # menjalankan E1
Tidak ada berkas yang ditimpa. Folder run TASK 07D dan cache lama hanya dibaca.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import platform
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import scipy
import sklearn
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

AKAR_BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR_BACKEND))
from app import audio as audio_io  # noqa: E402
from app import features  # noqa: E402
from app.config import settings  # noqa: E402
from ml import eval_ser as E  # noqa: E402
from ml import train_emotion as te  # noqa: E402

PROTOKOL = AKAR_BACKEND / "data" / "eksperimen" / "eval_ser" / "protokol_e1_v1.json"
ARGUMEN_DASAR = ("--ravdess data/ravdess --crema data/crema --indowave data/indowave "
                 "--indo-actor data/indo_actor --inesco data/inesco --augment "
                 "--cache data/eksperimen/eval_ser/fitur_v1.npz")
SEED_MODEL = (42, 7, 2027, 11, 123)
SEED_SPLIT = 42
N_LIPATAN_KALIMAT = 5
DOMAIN = ("inesco", "indowave")
CACHE_LAMA = "fitur_v1.npz"
CACHE_E1 = "fitur_e1_v1.npz"
KELUARAN = "e1_dalam_domain_v1"
POLA_RUJUKAN = "run_norm_base_s{seed}"
# file uji yang dipakai bersama oleh lengan dalam-domain dan rujukan lintas-domain
PEMBICARA_BANDING = {
    "inesco": tuple(f"inesco_{s}" for s in E.INESCO_PENUTUR),
    "indowave": tuple(f"indowave_{s}" for s in ("03", "04", "06", "09", "10")),
}
BA_TEKS_SAJA_INESCO = 0.633  # dari audit TASK 08B (lipatan E2-C, BUKAN lipatan E1): hanya rujukan
BERKAS_KODE = ("ml/loso_ser.py", "ml/eval_ser.py", "ml/train_emotion.py", "app/features.py", "app/audio.py",
               "app/config.py")
ATURAN_BACA = {
    "delta": "BA dalam-domain (rata-rata 5 seed) dikurangi BA lintas-domain (rata-rata 5 seed), file uji sama",
    "delta_besar": 0.15,
    "delta_kecil": 0.05,
    "jarak_min_dari_durasi": 0.05,
    "pergeseran_domain_berperan_besar": "delta >= 0.15 DAN BA dalam >= BA durasi-saja + 0.05",
    "tak_terbedakan_dari_isyarat_durasi_isi": "delta >= 0.15 TETAPI BA dalam < BA durasi-saja + 0.05",
    "campuran": "0.05 <= delta < 0.15",
    "indikasi_batas_fitur_model": "delta < 0.05",
    "sifat": "indikasi awal, bukan bukti kausal",
}
KETERBATASAN = [
    "Eksploratif. Hasil E1 tidak boleh digabung atau diperingkat bersama baseline TASK 07D seolah split-nya sama.",
    "Ukuran latih berbeda jauh: sekitar 1440 file (INESCO) atau 216 file (IndoWave) vs 4496 file (lintas-domain).",
    "INESCO: model dalam-domain punya 3 keluaran, model lintas-domain 4 (ada netral). BA terbatas 3 kelas "
    "dilaporkan deskriptif.",
    "INESCO: negatif_aktif di dalam-domain hanya anger, sedangkan model lintas-domain belajar anger+fear+disgust "
    "(terutama dari bahasa Inggris). Delta BA memuat ketidaksamaan label ini, tidak hanya pergeseran domain.",
    "INESCO: kalimat terikat emosi. Lipatan kalimat mencegah kalimat uji terlihat saat latih, tetapi gaya isi per "
    "emosi (durasi, pilihan kata) tetap bisa menjadi isyarat.",
    f"BA teks-saja INESCO {BA_TEKS_SAJA_INESCO} berasal dari lipatan audit lain; hanya rujukan. Bila BA "
    "dalam-domain di bawahnya, jangan klaim emosi akustik melampaui isyarat isi.",
    "IndoWave: tidak ada identitas kalimat, jadi kebocoran isi tidak bisa diperiksa; tidak diklaim bebas.",
    "IndoWave: rujukan lintas-domain bukan murni lintas-domain (aktor IndoWave lain ikut dilatih).",
    "Early stopping memakai 10 % baris latih acak (termasuk augmentasi/potongan dari file yang sama), sehingga "
    "best_validation_score_ optimistis dan BUKAN metrik generalisasi (opsi A: resep baseline dipertahankan).",
    "Akurasi/BA latih dihitung pada file latih asli, termasuk yang dipakai early stopping; hanya deskriptif.",
    "Hanya mode riset. Penolakan durasi produksi (min_seconds) akan membuang sebagian besar file INESCO.",
    "4 penutur (INESCO) dan 10 penutur (IndoWave) akting; tidak mewakili pengguna nyata.",
    "E1-C (aktor Indonesia) tidak dijalankan: 2 penutur.",
]


class GerbangGagal(RuntimeError):
    """Prasyarat atau gerbang tidak terpenuhi. Proses berhenti; tidak ada hasil parsial yang diberi verdict."""


def _wajib(syarat: bool, pesan: str) -> None:
    if not syarat:
        raise GerbangGagal(pesan)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj).encode()).hexdigest()


def sidik_kode() -> dict:
    return {r: sha(AKAR_BACKEND / r) for r in BERKAS_KODE}


def versi() -> dict:
    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "scikit-learn": sklearn.__version__}


# ------------------------------------------------------------------ indeks & lipatan (tanpa membaca audio)
def muat_indeks():
    """Daftar file persis seperti TASK 07D (fungsi eval_ser yang sama), plus salinan INESCO+IndoWave untuk E1."""
    args = E.build_parser().parse_args(ARGUMEN_DASAR.split())
    args.seed_model = args.seed
    recs = E.kumpulkan(args)
    E.tetapkan_split(recs, args)
    E.periksa_kebocoran(recs, args.kalimat == "ketat")
    aktif = [r for r in recs if r.split in E.SEMUA_SPLIT]
    kelas = sorted({r.target for r in recs})
    # salinan: split="latih" hanya agar E.ekstrak memberi augmentasi ke semua file; objek rujukan tidak berubah
    e1 = [dataclasses.replace(r, split="latih") for r in recs if r.dataset in DOMAIN]
    return args, recs, aktif, e1, kelas


def kunci_cache(aktif, augment: bool) -> str:
    """Salinan rumus kunci E.ekstrak, untuk memeriksa cache tanpa memicu ekstraksi."""
    tugas = [(r.path, bool(augment and r.split == "latih")) for r in aktif]
    return _hash([features.FEATURE_VERSION, te.MAX_SEGMENTS_PER_FILE, settings.segment_seconds, settings.sample_rate,
                  [(p.resolve().as_posix(), a) for p, a in tugas]])


def lipatan_kalimat_inesco(e1) -> dict[str, int]:
    rr = [r for r in e1 if r.dataset == "inesco"]
    label = {}
    for r in rr:
        _wajib(bool(r.kalimat), f"INESCO tanpa identitas kalimat: {r.path}")
        _wajib(label.setdefault(r.kalimat, r.target) == r.target, f"kalimat dengan dua emosi: {r.kalimat}")
    rng = E._rng(SEED_SPLIT, "e1", "inesco", "kalimat")
    hasil = {}
    for c in sorted(set(label.values())):
        ks = sorted(k for k, v in label.items() if v == c)
        for j, i in enumerate(rng.permutation(len(ks))):
            hasil[ks[i]] = j % N_LIPATAN_KALIMAT
    return hasil


def lipatan(e1) -> dict[str, list[dict]]:
    """Per dataset: daftar {nama, pembicara_uji, latih (indeks file), uji (indeks file)}."""
    lk = lipatan_kalimat_inesco(e1)
    out = {}
    for ds in DOMAIN:
        idx = [i for i, r in enumerate(e1) if r.dataset == ds]
        daftar = []
        for s in sorted({e1[i].pembicara for i in idx}):
            for f in range(N_LIPATAN_KALIMAT) if ds == "inesco" else (None,):
                uji = [i for i in idx if e1[i].pembicara == s and (f is None or lk[e1[i].kalimat] == f)]
                latih = [i for i in idx if e1[i].pembicara != s and (f is None or lk[e1[i].kalimat] != f)]
                daftar.append({"nama": f"{ds}/{s}" + ("" if f is None else f"/kal{f}"), "pembicara_uji": s,
                               "latih": latih, "uji": uji})
        out[ds] = daftar
    return out


def periksa_lipatan(e1, lip) -> dict:
    ringkas = {}
    for ds, daftar in lip.items():
        semua = [i for i, r in enumerate(e1) if r.dataset == ds]
        diuji = Counter(i for l in daftar for i in l["uji"])
        _wajib(set(diuji) == set(semua) and set(diuji.values()) == {1}, f"{ds}: tiap file harus diuji tepat sekali")
        kelas_ds = {e1[i].target for i in semua}
        for l in daftar:
            a, b = l["latih"], l["uji"]
            _wajib(bool(a) and bool(b), f"{l['nama']}: latih/uji kosong")
            _wajib(all(e1[i].dataset == ds for i in a + b), f"{l['nama']}: file dataset lain ikut")
            _wajib(not set(a) & set(b), f"{l['nama']}: file bocor")
            _wajib({e1[i].pembicara for i in b} == {l["pembicara_uji"]}, f"{l['nama']}: penutur uji campur")
            _wajib(l["pembicara_uji"] not in {e1[i].pembicara for i in a}, f"{l['nama']}: penutur bocor")
            kal_a = {e1[i].kalimat for i in a if e1[i].kalimat}
            _wajib(not kal_a & {e1[i].kalimat for i in b if e1[i].kalimat}, f"{l['nama']}: kalimat bocor")
            _wajib({e1[i].target for i in a} == kelas_ds, f"{l['nama']}: ada kelas hilang di latih")
        n_a, n_b = [len(l["latih"]) for l in daftar], [len(l["uji"]) for l in daftar]
        ringkas[ds] = {
            "n_model_per_seed": len(daftar), "n_file": len(semua), "kelas": sorted(kelas_ds),
            "latih_file_min_maks": [min(n_a), max(n_a)], "uji_file_min_maks": [min(n_b), max(n_b)],
            "sha256": _hash([[l["nama"], sorted(e1[i].path.as_posix() for i in l["latih"]),
                              sorted(e1[i].path.as_posix() for i in l["uji"])] for l in daftar]),
        }
    return ringkas


def daftar_file_e1(e1) -> dict:
    return {"n_file": len(e1), "per_dataset": dict(Counter(r.dataset for r in e1)),
            "sha256": _hash([(r.path.as_posix(), r.dataset, r.pembicara, r.target, r.kalimat) for r in e1])}


# ------------------------------------------------------------------ metrik
def ukur(y: np.ndarray, pred: np.ndarray, kelas: list[str]) -> dict:
    """Definisi sama dengan eval_ser.metrik: BA & macro-F1 atas kelas yang ADA di label benar."""
    K = len(kelas)
    C = np.zeros((K, K), np.int64)
    np.add.at(C, (y, pred), 1)
    sup, kol, benar = C.sum(1), C.sum(0), np.diag(C)
    ada = np.flatnonzero(sup)
    recall = benar[ada] / sup[ada]
    f1 = 2 * benar[ada] / (sup[ada] + kol[ada])
    return {"n_file": int(len(y)), "ba": float(recall.mean()), "macro_f1": float(f1.mean()),
            "ba_peluang": 1.0 / len(ada), "recall": {kelas[c]: float(r) for c, r in zip(ada, recall)},
            "confusion": {"label": kelas, "baris_benar_kolom_prediksi": C.tolist()}}


def per_pembicara(y, pred, spk, kelas) -> dict:
    per = {s: ukur(y[spk == s], pred[spk == s], kelas) for s in sorted(set(spk.tolist()))}
    return {"gabungan": ukur(y, pred, kelas), "per_pembicara": per,
            "ba_rata_per_pembicara": float(np.mean([m["ba"] for m in per.values()]))}


def antar_seed(nilai) -> dict:
    v = np.asarray(nilai, float)
    return {"rata": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0,
            "min": float(v.min()), "maks": float(v.max()), "per_seed": [float(x) for x in v]}


def baca_delta(delta: float, ba_dalam: float, ba_durasi: float, aturan: dict) -> str:
    tol = 1e-12
    if delta >= aturan["delta_besar"] - tol:
        if ba_dalam >= ba_durasi + aturan["jarak_min_dari_durasi"] - tol:
            return "pergeseran_domain_berperan_besar"
        return "tak_terbedakan_dari_isyarat_durasi_isi"
    if delta >= aturan["delta_kecil"] - tol:
        return "campuran"
    return "indikasi_batas_fitur_model"


# ------------------------------------------------------------------ gerbang
def banding_confusion(lap: dict, bagian: dict, kelas: list[str]) -> tuple[int, list[str]]:
    """Confusion model rujukan yang dilatih ulang vs laporan 07D (mode riset, semua split & kelompok)."""
    hasil = lap["mode"]["riset"]["hasil"]
    n, beda = 0, []
    for s in E.EVAL_SPLITS:
        b = bagian[s]
        grup = dict(E.per_kelompok(b))
        for jenis in ("mentah", "terkalibrasi"):
            if set(hasil[s][jenis]) != set(grup):
                beda.append(f"{s}/{jenis}: himpunan kelompok berbeda {sorted(hasil[s][jenis])} vs {sorted(grup)}")
                continue
            for g, m in grup.items():
                ref = hasil[s][jenis][g]["confusion"]
                ulang = ukur(b.y[m], b.P[m].argmax(1), kelas)["confusion"]
                n += 1
                if ref != ulang:
                    beda.append(f"{s}/{jenis}/{g}: rujukan {ref['baris_benar_kolom_prediksi']} != ulang "
                                f"{ulang['baris_benar_kolom_prediksi']}")
    return n, beda


def baris_asli_per_file(X, fi, aug) -> dict[int, np.ndarray]:
    asli = np.flatnonzero(~aug)
    urut = asli[np.argsort(fi[asli], kind="stable")]
    ids, mulai = np.unique(fi[urut], return_index=True)
    return {int(f): X[b] for f, b in zip(ids, np.split(urut, mulai[1:]))}


def banding_fitur(e1, e1_cache, aktif, lama_cache) -> dict:
    """GERBANG 2: untuk tiap file E1, baris asli (non-augmentasi) identik bit per bit dengan cache lama."""
    X, fi, aug, gagal = e1_cache
    Xl, fil, augl, gagal_l = lama_cache
    _wajib(X.dtype == Xl.dtype and X.shape[1] == Xl.shape[1], f"tipe/dimensi fitur beda: {X.dtype} {X.shape}")
    baru, lama = baris_asli_per_file(X, fi, aug), baris_asli_per_file(Xl, fil, augl)
    posisi = {r.path.as_posix(): i for i, r in enumerate(aktif)}
    beda, n_baris = [], 0
    for i, r in enumerate(e1):
        p = r.path.as_posix()
        if p not in posisi:
            beda.append(f"{p}: tidak ada di daftar cache lama")
            continue
        a, b = baru.get(i), lama.get(posisi[p])
        if a is None and b is None:
            continue  # gagal di kedua cache (diperiksa juga lewat daftar gagal di bawah)
        if a is None or b is None or a.shape != b.shape or a.tobytes() != b.tobytes():
            selisih = (f"maks |selisih| {np.abs(a - b).max():.3g}"
                       if a is not None and b is not None and a.shape == b.shape
                       else f"bentuk {None if a is None else a.shape} vs {None if b is None else b.shape}")
            beda.append(f"{p}: {selisih}")
        else:
            n_baris += len(a)
    _wajib(not beda, f"GERBANG 2 gagal: {len(beda)} file berbeda dari cache lama, contoh: {beda[:5]}")
    nama = {r.path.name for r in e1}
    g_baru = sorted(Path(g.split(": ")[0]).name for g in gagal)
    g_lama = sorted(n for n in (Path(g.split(": ")[0]).name for g in gagal_l) if n in nama)
    _wajib(g_baru == g_lama, f"GERBANG 2 gagal: daftar file gagal berbeda: {g_baru[:5]} vs {g_lama[:5]}")
    return {"n_file": len(e1), "n_baris_asli_identik": n_baris, "n_file_gagal": len(g_baru)}


# ------------------------------------------------------------------ protokol
def buat_isi_protokol(akar: Path) -> dict:
    _, recs, aktif, e1, kelas = muat_indeks()
    lip = lipatan(e1)
    rujukan = {}
    for s in SEED_MODEL:
        p = akar / POLA_RUJUKAN.format(seed=s) / "laporan.json"
        _wajib(p.exists(), f"laporan rujukan belum ada: {p}")
        lap = json.loads(p.read_text(encoding="utf-8"))
        _wajib(lap["seed_model"] == s and lap["normalisasi"]["mode"] == "tidak"
               and lap["bobot_kelas"]["mode"] == "tidak", f"{p}: bukan run baseline seed {s}")
        _wajib(lap["sidik_split"] == E.sidik_split(recs), f"{p}: sidik split berbeda dari indeks sekarang")
        kini = sidik_kode()
        _wajib(all(kini[k] == v for k, v in lap["sidik_kode"].items()), f"{p}: kode berbeda dari saat run rujukan")
        _wajib(lap["konfigurasi"]["kelas"] == kelas, f"{p}: daftar kelas berbeda")
        rujukan[str(s)] = sha(p)
    return {
        "nama": "protokol_e1_v1",
        "status": "dikunci sebelum run pertama; aturan baca tidak boleh diubah setelah hasil terlihat",
        "dibuat": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sifat": "eksploratif",
        "pertanyaan": "batas atas dalam-domain em-feat-v1 + MLP baseline vs lintas-domain TASK 07D, file uji sama",
        "resep": {"fitur": features.FEATURE_VERSION, "augmentasi": "train_emotion._featurize, hanya file latih "
                  "tiap lipatan yang dipakai baris augmentasinya", "model": "train_emotion.candidates(seed)['mlp']",
                  "normalisasi": "tidak", "bobot_kelas": "tidak", "skema_label": "empat",
                  "prediksi_per_file": "eval_ser.prob_per_file (mode riset)", "kelas": kelas,
                  "preprocessing": "StandardScaler di dalam pipeline, fit hanya pada baris latih lipatan"},
        "early_stopping": "opsi A: dipertahankan seperti baseline; best_validation_score_ dicatat sebagai optimistis "
                          "dan bukan metrik generalisasi",
        "seed_model": list(SEED_MODEL),
        "seed_split": SEED_SPLIT,
        "argumen_dasar": ARGUMEN_DASAR,
        "file_e1": daftar_file_e1(e1),
        "lipatan": periksa_lipatan(e1, lip),
        "n_lipatan_kalimat_inesco": N_LIPATAN_KALIMAT,
        "e1c": "dilewati: aktor Indonesia hanya 2 penutur",
        "pembicara_banding": {k: list(v) for k, v in PEMBICARA_BANDING.items()},
        "metrik": ["ba", "macro_f1", "recall per kelas", "confusion", "per penutur", "gabungan",
                   "rata-rata per penutur", "rata-rata dan sd antar-seed (ddof=1)", "ba/akurasi latih per file asli"],
        "kontrol": {"peluang": "1 / jumlah kelas yang ada", "durasi_saja": "StandardScaler + LogisticRegression("
                    "max_iter=1000) pada durasi setelah trim_silence; lipatan sama; file latih asli"},
        "aturan_baca": ATURAN_BACA,
        "ba_teks_saja_inesco_rujukan": BA_TEKS_SAJA_INESCO,
        "gerbang": ["1: confusion mode riset model rujukan identik dengan laporan baseline 07D (5 seed); bila tidak, "
                    "berhenti sebelum ekstraksi dan laporkan",
                    "2: baris fitur asli cache E1 identik bit per bit dengan cache lama; bila tidak, berhenti "
                    "sebelum training dalam-domain"],
        "berkas": {"cache_lama": CACHE_LAMA, "sha256_cache_lama": sha(akar / CACHE_LAMA), "cache_e1": CACHE_E1,
                   "keluaran": KELUARAN, "pola_rujukan": POLA_RUJUKAN, "sha256_laporan_rujukan": rujukan},
        "sidik_split_rujukan": E.sidik_split(recs),
        "sidik_kode": sidik_kode(),
        "versi": versi(),
        "keterbatasan": KETERBATASAN,
    }


def periksa(pro: dict, akar: Path):
    """Semua prasyarat yang bisa diperiksa tanpa decode audio, ekstraksi, training, atau inferensi."""
    kini = sidik_kode()
    beda = [k for k, v in pro["sidik_kode"].items() if kini.get(k) != v]
    _wajib(not beda, f"kode berubah sejak protokol dikunci: {beda}")
    _wajib(pro["versi"] == versi(), f"versi pustaka berbeda dari protokol: {versi()} vs {pro['versi']}")
    _wajib(pro["aturan_baca"] == ATURAN_BACA and pro["seed_model"] == list(SEED_MODEL)
           and pro["argumen_dasar"] == ARGUMEN_DASAR, "isi protokol tidak sesuai kode")
    b = pro["berkas"]
    _wajib(sha(akar / b["cache_lama"]) == b["sha256_cache_lama"], "cache lama berubah")
    for s, h in b["sha256_laporan_rujukan"].items():
        _wajib(sha(akar / b["pola_rujukan"].format(seed=s) / "laporan.json") == h, f"laporan rujukan s{s} berubah")
    args, recs, aktif, e1, kelas = muat_indeks()
    _wajib(E.sidik_split(recs) == pro["sidik_split_rujukan"], "sidik split rujukan berbeda")
    _wajib(daftar_file_e1(e1) == pro["file_e1"], "daftar file E1 berbeda dari protokol")
    lip = lipatan(e1)
    _wajib(periksa_lipatan(e1, lip) == pro["lipatan"], "lipatan berbeda dari protokol")
    with np.load(akar / b["cache_lama"], allow_pickle=False) as z:
        _wajib(str(z["kunci"]) == kunci_cache(aktif, args.augment), "cache lama tidak cocok dengan daftar file")
    _wajib(not (akar / b["keluaran"]).exists(), f"keluaran {akar / b['keluaran']} sudah ada (tidak ditimpa)")
    return args, aktif, e1, kelas, lip


# ------------------------------------------------------------------ rujukan lintas-domain
def _info_model(model) -> dict:
    akhir = model[-1] if hasattr(model, "__getitem__") else model
    es = getattr(akhir, "best_validation_score_", None)
    n = getattr(akhir, "n_iter_", None)
    return {"n_iter": None if n is None else int(n),
            "skor_early_stopping_OPTIMISTIS_bukan_generalisasi": None if es is None else float(es)}


def _latih_ukur(model, X, fi, aug, file_latih, daftar, kelas) -> dict:
    """BA & akurasi per file pada file latih ASLI (tanpa augmentasi)."""
    baris = np.flatnonzero(np.isin(fi, file_latih) & ~aug)
    ids, P = E.prob_per_file(model, X, fi, baris, len(kelas))
    y = np.array([kelas.index(daftar[i].target) for i in ids])
    pred = P.argmax(1)
    return {"n_file": int(len(y)), "ba": ukur(y, pred, kelas)["ba"], "akurasi": float((y == pred).mean())}


def rujukan_lintas(args, aktif, kelas, akar: Path, pro: dict) -> dict:
    """Latih ulang baseline 07D dari cache lama; GERBANG 1 per seed sebelum lanjut ke seed berikutnya."""
    b = pro["berkas"]
    cache = akar / b["cache_lama"]
    _wajib(cache.exists(), f"cache lama tidak ada: {cache}")  # jangan sampai E.ekstrak mengekstrak ulang
    X, fi, aug, gagal = E.ekstrak(aktif, args.augment, args.jobs, cache)
    k_idx = {c: i for i, c in enumerate(kelas)}
    split = np.array([aktif[i].split for i in fi])
    y = np.array([k_idx[aktif[i].target] for i in fi], np.int64)
    latih = split == "latih"
    baris = {s: np.flatnonzero((split == s) & ~aug) for s in E.EVAL_SPLITS}
    file_latih = np.unique(fi[latih])
    per_seed = {}
    for s in pro["seed_model"]:
        print(f"Rujukan lintas-domain seed {s}: melatih pada {int(latih.sum()):,} baris…", flush=True)
        model = te.candidates(s)["mlp"]
        model.fit(X[latih], y[latih])
        bagian = E.bangun_bagian(model, X, fi, baris, aktif, k_idx, len(kelas))
        lap = json.loads((akar / b["pola_rujukan"].format(seed=s) / "laporan.json").read_text(encoding="utf-8"))
        n, beda = banding_confusion(lap, bagian, kelas)
        _wajib(not beda, f"GERBANG 1 gagal pada seed {s}: {len(beda)}/{n} confusion berbeda. Kode, cache, laporan, "
                         f"split, dan versi sudah cocok dengan protokol, versi {versi()}. Contoh: {beda[:6]}")
        print(f"  GERBANG 1 seed {s}: {n} confusion identik", flush=True)
        u = bagian["uji_indo"]
        ids = np.unique(fi[baris["uji_indo"]])
        per_seed[s] = {"n_confusion_identik": n, "latih": _latih_ukur(model, X, fi, aug, file_latih, aktif, kelas),
                       "model": _info_model(model), "path": [aktif[i].path.as_posix() for i in ids],
                       "y": u.y, "P": u.P, "pembicara": u.pembicara, "dataset": u.dataset}
    return {"per_seed": per_seed, "cache": (X, fi, aug, gagal)}


# ------------------------------------------------------------------ dalam-domain
def dalam_domain(X, fi, aug, e1, lip_ds, kelas, seed: int) -> dict:
    """Satu seed, satu dataset. Mengembalikan prediksi tiap file uji (tiap file tepat sekali) + info per model."""
    k_idx = {c: i for i, c in enumerate(kelas)}
    y_baris = np.array([k_idx[e1[i].target] for i in fi], np.int64)
    P_semua, info = {}, []
    for l in lip_ds:
        latih = np.isin(fi, l["latih"])                       # asli + augmentasi file latih
        uji = np.flatnonzero(np.isin(fi, l["uji"]) & ~aug)    # hanya baris asli file uji
        _wajib(not np.isin(fi[latih], l["uji"]).any(), f"{l['nama']}: baris file uji masuk latih")
        model = te.candidates(seed)["mlp"]
        model.fit(X[latih], y_baris[latih])
        ids, P = E.prob_per_file(model, X, fi, uji, len(kelas))
        for i, p in zip(ids, P):
            _wajib(int(i) not in P_semua, f"{l['nama']}: file diuji dua kali")
            P_semua[int(i)] = p
        info.append({"nama": l["nama"], "n_file_latih": int(len(np.unique(fi[latih]))),
                     "n_baris_latih": int(latih.sum()),
                     "n_file_uji": int(len(ids)), "latih": _latih_ukur(model, X, fi, aug, l["latih"], e1, kelas),
                     "ba_uji_lipatan": ukur(np.array([k_idx[e1[i].target] for i in ids]), P.argmax(1), kelas)["ba"],
                     **_info_model(model)})
    ids = np.array(sorted(P_semua))
    return {"ids": ids, "P": np.stack([P_semua[i] for i in ids]),
            "y": np.array([k_idx[e1[i].target] for i in ids]),
            "pembicara": np.array([e1[i].pembicara for i in ids]), "model": info}


# ------------------------------------------------------------------ kontrol durasi
def _durasi_trim(path: Path) -> float:
    return len(audio_io.trim_silence(audio_io.decode_file(path, features.SR))) / features.SR


def durasi_file(e1, ids: np.ndarray, jobs: int) -> np.ndarray:
    """Durasi hanya untuk file yang berhasil diekstrak (ids); sisanya NaN dan tidak pernah dipakai."""
    dur = np.full(len(e1), np.nan)
    dur[ids] = Parallel(n_jobs=jobs)(delayed(_durasi_trim)(e1[i].path) for i in ids)
    return dur


def kontrol_durasi(dur: np.ndarray, e1, lip_ds, ids_ada: np.ndarray, kelas) -> dict:
    """Satu fitur (durasi), lipatan sama, hanya file yang berhasil diekstrak."""
    k_idx = {c: i for i, c in enumerate(kelas)}
    y = np.array([k_idx[r.target] for r in e1])
    ada = set(ids_ada.tolist())
    pred = {}
    for l in lip_ds:
        a = [i for i in l["latih"] if i in ada]
        b = [i for i in l["uji"] if i in ada]
        if not b:
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(dur[a, None], y[a])
        pred.update(zip(b, m.predict(dur[b, None])))
    _wajib(set(pred) == ada, "kontrol durasi tidak mencakup semua file uji")
    ids = np.array(sorted(pred))
    return {"ids": ids, "y": y[ids], "pred": np.array([pred[i] for i in ids]),
            "pembicara": np.array([e1[i].pembicara for i in ids])}


# ------------------------------------------------------------------ rangkuman
def _ringkas_seed(per_seed: dict[int, dict]) -> dict:
    """per_seed: seed -> hasil per_pembicara(). Rata-rata ± sd antar-seed untuk angka utama."""
    s = list(per_seed)
    g = [per_seed[x]["gabungan"] for x in s]
    spk = sorted(per_seed[s[0]]["per_pembicara"])
    return {
        "ba": antar_seed([m["ba"] for m in g]),
        "macro_f1": antar_seed([m["macro_f1"] for m in g]),
        "ba_rata_per_pembicara": antar_seed([per_seed[x]["ba_rata_per_pembicara"] for x in s]),
        "recall": {c: antar_seed([m["recall"][c] for m in g]) for c in g[0]["recall"]},
        "ba_per_pembicara": {p: antar_seed([per_seed[x]["per_pembicara"][p]["ba"] for x in s]) for p in spk},
        "confusion_jumlah_semua_seed": {"label": g[0]["confusion"]["label"], "baris_benar_kolom_prediksi":
                                        np.sum([m["confusion"]["baris_benar_kolom_prediksi"] for m in g], 0).tolist()},
        "ba_peluang": g[0]["ba_peluang"],
        "n_file": g[0]["n_file"],
        "per_seed": {str(x): per_seed[x] for x in s},
    }


def rangkum(ds: str, dalam: dict[int, dict], lintas: dict[int, dict], dur: dict, e1, kelas, pro: dict) -> dict:
    """Satu dataset. Delta dihitung pada file uji yang sama persis (dicocokkan lewat path)."""
    banding = set(pro["pembicara_banding"][ds])
    netral = kelas.index("netral")
    semua, sama, lin, lin3 = {}, {}, {}, {}
    for s, d in dalam.items():
        semua[s] = per_pembicara(d["y"], d["P"].argmax(1), d["pembicara"], kelas)
        m = np.isin(d["pembicara"], list(banding))
        sama[s] = per_pembicara(d["y"][m], d["P"][m].argmax(1), d["pembicara"][m], kelas)
        r = lintas[s]
        pos = {p: j for j, p in enumerate(r["path"])}
        path = [e1[i].path.as_posix() for i in d["ids"][m]]
        _wajib(all(p in pos for p in path), f"{ds}: file uji dalam-domain tidak ada di uji_indo rujukan")
        n_ref = int(((r["dataset"] == ds) & np.isin(r["pembicara"], list(banding))).sum())
        _wajib(n_ref == len(path), f"{ds}: himpunan file uji berbeda ({n_ref} vs {len(path)})")
        j = np.array([pos[p] for p in path])
        _wajib(np.array_equal(r["y"][j], d["y"][m]), f"{ds}: label benar tidak sejajar")
        lin[s] = per_pembicara(r["y"][j], r["P"][j].argmax(1), r["pembicara"][j], kelas)
        if ds == "inesco":
            P3 = r["P"][j].copy()
            P3[:, netral] = -1.0
            lin3[s] = per_pembicara(r["y"][j], P3.argmax(1), r["pembicara"][j], kelas)
    md = np.isin(dur["pembicara"], list(banding))
    durasi = {"semua": per_pembicara(dur["y"], dur["pred"], dur["pembicara"], kelas),
              "file_banding": per_pembicara(dur["y"][md], dur["pred"][md], dur["pembicara"][md], kelas)}
    out = {"dalam_domain_semua_file": _ringkas_seed(semua), "dalam_domain_file_banding": _ringkas_seed(sama),
           "lintas_domain_file_banding": _ringkas_seed(lin), "kontrol_durasi": durasi}
    ba_d = out["dalam_domain_file_banding"]["ba"]
    ba_l = out["lintas_domain_file_banding"]["ba"]
    ba_dur = durasi["file_banding"]["gabungan"]["ba"]
    delta = ba_d["rata"] - ba_l["rata"]
    out["delta"] = {"delta_ba": delta, "ba_dalam": ba_d["rata"], "ba_lintas": ba_l["rata"], "ba_durasi_saja": ba_dur,
                    "delta_per_seed": [a - b for a, b in zip(ba_d["per_seed"], ba_l["per_seed"])],
                    "pembacaan": baca_delta(delta, ba_d["rata"], ba_dur, pro["aturan_baca"])}
    if ds == "inesco":
        out["lintas_domain_terbatas_3_kelas"] = _ringkas_seed(lin3)
        out["delta"]["delta_ba_vs_lintas_3_kelas_deskriptif"] = ba_d["rata"] - \
            out["lintas_domain_terbatas_3_kelas"]["ba"]["rata"]
        out["delta"]["di_bawah_ba_teks_saja_rujukan"] = bool(ba_d["rata"] < pro["ba_teks_saja_inesco_rujukan"])
    return out


def tulis_md(lap: dict, path: Path) -> None:
    def f(r):
        return f"{r['rata']:.3f} ± {r['sd']:.3f}"

    L = ["# E1: batas atas dalam-domain SER", "",
         f"Protokol SHA-256: `{lap['sha256_protokol']}`. Eksploratif; split berbeda dari baseline TASK 07D. "
         "± = sd antar-seed (ddof=1), bukan antar-penutur.", "",
         f"Gerbang 1: {lap['gerbang_1']}. Gerbang 2: {lap['gerbang_2']}.", ""]
    for ds, h in lap["hasil"].items():
        d = h["delta"]
        L += [f"## {ds}", "", "| lengan | file | BA | macro-F1 | BA rata per penutur |", "|---|---|---|---|---|"]
        for nama in ("dalam_domain_semua_file", "dalam_domain_file_banding", "lintas_domain_file_banding",
                     "lintas_domain_terbatas_3_kelas"):
            if nama in h:
                r = h[nama]
                L.append(f"| {nama} | {r['n_file']} | {f(r['ba'])} | {f(r['macro_f1'])} | "
                         f"{f(r['ba_rata_per_pembicara'])} |")
        for nama, r in h["kontrol_durasi"].items():
            g = r["gabungan"]
            L.append(f"| durasi_saja ({nama}) | {g['n_file']} | {g['ba']:.3f} | {g['macro_f1']:.3f} | "
                     f"{r['ba_rata_per_pembicara']:.3f} |")
        L += ["", f"Peluang: {h['dalam_domain_semua_file']['ba_peluang']:.3f}.", "",
              f"**ΔBA (file sama) = {d['delta_ba']:+.3f}**; pembacaan: `{d['pembacaan']}` (indikasi, bukan kausal)."]
        if "di_bawah_ba_teks_saja_rujukan" in d:
            L.append(f"ΔBA vs lintas terbatas 3 kelas: {d['delta_ba_vs_lintas_3_kelas_deskriptif']:+.3f}. "
                     f"Di bawah BA teks-saja rujukan: {'ya' if d['di_bawah_ba_teks_saja_rujukan'] else 'tidak'}.")
        L += ["", "| recall | dalam (file banding) | lintas (file banding) |", "|---|---|---|"]
        for c, r in h["dalam_domain_file_banding"]["recall"].items():
            L.append(f"| {c} | {f(r)} | {f(h['lintas_domain_file_banding']['recall'][c])} |")
        L += ["", "| penutur | BA dalam-domain |", "|---|---|"]
        L += [f"| {p} | {f(r)} |" for p, r in h["dalam_domain_semua_file"]["ba_per_pembicara"].items()]
        for nama in ("dalam_domain_file_banding", "lintas_domain_file_banding"):
            c = h[nama]["confusion_jumlah_semua_seed"]
            L += ["", f"Confusion {nama} (jumlah semua seed; baris benar, kolom prediksi):", "",
                  "| | " + " | ".join(c["label"]) + " |", "|---" * (len(c["label"]) + 1) + "|"]
            L += [f"| {k} | " + " | ".join(str(v) for v in brs) + " |"
                  for k, brs in zip(c["label"], c["baris_benar_kolom_prediksi"])]
        t = h["latih_vs_uji"]
        L += ["", f"Latih (per file asli): BA {f(t['ba_latih'])}, akurasi {f(t['akurasi_latih'])}; "
                  f"uji (gabungan) BA {f(h['dalam_domain_semua_file']['ba'])}.",
              f"Skor early stopping (OPTIMISTIS, bukan metrik generalisasi): {f(t['skor_early_stopping_optimistis'])}; "
              f"n_iter {f(t['n_iter'])}.", ""]
    L += ["## Rujukan lintas-domain: latih", "", "| seed | BA latih | akurasi latih |", "|---|---|---|"]
    L += [f"| {s} | {r['latih']['ba']:.3f} | {r['latih']['akurasi']:.3f} |" for s, r in lap["rujukan_latih"].items()]
    L += ["", "## Keterbatasan", ""] + [f"- {x}" for x in lap["keterbatasan"]]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def latih_vs_uji(dalam: dict[int, dict]) -> dict:
    def rata(ambil):
        return antar_seed([np.mean([ambil(m) for m in d["model"]]) for d in dalam.values()])

    def atau_nol(v):
        return np.nan if v is None else v

    return {"ba_latih": rata(lambda m: m["latih"]["ba"]), "akurasi_latih": rata(lambda m: m["latih"]["akurasi"]),
            "n_iter": rata(lambda m: atau_nol(m["n_iter"])),
            "skor_early_stopping_optimistis": rata(
                lambda m: atau_nol(m["skor_early_stopping_OPTIMISTIS_bukan_generalisasi"])),
            "per_seed": {str(s): d["model"] for s, d in dalam.items()}}


def jalankan(pro: dict, akar: Path, sha_protokol: str) -> dict:
    t0 = time.time()
    args, aktif, e1, kelas, lip = periksa(pro, akar)
    b = pro["berkas"]
    ref = rujukan_lintas(args, aktif, kelas, akar, pro)                       # GERBANG 1
    cache_e1 = E.ekstrak(e1, True, args.jobs, akar / b["cache_e1"])           # file baru; tidak pernah menimpa
    g2 = banding_fitur(e1, cache_e1, aktif, ref["cache"])                     # GERBANG 2
    print(f"GERBANG 2: {g2['n_baris_asli_identik']} baris asli identik bit per bit", flush=True)
    X, fi, aug, gagal = cache_e1
    X = np.asarray(X)
    out = akar / b["keluaran"]
    out.mkdir(parents=False, exist_ok=False)
    ids_ada = np.unique(fi[~aug])
    dur = durasi_file(e1, ids_ada, args.jobs)
    hasil, simpan = {}, {}
    for ds in DOMAIN:
        dalam = {}
        for s in pro["seed_model"]:
            print(f"{ds} dalam-domain seed {s}: {len(lip[ds])} model…", flush=True)
            dalam[s] = dalam_domain(X, fi, aug, e1, lip[ds], kelas, s)
            _wajib(set(dalam[s]["ids"].tolist()) == {int(i) for i in ids_ada if e1[i].dataset == ds},
                   f"{ds}: tidak semua file diuji")
            simpan[f"{ds}_s{s}_P"] = dalam[s]["P"]
        ids = dalam[pro["seed_model"][0]]["ids"]
        simpan[f"{ds}_path"] = np.array([e1[i].path.as_posix() for i in ids])
        simpan[f"{ds}_y"] = dalam[pro["seed_model"][0]]["y"]
        kd = kontrol_durasi(dur, e1, lip[ds], ids, kelas)
        hasil[ds] = rangkum(ds, dalam, ref["per_seed"], kd, e1, kelas, pro)
        hasil[ds]["latih_vs_uji"] = latih_vs_uji(dalam)
    for s, r in ref["per_seed"].items():
        simpan[f"rujukan_s{s}_P"] = r["P"]
    simpan["rujukan_path"] = np.array(ref["per_seed"][pro["seed_model"][0]]["path"])
    simpan["rujukan_y"] = ref["per_seed"][pro["seed_model"][0]]["y"]
    lap = {
        "waktu": time.strftime("%Y%m%d_%H%M%S"), "sha256_protokol": sha_protokol, "kelas": kelas,
        "versi": versi(), "sidik_kode": sidik_kode(),
        "gerbang_1": f"lolos ({sum(r['n_confusion_identik'] for r in ref['per_seed'].values())} confusion identik)",
        "gerbang_2": f"lolos ({g2['n_baris_asli_identik']} baris asli identik, {g2['n_file']} file)",
        "sha256_cache_e1": sha(akar / b["cache_e1"]), "file_gagal": gagal,
        "hasil": hasil,
        "rujukan_latih": {str(s): {"latih": r["latih"], "model": r["model"]} for s, r in ref["per_seed"].items()},
        "keterbatasan": pro["keterbatasan"], "durasi_jalan_dtk": round(time.time() - t0, 1),
    }
    np.savez_compressed(out / "prediksi.npz", **simpan)
    (out / "laporan.json").write_text(json.dumps(E._js(lap), indent=2, ensure_ascii=False), encoding="utf-8")
    tulis_md(lap, out / "laporan.md")
    for ds, h in hasil.items():
        d = h["delta"]
        print(f"{ds}: dalam {d['ba_dalam']:.3f}, lintas {d['ba_lintas']:.3f}, ΔBA {d['delta_ba']:+.3f}, "
              f"durasi-saja {d['ba_durasi_saja']:.3f} → {d['pembacaan']}")
    print(f"Laporan: {out}")
    return lap


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    aksi = ap.add_mutually_exclusive_group(required=True)
    aksi.add_argument("--buat-protokol", action="store_true", dest="buat")
    aksi.add_argument("--periksa", action="store_true")
    aksi.add_argument("--jalankan", action="store_true")
    ap.add_argument("--protokol", type=Path, default=PROTOKOL, help="folder protokol = folder cache, rujukan, keluaran")
    args = ap.parse_args(argv)
    protokol = args.protokol.resolve()
    os.chdir(AKAR_BACKEND)  # path dataset di ARGUMEN_DASAR relatif, sama persis dengan run TASK 07D
    akar = protokol.parent
    try:
        if args.buat:
            _wajib(not protokol.exists(), f"{protokol} sudah ada (tidak ditimpa)")
            _wajib(not (akar / KELUARAN).exists() and not (akar / CACHE_E1).exists(),
                   "keluaran/cache E1 sudah ada: protokol harus dibuat sebelum run")
            isi = buat_isi_protokol(akar)
            with open(protokol, "x", encoding="utf-8") as fh:
                json.dump(isi, fh, indent=2, ensure_ascii=False)
            print(f"Protokol ditulis: {protokol}\nSHA-256: {sha(protokol)}")
            return None
        pro = json.loads(protokol.read_text(encoding="utf-8"))
        if args.periksa:
            _, _, e1, _, lip = periksa(pro, akar)
            ada = (akar / pro["berkas"]["cache_e1"]).exists()
            print(f"PERIKSA LULUS. File E1: {len(e1)}; model dalam-domain per seed: "
                  f"{ {d: len(v) for d, v in lip.items()} }; cache E1 {'sudah' if ada else 'belum'} ada.")
            return None
        return jalankan(pro, akar, sha(protokol))
    except (GerbangGagal, E.KebocoranData) as exc:
        raise SystemExit(f"DIHENTIKAN: {exc}")


if __name__ == "__main__":
    main()
