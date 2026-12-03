"""Jalur inferensi kandidat: audio -> potongan -> encoder Whisper Base -> mean+std -> LR -> probabilitas per file.

Harus identik dengan ekstraksi TASK 10A-L1 (`ml.embed_whisper_ser`) dan agregasi evaluasi L3
(`ml.eval_ser.prob_per_file`):
  y     = peak_normalize(trim_silence(decode_file(path, 16000)))                     (app.audio)
  segs  = train_emotion.chunks(y)         (<= 6 dtk utuh; selebihnya jendela 3 dtk overlap 50 %, maksimal 6 potongan)
  mel   = fe(seg); F = frame; enc = encode(pad_or_trim(mel)) -> [1, 1500, 512]
  n_v   = min(1500, ceil(F / 2)); x = enc[0, :n_v] (float64); embedding = [mean, std ddof=0] float32 -> 1024
  energi= features.extract(seg)[rms_mean]; bobot potongan = energi / maks, di bawah 0,15 -> 0 (semua 0 -> rata)
Tambahan KHUSUS inferensi (hanya menolak, tidak mengubah audio sah): audio mentah hening (puncak < 1e-4) ditolak.
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
from pathlib import Path

import numpy as np

from app import audio as A
from app import features
from app.config import settings
from ml import train_emotion as te

KELAS = ("negatif_aktif", "negatif_pasif", "netral", "positif")   # urutan = indeks kelas saat training L3
DIM = 512
N_EMB = 2 * DIM
RMS_IDX = features.FEATURE_NAMES.index("rms_mean")
AMBANG_HENING_POTONGAN = 0.15            # sama dengan eval_ser.AMBANG_HENING
PUNCAK_MINIMUM = 1e-4                    # sekitar -80 dBFS; audio dataset terlemah yang dicek: 6e-3
PANJANG_MINIMUM = features.SR // 4       # sama dengan train_emotion._featurize
ENCODER = {"nama": "base", "repo": "Systran/faster-whisper-base", "compute": "int8", "device": "cpu", "threads": 3}


class AudioDitolak(ValueError):
    """Audio tidak bisa atau tidak layak diproses."""


def _cek_pengaturan() -> None:
    if settings.sample_rate != 16_000 or settings.segment_seconds != 3.0 or features.SR != 16_000:
        raise RuntimeError(f"pengaturan audio berbeda dari saat ekstraksi L1: sr={settings.sample_rate}, "
                           f"segment_seconds={settings.segment_seconds}")
    if te.MAX_SEGMENTS_PER_FILE != 6:
        raise RuntimeError("MAX_SEGMENTS_PER_FILE berbeda dari saat ekstraksi L1")


# ------------------------------------------------------------------ encoder
def folder_encoder() -> Path:
    from faster_whisper.utils import download_model
    return Path(download_model(ENCODER["nama"], local_files_only=True))      # tidak pernah mengunduh


def sidik_encoder() -> dict:
    d = folder_encoder()
    h = hashlib.sha256()
    with open(d / "model.bin", "rb") as fh:
        for blok in iter(lambda: fh.read(1 << 20), b""):
            h.update(blok)
    return {**ENCODER, "revisi": d.name, "sha256_model_bin": h.hexdigest()}


def muat_encoder():
    from faster_whisper import WhisperModel
    return WhisperModel(str(folder_encoder()), device=ENCODER["device"], compute_type=ENCODER["compute"],
                        cpu_threads=ENCODER["threads"], local_files_only=True)


# ------------------------------------------------------------------ audio -> potongan -> embedding
def siapkan_audio(path) -> tuple[list[np.ndarray], dict]:
    _cek_pengaturan()
    p = Path(path)
    if not p.is_file():
        raise AudioDitolak(f"berkas tidak ditemukan: {p}")
    if p.stat().st_size == 0:
        raise AudioDitolak("berkas kosong")
    try:
        mentah = A.decode_file(p, features.SR)
    except A.AudioError as exc:
        raise AudioDitolak(f"audio tidak bisa dibaca: {exc}") from exc
    puncak = float(np.max(np.abs(mentah)))
    if puncak < PUNCAK_MINIMUM:
        raise AudioDitolak("audio hening (tidak ada sinyal)")
    y = A.peak_normalize(A.trim_silence(mentah))
    if y.size < PANJANG_MINIMUM:
        raise AudioDitolak("audio terlalu pendek setelah hening di tepi dibuang (< 0,25 dtk)")
    segs = te.chunks(y)
    win = settings.segment_seconds * features.SR
    semua = 1 if y.size <= 2 * win else sum(1 for _ in features.segments(y, features.SR, settings.segment_seconds))
    info = {"durasi_mentah_dtk": round(mentah.size / features.SR, 3),
            "durasi_dipakai_dtk": round(y.size / features.SR, 3),
            "puncak_mentah": puncak, "n_potongan": len(segs), "n_jendela_tersedia": int(semua),
            "terpotong_batas_6": bool(semua > len(segs))}
    return segs, info


def embedding_potongan(encoder, seg: np.ndarray) -> tuple[np.ndarray, int]:
    from faster_whisper.audio import pad_or_trim
    mel = encoder.feature_extractor(seg)
    n_frame = mel.shape[-1]
    out = np.array(encoder.encode(pad_or_trim(mel)))
    if out.shape != (1, 1500, DIM):
        raise RuntimeError(f"bentuk keluaran encoder tak terduga: {out.shape}")
    n_v = min(1500, math.ceil(n_frame / 2))
    x = out[0, :n_v].astype(np.float64)
    emb = np.concatenate([x.mean(0).astype(np.float32), x.std(0).astype(np.float32)])
    if not np.isfinite(emb).all():
        raise RuntimeError("embedding mengandung NaN/Inf")
    return emb, n_v


def ekstrak(encoder, segs: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    E = np.stack([embedding_potongan(encoder, s)[0] for s in segs])
    energi = np.array([features.extract(s, features.SR)[RMS_IDX] for s in segs], np.float32).astype(np.float64)
    return E, energi


def agregasi(P: np.ndarray, energi: np.ndarray) -> np.ndarray:
    """Probabilitas per potongan -> per file; rumus sama persis dengan eval_ser.prob_per_file."""
    w = energi / (energi.max() + 1e-9)
    w = np.where(w < AMBANG_HENING_POTONGAN, 0.0, w)
    if w.sum() == 0:
        w = np.ones_like(w)
    out = (P * w[:, None]).sum(0) / w.sum()
    return out / out.sum()


# ------------------------------------------------------------------ classifier (bobot linear; tanpa pickle)
class ModelLinear:
    """StandardScaler + LogisticRegression multinomial sebagai array biasa."""

    def __init__(self, mean, scale, coef, intercept, kelas=KELAS):
        self.mean, self.scale = np.asarray(mean, np.float64), np.asarray(scale, np.float64)
        self.coef, self.intercept = np.asarray(coef), np.asarray(intercept)
        self.kelas = tuple(kelas)
        n, k = self.mean.size, len(self.kelas)
        if self.kelas != KELAS or self.scale.shape != (n,) or self.coef.shape != (k, n) or self.intercept.shape != (k,):
            raise ValueError(f"bentuk model tidak konsisten: {self.coef.shape}, {self.kelas}")

    def predict_proba(self, F: np.ndarray) -> np.ndarray:
        z = np.array(F, np.float32, copy=True)
        if z.ndim != 2 or z.shape[1] != self.mean.size:
            raise ValueError(f"masukan {z.shape}, model mengharapkan {self.mean.size} fitur")
        z -= self.mean
        z /= self.scale
        d = z @ self.coef.T + self.intercept
        d = d - d.max(1, keepdims=True)
        e = np.exp(d)
        return e / e.sum(1, keepdims=True)


def sha_berkas(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def versi() -> dict:
    import ctranslate2
    import faster_whisper
    import scipy
    import sklearn
    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "scikit-learn": sklearn.__version__, "ctranslate2": ctranslate2.__version__,
            "faster_whisper": faster_whisper.__version__}


def simpan_model(folder: Path, model: ModelLinear, meta: dict) -> None:
    """Menulis model.npz + model.json ke folder BARU."""
    folder.mkdir(parents=True, exist_ok=False)
    np.savez(folder / "model.npz", mean=model.mean, scale=model.scale, coef=model.coef, intercept=model.intercept)
    meta = {**meta, "kelas": list(model.kelas), "n_fitur": int(model.mean.size),
            "sha256_model_npz": sha_berkas(folder / "model.npz")}
    with open(folder / "model.json", "x", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1, ensure_ascii=False)


def muat_model(folder: Path) -> tuple[ModelLinear, dict]:
    folder = Path(folder)
    meta = json.loads((folder / "model.json").read_text(encoding="utf-8"))
    if sha_berkas(folder / "model.npz") != meta["sha256_model_npz"]:
        raise RuntimeError("model.npz tidak cocok dengan checksum di model.json")
    with np.load(folder / "model.npz", allow_pickle=False) as z:
        m = ModelLinear(z["mean"], z["scale"], z["coef"], z["intercept"], meta["kelas"])
    return m, meta


class Kandidat:
    """Model + encoder siap pakai. Encoder diperiksa terhadap checksum yang dicatat saat training."""

    def __init__(self, folder: Path, izinkan_tiruan: bool = False):
        self.model, self.meta = muat_model(folder)
        if self.meta.get("tiruan") and not izinkan_tiruan:
            raise RuntimeError("model ini TIRUAN (smoke test), bukan hasil training")
        kini = sidik_encoder()
        if kini["sha256_model_bin"] != self.meta["encoder"]["sha256_model_bin"]:
            raise RuntimeError("berkas encoder Whisper berbeda dari yang dipakai saat training")
        beda = {k: (v, versi().get(k)) for k, v in self.meta.get("versi", {}).items() if versi().get(k) != v}
        self.peringatan_versi = beda
        self.encoder = muat_encoder()

    def prediksi(self, path) -> dict:
        segs, info = siapkan_audio(path)
        emb, energi = ekstrak(self.encoder, segs)
        P = self.model.predict_proba(emb)
        p = agregasi(P, energi)
        i = int(p.argmax())
        catatan = ["probabilitas belum dikalibrasi; bukan ukuran kebenaran",
                   "model hanya diuji pada rekaman akting; belum pada percakapan bebas"]
        if info["terpotong_batas_6"]:
            catatan.append("audio panjang: hanya 6 potongan yang tersebar merata yang dianalisis "
                           "(sama dengan training)")
        return {"label": self.model.kelas[i], "keyakinan": float(p[i]),
                "probabilitas": {k: float(v) for k, v in zip(self.model.kelas, p)},
                "potongan": [{k: float(v) for k, v in zip(self.model.kelas, r)} for r in P],
                "audio": info, "catatan": catatan}
