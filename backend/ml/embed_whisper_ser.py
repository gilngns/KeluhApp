"""TASK 10A-L1: ekstraksi embedding encoder Whisper Base untuk seluruh unit mode riset (CPU, int8).

Unit = baris ASLI (bukan augmentasi) di data/eksperimen/eval_ser/fitur_v1.npz, dalam urutan cache: potongan <= 3 detik
dari `train_emotion.chunks` per file, dengan preprocessing yang sama persis (decode -> trim_silence -> peak_normalize).
Embedding per unit = [rata-rata, simpangan baku] atas frame valid keluaran lapisan akhir encoder (512 + 512 dimensi).
Hanya baris asli diekstrak: augmentasi (derau/gain) tidak ikut.

Konfigurasi (dari benchmark L0b): 2 proses x 3 thread, batch 1, compute int8, CPU, model dari cache lokal saja.
Unit dibagi deterministik: blok berurutan (~250 unit, selalu selaras batas file), blok ke-b dikerjakan proses b % 2.
Tiap blok ditulis atomik (berkas sementara -> os.replace) dengan checksum; resume hanya melewati blok yang lolos
validasi penuh (id unit, bentuk, hingga, checksum). Blok yang rusak TIDAK dihapus: diganti nama (.rusak_<waktu>).

Perintah (dari folder backend):
  python -m ml.embed_whisper_ser --jalankan   # siapkan manifest bila belum ada, 2 pekerja, gabung, verifikasi
Resume: jalankan perintah yang sama lagi. Tidak ada berkas yang ditimpa. Cache sumber hanya dibaca.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import ctypes
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

import numpy as np

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
os.chdir(AKAR)                                   # path dataset relatif, sama dengan run sebelumnya
os.environ.setdefault("HF_HUB_OFFLINE", "1")     # tidak pernah mengunduh
from app import audio as A  # noqa: E402
from app import features  # noqa: E402
from ml import eval_ser as E  # noqa: E402
from ml import loso_ser as L  # noqa: E402
from ml import train_emotion as te  # noqa: E402

DIR_UTAMA = AKAR / "data" / "eksperimen" / "eval_ser" / "emb_whisper_base_v1"
CACHE = AKAR / "data" / "eksperimen" / "eval_ser" / "fitur_v1.npz"
KONFIG = {"model": "base", "device": "cpu", "compute": "int8", "threads": 3, "n_proses": 2, "batch": 1,
          "blok_target": 250, "dim": 512, "pooling": "rata-rata dan simpangan baku atas frame valid, lapisan akhir",
          "frame_valid": "min(1500, ceil(F/2)), F = jumlah frame log-Mel sebelum padding 3000", "n_unit_diharapkan": 9818}
BERKAS_KODE = ("ml/embed_whisper_ser.py", "ml/eval_ser.py", "ml/loso_ser.py", "ml/train_emotion.py",
               "app/features.py", "app/audio.py", "app/config.py")
RAM_MAKS_MB = 2048


class Gagal(RuntimeError):
    pass


def _wajib(ok: bool, pesan: str) -> None:
    if not ok:
        raise Gagal(pesan)


def sha_berkas(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sha_array(*arr) -> str:
    h = hashlib.sha256()
    for a in arr:
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


def sidik_kode() -> dict:
    return {r: sha_berkas(AKAR / r) for r in BERKAS_KODE}


class _PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]


def ram_mb() -> tuple[float, float]:
    """(working set sekarang, puncak) proses ini, MB."""
    p = _PMC()
    p.cb = ctypes.sizeof(p)
    k32, ps = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    ps.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PMC), wintypes.DWORD]
    ps.GetProcessMemoryInfo.restype = wintypes.BOOL
    _wajib(bool(ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(p), p.cb)), "GetProcessMemoryInfo gagal")
    return p.WorkingSetSize / 2**20, p.PeakWorkingSetSize / 2**20


# ------------------------------------------------------------------ tabel unit dan blok (dari cache; tanpa decode)
def bangun_tabel(ufi: np.ndarray, blok_target: int) -> tuple[np.ndarray, list[tuple[int, int, int]]]:
    n = len(ufi)
    _wajib(bool((np.diff(ufi) >= 0).all()), "urutan file pada cache tidak menaik")
    chunk = np.zeros(n, np.int32)
    for u in range(1, n):
        chunk[u] = chunk[u - 1] + 1 if ufi[u] == ufi[u - 1] else 0
    bloks, u0 = [], 0
    for u in range(1, n + 1):
        if u == n or (u - u0 >= blok_target and ufi[u] != ufi[u - 1]):
            bloks.append((len(bloks), u0, u))
            u0 = u
    _wajib(bloks[0][1] == 0 and bloks[-1][2] == n and all(a[2] == b[1] for a, b in zip(bloks, bloks[1:])),
           "blok tidak menutup seluruh unit tanpa celah")
    return chunk, bloks


def siapkan(d: Path, batas_unit: int = 0, blok_target: int | None = None) -> dict:
    """Menulis manifest + tabel unit (sekali; tidak menimpa). Bila sudah ada: hanya memverifikasi konsistensi."""
    d.mkdir(parents=True, exist_ok=True)
    mf = d / "manifest.json"
    if mf.exists():
        m = json.loads(mf.read_text(encoding="utf-8"))
        kini = sidik_kode()
        beda = [k for k, v in m["sidik_kode"].items() if kini.get(k) != v]
        _wajib(not beda, f"kode berubah sejak manifest dibuat: {beda}")
        _wajib(sha_berkas(CACHE) == m["sha256_cache"], "cache sumber berubah")
        return m
    args, recs, aktif, e1, kelas = L.muat_indeks()
    with np.load(CACHE, allow_pickle=False) as z:
        _wajib(str(z["kunci"]) == L.kunci_cache(aktif, args.augment), "cache tidak cocok dengan daftar file")
        fi, aug = z["fi"], z["aug"]
    orig = np.flatnonzero(~aug)
    ufi = fi[orig]
    if batas_unit:                       # hanya untuk uji kecil di folder lain
        ufi = ufi[:batas_unit]
        orig = orig[:batas_unit]
    bt = blok_target or KONFIG["blok_target"]
    chunk, bloks = bangun_tabel(ufi, bt)
    n = len(ufi)
    if not batas_unit:
        _wajib(n == KONFIG["n_unit_diharapkan"], f"jumlah unit {n} != {KONFIG['n_unit_diharapkan']}")
    tabel = {"unit_id": np.arange(n), "baris_cache": orig, "fi": ufi, "chunk": chunk,
             "path": np.array([aktif[i].path.as_posix() for i in ufi]),
             "dataset": np.array([aktif[i].dataset for i in ufi]), "split": np.array([aktif[i].split for i in ufi]),
             "target": np.array([aktif[i].target for i in ufi]), "pembicara": np.array([aktif[i].pembicara for i in ufi])}
    np.savez(d / "tabel_unit.npz", **tabel)
    import ctranslate2
    import faster_whisper
    m = {"nama": "emb_whisper_base_v1", "dibuat": time.strftime("%Y-%m-%d %H:%M:%S"), "konfig": {**KONFIG, "blok_target": bt},
         "sumber": "baris asli (non-augmentasi) fitur_v1.npz, urutan cache", "n_unit": n, "n_blok": len(bloks),
         "bloks": [list(b) for b in bloks], "penugasan": {str(k): [b[0] for b in bloks if b[0] % KONFIG["n_proses"] == k]
                                                         for k in range(KONFIG["n_proses"])},
         "sha256_cache": sha_berkas(CACHE), "sha256_fi_unit": sha_array(ufi), "sidik_kode": sidik_kode(),
         "versi": {"python": platform.python_version(), "numpy": np.__version__, "ctranslate2": ctranslate2.__version__,
                   "faster_whisper": faster_whisper.__version__}}
    with open(mf, "x", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
    return m


# ------------------------------------------------------------------ blok: tulis dan validasi
def nama_blok(d: Path, b: int) -> Path:
    return d / f"blok_{b:04d}.npz"


def tulis_blok(d: Path, b: int, u0: int, u1: int, mean, std, n_valid, pekerja: int) -> None:
    tmp = d / f"blok_{b:04d}.tmp.npz"
    np.savez(tmp, unit_id=np.arange(u0, u1), mean=mean, std=std, n_valid=n_valid,
             sha=np.array(sha_array(mean, std, n_valid)), pekerja=np.array(pekerja))
    os.replace(tmp, nama_blok(d, b))


def validasi_blok(path: Path, b: int, u0: int, u1: int, dim: int) -> tuple[bool, str]:
    try:
        with np.load(path, allow_pickle=False) as z:
            uid, mean, std, nv, sha = z["unit_id"], z["mean"], z["std"], z["n_valid"], str(z["sha"])
    except Exception as exc:                       # berkas terpotong atau tidak terbaca
        return False, f"tidak terbaca: {exc}"
    n = u1 - u0
    if not np.array_equal(uid, np.arange(u0, u1)):
        return False, "id unit tidak sesuai blok"
    if mean.shape != (n, dim) or std.shape != (n, dim) or nv.shape != (n,):
        return False, f"bentuk salah: {mean.shape} {std.shape} {nv.shape}"
    if mean.dtype != np.float32 or std.dtype != np.float32:
        return False, "dtype bukan float32"
    if not (np.isfinite(mean).all() and np.isfinite(std).all()):
        return False, "mengandung NaN/Inf"
    if (nv < 1).any() or (nv > 1500).any():
        return False, "n_valid di luar 1..1500"
    if sha != sha_array(mean, std, nv):
        return False, "checksum tidak cocok"
    return True, "ok"


def amankan_rusak(path: Path) -> Path:
    baru = path.with_name(path.name + f".rusak_{time.strftime('%H%M%S')}")
    os.replace(path, baru)                         # tidak dihapus
    return baru


# ------------------------------------------------------------------ pekerja
def siapkan_file(path: str, n_harap: int):
    """Preprocessing identik dengan train_emotion._featurize; mengembalikan daftar potongan."""
    y = A.peak_normalize(A.trim_silence(A.decode_file(Path(path), features.SR)))
    if y.size < features.SR // 4:
        return None, f"terlalu pendek: {path}"
    segs = te.chunks(y)
    if len(segs) != n_harap:
        return None, f"jumlah potongan {len(segs)} != {n_harap} pada cache: {path}"
    return segs, None


def pekerja(d: Path, k: int, run: str) -> int:
    m = siapkan(d)
    cfg = m["konfig"]
    t = np.load(d / "tabel_unit.npz", allow_pickle=False)
    ufi, path = t["fi"], t["path"]
    stop = d / f"STOP_{run}"
    log = open(d / f"log_pekerja{k}_{run}.jsonl", "x", encoding="utf-8")

    def catat(**kw):
        log.write(json.dumps({"t": time.strftime("%H:%M:%S"), "pekerja": k, **kw}) + "\n")
        log.flush()

    ditugaskan = [tuple(m["bloks"][b]) for b in m["penugasan"][str(k)]]
    tunda, lewati = [], 0
    for b, u0, u1 in ditugaskan:
        p = nama_blok(d, b)
        if p.exists():
            ok, alasan = validasi_blok(p, b, u0, u1, cfg["dim"])
            if ok:
                lewati += 1
                continue
            catat(peristiwa="blok_rusak_diamankan", blok=b, alasan=alasan, jadi=str(amankan_rusak(p).name))
        tunda.append((b, u0, u1))
    catat(peristiwa="mulai", ditugaskan=len(ditugaskan), dilewati_valid=lewati, dikerjakan=len(tunda))
    from faster_whisper import WhisperModel
    from faster_whisper.audio import pad_or_trim
    t0 = time.perf_counter()
    model = WhisperModel(cfg["model"], device=cfg["device"], compute_type=cfg["compute"], cpu_threads=cfg["threads"],
                         local_files_only=True)
    catat(peristiwa="model_dimuat", detik=round(time.perf_counter() - t0, 2), ram_mb=round(ram_mb()[0]))
    fe = model.feature_extractor

    antrian = [(b, int(f)) for b, u0, u1 in tunda for f in dict.fromkeys(ufi[u0:u1].tolist())]
    harap = {f: int((ufi == f).sum()) for _, f in antrian}
    pool, futs, nxt = cf.ThreadPoolExecutor(max_workers=1), collections.deque(), 0
    contoh_path = {f: str(path[np.flatnonzero(ufi == f)[0]]) for _, f in antrian}

    def isi():
        nonlocal nxt
        while len(futs) < 4 and nxt < len(antrian):
            b, f = antrian[nxt]
            futs.append((b, f, pool.submit(siapkan_file, contoh_path[f], harap[f])))
            nxt += 1

    isi()
    waktu_unit, n_selesai, cpu0, w0 = [], 0, time.process_time(), time.perf_counter()
    try:
        for b, u0, u1 in tunda:
            if stop.exists():
                catat(peristiwa="berhenti_aman", sebelum_blok=b)
                return 3
            tb = time.perf_counter()
            mean = np.zeros((u1 - u0, cfg["dim"]), np.float32)
            std = np.zeros((u1 - u0, cfg["dim"]), np.float32)
            nv = np.zeros(u1 - u0, np.int16)
            kursor = 0
            while kursor < u1 - u0:
                bb, f, fut = futs.popleft()
                _wajib(bb == b, f"urutan antrian tidak sesuai (blok {bb} != {b})")
                segs, err = fut.result()
                _wajib(err is None, err or "")
                isi()
                for seg in segs:
                    ta = time.perf_counter()
                    mel = fe(seg)
                    F = mel.shape[-1]
                    out = np.array(model.encode(pad_or_trim(mel)))
                    _wajib(out.shape == (1, 1500, cfg["dim"]), f"bentuk keluaran encoder {out.shape}")
                    n_v = min(1500, math.ceil(F / 2))
                    x = out[0, :n_v].astype(np.float64)
                    mean[kursor] = x.mean(0)
                    std[kursor] = x.std(0)
                    nv[kursor] = n_v
                    kursor += 1
                    waktu_unit.append(time.perf_counter() - ta)
                _wajib(kursor <= u1 - u0, "jumlah unit melebihi blok")
            _wajib(bool(np.isfinite(mean).all() and np.isfinite(std).all()), f"NaN/Inf pada blok {b}")
            tulis_blok(d, b, u0, u1, mean, std, nv, k)
            ok, alasan = validasi_blok(nama_blok(d, b), b, u0, u1, cfg["dim"])
            _wajib(ok, f"blok {b} gagal validasi setelah ditulis: {alasan}")
            n_selesai += u1 - u0
            ws, puncak = ram_mb()
            catat(peristiwa="blok_selesai", blok=b, n_unit=u1 - u0, detik=round(time.perf_counter() - tb, 1),
                  ms_unit_median=round(1e3 * float(np.median(waktu_unit[-(u1 - u0):])), 1), ram_mb=round(ws),
                  ram_puncak_mb=round(puncak))
            _wajib(ws < RAM_MAKS_MB, f"RAM {ws:.0f} MB melebihi batas {RAM_MAKS_MB} MB")
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    wall = time.perf_counter() - w0
    catat(peristiwa="selesai", n_unit=n_selesai, detik=round(wall, 1), ram_puncak_mb=round(ram_mb()[1]),
          core_rata=round((time.process_time() - cpu0) / wall, 2) if wall else None,
          ms_unit_median=round(1e3 * float(np.median(waktu_unit)), 1) if waktu_unit else None)
    return 0


# ------------------------------------------------------------------ gabung dan verifikasi
def gabung(d: Path) -> dict:
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    t = np.load(d / "tabel_unit.npz", allow_pickle=False)
    n, dim = m["n_unit"], m["konfig"]["dim"]
    mean, std, nv = np.zeros((n, dim), np.float32), np.zeros((n, dim), np.float32), np.zeros(n, np.int16)
    terisi = np.zeros(n, int)
    for b, u0, u1 in m["bloks"]:
        p = nama_blok(d, b)
        _wajib(p.exists(), f"blok {b} belum ada")
        ok, alasan = validasi_blok(p, b, u0, u1, dim)
        _wajib(ok, f"blok {b} tidak valid: {alasan}")
        with np.load(p, allow_pickle=False) as z:
            mean[u0:u1], std[u0:u1], nv[u0:u1] = z["mean"], z["std"], z["n_valid"]
        terisi[u0:u1] += 1
    _wajib(bool((terisi == 1).all()), "ada unit terlewat atau terduplikasi antar-blok")
    keluar = d / "emb_whisper_base_v1.npz"
    _wajib(not keluar.exists(), f"{keluar} sudah ada (tidak ditimpa)")
    np.savez_compressed(keluar, unit_id=t["unit_id"], baris_cache=t["baris_cache"], fi=t["fi"], chunk=t["chunk"],
                        mean=mean, std=std, n_valid=nv, sha=np.array(sha_array(mean, std, nv)))
    return {"berkas": keluar.name, "ukuran_mb": round(keluar.stat().st_size / 2**20, 1)}


def periksa_akhir(d: Path, n_sampel_fitur: int = 200, n_sampel_ulang: int = 20) -> dict:
    """Pemeriksaan integritas pada berkas gabungan + kesetaraan dengan cache fitur + determinisme encoder."""
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    cfg = m["konfig"]
    with np.load(d / "emb_whisper_base_v1.npz", allow_pickle=False) as z:   # cache dapat dibaca kembali
        emb = {k: z[k] for k in z.files}
    n, dim = m["n_unit"], cfg["dim"]
    hasil = {"n_unit": int(len(emb["unit_id"])), "n_diharapkan": n}
    hasil["urutan_menaik_tanpa_duplikat"] = bool(np.array_equal(emb["unit_id"], np.arange(n)))
    hasil["bentuk"] = {"mean": list(emb["mean"].shape), "std": list(emb["std"].shape), "dtype": str(emb["mean"].dtype)}
    hasil["bentuk_sesuai"] = emb["mean"].shape == (n, dim) and emb["std"].shape == (n, dim)
    hasil["nan_inf"] = int((~np.isfinite(emb["mean"])).sum() + (~np.isfinite(emb["std"])).sum())
    hasil["std_negatif"] = int((emb["std"] < 0).sum())
    hasil["checksum_cocok"] = str(emb["sha"]) == sha_array(emb["mean"], emb["std"], emb["n_valid"])
    with np.load(CACHE, allow_pickle=False) as z:
        fi_c, aug_c = z["fi"], z["aug"]
    orig = np.flatnonzero(~aug_c)[:n]
    hasil["urutan_sama_dengan_cache"] = bool(np.array_equal(emb["fi"], fi_c[orig])
                                             and np.array_equal(emb["baris_cache"], orig))
    hasil["sha256_fi_sesuai_manifest"] = sha_array(emb["fi"]) == m["sha256_fi_unit"]
    hasil["n_valid"] = {"min": int(emb["n_valid"].min()), "median": float(np.median(emb["n_valid"])),
                        "maks": int(emb["n_valid"].max())}
    hasil["mean_abs_nilai"] = float(np.abs(emb["mean"]).mean())
    spl, cnt = np.unique(np.load(d / "tabel_unit.npz")["split"], return_counts=True)
    hasil["jumlah_per_split"] = {str(x): int(c) for x, c in zip(spl, cnt)}
    # (a) kesetaraan unit dengan baris cache fitur: potongan yang sama menghasilkan fitur bit-identik
    t = np.load(d / "tabel_unit.npz", allow_pickle=False)
    with np.load(CACHE, allow_pickle=False) as z:
        X = z["X"]
    rng = np.random.default_rng(0)
    pilih = sorted(rng.choice(n, min(n_sampel_fitur, n), replace=False).tolist())
    sama, cache_dec = 0, {}
    for u in pilih:
        f = int(t["fi"][u])
        if f not in cache_dec:
            y = A.peak_normalize(A.trim_silence(A.decode_file(Path(str(t["path"][u])), features.SR)))
            cache_dec = {f: te.chunks(y)}
        seg = cache_dec[f][int(t["chunk"][u])]
        sama += int(np.array_equal(features.extract(seg), X[int(t["baris_cache"][u])]))
    hasil["kesetaraan_fitur_sampel"] = {"n": len(pilih), "bit_identik": sama}
    # (b) determinisme encoder: encode ulang beberapa unit, harus identik bit dengan yang tersimpan
    from faster_whisper import WhisperModel
    from faster_whisper.audio import pad_or_trim
    model = WhisperModel(cfg["model"], device=cfg["device"], compute_type=cfg["compute"], cpu_threads=cfg["threads"],
                         local_files_only=True)
    ulang = sorted(np.random.default_rng(1).choice(n, min(n_sampel_ulang, n), replace=False).tolist())
    ident, cache_dec = 0, {}
    for u in ulang:
        f = int(t["fi"][u])
        if f not in cache_dec:
            y = A.peak_normalize(A.trim_silence(A.decode_file(Path(str(t["path"][u])), features.SR)))
            cache_dec = {f: te.chunks(y)}
        seg = cache_dec[f][int(t["chunk"][u])]
        mel = model.feature_extractor(seg)
        n_v = min(1500, math.ceil(mel.shape[-1] / 2))
        x = np.array(model.encode(pad_or_trim(mel)))[0, :n_v].astype(np.float64)
        ident += int(np.array_equal(x.mean(0).astype(np.float32), emb["mean"][u])
                     and np.array_equal(x.std(0).astype(np.float32), emb["std"][u]))
    hasil["determinisme_encode_ulang"] = {"n": len(ulang), "bit_identik": ident}
    return hasil


# ------------------------------------------------------------------ driver
class _FT(ctypes.Structure):
    _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]


class _MS(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def _sistem():
    k32 = ctypes.WinDLL("kernel32")
    k32.GetSystemTimes.argtypes = [ctypes.POINTER(_FT)] * 3
    k32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(_MS)]
    i, k, u = _FT(), _FT(), _FT()
    k32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
    s = _MS()
    s.dwLength = ctypes.sizeof(s)
    k32.GlobalMemoryStatusEx(ctypes.byref(s))
    v = lambda x: (x.hi << 32) | x.lo  # noqa: E731
    return v(i), v(k), v(u), s.ullAvailPhys / 2**20


def jalankan(d: Path, batas_unit: int = 0, blok_target: int | None = None) -> dict:
    t_awal = time.time()
    m = siapkan(d, batas_unit, blok_target)
    run = time.strftime("%Y%m%d_%H%M%S")
    print(f"Manifest: {m['n_unit']} unit, {m['n_blok']} blok; penugasan "
          f"{ {k: len(v) for k, v in m['penugasan'].items()} }; run {run}", flush=True)
    pantau = open(d / f"pantau_{run}.csv", "x", encoding="utf-8")
    pantau.write("waktu,cpu_sistem_persen,ram_bebas_mb,blok_selesai\n")
    stop_mon, bebas_min = threading.Event(), [1e9]

    def selesai_blok():
        return len(list(d.glob("blok_????.npz")))

    def mon():
        i0, k0, u0, _ = _sistem()
        while not stop_mon.wait(10):
            i1, k1, u1, bebas = _sistem()
            cpu = 100 * (1 - (i1 - i0) / max(1, (k1 - k0) + (u1 - u0)))
            i0, k0, u0 = i1, k1, u1
            bebas_min[0] = min(bebas_min[0], bebas)
            pantau.write(f"{time.strftime('%H:%M:%S')},{cpu:.0f},{bebas:.0f},{selesai_blok()}\n")
            pantau.flush()
            if bebas < 600:
                (d / f"STOP_{run}").write_text("RAM sistem hampir habis")
    th = threading.Thread(target=mon, daemon=True)
    th.start()
    i0, k0, u0, _ = _sistem()
    sebelum = selesai_blok()
    procs = []
    for k in range(m["konfig"]["n_proses"]):
        out = open(d / f"stdout_pekerja{k}_{run}.txt", "x", encoding="utf-8")
        procs.append((k, subprocess.Popen([sys.executable, "-m", "ml.embed_whisper_ser", "--dir", str(d), "--pekerja",
                                           str(k), "--run", run], stdout=out, stderr=subprocess.STDOUT, cwd=str(AKAR),
                                          env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})))
    kode = {}
    while len(kode) < len(procs):
        for k, p in procs:
            if k not in kode and p.poll() is not None:
                kode[k] = p.returncode
                if p.returncode != 0:
                    (d / f"STOP_{run}").write_text(f"pekerja {k} berakhir kode {p.returncode}")
        time.sleep(2)
    stop_mon.set()
    th.join()
    pantau.close()
    i1, k1, u1, _ = _sistem()
    wall = time.time() - t_awal
    ringkas = {"run": run, "kode_pekerja": kode, "durasi_total_dtk": round(wall, 1),
               "cpu_sistem_rata_persen": round(100 * (1 - (i1 - i0) / max(1, (k1 - k0) + (u1 - u0))), 1),
               "ram_sistem_bebas_min_mb": round(bebas_min[0]), "blok_baru_selesai": selesai_blok() - sebelum}
    if any(c != 0 for c in kode.values()):
        ringkas["status"] = "DIHENTIKAN: ada pekerja gagal/berhenti. Artefak tidak dihapus; resume = jalankan ulang."
        (d / f"ringkasan_{run}.json").write_text(json.dumps(ringkas, indent=1), encoding="utf-8")
        print(json.dumps(ringkas, indent=1), flush=True)
        return ringkas
    t_ekstrak = time.time() - t_awal
    ringkas["gabung"] = gabung(d)
    ringkas["pemeriksaan"] = periksa_akhir(d)
    ringkas["status"] = "selesai"
    ringkas["durasi_ekstraksi_dtk"] = round(t_ekstrak, 1)
    (d / f"ringkasan_{run}.json").write_text(json.dumps(ringkas, indent=1), encoding="utf-8")
    print(json.dumps(ringkas, indent=1), flush=True)
    return ringkas


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    aksi = ap.add_mutually_exclusive_group(required=True)
    aksi.add_argument("--jalankan", action="store_true")
    aksi.add_argument("--pekerja", type=int, help="internal: indeks pekerja")
    ap.add_argument("--dir", type=Path, default=DIR_UTAMA)
    ap.add_argument("--run", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--batas-unit", type=int, default=0, dest="batas_unit", help="hanya uji kecil di folder non-utama")
    ap.add_argument("--blok", type=int, default=None, help="hanya uji kecil di folder non-utama")
    a = ap.parse_args(argv)
    if (a.batas_unit or a.blok) and a.dir.resolve() == DIR_UTAMA.resolve():
        ap.error("--batas-unit/--blok tidak boleh dipakai pada folder utama")
    try:
        if a.pekerja is not None:
            return pekerja(a.dir, a.pekerja, a.run)
        jalankan(a.dir, a.batas_unit, a.blok)
        return 0
    except (Gagal, L.GerbangGagal) as exc:
        print(f"DIHENTIKAN: {exc}", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
