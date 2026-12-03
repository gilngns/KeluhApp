"""Harness evaluasi SER yang jujur (Fase 0): split per pembicara + per kalimat, uji Indonesia tertahan,
kalibrasi temperature scaling, dan abstain. TIDAK menyentuh model produksi (models/emotion.joblib) maupun dataset.

Yang dievaluasi adalah RESEP training produksi (fitur em-feat-v1 lewat `train_emotion._featurize`, model dari
`train_emotion.candidates`), dilatih ulang HANYA pada split latih. Model produksi sendiri tidak dimuat, karena ia
sudah melihat seluruh data (termasuk penutur Indonesia), sehingga mengujinya di data yang sama tidak jujur.

Pembagian data (lihat `bagi_pembicara`, `bagi_kalimat`, `tetapkan_split`):
  uji_indo : penutur Indonesia tertahan. TIDAK pernah masuk latih, val, maupun pemilihan T/ambang.
             INESCO selalu di sini (tidak termasuk resep produksi; isi kalimat terikat emosi).
  latih    : pembicara latih (dan, mode --kalimat ketat, hanya kalimat latih). Satu-satunya split beraugmentasi.
  val      : pembicara val. Satu-satunya sumber parameter kalibrasi (T) dan ambang abstain.
  uji      : pembicara uji dari dataset pool (in-domain, mis. RAVDESS/CREMA-D) untuk pembanding.

Dua mode evaluasi (model yang SAMA, dilatih sekali):
  riset    : semua file evaluasi yang valid, diproses seperti training (`train_emotion._featurize`).
  produksi : file evaluasi diproses meniru `main.analyze` + `emotion.analyze`: durasi bersuara < settings.min_seconds
             DITOLAK, jendela settings.segment_seconds dengan overlap 50 %, bobot RMS sampel per potongan.
             T dan ambang dipelajari ulang dari val versi produksi. Ini BUKAN performa produksi sebenarnya:
             domain rekaman dataset (akting, WAV) tetap berbeda dari audio pengguna.

Angka utama uji Indonesia adalah PER DATASET (INESCO, IndoWave, aktor Indonesia) + rata-rata makro antar-dataset;
angka gabungan per file hanya pelengkap karena didominasi dataset terbesar.

Contoh (dari folder backend):
  python -m ml.eval_ser --ravdess data/ravdess --crema data/crema --indowave data/indowave \
      --indo-actor data/indo_actor --inesco data/inesco --augment --cache data/eksperimen/eval_ser/fitur_v1.npz
  # lintas bahasa murni (semua penutur Indonesia hanya untuk uji):
  python -m ml.eval_ser ... --indo-hanya-uji
  # eksperimen pembobotan kelas (sama persis, hanya MLP diberi sample_weight seimbang dari split latih):
  python -m ml.eval_ser ... --bobot-kelas seimbang --out data/eksperimen/eval_ser/run_class_weight_v1

--bobot-kelas tidak (default) = resep produksi apa adanya; jalur kodenya identik dengan run_utama_v1.
--normalisasi cmvn_mfcc_unit: CMVN 20 koefisien MFCC per unit analisis (lihat `cmvn_mfcc_unit`), diterapkan pada
matriks fitur SETELAH dibaca dari cache (cache selalu berisi fitur mentah). Default `tidak` = fitur apa adanya.
--seed-model hanya mengubah random_state model (default = --seed); split, augmentasi, dan bootstrap tetap ikut --seed.
Multi-seed + kriteria K1-K5: lihat `ml.agregat_ser` dan data/eksperimen/eval_ser/protokol_norm_v1.json.

Keluaran: folder BARU di --out (gagal bila sudah ada): laporan.json, laporan.md, dan grafik PNG bila matplotlib
tersedia. Tidak ada berkas lain yang ditulis atau ditimpa; --cache dan --cache-produksi hanya dibuat bila belum ada.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import sys
import time
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from scipy.optimize import minimize_scalar
from sklearn.metrics import confusion_matrix, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import audio as audio_io  # noqa: E402
from app import features  # noqa: E402
from app.config import settings  # noqa: E402
from ml import train_emotion as te  # noqa: E402

# ------------------------------------------------------------------ skema label bersama (ditetapkan SEBELUM evaluasi)
# "empat": skema kasar yang relevan untuk stres. surprise DIBUANG (valensinya ambigu: bisa positif atau negatif),
# bukan ditebak ke salah satu kelas. disgust dan fear digabung dengan angry sebagai negatif ber-arousal tinggi.
# "tujuh": label asli train_emotion (untuk pembanding dengan metrics produksi).
SKEMA: dict[str, dict[str, str | None]] = {
    "empat": {
        "neutral": "netral",
        "happy": "positif",
        "angry": "negatif_aktif", "fear": "negatif_aktif", "disgust": "negatif_aktif",
        "sad": "negatif_pasif",
        "surprise": None,
    },
    "tujuh": {k: k for k in ("neutral", "happy", "sad", "angry", "fear", "disgust", "surprise")},
}

INDO_DATASETS = ("indowave", "indo_actor", "inesco")
EVAL_SPLITS = ("val", "uji", "uji_indo")
SEMUA_SPLIT = ("latih",) + EVAL_SPLITS
MODES = ("riset", "produksi")

# INESCO (CC BY 4.0, data/inesco/SUMBER.md): <penutur>_<h|a|s><nnn>.wav; nnn unik per kalimat, terikat emosi.
INESCO_MAP = {"h": "happy", "a": "angry", "s": "sad"}
INESCO_PENUTUR = ("fcim", "fyat", "mbaz", "mdpa")
INESCO_RUSAK = {"mbaz_h138"}  # header WAV rusak di rilis resmi (SUMBER.md)

RMS_IDX = features.FEATURE_NAMES.index("rms_mean")
AMBANG_HENING = 0.15  # sama dengan emotion.analyze: potongan dengan energi relatif < 0,15 diberi bobot 0
N_BIN_ECE = 15

# Perbedaan dengan serving yang BELUM (atau tidak bisa) direplikasi oleh mode produksi. Ikut ditulis ke laporan.
BEDA_SERVING = [
    "Decode: file dataset dibaca dengan app.audio.decode_file (ffmpeg, argumen keluaran sama); produksi memakai "
    "decode_bytes dari pipe. Hasilnya sama untuk berkas yang sama, tetapi audio pengguna berupa webm/opus dari mic "
    "HP/laptop, sedangkan dataset adalah WAV akting (studio/lavalier, sebagian sudah di-noise-reduction). Beda "
    "domain ini tidak bisa direplikasi oleh harness.",
    "Model: yang dievaluasi adalah resep yang dilatih ulang pada split latih dengan skema label evaluasi, bukan "
    "models/emotion.joblib (7 kelas, seluruh data). Skor stres (emotion.stress_from_probs) tidak dievaluasi.",
    "Kalibrasi T dan ambang abstain tidak ada di produksi; keduanya hanya bagian harness.",
    "Training tetap memakai train_emotion.chunks (klip <= 2 jendela dipakai utuh). Hanya file EVALUASI yang "
    "diproses ala serving. Ketidaksamaan unit latih vs serving ini juga ada pada model produksi saat ini.",
    "Penolakan lain di main.py (ukuran berkas > batas, format tak terbaca dari browser) tidak direplikasi; batas "
    "settings.max_seconds diterapkan dengan memotong audio seperti main.py.",
]


class KebocoranData(RuntimeError):
    """Pelanggaran integritas split/data. Selalu lewat `raise` eksplisit, jadi tetap aktif pada `python -O`."""


def _wajib(kondisi: bool, pesan: str) -> None:
    if not kondisi:
        raise KebocoranData(pesan)


@dataclass
class Rekaman:
    path: Path
    label: str          # label asli (7 kelas train_emotion)
    pembicara: str
    dataset: str
    kalimat: str        # "" bila dataset tidak punya identitas kalimat
    target: str = ""    # label menurut skema bersama
    split: str = ""


@dataclass
class Bagian:
    """Prediksi tingkat FILE untuk satu split. `nama` dipakai sebagai pengaman: kalibrasi & ambang hanya dari 'val'."""
    nama: str
    P: np.ndarray            # (n_file, K) float64, baris berjumlah 1
    y: np.ndarray            # (n_file,) int, indeks kelas
    pembicara: np.ndarray    # (n_file,) str
    dataset: np.ndarray      # (n_file,) str
    kalimat: np.ndarray      # (n_file,) str


# ------------------------------------------------------------------ indeks dataset (memakai ulang train_emotion)
def index_inesco(root: Path):
    for p in sorted(root.rglob("*.wav")):
        tok = p.stem.split("_")
        if (len(tok) == 2 and tok[0] in INESCO_PENUTUR and len(tok[1]) == 4 and tok[1][0] in INESCO_MAP
                and tok[1][1:].isdigit() and p.stem not in INESCO_RUSAK):
            yield p, INESCO_MAP[tok[1][0]], f"inesco_{tok[0]}"


def _kal_ravdess(p: Path) -> str:   # 03-01-EE-II-SS-RR-AA: SS = pernyataan (01/02), sama untuk semua aktor
    return f"ravdess_s{p.stem.split('-')[4]}"


def _kal_tess(p: Path) -> str:      # OAF_back_angry: kata target sama untuk kedua pembicara
    return f"tess_{p.stem.lower().split('_')[1]}"


def _kal_crema(p: Path) -> str:     # 1001_DFA_ANG_XX: DFA = kode kalimat (12 kalimat, sama untuk semua aktor)
    return f"crema_{p.stem.split('_')[1]}"


def _kal_indo_actor(p: Path) -> str:
    # f_01_neutral: README dataset §3: nomor = "sample number (1 to 60) within the emotion of that actor", yaitu
    # nomor rekaman per aktor, BUKAN identitas kalimat lintas aktor. Jadi dianggap tidak diketahui (""). Bila
    # ternyata skenario f dan m sama isinya, ada kebocoran isi yang tidak tertangkap (dicatat sebagai risiko).
    return ""


def _kal_inesco(p: Path) -> str:
    return f"inesco_{p.stem.split('_')[1][1:]}"


def kumpulkan(args) -> list[Rekaman]:
    sumber = [
        ("ravdess", args.ravdess, te.index_ravdess, _kal_ravdess),
        ("tess", args.tess, te.index_tess, _kal_tess),
        ("crema", args.crema, te.index_crema, _kal_crema),
        ("indowave", args.indowave, te.index_indowave, lambda p: ""),  # nama file tanpa identitas kalimat
        ("indo_actor", args.indo_actor, te.index_indo_actor, _kal_indo_actor),
        ("inesco", args.inesco, index_inesco, _kal_inesco),
    ]
    recs = []
    for ds, root, index, kal in sumber:
        if root:
            recs += [Rekaman(Path(p), lab, spk, ds, kal(Path(p))) for p, lab, spk in index(Path(root))]
    if not recs:
        raise ValueError("Tidak ada file audio ditemukan.")
    peta = SKEMA[args.skema]
    for r in recs:
        r.target = peta.get(r.label) or ""
    dibuang = Counter(r.label for r in recs if not r.target)
    recs = [r for r in recs if r.target]
    if args.limit:
        rng = np.random.default_rng(args.seed)
        recs = [recs[i] for i in sorted(rng.choice(len(recs), min(args.limit, len(recs)), replace=False))]
    print(f"File: {len(recs)} (dibuang karena skema '{args.skema}': {dict(dibuang)})")
    return recs


# ------------------------------------------------------------------ pembagian data
def _rng(seed: int, *kunci: str) -> np.random.Generator:
    """RNG deterministik per tujuan, tidak bergantung urutan pemanggilan."""
    return np.random.default_rng([seed, zlib.crc32("|".join(kunci).encode())])


def tentukan_uji_indo(recs: list[Rekaman], args) -> set[str]:
    spk = defaultdict(set)
    for r in recs:
        spk[r.dataset].add(r.pembicara)
    uji = set(spk.get("inesco", ()))
    if args.uji_indo:
        dikenal = set().union(*(spk.get(d, set()) for d in INDO_DATASETS))
        asing = set(args.uji_indo) - dikenal
        if asing:
            raise ValueError(f"--uji-indo berisi pembicara yang tidak dikenal: {sorted(asing)}")
        return uji | set(args.uji_indo)
    if args.indo_hanya_uji:
        return uji | set().union(*(spk.get(d, set()) for d in INDO_DATASETS))
    iw = sorted(spk.get("indowave", ()))
    if iw:
        n = min(args.n_uji_indowave, len(iw))
        uji |= {iw[i] for i in _rng(args.seed, "uji_indo", "indowave").choice(len(iw), n, replace=False)}
    ia = sorted(spk.get("indo_actor", ()))
    pilih = {"f": ["indo_actor_f"], "m": ["indo_actor_m"], "keduanya": ia, "tidak": []}[args.uji_indo_actor]
    uji |= {s for s in pilih if s in ia}
    return uji


def bagi_pembicara(recs: list[Rekaman], uji_indo: set[str], args) -> dict[str, str]:
    """Pembicara pool dibagi latih/val/uji PER DATASET, agar tiap dataset terwakili di tiap split."""
    peran = {s: "uji_indo" for s in uji_indo}
    pool = defaultdict(set)
    for r in recs:
        if r.pembicara not in uji_indo:
            pool[r.dataset].add(r.pembicara)
    for ds, spks in sorted(pool.items()):
        spks = sorted(spks)
        urut = [spks[i] for i in _rng(args.seed, "pembicara", ds).permutation(len(spks))]
        n = len(urut)
        if n >= 3:
            n_val, n_uji = max(1, round(args.frac_val * n)), max(1, round(args.frac_uji * n))
            if n_val + n_uji >= n:
                n_val, n_uji = 1, 1
        elif n == 2:
            n_val, n_uji = 1, 0
        else:
            n_val, n_uji = 0, 0
        for i, s in enumerate(urut):
            peran[s] = "val" if i < n_val else ("uji" if i < n_val + n_uji else "latih")
    return peran


def bagi_kalimat(recs: list[Rekaman], peran: dict[str, str], args) -> dict[str, str]:
    """Kalimat (bila diketahui) dibagi 'latih' vs 'evaluasi' per dataset, berstrata menurut himpunan labelnya.
    Kalimat yang terikat emosi (aktor Indonesia) jadi terbagi rata per emosi."""
    pool = [r for r in recs if peran[r.pembicara] != "uji_indo"]
    hasil: dict[str, str] = {}
    for ds in sorted({r.dataset for r in pool}):
        rr = [r for r in pool if r.dataset == ds and r.kalimat]
        if not rr:
            continue
        ada_eval = any(peran[r.pembicara] in ("val", "uji") for r in pool if r.dataset == ds)
        lab_kal = defaultdict(set)
        for r in rr:
            lab_kal[r.kalimat].add(r.target)
        if not ada_eval:
            hasil.update({k: "latih" for k in lab_kal})
            continue
        strata = defaultdict(list)
        for k, labs in lab_kal.items():
            strata[tuple(sorted(labs))].append(k)
        for st, keys in sorted(strata.items()):
            keys = sorted(keys)
            urut = [keys[i] for i in _rng(args.seed, "kalimat", ds, *st).permutation(len(keys))]
            n_eval = max(1, round(args.frac_kalimat_eval * len(urut))) if len(urut) >= 2 else 0
            for i, k in enumerate(urut):
                hasil[k] = "evaluasi" if i < n_eval else "latih"
    return hasil


def tetapkan_split(recs: list[Rekaman], args) -> dict:
    uji_indo = tentukan_uji_indo(recs, args)
    peran = bagi_pembicara(recs, uji_indo, args)
    ketat = args.kalimat == "ketat"
    kal = bagi_kalimat(recs, peran, args) if ketat else {}
    for r in recs:
        p = peran[r.pembicara]
        if p != "uji_indo" and ketat and r.kalimat:
            perlu = "latih" if p == "latih" else "evaluasi"
            if kal[r.kalimat] != perlu:
                r.split = "dibuang_kalimat"
                continue
        r.split = p
    if ketat:  # uji Indonesia: buang kalimat yang pernah didengar saat latih ATAU dipakai memilih T/ambang (val)
        terlihat = {r.kalimat for r in recs if r.split in ("latih", "val") and r.kalimat}
        for r in recs:
            if r.split == "uji_indo" and r.kalimat in terlihat:
                r.split = "dibuang_kalimat_indo"
    return {"uji_indo": sorted(uji_indo), "kalimat_evaluasi": sorted(k for k, v in kal.items() if v == "evaluasi"),
            "dibuang": dict(Counter(r.split for r in recs if r.split.startswith("dibuang")))}


def periksa_kebocoran(recs: list[Rekaman], ketat: bool) -> dict:
    """Gagal keras (KebocoranData) bila ada kebocoran pembicara/kalimat antarsplit. Tanpa `assert`."""
    spk = {s: {r.pembicara for r in recs if r.split == s} for s in SEMUA_SPLIT}
    for i, a in enumerate(SEMUA_SPLIT):
        for b in SEMUA_SPLIT[i + 1:]:
            irisan = spk[a] & spk[b]
            _wajib(not irisan, f"pembicara bocor {a}↔{b}: {sorted(irisan)[:5]}")
    kal = {s: {r.kalimat for r in recs if r.split == s and r.kalimat} for s in SEMUA_SPLIT}
    hasil = {"pembicara_disjoint": True, "irisan_kalimat": {}}
    for a, b in (("latih", "val"), ("latih", "uji"), ("latih", "uji_indo"), ("val", "uji_indo")):
        irisan = kal[a] & kal[b]
        hasil["irisan_kalimat"][f"{a}~{b}"] = len(irisan)
        if ketat:
            _wajib(not irisan, f"kalimat bocor {a}↔{b}: {sorted(irisan)[:5]}")
    for s in SEMUA_SPLIT:
        _wajib(bool(spk[s]), f"split '{s}' kosong; periksa dataset/opsi")
    # penutur tertahan yang semua filenya terbuang karena filter kalimat: dilaporkan, bukan diam-diam hilang
    tertahan = {r.pembicara for r in recs if r.split in ("uji_indo", "dibuang_kalimat_indo")}
    hasil["uji_indo_tanpa_file"] = sorted(tertahan - spk["uji_indo"])
    if hasil["uji_indo_tanpa_file"]:
        print(f"PERINGATAN: penutur tertahan tanpa file tersisa: {hasil['uji_indo_tanpa_file']}")
    return hasil


# ------------------------------------------------------------------ fitur (fungsi decode + fitur yang SAMA dengan training)
def ekstrak(aktif: list[Rekaman], augment: bool, jobs: int, cache: Path | None):
    tugas = [(r.path, bool(augment and r.split == "latih")) for r in aktif]  # augmentasi HANYA split latih
    kunci = hashlib.sha256(json.dumps([
        features.FEATURE_VERSION, te.MAX_SEGMENTS_PER_FILE, settings.segment_seconds, settings.sample_rate,
        [(p.resolve().as_posix(), a) for p, a in tugas]]).encode()).hexdigest()
    if cache is not None and cache.exists():
        with np.load(cache, allow_pickle=False) as z:
            if str(z["kunci"]) != kunci:
                raise SystemExit(f"Cache {cache} tidak cocok dengan konfigurasi ini. Pakai path --cache lain "
                                 "(berkas yang ada tidak akan ditimpa).")
            print(f"Fitur dari cache {cache}")
            return z["X"], z["fi"], z["aug"], [str(s) for s in z["gagal"]]
    t0 = time.time()
    hasil = Parallel(n_jobs=jobs, verbose=5)(delayed(te._featurize)(p, a, i) for i, (p, a) in enumerate(tugas))
    X, fi, aug, gagal = [], [], [], []
    for i, (path, feats, err) in enumerate(hasil):
        if feats is None:
            gagal.append(f"{path}: {err}")
            continue
        for f, is_aug in feats:
            X.append(f); fi.append(i); aug.append(is_aug)
    X = np.asarray(X, np.float32).reshape(-1, features.N_FEATURES)
    fi, aug = np.asarray(fi, np.int64), np.asarray(aug, bool)
    print(f"Fitur: {len(X)} baris dari {len(tugas)} file ({len(gagal)} gagal) dalam {time.time() - t0:.0f} dtk")
    if cache is not None:  # hanya dibuat bila belum ada (dicek di atas): tidak pernah menimpa
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache, X=X, fi=fi, aug=aug, gagal=np.asarray(gagal, dtype=str), kunci=np.asarray(kunci))
    return X, fi, aug, gagal


# ------------------------------------------------------------------ fitur mode produksi (meniru main.analyze + emotion.analyze)
def _featurize_produksi(path: Path):
    """Satu file evaluasi diproses seperti serving. Mengembalikan (X (n, F) | None, energi (n,) | None,
    durasi_bersuara | None, status) dengan status 'ok', 'ditolak_durasi', atau 'gagal: …'."""
    try:
        y = audio_io.decode_file(path, settings.sample_rate)             # main.py: decode_bytes (ffmpeg sama)
    except Exception as exc:
        return None, None, None, f"gagal: {exc}"
    start, end = audio_io.voiced_bounds(y)                               # main.py: voiced_bounds
    y = audio_io.peak_normalize(y[start:end])                            # main.py: peak_normalize(y[start:end])
    dur = audio_io.duration(y)
    if dur < settings.min_seconds:                                       # main.py: HTTP 422, tidak dianalisis
        return None, None, dur, "ditolak_durasi"
    if dur > settings.max_seconds:                                       # main.py: dipotong ke max_seconds
        y = y[: int(settings.max_seconds * settings.sample_rate)]
    segs = list(features.segments(y, features.SR, settings.segment_seconds))         # emotion.analyze
    X = np.stack([features.extract(s, features.SR) for _, s in segs]).astype(np.float32)
    energi = np.array([float(np.sqrt(np.mean(s.astype(np.float64) ** 2))) for _, s in segs])
    return X, energi, dur, "ok"


def ekstrak_produksi(aktif: list[Rekaman], jobs: int, cache: Path | None) -> dict:
    """Fitur mode produksi HANYA untuk file split evaluasi (val/uji/uji_indo); file latih tidak pernah diproses.
    Cache terpisah dari cache riset; dibaca bila kuncinya cocok, dibuat bila belum ada, tidak pernah ditimpa."""
    tugas = np.array([i for i, r in enumerate(aktif) if r.split in EVAL_SPLITS], dtype=np.int64)
    _wajib(all(aktif[i].split != "latih" for i in tugas), "mode produksi menyentuh file latih")
    kunci = hashlib.sha256(json.dumps([
        "produksi-v1", features.FEATURE_VERSION, settings.segment_seconds, settings.sample_rate,
        settings.min_seconds, settings.max_seconds, [aktif[i].path.resolve().as_posix() for i in tugas]]).encode()
    ).hexdigest()
    if cache is not None and cache.exists():
        with np.load(cache, allow_pickle=False) as z:
            if str(z["kunci"]) != kunci:
                raise SystemExit(f"Cache produksi {cache} tidak cocok dengan konfigurasi ini. Pakai path "
                                 "--cache-produksi lain (berkas yang ada tidak akan ditimpa).")
            print(f"Fitur mode produksi dari cache {cache}")
            out = {k: z[k] for k in ("tugas", "X", "fi", "energi", "durasi")}
            out["status"] = [str(s) for s in z["status"]]
        _wajib(np.array_equal(out["tugas"], tugas), "isi cache produksi tidak sejajar dengan daftar file evaluasi")
        return out
    t0 = time.time()
    hasil = Parallel(n_jobs=jobs, verbose=5)(delayed(_featurize_produksi)(aktif[i].path) for i in tugas)
    X, fi, energi = [], [], []
    durasi = np.full(len(tugas), np.nan)
    status = []
    for j, (Xf, e, dur, st) in enumerate(hasil):
        status.append(st)
        if dur is not None:
            durasi[j] = dur
        if Xf is not None:
            X.append(Xf); energi.append(e); fi += [int(tugas[j])] * len(Xf)
    out = {
        "tugas": tugas,
        "X": (np.concatenate(X) if X else np.zeros((0, features.N_FEATURES))).astype(np.float32),
        "fi": np.asarray(fi, np.int64),
        "energi": np.concatenate(energi) if energi else np.zeros(0),
        "durasi": durasi,
        "status": status,
    }
    print(f"Fitur mode produksi: {len(out['X'])} potongan dari {len(tugas)} file evaluasi "
          f"({dict(Counter(s.split(':')[0] for s in status))}) dalam {time.time() - t0:.0f} dtk")
    if cache is not None:  # hanya dibuat bila belum ada (dicek di atas): tidak pernah menimpa
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache, **{k: out[k] for k in ("tugas", "X", "fi", "energi", "durasi")},
                            status=np.asarray(status, dtype=str), kunci=np.asarray(kunci))
    return out


# ------------------------------------------------------------------ prediksi tingkat file
def prob_per_file(model, X: np.ndarray, fi: np.ndarray, baris: np.ndarray, K: int, energi: np.ndarray | None = None):
    """Probabilitas per potongan → per file dengan rata-rata berbobot energi, seperti emotion.analyze.
    energi=None (mode riset): energi didekati fitur rms_mean. Mode produksi: RMS sampel per potongan, dihitung
    persis seperti emotion.analyze."""
    P = np.zeros((len(baris), K))
    P[:, model.classes_.astype(int)] = model.predict_proba(X[baris])
    e = (X[baris, RMS_IDX] if energi is None else energi[baris]).astype(np.float64)
    ids = np.unique(fi[baris])
    out = np.zeros((len(ids), K))
    for j, f in enumerate(ids):
        m = fi[baris] == f
        w = e[m] / (e[m].max() + 1e-9)
        w = np.where(w < AMBANG_HENING, 0.0, w)
        if w.sum() == 0:
            w = np.ones_like(w)
        out[j] = (P[m] * w[:, None]).sum(0) / w.sum()
    out /= out.sum(1, keepdims=True)
    return ids, out


def bangun_bagian(model, X: np.ndarray, fi: np.ndarray, baris_split: dict[str, np.ndarray], aktif: list[Rekaman],
                  k_idx: dict[str, int], K: int, energi: np.ndarray | None = None) -> dict[str, Bagian]:
    out = {}
    for s in EVAL_SPLITS:
        baris = baris_split[s]
        if len(baris) == 0:
            kosong = np.array([], dtype=str)
            out[s] = Bagian(s, np.zeros((0, K)), np.zeros(0, np.int64), kosong, kosong, kosong)
            continue
        ids, P = prob_per_file(model, X, fi, baris, K, energi)
        assert P.shape == (len(ids), K) and np.allclose(P.sum(1), 1)  # pemeriksaan matematis internal
        out[s] = Bagian(s, P, np.array([k_idx[aktif[i].target] for i in ids], dtype=np.int64),
                        np.array([aktif[i].pembicara for i in ids]), np.array([aktif[i].dataset for i in ids]),
                        np.array([aktif[i].kalimat for i in ids]))
    return out


# ------------------------------------------------------------------ kalibrasi & abstain (HANYA dari val)
def _wajib_val(b: Bagian, apa: str) -> None:
    if b.nama != "val":
        raise ValueError(f"{apa} hanya boleh dipelajari dari validation set, bukan '{b.nama}'")


def terapkan_suhu(P: np.ndarray, T: float) -> np.ndarray:
    z = np.log(np.clip(P, 1e-12, 1.0)) / T
    z -= z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def fit_temperature(val: Bagian) -> float:
    """Temperature scaling pada log-probabilitas: satu skalar T > 0, meminimalkan NLL di val."""
    _wajib_val(val, "Kalibrasi")
    idx = np.arange(len(val.y))

    def nll(log_t: float) -> float:
        return float(-np.log(terapkan_suhu(val.P, float(np.exp(log_t)))[idx, val.y] + 1e-12).mean())

    res = minimize_scalar(nll, bounds=(np.log(0.05), np.log(20.0)), method="bounded")
    return float(np.exp(res.x))


def pilih_ambang(val_kal: Bagian, target_cakupan: float) -> float:
    """Ambang keyakinan (maks. probabilitas TERKALIBRASI) agar cakupan di val ≈ target."""
    _wajib_val(val_kal, "Ambang abstain")
    conf = val_kal.P.max(1)
    return float(np.quantile(conf, 1.0 - target_cakupan, method="lower"))


def dengan_P(b: Bagian, P: np.ndarray) -> Bagian:
    return dataclasses.replace(b, P=P)


def ambil(b: Bagian, m: np.ndarray) -> Bagian:
    return Bagian(b.nama, b.P[m], b.y[m], b.pembicara[m], b.dataset[m], b.kalimat[m])


# ------------------------------------------------------------------ metrik
DEFINISI_BA_SELEKTIF = ("rata-rata, atas SEMUA kelas yang ada di label benar, dari benar_diterima_c / diterima_c; "
                        "kelas yang seluruh filenya di-abstain (tidak terlayani) bernilai 0, tidak dibuang")


def _ba(y: np.ndarray, pred: np.ndarray) -> float:
    """Balanced accuracy = rata-rata recall atas kelas yang ADA di y. pred = -1 (abstain) selalu dihitung salah."""
    return float(np.mean([np.mean(pred[y == c] == c) for c in np.unique(y)]))


def rekap_selektif(y: np.ndarray, pred: np.ndarray, terima: np.ndarray, kelas: list[str]) -> dict:
    """BA selektif atas semua kelas di y. Kelas tanpa satu pun file yang diterima = tidak terlayani → recall 0."""
    rinci, recall = {}, []
    for c in np.unique(y):
        m = y == c
        n_t = int((m & terima).sum())
        n_b = int((m & terima & (pred == c)).sum())
        rinci[kelas[c]] = {"n": int(m.sum()), "diterima": n_t, "benar": n_b,
                           "recall_selektif": round(n_b / n_t, 4) if n_t else None}
        recall.append(n_b / n_t if n_t else 0.0)
    return {
        "ba_selektif": round(float(np.mean(recall)), 4),
        "n_kelas": len(rinci),
        "kelas_terlayani": [k for k, v in rinci.items() if v["diterima"]],
        "kelas_tidak_terlayani": [k for k, v in rinci.items() if not v["diterima"]],
        "per_kelas": rinci,
    }


def ece_dan_bin(P: np.ndarray, y: np.ndarray, n_bin: int = N_BIN_ECE):
    conf, benar = P.max(1), (P.argmax(1) == y)
    tepi = np.linspace(0, 1, n_bin + 1)
    idx = np.clip(np.digitize(conf, tepi[1:-1], right=True), 0, n_bin - 1)
    bins, ece = [], 0.0
    for k in range(n_bin):
        m = idx == k
        if m.any():
            ece += m.mean() * abs(conf[m].mean() - benar[m].mean())
            bins.append({"bawah": round(tepi[k], 4), "atas": round(tepi[k + 1], 4), "n": int(m.sum()),
                         "keyakinan": round(float(conf[m].mean()), 4), "akurasi": round(float(benar[m].mean()), 4)})
    return float(ece), bins


def kurva_risk_coverage(P: np.ndarray, y: np.ndarray) -> dict:
    """Kurva risk-coverage dengan definisi yang SAMA dengan `rekap_selektif`: pada cakupan k file teryakin,
    BA selektif = rata-rata atas semua kelas di y (kelas tanpa file diterima = 0). Risiko utama = 1 − BA selektif
    (aurc_ba); galat biasa (1 − akurasi, aurc_galat) ikut dilaporkan sebagai pelengkap."""
    conf, pred = P.max(1), P.argmax(1)
    n = len(y)
    urut = np.argsort(-conf, kind="stable")
    ys, benar = y[urut], pred[urut] == y[urut]
    kelas_ada = np.unique(y)
    terima_c = np.stack([np.cumsum(ys == c) for c in kelas_ada])               # (C, n)
    benar_c = np.stack([np.cumsum((ys == c) & benar) for c in kelas_ada])      # (C, n)
    ba_sel = np.where(terima_c > 0, benar_c / np.maximum(terima_c, 1), 0.0).mean(0)   # (n,)
    terlayani = (terima_c > 0).sum(0)                                          # (n,)
    galat = np.cumsum(~benar) / np.arange(1, n + 1)                            # (n,)
    titik = []
    for c in np.round(np.arange(0.1, 1.0001, 0.05), 2):
        k = max(1, int(np.ceil(c * n)))
        titik.append({"cakupan": float(c), "ambang": round(float(conf[urut[k - 1]]), 4),
                      "ba_selektif": round(float(ba_sel[k - 1]), 4), "kelas_terlayani": int(terlayani[k - 1]),
                      "n_kelas": int(len(kelas_ada)), "galat": round(float(galat[k - 1]), 4)})
    return {"aurc_ba": round(float((1.0 - ba_sel).mean()), 4), "aurc_galat": round(float(galat.mean()), 4),
            "titik": titik}


def ci_bootstrap(b: Bagian, n: int, seed: int):
    """CI 95% BA dengan resampling PEMBICARA (bukan file), karena file dari satu pembicara saling berkorelasi."""
    spk = np.unique(b.pembicara)
    if n <= 0 or len(spk) < 2:
        return None
    per = {s: np.where(b.pembicara == s)[0] for s in spk}
    pred = b.P.argmax(1)
    rng = np.random.default_rng(seed)
    nilai = []
    for _ in range(n):
        idx = np.concatenate([per[s] for s in rng.choice(spk, len(spk), replace=True)])
        nilai.append(_ba(b.y[idx], pred[idx]))
    return [round(float(np.percentile(nilai, 2.5)), 4), round(float(np.percentile(nilai, 97.5)), 4)]


def metrik(b: Bagian, kelas: list[str], tau: float | None = None, bootstrap: int = 0, seed: int = 0) -> dict:
    K = len(kelas)
    y, P = b.y, b.P
    pred, conf = P.argmax(1), P.max(1)
    ada = np.unique(y)
    onehot = np.eye(K)[y]
    ece, bins = ece_dan_bin(P, y)
    hitung = np.bincount(y, minlength=K)
    out = {
        "n_file": int(len(y)),
        "n_pembicara": int(len(np.unique(b.pembicara))),
        "distribusi_kelas": {kelas[c]: int(hitung[c]) for c in range(K)},
        "kelas_ada": [kelas[c] for c in ada],
        "kelas_tidak_ada": [kelas[c] for c in range(K) if hitung[c] == 0],
        "ba_peluang": round(1.0 / len(ada), 4),
        "ba": round(_ba(y, pred), 4),
        "ba_ci95_per_pembicara": ci_bootstrap(b, bootstrap, seed),
        "macro_f1": round(float(f1_score(y, pred, labels=ada, average="macro", zero_division=0)), 4),
        "recall_per_kelas": {kelas[c]: round(float(np.mean(pred[y == c] == c)), 4) for c in ada},
        "confusion": {"label": kelas, "baris_benar_kolom_prediksi":
                      confusion_matrix(y, pred, labels=list(range(K))).tolist()},
        "ece": round(ece, 4),
        "brier": round(float(np.mean(np.sum((P - onehot) ** 2, 1))), 4),
        "nll": round(float(-np.mean(np.log(P[np.arange(len(y)), y] + 1e-12))), 4),
        "reliabilitas": bins,
        "risk_coverage": kurva_risk_coverage(P, y),
    }
    if tau is not None:
        terima = conf >= tau
        sel = rekap_selektif(y, pred, terima, kelas)
        out["abstain"] = {
            "ambang": round(tau, 4),
            # cakupan dan BA selektif SELALU berpasangan; BA selektif tidak pernah membuang kelas yang sulit
            "cakupan": round(float(terima.mean()), 4),
            "ba_selektif": sel["ba_selektif"],
            "definisi_ba_selektif": DEFINISI_BA_SELEKTIF,
            "n_kelas": sel["n_kelas"],
            "n_kelas_terlayani": len(sel["kelas_terlayani"]),
            "kelas_tidak_terlayani": sel["kelas_tidak_terlayani"],
            # abstain dihitung SALAH (tidak pernah dianggap benar)
            "ba_abstain_dihitung_salah": round(_ba(y, np.where(terima, pred, -1)), 4),
            "per_kelas": sel["per_kelas"],
        }
    return out


def baseline(latih_y: np.ndarray, latih_kal: np.ndarray, b: Bagian, kelas: list[str]) -> dict:
    K = len(kelas)
    prior = np.bincount(latih_y, minlength=K) / len(latih_y)
    maj = int(prior.argmax())
    m = metrik(dengan_P(b, np.tile(prior, (len(b.y), 1))), kelas)
    hasil = {"mayoritas": {"kelas": kelas[maj], "ba": m["ba"], "macro_f1": m["macro_f1"],
                           "ece_prior": m["ece"], "brier_prior": m["brier"]}}
    # Baseline isi kalimat (pemeriksa kebocoran): tebak label mayoritas kalimat yang sama di latih.
    peta = {}
    for k in np.unique(latih_kal[latih_kal != ""]):
        peta[k] = int(np.bincount(latih_y[latih_kal == k], minlength=K).argmax())
    pred = np.array([peta.get(k, maj) if k else maj for k in b.kalimat])
    terlihat = np.array([bool(k) and k in peta for k in b.kalimat])
    hasil["isi_kalimat"] = {"ba": round(_ba(b.y, pred), 4),
                            "frac_file_kalimatnya_terlihat_di_latih": round(float(terlihat.mean()), 4)}
    hasil["teks_saja"] = ("tidak diimplementasikan: butuh transkrip (Whisper = inferensi) dan data latih teks "
                          "berlabel emosi Bahasa Indonesia yang tidak tersedia. Lihat baseline isi_kalimat.")
    return hasil


def per_kelompok(b: Bagian):
    yield "semua", np.ones(len(b.y), bool)
    bahasa = np.array(["id" if d in INDO_DATASETS else "en" for d in b.dataset])
    for L in sorted(set(bahasa)):
        yield f"bahasa={L}", bahasa == L
    for d in sorted(set(b.dataset)):
        yield f"dataset={d}", b.dataset == d


def _ringkas(nama: str, m: dict, mm: dict, bl: dict) -> dict:
    """Satu baris ringkasan (dipakai per dataset dan untuk gabungan per file)."""
    ab = m["abstain"]
    catatan = ""
    if m["kelas_tidak_ada"]:
        catatan = (f"BA hanya atas {len(m['kelas_ada'])} kelas yang ada ({', '.join(m['kelas_ada'])}); "
                   f"kelas {', '.join(m['kelas_tidak_ada'])} tidak ada di data ini.")
    return {
        "dataset": nama, "n_pembicara": m["n_pembicara"], "n_file": m["n_file"],
        "distribusi_kelas": m["distribusi_kelas"], "kelas_tidak_ada": m["kelas_tidak_ada"],
        "ba": m["ba"], "ba_ci95_per_pembicara": m["ba_ci95_per_pembicara"], "ba_peluang": m["ba_peluang"],
        "macro_f1": m["macro_f1"], "recall_per_kelas": m["recall_per_kelas"],
        "ece_mentah": mm["ece"], "ece": m["ece"], "brier": m["brier"],
        "cakupan": ab["cakupan"], "ba_selektif": ab["ba_selektif"], "n_kelas": ab["n_kelas"],
        "n_kelas_terlayani": ab["n_kelas_terlayani"], "kelas_tidak_terlayani": ab["kelas_tidak_terlayani"],
        "ba_abstain_dihitung_salah": ab["ba_abstain_dihitung_salah"],
        "ba_mayoritas": bl["mayoritas"]["ba"], "ba_isi_kalimat": bl["isi_kalimat"]["ba"],
        "catatan": catatan,
    }


KUNCI_MAKRO = ("ba", "ba_peluang", "macro_f1", "ece", "brier", "cakupan", "ba_selektif",
               "ba_abstain_dihitung_salah", "ba_mayoritas")


def ringkasan_dataset(h: dict, datasets: list[str]) -> dict:
    """Angka UTAMA: satu baris per dataset yang seharusnya ada di split ini, + rata-rata makro TAK berbobot.
    Dataset tanpa file pada mode ini (mis. semua ditolak batas durasi) tetap tercantum, tidak disembunyikan."""
    per = []
    for d in datasets:
        g = f"dataset={d}"
        if g not in h["terkalibrasi"]:
            per.append({"dataset": d, "n_pembicara": 0, "n_file": 0,
                        "catatan": "tidak ada file pada mode ini (mis. semua ditolak batas durasi produksi)"})
            continue
        per.append(_ringkas(d, h["terkalibrasi"][g], h["mentah"][g], h["baseline"][g]))
    ok = [p for p in per if p["n_file"]]
    makro = {k: (round(float(np.mean([p[k] for p in ok])), 4) if ok else None) for k in KUNCI_MAKRO}
    makro.update({
        "dataset": [p["dataset"] for p in ok],
        "dataset_tanpa_hasil": [p["dataset"] for p in per if not p["n_file"]],
        "catatan": "rata-rata TAK berbobot antar-dataset. Tiap dataset dirata-rata atas kelasnya sendiri, jadi "
                   "himpunan kelasnya bisa berbeda; baca bersama baris per dataset.",
    })
    gabungan = None
    if "semua" in h["terkalibrasi"]:
        gabungan = _ringkas("gabungan per file (bukan angka utama)", h["terkalibrasi"]["semua"],
                            h["mentah"]["semua"], h["baseline"]["semua"])
    return {"per_dataset": per, "makro_antar_dataset": makro, "gabungan_per_file": gabungan}


def evaluasi_mode(nama: str, bagian: dict[str, Bagian], kelas: list[str], args, latih_y: np.ndarray,
                  latih_kal: np.ndarray, ds_split: dict[str, list[str]]) -> dict:
    """Kalibrasi + ambang dari val mode ini, lalu metrik semua split evaluasi."""
    val = bagian["val"]
    if len(val.y) == 0 or len(np.unique(val.y)) < 2:
        return {"status": "tidak_dievaluasi",
                "alasan": f"val mode {nama} berisi {len(val.y)} file / {len(np.unique(val.y))} kelas; "
                          "kalibrasi tidak bermakna"}
    T = fit_temperature(val)                                   # HANYA val
    kal = {s: dengan_P(b, terapkan_suhu(b.P, T)) for s, b in bagian.items()}
    tau = pilih_ambang(kal["val"], args.target_cakupan)        # HANYA val (terkalibrasi)
    hasil = {}
    for s in EVAL_SPLITS:
        h = {"status": "ok" if len(bagian[s].y) else "kosong", "mentah": {}, "terkalibrasi": {}, "baseline": {}}
        if len(bagian[s].y):
            for g, m in per_kelompok(bagian[s]):
                seed_g = zlib.crc32(f"{nama}|{s}|{g}".encode())
                h["mentah"][g] = metrik(ambil(bagian[s], m), kelas)
                h["terkalibrasi"][g] = metrik(ambil(kal[s], m), kelas, tau, args.bootstrap, args.seed + seed_g)
                h["baseline"][g] = baseline(latih_y, latih_kal, ambil(bagian[s], m), kelas)
        h["ringkasan_dataset"] = ringkasan_dataset(h, ds_split[s])
        hasil[s] = h
    return {"status": "ok", "T": T, "T_dipelajari_dari": "val", "ambang": tau,
            "ambang_dipilih_dari": "val (terkalibrasi)", "target_cakupan": args.target_cakupan,
            "cakupan_val": round(float((kal["val"].P.max(1) >= tau).mean()), 4), "hasil": hasil}


# ------------------------------------------------------------------ pelaporan
def tabel_jumlah(fi: np.ndarray, aug: np.ndarray, aktif: list[Rekaman]) -> dict:
    baris = Counter((aktif[i].split, aktif[i].dataset, bool(a)) for i, a in zip(fi.tolist(), aug.tolist()))
    ok = set(fi.tolist())
    out = {}
    for s in SEMUA_SPLIT:
        for d in sorted({r.dataset for r in aktif if r.split == s}):
            rr = [r for i, r in enumerate(aktif) if r.split == s and r.dataset == d and i in ok]
            out[f"{s}/{d}"] = {
                "pembicara": len({r.pembicara for r in rr}), "file": len(rr),
                "baris_asli": baris[(s, d, False)], "baris_augmentasi": baris[(s, d, True)],
                "label_file": dict(sorted(Counter(r.target for r in rr).items())),
            }
    return out


def tabel_durasi(aktif: list[Rekaman], prod: dict) -> dict:
    """Jumlah & persentase file evaluasi yang ditolak batas durasi produksi, per split/dataset."""
    grup = defaultdict(list)
    for j, i in enumerate(prod["tugas"].tolist()):
        grup[(aktif[i].split, aktif[i].dataset)].append(j)
    out = {}
    for (s, d), js in sorted(grup.items(), key=lambda kv: (EVAL_SPLITS.index(kv[0][0]), kv[0][1])):
        st = [prod["status"][j].split(":")[0] for j in js]
        dur = prod["durasi"][js]
        dur = dur[np.isfinite(dur)]
        n, tolak = len(js), st.count("ditolak_durasi")
        out[f"{s}/{d}"] = {
            "file_evaluasi": n, "lolos": st.count("ok"), "ditolak_durasi": tolak,
            "persen_ditolak": round(100.0 * tolak / n, 1) if n else 0.0, "gagal_decode": st.count("gagal"),
            "durasi_bersuara_median": round(float(np.median(dur)), 2) if dur.size else None,
            "pembicara_lolos": len({aktif[prod["tugas"][j]].pembicara for j, x in zip(js, st) if x == "ok"}),
        }
    return out


def keterbatasan(jumlah: dict, modes: dict, durasi: dict | None) -> list[str]:
    cat = []
    riset = modes["riset"]
    if riset["status"] == "ok":
        per = riset["hasil"]["uji_indo"]["ringkasan_dataset"]["per_dataset"]
        n_id = sum(p["n_pembicara"] for p in per)
        rinci = ", ".join(f"{p['dataset']} {p['n_pembicara']}" for p in per)
        cat.append(f"Uji Indonesia hanya {n_id} pembicara ({rinci}). CI per pembicara akan lebar; selisih BA kecil "
                   "antarvarian tidak bermakna. Semua data Indonesia adalah ujaran AKTING, bukan curhatan spontan.")
    for k, v in jumlah.items():
        if k.split("/")[0] in EVAL_SPLITS and v["pembicara"] < 5:
            cat.append(f"{k}: hanya {v['pembicara']} pembicara; angka per dataset ini sangat tidak stabil.")
    for mode, hm in modes.items():
        if hm["status"] != "ok":
            cat.append(f"Mode {mode} tidak dievaluasi: {hm['alasan']}")
            continue
        for s in EVAL_SPLITS:
            for p in hm["hasil"][s]["ringkasan_dataset"]["per_dataset"]:
                if p.get("catatan"):
                    cat.append(f"[{mode}] {s}/{p['dataset']}: {p['catatan']}")
    if durasi:
        for k, v in durasi.items():
            if v["persen_ditolak"] >= 20:
                cat.append(f"{k}: {v['persen_ditolak']}% file evaluasi ditolak batas durasi produksi "
                           f"({settings.min_seconds:g} dtk); mode produksi hanya mewakili sisanya.")
    cat.append("Kalibrasi & ambang dipelajari di val (pembicara dataset pool). Bila val tidak mewakili penutur "
               "Indonesia, kalibrasi di uji_indo bisa tetap buruk; lihat ECE uji_indo, bukan ECE val.")
    cat.append("Mode produksi meniru pemrosesan serving, tetapi domain rekaman dataset (akting, WAV) tetap berbeda "
               "dari audio pengguna: hasilnya BUKAN performa produksi sebenarnya.")
    return cat


def _f(x) -> str:
    return "-" if x is None else (f"{x:.3f}" if isinstance(x, float) else str(x))


def _ci(ci) -> str:
    return f" [{_f(ci[0])}; {_f(ci[1])}]" if ci else ""


KEPALA_DATASET = ("| dataset | spk | file | distribusi kelas | BA [CI95 spk] | peluang | macro-F1 | ECE mentah→kal | "
                  "cakupan | BA selektif¹ | kelas terlayani | BA (abstain=salah) | BA mayoritas |\n"
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def _baris_md(p: dict) -> str:
    if not p.get("n_file"):
        return f"| {p['dataset']} | 0 | 0 | {p.get('catatan', '')} | - | - | - | - | - | - | - | - | - |"
    dist = ", ".join(f"{k} {v}" for k, v in p["distribusi_kelas"].items())
    return (f"| {p['dataset']} | {p['n_pembicara']} | {p['n_file']} | {dist} | "
            f"{_f(p['ba'])}{_ci(p['ba_ci95_per_pembicara'])} | {_f(p['ba_peluang'])} | {_f(p['macro_f1'])} | "
            f"{_f(p['ece_mentah'])}→{_f(p['ece'])} | {_f(p['cakupan'])} | {_f(p['ba_selektif'])} | "
            f"{p['n_kelas_terlayani']}/{p['n_kelas']} | {_f(p['ba_abstain_dihitung_salah'])} | {_f(p['ba_mayoritas'])} |")


def _tabel_split(L: list[str], h: dict, judul: str) -> None:
    rd = h["ringkasan_dataset"]
    mk = rd["makro_antar_dataset"]
    L += [f"### {judul}", "", KEPALA_DATASET]
    L += [_baris_md(p) for p in rd["per_dataset"]]
    L.append(f"| **makro antar-dataset** ({len(mk['dataset'])}) | - | - | tak berbobot | {_f(mk['ba'])} | "
             f"{_f(mk['ba_peluang'])} | {_f(mk['macro_f1'])} | -→{_f(mk['ece'])} | {_f(mk['cakupan'])} | "
             f"{_f(mk['ba_selektif'])} | - | {_f(mk['ba_abstain_dihitung_salah'])} | {_f(mk['ba_mayoritas'])} |")
    if rd["gabungan_per_file"]:
        L.append(_baris_md(rd["gabungan_per_file"]))
    if mk["dataset_tanpa_hasil"]:
        L += ["", f"Dataset tanpa hasil pada mode ini: {', '.join(mk['dataset_tanpa_hasil'])}."]
    cat = [f"- {p['dataset']}: {p['catatan']}" for p in rd["per_dataset"] if p.get("catatan") and p.get("n_file")]
    L += ([""] + cat if cat else []) + [""]


def tulis_md(lap: dict, path: Path) -> None:
    k = lap["konfigurasi"]
    L = [f"# Evaluasi SER (Fase 0) — {lap['waktu']}", "",
         f"Resep: model `{k['model']}`, fitur `{k['feature_version']}`, skema `{k['skema']}`, kalimat `{k['kalimat']}`, "
         f"augmentasi {k['augment']}. Model produksi TIDAK dimuat.", "",
         "> Angka di sini BUKAN performa produksi: data uji adalah ujaran akting (WAV), bukan audio pengguna.", ""]
    bk = lap.get("bobot_kelas") or {"mode": "tidak"}
    if bk["mode"] != "tidak":
        L += [f"Bobot kelas: `{bk['mode']}` ({bk['rumus']}), dari {bk['dihitung_dari']}. "
              f"Bobot: {bk['bobot_per_kelas']}; porsi baris latih: {bk['porsi_baris_latih']}.", ""]
    nm = (lap.get("normalisasi") or {}).get("mode", "tidak")
    if nm != "tidak" or lap.get("seed_model", k["seed"]) != k["seed"]:
        L += [f"Normalisasi fitur: `{nm}`; seed model: {lap.get('seed_model', k['seed'])} (seed split: {k['seed']}).", ""]
    L += ["## Skema label", "", "| asli | bersama |", "|---|---|"]
    L += [f"| {a} | {b or '(dibuang)'} |" for a, b in lap["skema_label"].items()]
    L += ["", "## Jumlah per split (mode riset)", "",
          "| split/dataset | pembicara | file | baris asli | baris aug | label (file) |", "|---|---|---|---|---|---|"]
    L += [f"| {a} | {v['pembicara']} | {v['file']} | {v['baris_asli']} | {v['baris_augmentasi']} | {v['label_file']} |"
          for a, v in lap["jumlah"].items()]
    if lap["durasi_produksi"]:
        L += ["", f"## Batas durasi produksi (bersuara ≥ {settings.min_seconds:g} dtk)", "",
              "| split/dataset | file evaluasi | lolos | ditolak durasi | % ditolak | gagal decode | "
              "median durasi bersuara | pembicara lolos |", "|---|---|---|---|---|---|---|---|"]
        L += [f"| {a} | {v['file_evaluasi']} | {v['lolos']} | {v['ditolak_durasi']} | {v['persen_ditolak']} | "
              f"{v['gagal_decode']} | {_f(v['durasi_bersuara_median'])} | {v['pembicara_lolos']} |"
              for a, v in lap["durasi_produksi"].items()]
    L += ["", "## Perbedaan dengan serving yang belum direplikasi", ""] + [f"- {b}" for b in BEDA_SERVING]
    L += ["", f"¹ BA selektif: {DEFINISI_BA_SELEKTIF}. Selalu dibaca bersama kolom cakupan.", ""]
    for mode in MODES:
        hm = lap["mode"].get(mode)
        if hm is None:
            continue
        judul = {"riset": "Mode riset (semua file valid, unit seperti training)",
                 "produksi": "Mode produksi (durasi ≥ batas, jendela & bobot seperti serving)"}[mode]
        L += [f"## {judul}", ""]
        if hm["status"] != "ok":
            L += [f"Tidak dievaluasi: {hm['alasan']}", ""]
            continue
        L += [f"T = {hm['T']:.3f} (dari val). Ambang abstain = {hm['ambang']:.3f}; cakupan val "
              f"{hm['cakupan_val']:.3f} (target {hm['target_cakupan']}).", ""]
        _tabel_split(L, hm["hasil"]["uji_indo"], "uji_indo — per dataset (angka utama)")
        _tabel_split(L, hm["hasil"]["uji"], "uji — pembicara tertahan dataset pool")
        _tabel_split(L, hm["hasil"]["val"], "val — OPTIMISTIS (T dan ambang dipilih di sini)")
    L += ["## Pemeriksaan kebocoran", "", f"```\n{json.dumps(lap['kebocoran'], indent=2, ensure_ascii=False)}\n```",
          "", "## Keterbatasan", ""]
    L += [f"- {x}" for x in lap["keterbatasan"]]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def gambar(lap: dict, out: Path) -> list[str]:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib tidak tersedia: grafik dilewati (data reliabilitas & risk-coverage tetap ada di JSON).")
        return []
    warna = ["#2B7A80", "#7B5EA7", "#E8B04B", "#1D2340", "#9AA0B4"]
    dibuat = []
    for mode, hm in lap["mode"].items():
        if hm["status"] != "ok":
            continue
        for s in ("uji_indo", "uji"):
            grup = [g for g in hm["hasil"][s]["terkalibrasi"] if g.startswith("dataset=")]
            if not grup:
                continue
            fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2))
            for g, wr in zip(grup, warna * 3):
                m = hm["hasil"][s]["terkalibrasi"][g]
                d = g.split("=", 1)[1]
                a1.plot([b["keyakinan"] for b in m["reliabilitas"]], [b["akurasi"] for b in m["reliabilitas"]],
                        "o-", color=wr, lw=2, ms=5, label=f"{d} (ECE {m['ece']:.3f})")
                rc = m["risk_coverage"]["titik"]
                a2.plot([t["cakupan"] for t in rc], [t["ba_selektif"] for t in rc], "-", color=wr, lw=2,
                        label=f"{d} (cakupan di ambang {m['abstain']['cakupan']:.2f})")
            a1.plot([0, 1], [0, 1], ":", color="#1D2340", lw=1)
            a1.set(xlabel="keyakinan rata-rata (terkalibrasi)", ylabel="akurasi",
                   title=f"reliabilitas · {mode} · {s}", xlim=(0, 1), ylim=(0, 1))
            a2.set(xlabel="cakupan", ylabel="BA selektif (semua kelas; tak terlayani = 0)",
                   title=f"risk-coverage · {mode} · {s}", xlim=(0, 1), ylim=(0, 1))
            for a in (a1, a2):
                a.grid(alpha=0.25)
                a.legend(fontsize=8, frameon=False)
            fig.tight_layout()
            p = out / f"kalibrasi_{mode}_{s}.png"
            fig.savefig(p, dpi=130)
            plt.close(fig)
            dibuat.append(p.name)
    return dibuat


def _js(o):
    if isinstance(o, dict):
        return {str(k): _js(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_js(v) for v in o]
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, Path):
        return o.as_posix()
    return o


# ------------------------------------------------------------------ eksperimen normalisasi fitur
EPS_CMVN = 1e-6


def _kolom_mfcc(pola: str) -> np.ndarray:
    return np.array([features.FEATURE_NAMES.index(pola.format(i)) for i in range(features.N_MFCC)])


IDX_MFCC_MEAN = _kolom_mfcc("mfcc{}_mean")
IDX_MFCC_STD = _kolom_mfcc("mfcc{}_std")
IDX_DMFCC_MEAN = _kolom_mfcc("dmfcc{}_mean")
IDX_DMFCC_STD = _kolom_mfcc("dmfcc{}_std")


def cmvn_mfcc_unit(X: np.ndarray) -> np.ndarray:
    """CMVN 20 koefisien MFCC per UNIT analisis (satu baris = satu potongan yang masuk features.extract).

    Setara dengan menormalkan frame MFCC unit itu, mfcc' = (mfcc - mu_i) / sd_i, lalu menghitung ulang statistik:
      mfcc_i_mean' = 0, mfcc_i_std' = 1, dmfcc_i_mean' = dmfcc_i_mean / sd_i, dmfcc_i_std' = dmfcc_i_std / sd_i
    (np.gradient linear; offset konstan lenyap). sd_i adalah mfcc_i_std BARIS ITU SENDIRI, jadi tidak ada statistik
    antar-baris, antar-file, antar-penutur, maupun dari split mana pun. Bila sd_i < EPS_CMVN koefisien dianggap
    konstan: frame ternormalisasi = 0, sehingga mean', std', dan kedua statistik delta = 0.
    60 kolom lain (RMS, spektral, F0, voiced_ratio, jitter) dan jumlah dimensi tidak berubah."""
    _wajib(X.ndim == 2 and X.shape[1] == features.N_FEATURES, f"bentuk fitur tidak dikenal: {X.shape}")
    sd = X[:, IDX_MFCC_STD].astype(np.float64)
    ok = sd >= EPS_CMVN
    skala = np.where(ok, 1.0 / np.where(ok, sd, 1.0), 0.0)
    out = X.copy()
    out[:, IDX_MFCC_MEAN] = 0.0
    out[:, IDX_MFCC_STD] = ok.astype(out.dtype)
    for idx in (IDX_DMFCC_MEAN, IDX_DMFCC_STD):
        out[:, idx] = (X[:, idx].astype(np.float64) * skala).astype(out.dtype)
    _wajib(bool(np.isfinite(out).all()), "hasil CMVN mengandung nilai tak hingga/NaN")
    return out


def terapkan_normalisasi(X: np.ndarray, mode: str) -> tuple[np.ndarray, dict]:
    """Satu pintu untuk fitur riset (latih + evaluasi) DAN produksi. mode 'tidak' mengembalikan objek yang sama."""
    if mode == "tidak":
        return X, {"n_unit": int(len(X))}
    _wajib(mode == "cmvn_mfcc_unit", f"normalisasi tidak dikenal: {mode}")
    return cmvn_mfcc_unit(X), {"n_unit": int(len(X)),
                               "koefisien_unit_di_bawah_eps": int((X[:, IDX_MFCC_STD] < EPS_CMVN).sum())}


def sidik_kode() -> dict:
    akar = Path(__file__).resolve().parent.parent
    return {r: hashlib.sha256((akar / r).read_bytes()).hexdigest()
            for r in ("ml/eval_ser.py", "ml/train_emotion.py", "app/features.py", "app/audio.py", "app/config.py")}


# ------------------------------------------------------------------ eksperimen pembobotan kelas
def bobot_kelas_latih(y_latih: np.ndarray, K: int, kelas: list[str]) -> tuple[np.ndarray, dict]:
    """sample_weight per baris = n / (K * n_kelas), rumus class_weight='balanced' sklearn.

    Argumennya HANYA label baris split latih (termasuk baris augmentasi & potongan, karena itulah yang dilihat
    MLP). Val/uji/uji_indo tidak pernah masuk ke sini. Rata-rata bobot = 1, jadi skala loss & regularisasi L2
    (dibagi jumlah bobot di sklearn) setara dengan tanpa bobot."""
    n_k = np.bincount(y_latih, minlength=K)
    _wajib(bool((n_k > 0).all()), f"kelas tanpa baris latih: {[kelas[c] for c in range(K) if n_k[c] == 0]}")
    w_k = len(y_latih) / (K * n_k)
    w = w_k[y_latih]
    _wajib(len(w) == len(y_latih) and abs(float(w.mean()) - 1.0) < 1e-9, "bobot latih tidak konsisten")
    info = {
        "mode": "seimbang",
        "rumus": "n_baris_latih / (K * n_baris_latih_kelas)",
        "dihitung_dari": "baris split latih saja (asli + augmentasi + potongan); val/uji/uji_indo tidak dipakai",
        "n_baris_latih": int(len(y_latih)),
        "baris_latih_per_kelas": {kelas[c]: int(n_k[c]) for c in range(K)},
        "porsi_baris_latih": {kelas[c]: round(float(n_k[c] / len(y_latih)), 4) for c in range(K)},
        "bobot_per_kelas": {kelas[c]: round(float(w_k[c]), 6) for c in range(K)},
        "catatan": "StandardScaler tidak diberi bobot (sama dengan baseline). Early stopping internal MLP memakai "
                   "akurasi berbobot pada 10 % baris latih yang sama dengan baseline (indeks train_test_split "
                   "tidak bergantung pada bobot).",
    }
    return w, info


def sidik_split(recs: list[Rekaman]) -> dict:
    """SHA-256 daftar (path, dataset, pembicara, split, target) per split: bukti test set identik antar-run."""
    out = {}
    for s in SEMUA_SPLIT:
        baris = sorted((r.path.as_posix(), r.dataset, r.pembicara, r.split, r.target) for r in recs if r.split == s)
        out[s] = {"n_file": len(baris), "sha256": hashlib.sha256(json.dumps(baris).encode()).hexdigest()}
    return out


# ------------------------------------------------------------------ CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for nama in ("ravdess", "tess", "crema", "indowave", "inesco"):
        ap.add_argument(f"--{nama}", type=Path)
    ap.add_argument("--indo-actor", type=Path, dest="indo_actor")
    ap.add_argument("--skema", choices=sorted(SKEMA), default="empat")
    ap.add_argument("--model", choices=["mlp", "random_forest"], default="mlp",
                    help="resep dari train_emotion.candidates; TIDAK ada pemilihan model berdasarkan skor uji")
    ap.add_argument("--augment", action="store_true", help="augmentasi train_emotion, HANYA untuk split latih")
    ap.add_argument("--bobot-kelas", choices=["tidak", "seimbang"], default="tidak", dest="bobot_kelas",
                    help="seimbang: sample_weight MLP = n / (K * n_kelas), dihitung HANYA dari baris split latih "
                         "(setara class_weight='balanced'). Default tidak = resep produksi.")
    ap.add_argument("--normalisasi", choices=["tidak", "cmvn_mfcc_unit"], default="tidak",
                    help="cmvn_mfcc_unit: CMVN 20 koefisien MFCC per unit analisis, sama untuk latih dan evaluasi")
    ap.add_argument("--seed-model", type=int, default=None, dest="seed_model",
                    help="random_state model saja (default = --seed); tidak mengubah split atau bootstrap")
    ap.add_argument("--kalimat", choices=["ketat", "longgar"], default="ketat",
                    help="ketat: kalimat latih dan evaluasi disjoint (bila identitas kalimat diketahui)")
    ap.add_argument("--indo-hanya-uji", action="store_true", help="semua penutur Indonesia hanya untuk uji")
    ap.add_argument("--uji-indo", nargs="+", default=None, metavar="PEMBICARA",
                    help="daftar eksplisit pembicara Indonesia tertahan (INESCO selalu tertahan)")
    ap.add_argument("--n-uji-indowave", type=int, default=5, help="jumlah aktor IndoWave tertahan (acak, seed tetap)")
    ap.add_argument("--uji-indo-actor", choices=["f", "m", "keduanya", "tidak"], default="m")
    ap.add_argument("--frac-val", type=float, default=0.15)
    ap.add_argument("--frac-uji", type=float, default=0.15)
    ap.add_argument("--frac-kalimat-eval", type=float, default=0.34)
    ap.add_argument("--target-cakupan", type=float, default=0.8, help="cakupan abstain yang dituju DI VAL")
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--cache", type=Path, help="berkas .npz fitur riset; dipakai bila cocok, dibuat bila belum ada")
    ap.add_argument("--cache-produksi", type=Path, dest="cache_produksi",
                    help="berkas .npz fitur mode produksi (default: <cache>_produksi.npz bila --cache diberikan)")
    ap.add_argument("--tanpa-mode-produksi", action="store_true", dest="tanpa_mode_produksi",
                    help="lewati mode produksi (hanya mode riset)")
    ap.add_argument("--out", type=Path, help="folder BARU untuk laporan (default data/eksperimen/eval_ser/run_<waktu>)")
    ap.add_argument("--jobs", type=int, default=-1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limit", type=int, default=0)
    return ap


def main(argv=None) -> dict:
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.cache is not None and args.cache.suffix != ".npz":
        ap.error("--cache harus berakhiran .npz")
    if args.cache_produksi is None and args.cache is not None:
        args.cache_produksi = args.cache.with_name(args.cache.stem + "_produksi.npz")
    if args.cache_produksi is not None and args.cache_produksi.suffix != ".npz":
        ap.error("--cache-produksi harus berakhiran .npz")
    if args.cache is not None and args.cache_produksi is not None and \
            args.cache.resolve() == args.cache_produksi.resolve():
        ap.error("--cache dan --cache-produksi harus berkas yang berbeda")
    if not 0 < args.target_cakupan <= 1:
        ap.error("--target-cakupan harus di (0, 1]")
    if args.seed_model is None:
        args.seed_model = args.seed
    if args.bobot_kelas != "tidak" and args.model != "mlp":
        ap.error("--bobot-kelas hanya untuk --model mlp (random_forest di resep sudah memakai class_weight)")
    waktu = time.strftime("%Y%m%d_%H%M%S")
    out = args.out or Path(__file__).resolve().parent.parent / "data" / "eksperimen" / "eval_ser" / f"run_{waktu}"
    if out.exists():
        ap.error(f"--out {out} sudah ada; pilih folder baru (berkas yang ada tidak akan ditimpa)")

    try:
        recs = kumpulkan(args)
        info_split = tetapkan_split(recs, args)
    except ValueError as exc:
        ap.error(str(exc))
    kebocoran = periksa_kebocoran(recs, args.kalimat == "ketat")  # KebocoranData → berhenti keras
    kelas = sorted({r.target for r in recs})
    k_idx = {c: i for i, c in enumerate(kelas)}
    K = len(kelas)
    aktif = [r for r in recs if r.split in SEMUA_SPLIT]
    ds_split = {s: sorted({r.dataset for r in aktif if r.split == s}) for s in EVAL_SPLITS}
    print("Split:", dict(Counter(r.split for r in recs)))
    out.mkdir(parents=True, exist_ok=False)  # dibuat setelah split lolos pemeriksaan kebocoran

    # ---- mode riset: fitur seperti training (fungsi & kunci cache tidak berubah → cache lama tetap kompatibel)
    X, fi, aug, gagal = ekstrak(aktif, args.augment, args.jobs, args.cache)
    _wajib(X.shape == (len(fi), features.N_FEATURES) and aug.shape == fi.shape,
           f"bentuk fitur/cache tidak konsisten: X {X.shape}, fi {fi.shape}, aug {aug.shape}")
    _wajib(len(fi) == 0 or (int(fi.min()) >= 0 and int(fi.max()) < len(aktif)),
           "indeks file pada fitur di luar daftar aktif")
    X, norm_riset = terapkan_normalisasi(X, args.normalisasi)   # setelah cache; latih dan evaluasi sekaligus
    info_norm = {"mode": args.normalisasi, "riset": norm_riset}
    if args.normalisasi != "tidak":
        info_norm |= {"unit": "per baris fitur (satu potongan yang masuk features.extract)", "eps": EPS_CMVN,
                      "kolom_diubah": [int(i) for i in np.concatenate(
                          [IDX_MFCC_MEAN, IDX_MFCC_STD, IDX_DMFCC_MEAN, IDX_DMFCC_STD])]}
    split_baris = np.array([aktif[i].split for i in fi])
    y_baris = np.array([k_idx[aktif[i].target] for i in fi], dtype=np.int64)
    _wajib(not aug[split_baris != "latih"].any(), "baris augmentasi di luar split latih")

    latih = split_baris == "latih"
    hilang = set(range(K)) - set(np.unique(y_baris[latih]).tolist())
    if hilang:
        raise SystemExit(f"Kelas tidak ada di split latih: {[kelas[i] for i in hilang]}")
    print(f"Melatih {args.model} pada {int(latih.sum()):,} baris latih…", flush=True)
    model = te.candidates(args.seed_model)[args.model]          # satu-satunya pemakaian --seed-model
    info_bobot = {"mode": "tidak"}
    if args.bobot_kelas == "tidak":
        model.fit(X[latih], y_baris[latih])                    # resep produksi, identik dengan run_utama_v1
    else:
        w_latih, info_bobot = bobot_kelas_latih(y_baris[latih], K, kelas)   # HANYA label baris latih
        langkah = model.steps[-1][0]
        _wajib(langkah == "mlpclassifier", f"langkah terakhir pipeline bukan MLP: {langkah}")
        print("Bobot kelas (dari latih):", info_bobot["bobot_per_kelas"], flush=True)
        model.fit(X[latih], y_baris[latih], **{f"{langkah}__sample_weight": w_latih})

    latih_file = sorted(set(fi[latih].tolist()))
    latih_y = np.array([k_idx[aktif[i].target] for i in latih_file], dtype=np.int64)
    latih_kal = np.array([aktif[i].kalimat for i in latih_file])

    modes: dict[str, dict] = {}
    baris_r = {s: np.where((split_baris == s) & ~aug)[0] for s in EVAL_SPLITS}
    bagian_r = bangun_bagian(model, X, fi, baris_r, aktif, k_idx, K)
    modes["riset"] = evaluasi_mode("riset", bagian_r, kelas, args, latih_y, latih_kal, ds_split)

    # ---- mode produksi: file evaluasi diproses ala serving; model yang SAMA
    durasi = None
    if not args.tanpa_mode_produksi:
        prod = ekstrak_produksi(aktif, args.jobs, args.cache_produksi)
        Xp, fip, ep = prod["X"], prod["fi"], prod["energi"]
        _wajib(Xp.shape == (len(fip), features.N_FEATURES) and ep.shape == fip.shape,
               f"bentuk fitur produksi tidak konsisten: X {Xp.shape}, fi {fip.shape}, energi {ep.shape}")
        _wajib(len(prod["status"]) == len(prod["tugas"]) == len(prod["durasi"]),
               "status/durasi mode produksi tidak sejajar dengan daftar file evaluasi")
        Xp, info_norm["produksi"] = terapkan_normalisasi(Xp, args.normalisasi)   # transformasi yang sama
        split_p = np.array([aktif[i].split for i in fip])
        _wajib(not np.isin(split_p, ["latih"]).any(), "fitur mode produksi berisi file latih")
        baris_p = {s: np.where(split_p == s)[0] for s in EVAL_SPLITS}
        bagian_p = bangun_bagian(model, Xp, fip, baris_p, aktif, k_idx, K, energi=ep)
        modes["produksi"] = evaluasi_mode("produksi", bagian_p, kelas, args, latih_y, latih_kal, ds_split)
        durasi = tabel_durasi(aktif, prod)

    jumlah = tabel_jumlah(fi, aug, aktif)
    lap = {
        "waktu": waktu,
        "konfigurasi": {**{k: v for k, v in vars(args).items()}, "feature_version": features.FEATURE_VERSION,
                        "segment_seconds": settings.segment_seconds, "min_seconds": settings.min_seconds,
                        "max_seconds": settings.max_seconds, "kelas": kelas},
        "skema_label": SKEMA[args.skema],
        "split": info_split,
        "sidik_split": sidik_split(recs),
        "bobot_kelas": info_bobot,
        "normalisasi": info_norm,
        "seed_model": args.seed_model,
        "sidik_kode": sidik_kode(),
        "jumlah": jumlah,
        "durasi_produksi": durasi,
        "beda_serving": BEDA_SERVING,
        "file_gagal": gagal,
        "kebocoran": kebocoran,
        "definisi_ba_selektif": DEFINISI_BA_SELEKTIF,
        "mode": modes,
    }
    lap["keterbatasan"] = keterbatasan(jumlah, modes, durasi)
    lap["grafik"] = gambar(lap, out)
    (out / "laporan.json").write_text(json.dumps(_js(lap), indent=2, ensure_ascii=False), encoding="utf-8")
    tulis_md(lap, out / "laporan.md")
    for mode, hm in modes.items():
        if hm["status"] != "ok":
            print(f"[{mode}] tidak dievaluasi: {hm['alasan']}")
            continue
        rd = hm["hasil"]["uji_indo"]["ringkasan_dataset"]
        for p in rd["per_dataset"]:
            if not p["n_file"]:
                print(f"[{mode}] uji_indo/{p['dataset']}: 0 file ({p['catatan']})")
                continue
            print(f"[{mode}] uji_indo/{p['dataset']}: {p['n_pembicara']} spk, {p['n_file']} file, BA {p['ba']:.3f} "
                  f"(peluang {p['ba_peluang']:.3f}); cakupan {p['cakupan']:.2f} → BA selektif {p['ba_selektif']:.3f} "
                  f"({p['n_kelas_terlayani']}/{p['n_kelas']} kelas terlayani)")
        mk = rd["makro_antar_dataset"]
        if mk["ba"] is not None:
            print(f"[{mode}] uji_indo makro antar-dataset ({len(mk['dataset'])}): BA {mk['ba']:.3f}, "
                  f"cakupan {mk['cakupan']:.2f} → BA selektif {mk['ba_selektif']:.3f}")
    print(f"Laporan: {out}")
    return lap


if __name__ == "__main__":
    main()
