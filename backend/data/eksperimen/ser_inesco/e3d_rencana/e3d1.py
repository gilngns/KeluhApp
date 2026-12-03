"""E3-D1: normalisasi F0 per penutur saat inferensi pada model produksi yang dibekukan (INESCO). Protokol: protokol_e3d1.json.

Dari folder backend (venv lab):
    python -I data/eksperimen/ser_inesco/e3d_rencana/e3d1.py --bagian fitur      # ekstraksi fitur jalur /analyze (TANPA model)
    python -I data/eksperimen/ser_inesco/e3d_rencana/e3d1.py --bagian praujian   # uji transformasi (TANPA model; joblib/sklearn diblokir)
    python -I data/eksperimen/ser_inesco/e3d_rencana/e3d1.py --bagian inferensi --konfirmasi-inferensi   # HANYA setelah dikunci + disetujui

Seluruh skrip menolak python -O/-OO (termasuk PYTHONOPTIMIZE) sebelum kode lain berjalan.
Bagian 'fitur' dan 'praujian' tidak memuat model, tidak memanggil predict/predict_proba, dan tidak melatih apa pun.

Ikatan (tidak melingkar): protokol mematok SHA skrip ini (skrip_terpatok) dan SHA keempat input (input_terpatok: model,
manifest, fitur_cache, fitur_inesco). Skrip TIDAK memuat SHA protokol. Praujian mencatat SHA protokol, skrip, dan input.

Folder praujian ditentukan status protokol (tanpa mengedit skrip):
  - protokol belum dikunci -> run/praujian_U_v7/   (pemeriksaan pra-kunci; acuan ikatan kunci)
  - protokol 'dikunci...'  -> run/praujian_terkunci/ (wajib: protokol dan skrip sudah di-commit tanpa perubahan lokal)
  run/praujian_U_v6/, v5/, v4/, v3/, v2/, praujian_U/ = bukti audit lama, tidak pernah ditulis.

Bagian 'inferensi' memanggil periksa_gerbang_inferensi() sebagai pernyataan pertama; gerbang (raise SystemExit, bukan
assert) menolak kecuali: (0) tanpa -O, (1) --konfirmasi-inferensi, (2) protokol berstatus 'dikunci', (3) byte protokol dan
skrip yang DIPAKAI = blob di commit HEAD repo ini (id blob dihitung sendiri + git cat-file; tanpa git diff/status, semua
variabel GIT_* dibuang, tanpa objek pengganti, .git tidak boleh dialihkan), (4) byte protokol di disk = byte yang dibaca saat start dan objek PROT = byte itu;
SHA skrip (yang berjalan dan di disk) = skrip_terpatok, (5) run/praujian_terkunci/praujian_e3d1.json ter-commit, JSON valid,
lulus, tahap pasca_kunci, SHA protokol dan skrip sama, (6) SHA model, manifest, fitur_cache, dan fitur_inesco = protokol
input_terpatok (dan = catatan praujian). Semua input dimuat dari BYTE yang SHA-nya diverifikasi gerbang (tanpa membaca ulang
disk). GERBANG 7 (muat_pustaka_ml, sebelum joblib.load): joblib/sklearn harus dari site-packages interpreter (berkas bayangan
di backend/ ditolak, sys.path dibersihkan, asal modul + fungsi diverifikasi); 7b setelah unpickle: tidak ada modul dari
backend/ selain skrip + app, kelas pipeline dari site-packages. Semua keluaran di e3d_rencana/run/ (tanpa menimpa).

Perbaikan audit putaran 5: git dicari sendiri di entri PATH absolut di luar repo, hanya .exe (B-P5-2); paket app TIDAK
diimpor - STRESS_WEIGHT dibaca dari byte app/emotion.py terverifikasi dan semua backend/app/*.py = HEAD (B-P5-1); protokol
terkunci harus identik dengan protokol yang divalidasi praujian pra-kunci (run/praujian_U_v7) kecuali 'status' (B-P5-3);
perbaikan putaran 6 (B-P6-1): git dijalankan dengan GIT_GRAFT_FILE ke path yang tidak ada; repo shallow dan berkas
.git/info/grafts ditolak, sehingga riwayat yang dipakai ikatan_audit tidak bisa dipalsukan secara lokal;
isi cek praujian divalidasi (W-P4-1); HEAD = cabang main = origin/main (W-P5-1); keluaran inferensi yang sudah ada
ditolak di GERBANG 8 dan pemulihan mengikuti protokol 'prosedur_pemulihan' (W-P4-3).

Prosedur (lihat protokol 'prosedur_penguncian'): praujian pra-kunci -> commit+push -> kunci status -> commit+push ->
--bagian praujian -> commit run/praujian_terkunci/ (git add -f) + push -> --bagian inferensi --konfirmasi-inferensi.
"""
import argparse
import ast
import builtins
import hashlib
import inspect
import json
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
import uuid
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--bagian", required=True, choices=["fitur", "praujian", "inferensi"])
ap.add_argument("--konfirmasi-inferensi", action="store_true")
arg = ap.parse_args()
if sys.flags.optimize:                       # -O/-OO membuang assert -> semua pemeriksaan berbasis assert hilang; tolak SEMUA bagian
    raise SystemExit("DITOLAK: e3d1.py tidak boleh dijalankan dengan python -O/-OO (sys.flags.optimize = "
                     f"{sys.flags.optimize}); jalankan tanpa -O")

SKRIP_PATH = Path(__file__).resolve()
SKRIP_BYTES = SKRIP_PATH.read_bytes()        # byte skrip saat start; SHA-nya dibandingkan dengan skrip_terpatok (protokol)
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "features.py").exists(), "jalankan dari folder backend"
sys.path.insert(0, str(BACKEND))
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
OUT = EKS / "e3d_rencana"
RUN = OUT / "run"
RUN.mkdir(exist_ok=True)
PROT_PATH = OUT / "protokol_e3d1.json"
PROT_BYTES = PROT_PATH.read_bytes()          # dibaca SEKALI; PROT diturunkan dari byte ini; gerbang memverifikasi byte ini
PROT = json.loads(PROT_BYTES.decode("utf-8"))
SHA_PROT = hashlib.sha256(PROT_BYTES).hexdigest()
SHA_SKRIP = hashlib.sha256(SKRIP_BYTES).hexdigest()
TERKUNCI = str(PROT.get("status", "")).startswith("dikunci")
FITUR_NPZ = RUN / "fitur_inesco_em1.npz"
# praujian_U_v3/, praujian_U_v2/, praujian_U/, dan run/praujian_e3d1*.json (definisi P) = bukti lama, TIDAK pernah ditulis
PRAUJIAN_PRA = RUN / "praujian_U_v7"         # protokol belum dikunci; protokol yang DIVALIDASI di sini = acuan ikatan kunci (B-P5-3)
# praujian_U_v6 / v5 / v4 / v3 = bukti audit putaran 6 / 5 / 4 / 3, tidak pernah ditulis
PRAUJIAN_PASCA = RUN / "praujian_terkunci"   # protokol dikunci + ter-commit; HANYA folder ini yang diterima gerbang
PRAUJIAN_DIR = PRAUJIAN_PASCA if TERKUNCI else PRAUJIAN_PRA
PRAUJIAN_JSON = PRAUJIAN_DIR / "praujian_e3d1.json"
PRAUJIAN_KELUARAN = ("praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv", "praujian_e3d1.json")
KELUARAN_INFERENSI = (RUN / "e3d1_confusion_stress.csv", RUN / "e3d1_hasil_per_kondisi.csv", RUN / "e3d1_verdict.json")
CEK_WAJIB = ("sha_skrip_sama_protokol", "protokol_disk_sama_byte_start", "predict_dan_joblib_hanya_di_bagian_inferensi",
             "ambang_sama_dengan_AUDIT", "sha_model_sama_protokol", "sha_manifest_sama_protokol", "sha_fitur_cache_sama_protokol",
             "sha_fitur_inesco_sama_protokol", "acuan_populasi_sama_protokol", "rentang_latih_sama_protokol", "127_acuan_latih_sama_r1",
             "semua_ucapan_punya_potongan", "fitur_baseline_finite", "silang_f0_mean_vs_audit_f0_ucapan_1_potongan",
             "rencana_kondisi_deterministik", "jumlah_undian_sesuai", "fitur_di_luar_kolom_terubah_identik_semua_kondisi",
             "fitur_terubah_tanpa_negatif_nan_inf", "skala_tepat_r_semua_kondisi", "potongan_tak_bersuara_tetap_nol",
             "e1_acuan_dari_127_latih", "e2_tepat_kebalikan_oracle", "geser_oracle_sama_review_r2_dalam_0_5_st",
             "bobot_ucapan_sama_invarian_penggandaan_potongan", "bobot_ucapan_sama_implementasi_independen",
             "gerbang_inferensi_eksplisit_sebelum_model", "joblib_sklearn_torch_tidak_diimpor")
INPUT = {"model": BACKEND / "models" / "emotion.joblib", "manifest": BACKEND / "data" / "inesco" / "manifest.csv",
         "fitur_cache": BACKEND / "data" / "fitur_cache.npz", "fitur_inesco": FITUR_NPZ}   # SHA terpatok di PROT["input_terpatok"]
PENUTUR, KELAS3 = ["fcim", "fyat", "mbaz", "mdpa"], ["angry", "happy", "sad"]
I_F0 = [93, 94, 95, 96, 97]
I_CENT = [85, 86]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


REPO_ROOT = BACKEND.parent
# B-P6-1: GIT_GRAFT_FILE diarahkan ke path absolut acak yang TIDAK ADA (dicek di setiap pemanggilan git)
GRAFT_KOSONG = (Path(tempfile.gettempdir()) / f"e3d1-tanpa-grafts-{uuid.uuid4().hex}").resolve()


def _di_dalam(p, akar) -> bool:
    try:
        Path(p).resolve().relative_to(Path(akar).resolve())
        return True
    except (ValueError, OSError, TypeError):
        return False


def _git_tidak_sah(p) -> str | None:
    """Alasan bila `p` bukan executable git yang boleh dipakai: harus path absolut, berkas ada, di LUAR repo, dan di
    Windows berekstensi .exe (.cmd/.bat ditolak). None bila sah."""
    if not isinstance(p, (str, Path)) or not str(p) or not os.path.isabs(str(p)):
        return f"executable git bukan path absolut ({p!r})"
    rp = Path(p).resolve()
    if not rp.is_file():
        return f"executable git tidak ada ({p})"
    if _di_dalam(rp, REPO_ROOT):
        return f"executable git berada di dalam repo ({rp})"
    if os.name == "nt" and rp.suffix.lower() != ".exe":
        return f"executable git bukan .exe ({rp.name}); .cmd/.bat ditolak"
    return None


def _cari_git() -> str | None:
    """B-P5-2: git dicari SENDIRI (bukan shutil): hanya entri PATH yang absolut dan di luar repo, hanya berkas git.exe
    (Windows) / git (POSIX). Folder kerja dan entri relatif tidak pernah dipakai, sehingga tidak bergantung pada
    NoDefaultCurrentDirectoryInExePath."""
    nama = "git.exe" if os.name == "nt" else "git"
    for d in os.environ.get("PATH", "").split(os.pathsep):
        d = d.strip().strip('"')
        if not d or not os.path.isabs(d) or _di_dalam(d, REPO_ROOT):
            continue
        f = Path(d) / nama
        if f.is_file() and _git_tidak_sah(f) is None:
            return str(f.resolve())
    return None


GIT_EXE = _cari_git()                        # di-resolve SEKALI; divalidasi ulang di setiap pemanggilan; dicatat


def git(*a) -> subprocess.CompletedProcess:
    """git pada repo INI dengan executable terverifikasi: semua variabel lingkungan GIT_* dibuang (GIT_DIR,
    GIT_WORK_TREE, GIT_INDEX_FILE, GIT_OBJECT_DIRECTORY, GIT_CONFIG_*, ...) dan objek pengganti diabaikan. Keluaran = byte."""
    alasan = _git_tidak_sah(GIT_EXE) if GIT_EXE else "executable git tidak ditemukan di entri PATH absolut di luar repo"
    if alasan:
        raise SystemExit(f"GIT DITOLAK: {alasan}")
    if GRAFT_KOSONG.exists():                    # B-P6-1: path penonaktif grafts harus benar-benar tidak ada
        raise SystemExit(f"GIT DITOLAK: path penonaktif grafts ternyata ada ({GRAFT_KOSONG})")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}   # GIT_GRAFT_FILE lama ikut dibuang
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    env["GIT_GRAFT_FILE"] = str(GRAFT_KOSONG)     # B-P6-1: --no-replace-objects TIDAK mematikan grafts; ini yang mematikan
    return subprocess.run([str(Path(GIT_EXE).resolve()), "--no-replace-objects", *a], cwd=REPO_ROOT, capture_output=True, env=env)


def info_git() -> dict:
    v, h = git("--version"), git("rev-parse", "--verify", "HEAD")
    s, o = git("symbolic-ref", "-q", "HEAD"), git("rev-parse", "--verify", "-q", "refs/remotes/origin/main")
    return {"git_exe": GIT_EXE, "git_versi": v.stdout.decode(errors="replace").strip(),
            "head": h.stdout.decode().strip() if h.returncode == 0 else None,
            "cabang": s.stdout.decode().strip() if s.returncode == 0 else None,
            "origin_main": o.stdout.decode().strip() if o.returncode == 0 else None}


def cabang_sah() -> str | None:
    """W-P5-1: HEAD harus cabang main (bukan detached/cabang lain) dan sama dengan refs/remotes/origin/main (sudah di-push)."""
    s = git("symbolic-ref", "-q", "HEAD")
    if s.returncode != 0 or s.stdout.decode().strip() != "refs/heads/main":
        return "HEAD harus cabang main (detached HEAD / cabang lain ditolak)"
    h, o = git("rev-parse", "--verify", "HEAD"), git("rev-parse", "--verify", "-q", "refs/remotes/origin/main")
    if o.returncode != 0:
        return "refs/remotes/origin/main tidak ada (push lalu fetch dulu)"
    if h.returncode != 0 or o.stdout.strip() != h.stdout.strip():
        return "HEAD belum sama dengan origin/main (push commit kunci/praujian dulu)"
    return None


def praujian_tidak_sah(pu, tahap: str) -> str | None:
    """W-P4-1: validasi isi praujian, bukan hanya 'lulus'. None bila sah."""
    if not isinstance(pu, dict):
        return "isi praujian bukan objek JSON"
    if pu.get("lulus") is not True:
        return "praujian tidak lulus"
    if pu.get("tahap") != tahap:
        return f"praujian bukan hasil tahap {tahap}"
    cek = pu.get("cek")
    if not isinstance(cek, dict) or not cek:
        return "cek praujian tidak ada / bukan objek"
    hilang, asing = [k for k in CEK_WAJIB if k not in cek], [k for k in cek if k not in CEK_WAJIB]
    if hilang or asing:
        return f"daftar cek praujian tidak sesuai (hilang {hilang}, asing {asing})"
    salah = [k for k, v in cek.items() if v is not True]
    if salah:
        return f"cek praujian tidak bernilai true (bool): {salah}"
    return None


def _norm(p) -> str:
    return os.path.normcase(str(Path(p).resolve()))


def ikatan_audit() -> str | None:
    """B-P5-3: protokol terkunci (PROT) HARUS identik dengan protokol yang divalidasi praujian pra-kunci (PRAUJIAN_PRA,
    ter-commit sekali, sah), kecuali field 'status'. Protokol acuan = blob protokol di commit yang menambahkan praujian
    pra-kunci (dibaca git cat-file) dan SHA-256-nya harus = yang dicatat praujian itu. None bila sah."""
    pj = PRAUJIAN_PRA / "praujian_e3d1.json"
    if not pj.is_file():
        return f"praujian pra-kunci {PRAUJIAN_PRA.name}/ tidak ada"
    b = pj.read_bytes()
    alasan = sama_dengan_head(pj, b)
    if alasan:
        return f"praujian pra-kunci harus ter-commit: {alasan}"
    try:
        pra = json.loads(b.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return "praujian pra-kunci rusak / bukan JSON valid"
    alasan = praujian_tidak_sah(pra, "pra_kunci")
    if alasan:
        return f"praujian pra-kunci: {alasan}"
    if pra.get("sha256_skrip") != pin_skrip():
        return "praujian pra-kunci dijalankan dengan skrip yang berbeda dari skrip_terpatok"
    sha_pra = pra.get("sha256_protokol")
    if not hex64(sha_pra):
        return "praujian pra-kunci tidak mencatat sha256_protokol yang sah"
    # praujian pra-kunci harus ditambahkan TEPAT SEKALI dan tidak pernah diubah/dibuat ulang; protokol acuan = protokol
    # di commit yang sama (bukan dicari bebas di riwayat), sehingga v6 palsu yang menunjuk versi lain tidak bisa dipakai
    rel_pj = pj.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    rel = PROT_PATH.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    log_pj = git("rev-list", "HEAD", "--", rel_pj)
    if log_pj.returncode != 0:
        return "riwayat git praujian pra-kunci tidak terbaca"
    commit_pj = log_pj.stdout.decode().split()
    if len(commit_pj) != 1:
        return f"praujian pra-kunci diubah/dibuat ulang setelah ditambahkan ({len(commit_pj)} commit menyentuhnya)"
    r = git("rev-parse", "--verify", "--quiet", f"{commit_pj[0]}:{rel}")
    isi = git("cat-file", "blob", r.stdout.decode().strip()) if r.returncode == 0 else r
    if r.returncode != 0 or isi.returncode != 0 or hashlib.sha256(isi.stdout).hexdigest() != sha_pra:
        return f"protokol di commit praujian pra-kunci ({commit_pj[0][:10]}) bukan protokol yang divalidasinya"
    try:
        diaudit = json.loads(isi.stdout.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return "protokol acuan di riwayat git rusak"
    if not isinstance(diaudit, dict):
        return f"protokol yang divalidasi {PRAUJIAN_PRA.name} ({sha_pra[:16]}...) tidak ditemukan di riwayat git HEAD"
    if str(diaudit.get("status", "")).startswith("dikunci"):
        return "protokol acuan praujian pra-kunci sudah berstatus dikunci"
    a = {k: v for k, v in diaudit.items() if k != "status"}
    z = {k: v for k, v in PROT.items() if k != "status"}
    if a != z:
        beda = sorted(k for k in set(a) | set(z) if a.get(k) != z.get(k))
        return f"protokol terkunci berbeda dari protokol yang diaudit selain 'status' (field: {beda})"
    return None


def repo_sah() -> str | None:
    """None bila git benar-benar menunjuk repo INI (.git = direktori di REPO_ROOT, tidak dialihkan), riwayatnya utuh
    (tidak shallow) dan tanpa berkas grafts; selain itu alasan."""
    top, gd = git("rev-parse", "--show-toplevel"), git("rev-parse", "--absolute-git-dir")
    if top.returncode != 0 or gd.returncode != 0:
        return "folder ini bukan repo git"
    if _norm(top.stdout.decode().strip()) != _norm(REPO_ROOT):
        return "toplevel git bukan repo ini"
    if not (REPO_ROOT / ".git").is_dir() or _norm(gd.stdout.decode().strip()) != _norm(REPO_ROOT / ".git"):
        return "direktori .git dialihkan ke repo lain"
    # B-P6-1: riwayat harus utuh. Clone dangkal dan grafts memalsukan riwayat yang dipakai ikatan_audit (rev-list).
    sh = git("rev-parse", "--is-shallow-repository")
    if sh.returncode != 0 or sh.stdout.decode().strip() != "false" or (REPO_ROOT / ".git" / "shallow").exists():
        return "repositori shallow (clone dangkal) ditolak: riwayat tidak utuh; gunakan clone penuh (git fetch --unshallow)"
    if (REPO_ROOT / ".git" / "info" / "grafts").exists():
        return "berkas .git/info/grafts ditemukan: riwayat lokal dimanipulasi; hapus berkas itu (tidak ikut di-commit/push)"
    return None


def sama_dengan_head(path: Path, data: bytes, normalisasi_eol: bool = False) -> str | None:
    """None bila `data` (byte yang benar-benar dipakai) == blob `path` di commit HEAD; selain itu alasan.
    Tidak memakai indeks/working tree git (kebal assume-unchanged, skip-worktree, filter clean): id blob dihitung
    sendiri dari byte lalu dibandingkan dengan entri pohon HEAD, dan isi blob dibaca ulang lewat cat-file.
    normalisasi_eol=True (HANYA untuk kode backend/app yang tidak dieksekusi): CRLF di working tree dinormalisasi ke LF
    seperti git menyimpannya (core.autocrlf / text=auto); skrip, protokol, dan praujian tetap dibandingkan byte-persis."""
    alasan = repo_sah()
    if alasan:
        return alasan
    try:
        rel = path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return f"{path.name} berada di luar repo"
    r = git("rev-parse", "--verify", "--quiet", f"HEAD:{rel}")
    if r.returncode != 0:
        return f"{path.name} tidak ada di commit HEAD (belum di-commit)"
    oid = r.stdout.decode().strip()
    algo = {40: "sha1", 64: "sha256"}.get(len(oid))
    if algo is None:
        return "format objek git tidak dikenal"
    def oid_dari(b: bytes) -> str:
        h = hashlib.new(algo)
        h.update(b"blob %d\0" % len(b))
        h.update(b)
        return h.hexdigest()
    if oid_dari(data) != oid:
        if normalisasi_eol and oid_dari(data.replace(b"\r\n", b"\n")) == oid:
            data = data.replace(b"\r\n", b"\n")
        else:
            return f"{path.name} berbeda dari blob di commit HEAD (perubahan belum di-commit)"
    c = git("cat-file", "blob", oid)
    if c.returncode != 0 or c.stdout != data:
        return f"isi blob HEAD untuk {path.name} tidak cocok"
    return None


def hex64(s) -> bool:
    return isinstance(s, str) and len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def pin_skrip():
    sk = PROT.get("skrip_terpatok")
    return sk.get("sha256") if isinstance(sk, dict) else None


def versi_lingkungan() -> dict:
    """Versi paket dari metadata (TANPA mengimpor sklearn/joblib)."""
    from importlib import metadata
    v = {"python": sys.version.split()[0]}
    for p in ("numpy", "pandas", "scipy", "scikit-learn", "joblib"):
        try:
            v[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            v[p] = None
    return v


def tulis(path: Path, data) -> None:
    assert not path.exists(), f"{path.name} sudah ada: tidak ditimpa"
    if isinstance(data, pd.DataFrame):
        data.to_csv(path, index=False)
    else:
        path.write_bytes(json.dumps(data, indent=1, ensure_ascii=False, default=float).encode("utf-8"))   # LF


# ------------------------------------------------ data dasar (tanpa model) ------------------------------------------------
def muat_manifest(data: bytes) -> pd.DataFrame:
    """data = byte manifest yang SHA-nya sudah diverifikasi (tidak ada jalur baca berkas)."""
    import io
    if not isinstance(data, bytes):
        raise SystemExit("DITOLAK: muat_manifest butuh byte terverifikasi")
    m = pd.read_csv(io.BytesIO(data))
    df = m[m["status"] == "ok"].copy().reset_index(drop=True)
    assert len(df) == 2398
    df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
    df["y3"] = df["label"].map({k: i for i, k in enumerate(KELAS3)}).astype(int)
    df["pi"] = df["penutur"].map({p: i for i, p in enumerate(PENUTUR)}).astype(int)
    return df


def bagian_fitur():
    # Semua penolakan SEBELUM impor app / ekstraksi. Fitur INESCO terpatok di input_terpatok['fitur_inesco']: berkas hasil
    # ekstraksi ulang yang berbeda SHA ditolak praujian dan GERBANG 6, tetapi jalur ini juga menolak lebih awal.
    if TERKUNCI:
        raise SystemExit("FITUR DITOLAK: protokol sudah dikunci; fitur INESCO terpatok tidak boleh diekstraksi ulang")
    if FITUR_NPZ.exists():
        raise SystemExit("FITUR DITOLAK: fitur sudah diekstrak; tidak ditimpa")
    harap = (PROT.get("input_terpatok", {}).get("manifest") or {}).get("sha256")
    data_manifest = INPUT["manifest"].read_bytes()
    if not hex64(harap) or hashlib.sha256(data_manifest).hexdigest() != harap:
        raise SystemExit("FITUR DITOLAK: SHA manifest tidak sama dengan input_terpatok")
    from app import audio, features
    from app.config import settings
    assert features.FEATURE_VERSION == PROT["model"]["feature_version_wajib"]
    seg_s = PROT["fitur"]["segment_seconds"]
    assert settings.segment_seconds == seg_s, f"segment_seconds {settings.segment_seconds} != protokol {seg_s}"
    for n, i in {**PROT["fitur"]["diubah"], "voiced_ratio": 98, "f0_jitter": 99}.items():
        assert features.FEATURE_NAMES[i] == n, f"indeks {n} tidak cocok"
    df = muat_manifest(data_manifest)
    X, utt, rms, t0 = [], [], [], time.time()
    for i, r in df.iterrows():
        y = audio.decode_bytes((BACKEND / "data" / "inesco" / r["path"]).read_bytes())   # jalur /analyze
        a, b = audio.voiced_bounds(y)
        y = audio.peak_normalize(y[a:b])
        for _, s in features.segments(y, features.SR, seg_s):
            X.append(features.extract(s, features.SR))
            utt.append(i)
            rms.append(float(np.sqrt(np.mean(s.astype(np.float64) ** 2))))      # = energy di emotion.analyze
        if (i + 1) % 400 == 0:
            print(f"  {i + 1}/{len(df)} ucapan, {time.time() - t0:.0f} dtk", flush=True)
    np.savez(FITUR_NPZ, X=np.stack(X).astype(np.float32), utt=np.array(utt), rms=np.array(rms), path=df["path"].to_numpy().astype(str),
             feature_version=np.array(features.FEATURE_VERSION), sha256_features_py=np.array(sha(BACKEND / "app" / "features.py")),
             sha256_audio_py=np.array(sha(BACKEND / "app" / "audio.py")))
    print(f"selesai: {len(X)} potongan dari {len(df)} ucapan, {time.time() - t0:.0f} dtk -> {FITUR_NPZ.name}")
    pin_f = (PROT.get("input_terpatok", {}).get("fitur_inesco") or {}).get("sha256")
    if pin_f:
        print("SHA fitur baru", "SAMA" if sha(FITUR_NPZ) == pin_f else "BERBEDA (akan ditolak praujian dan gerbang)",
              "dengan input_terpatok['fitur_inesco']")


def muat_fitur(df, data: bytes):
    """data = byte berkas fitur yang SHA-nya sudah diverifikasi (praujian dan inferensi; tidak ada jalur baca berkas)."""
    import io
    if not isinstance(data, bytes):
        raise SystemExit("DITOLAK: muat_fitur butuh byte terverifikasi")
    z = np.load(io.BytesIO(data), allow_pickle=False)
    if str(z["feature_version"]) != PROT["model"]["feature_version_wajib"]:
        raise SystemExit("DITOLAK: feature_version berkas fitur tidak sesuai protokol")
    if not (z["path"] == df["path"].to_numpy().astype(str)).all():
        raise SystemExit("DITOLAK: urutan ucapan berkas fitur berbeda dari manifest")
    return z["X"], z["utt"], z["rms"]


def acuan_latih(data: bytes):
    """Acuan populasi + 127 acuan penutur latih dari fitur_cache.npz (data, bukan model). data = byte terverifikasi."""
    import io
    if not isinstance(data, bytes):
        raise SystemExit("DITOLAK: acuan_latih butuh byte terverifikasi")
    z = np.load(io.BytesIO(data), allow_pickle=False)
    assert "fitur em-feat-v1" in str(z["kunci"])
    X, g, aug = z["X"], z["g"], z["is_aug"]
    f0 = X[~aug, I_F0[0]].astype(np.float64)
    gg = g[~aug]
    ok = f0 > 0
    per = pd.Series(np.log2(f0[ok])).groupby(gg[ok]).median()
    rng_latih = [float(f0[ok].min()), float(f0[ok].max())]
    return float(per.median()), per.sort_index(), rng_latih


# ------------------------------------------------ kondisi & transformasi (tanpa model) ------------------------------------------------
def acuan_penutur(X, utt, utt_mask):
    """Definisi U (revisi 2026-12-03): (1) per ucapan, median log2(f0_mean) atas potongan BERSUARA ucapan itu;
    (2) acuan = median atas ucapan dari nilai (1). Setiap ucapan berbobot sama, terlepas dari jumlah potongan/durasinya.
    Ucapan tanpa potongan bersuara tidak ikut (tidak ada di INESCO: 0 potongan tak bersuara)."""
    seg = utt_mask[utt] & (X[:, I_F0[0]] > 0)
    assert seg.sum() > 0, "tidak ada potongan bersuara untuk acuan"
    per_ucapan = pd.Series(np.log2(X[seg, I_F0[0]].astype(np.float64))).groupby(utt[seg]).median()
    return float(np.median(per_ucapan.to_numpy()))


def rencana_kondisi(df, X, utt, pop, ref_latih):
    """Daftar kondisi deterministik. Setiap kondisi: r per penutur (dict), kolom diubah, mask evaluasi per ucapan."""
    n = len(df)
    semua = np.ones(n, bool)
    oracle = {p: acuan_penutur(X, utt, (df.penutur == p).to_numpy()) for p in PENUTUR}
    r_or = {p: 2.0 ** (pop - oracle[p]) for p in PENUTUR}
    K = [{"kondisi": "a_baseline", "undian": -1, "r": {p: 1.0 for p in PENUTUR}, "kolom": [], "eval": semua, "kal": {}},
         {"kondisi": "b_oracle", "undian": -1, "r": r_or, "kolom": I_F0, "eval": semua, "kal": {}},
         {"kondisi": "e2_tanda_terbalik", "undian": -1, "r": {p: 1.0 / r_or[p] for p in PENUTUR}, "kolom": I_F0, "eval": semua, "kal": {}},
         {"kondisi": "f_kontrol_non_f0", "undian": -1, "r": r_or, "kolom": I_CENT, "eval": semua, "kal": {}}]
    kode = {"c10": 1, "c20": 2, "d_angry": 3, "d_happy": 4, "d_sad": 5}
    assert PROT["rng"]["kalibrasi"].count("c10 = 1") == 1 and "d_sad = 5" in PROT["rng"]["kalibrasi"]
    for nama, kd in kode.items():
        N = 20 if nama == "c20" else 10
        for u in range(20):
            ev, kal, r = semua.copy(), {}, {}
            for pi, p in enumerate(PENUTUR):
                pool = df.index[(df.penutur == p) & ((df.label == nama[2:]) if nama.startswith("d_") else True)].to_numpy()
                pilih = np.sort(np.random.default_rng([20261204, pi, kd, u]).choice(pool, N, replace=False))
                m = np.zeros(n, bool)
                m[pilih] = True
                r[p] = 2.0 ** (pop - acuan_penutur(X, utt, m))
                ev[pilih] = False
                kal[p] = pilih
            K.append({"kondisi": f"c_kalibrasi_campuran_N{N}" if nama.startswith("c") else f"d_kalibrasi_{nama[2:]}_N10",
                      "undian": u, "r": r, "kolom": I_F0, "eval": ev, "kal": kal})
    refs = ref_latih.to_numpy()
    for u in range(50):
        r, ditarik = {}, {}
        for pi, p in enumerate(PENUTUR):
            ref = float(np.random.default_rng([20261205, pi, u]).choice(refs))
            r[p], ditarik[p] = 2.0 ** (pop - ref), ref
        K.append({"kondisi": "e1_plasebo_acak", "undian": u, "r": r, "kolom": I_F0, "eval": semua, "kal": {}, "ref_ditarik": ditarik})
    return K, oracle, r_or


def terapkan(X, utt, df, k):
    """Matriks fitur kondisi k. Kolom terubah: float32(float64(x) * r_penutur); kolom lain disalin persis."""
    Y = X.copy()
    if k["kolom"]:
        r_seg = df["penutur"].map(k["r"]).to_numpy()[utt]
        Y[:, k["kolom"]] = (X[:, k["kolom"]].astype(np.float64) * r_seg[:, None]).astype(np.float32)
    return Y


# ------------------------------------------------ praujian (tanpa model) ------------------------------------------------
def pasang_penjaga_impor():
    asli = builtins.__import__

    def penjaga(nama, *a, **k):
        if nama.split(".")[0] in ("joblib", "sklearn", "torch"):
            raise RuntimeError(f"praujian dilarang mengimpor '{nama}'")
        return asli(nama, *a, **k)
    builtins.__import__ = penjaga


def bagian_praujian():
    pasang_penjaga_impor()
    # B3: folder ditentukan status protokol. Pasca-kunci: protokol dan skrip WAJIB sudah di-commit (praujian ini lalu
    # mengikat protokol terkunci yang ter-commit). Folder hasil lama tidak pernah ditimpa.
    if TERKUNCI:
        for path, data in ((PROT_PATH, PROT_BYTES), (SKRIP_PATH, SKRIP_BYTES)):
            alasan = sama_dengan_head(path, data)
            if alasan:
                raise SystemExit(f"PRAUJIAN PASCA-KUNCI DITOLAK: {alasan} (commit protokol terkunci dan skrip dulu)")
        alasan = cabang_sah()
        if alasan:
            raise SystemExit(f"PRAUJIAN PASCA-KUNCI DITOLAK: {alasan}")
        alasan = ikatan_audit()
        if alasan:
            raise SystemExit(f"PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: {alasan}")
    ada = [n for n in PRAUJIAN_KELUARAN if (PRAUJIAN_DIR / n).exists()]
    if ada:
        raise SystemExit(f"PRAUJIAN DITOLAK: {PRAUJIAN_DIR.name}/ sudah berisi {ada}; hasil lama tidak ditimpa")
    hasil, t0 = {"cek": {}, "tahap": "pasca_kunci" if TERKUNCI else "pra_kunci", "folder": PRAUJIAN_DIR.name}, time.time()
    cek = hasil["cek"]
    # 0a. B1: SHA skrip (byte saat start dan di disk) = skrip_terpatok protokol; N2: byte protokol di disk = byte saat start
    cek["sha_skrip_sama_protokol"] = hex64(pin_skrip()) and SHA_SKRIP == pin_skrip() and sha(SKRIP_PATH) == pin_skrip()
    cek["protokol_disk_sama_byte_start"] = sha(PROT_PATH) == SHA_PROT
    # 0. struktur skrip: joblib / predict_proba hanya di fungsi bagian_inferensi dan turunannya
    import ast
    sumber = SKRIP_BYTES.decode("utf-8")
    pohon = ast.parse(sumber)
    lok_pred, lok_ml = set(), set()
    for fn in [n for n in pohon.body if isinstance(n, ast.FunctionDef)]:          # fungsi tingkat atas (termasuk isi bersarangnya)
        for n in ast.walk(fn):
            if isinstance(n, ast.Attribute) and n.attr in ("predict_proba", "predict", "fit", "partial_fit"):
                lok_pred.add(fn.name)
            if (isinstance(n, ast.Name) and n.id == "joblib") or \
               (isinstance(n, ast.Import) and any(a.name.split(".")[0] in ("joblib", "sklearn") for a in n.names)) or \
               (isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] in ("joblib", "sklearn")):
                lok_ml.add(fn.name)
    modul_atas = [n for n in pohon.body if not isinstance(n, ast.FunctionDef)]
    di_modul = any((isinstance(n, ast.Attribute) and n.attr in ("predict_proba", "predict", "fit")) or (isinstance(n, ast.Name) and n.id == "joblib")
                   for m in modul_atas for n in ast.walk(m))
    # predict hanya di bagian_inferensi; impor joblib/sklearn hanya di muat_pustaka_ml (GERBANG 7); pemakaian joblib di inferensi
    cek["predict_dan_joblib_hanya_di_bagian_inferensi"] = lok_pred == {"bagian_inferensi"} and \
        lok_ml == {"bagian_inferensi", "muat_pustaka_ml"} and not di_modul
    # 1. ambang konfigurasi = teks AUDIT §7 (tidak diubah)
    audit = (OUT / "AUDIT_E3D_NORMALISASI_F0.md").read_text(encoding="utf-8")
    Kr = PROT["kriteria"]
    fmt = lambda x: f"{x:.2f}".replace(".", ",")
    cek["ambang_sama_dengan_AUDIT"] = all(s in audit for s in [
        f"BA rata ≥ +{fmt(Kr['K_oracle']['ba_naik_min'])}", f"turun ≥ {fmt(Kr['K_oracle']['porsi_bias_turun_min'])}",
        f"(a) − {fmt(Kr['K_oracle']['penutur_lain_turun_maks'])}", f"{int(Kr['K_plasebo']['kelipatan'])} × manfaat plasebo",
        f"≥ {int(Kr['K_realistis']['porsi_manfaat_oracle_min'] * 100)}% manfaat", f"(a) − {fmt(Kr['K_satu_emosi']['ba_turun_maks'])}",
        f"turun > {fmt(Kr['K_satu_emosi']['recall_kelas_turun_maks'])}"])
    # 1b. input terpatok (model / manifest / fitur_cache / fitur_inesco): SHA berkas = protokol; berkas hilang -> ditolak.
    #     Model HANYA di-hash (byte), tidak dimuat. Manifest, cache, dan fitur dipakai dari byte yang diverifikasi.
    terpatok = PROT.get("input_terpatok", {})
    byte_input, hasil["sha256_input"] = {}, {}
    for nama, path in INPUT.items():
        if not path.is_file():
            raise SystemExit(f"PRAUJIAN DITOLAK: berkas input '{nama}' tidak ada ({path})")
        byte_input[nama] = path.read_bytes()
        hasil["sha256_input"][nama] = hashlib.sha256(byte_input[nama]).hexdigest()
        harap = (terpatok.get(nama) or {}).get("sha256")
        cek[f"sha_{nama}_sama_protokol"] = hex64(harap) and hasil["sha256_input"][nama] == harap
    # 2. acuan populasi & 127 acuan latih
    pop_hitung, ref_latih, rng_latih = acuan_latih(byte_input["fitur_cache"])
    pop = PROT["acuan_populasi"]["nilai_terkunci"]["log2"]          # NILAI TERKUNCI dipakai; hitung ulang hanya verifikasi
    hasil["acuan_populasi_hitung_ulang_beda_st"] = 12 * (pop_hitung - pop)
    cek["acuan_populasi_sama_protokol"] = abs(pop_hitung - pop) < 1e-6        # float64 vs float32 terkunci: ~1e-7
    cek["rentang_latih_sama_protokol"] = np.allclose(rng_latih, PROT["acuan_populasi"]["rentang_latih_f0_mean_hz"], rtol=0, atol=1e-6)
    r1 = pd.read_csv(OUT / "r1_cache_per_penutur.csv").set_index("g")["med_lf0"].sort_index()
    cek["127_acuan_latih_sama_r1"] = len(ref_latih) == 127 and np.allclose(ref_latih.to_numpy(), r1.reindex(ref_latih.index).to_numpy(), atol=1e-6)
    # 3. fitur INESCO
    df = muat_manifest(byte_input["manifest"])
    X, utt, rms = muat_fitur(df, byte_input["fitur_inesco"])
    hasil["fitur"] = {"potongan": int(len(X)), "ucapan": int(len(np.unique(utt))), "potongan_per_ucapan_maks": int(np.bincount(utt).max()),
                      "potongan_tak_bersuara": int((X[:, I_F0[0]] <= 0).sum()), "nan_inf": int((~np.isfinite(X)).sum())}
    cek["semua_ucapan_punya_potongan"] = hasil["fitur"]["ucapan"] == len(df)
    cek["fitur_baseline_finite"] = hasil["fitur"]["nan_inf"] == 0
    # silang: ucapan 1 potongan -> f0_mean potongan = F0 produksi per ucapan dari audit_f0.py (pitch_track pada sinyal yang sama)
    P = pd.read_csv(OUT / "f0_produksi_per_ucapan.csv").set_index("path")
    satu = np.bincount(utt) == 1
    seg1 = np.flatnonzero(satu[utt])
    a = X[seg1, I_F0[0]].astype(np.float64)
    b = P.loc[df["path"].to_numpy()[utt[seg1]], "f0_mean_prod"].fillna(0).to_numpy()
    cek["silang_f0_mean_vs_audit_f0_ucapan_1_potongan"] = bool(np.allclose(a, b, rtol=1e-5, atol=1e-3))
    hasil["silang"] = {"n_ucapan_1_potongan": int(satu.sum()), "beda_maks_hz": float(np.abs(a - b).max())}
    # 4. kondisi
    K, oracle, r_or = rencana_kondisi(df, X, utt, pop, ref_latih)
    K2, _, _ = rencana_kondisi(df, X, utt, pop, ref_latih)
    cek["rencana_kondisi_deterministik"] = all(k1["r"] == k2["r"] and all(np.array_equal(k1["kal"][p], k2["kal"][p]) for p in k1["kal"])
                                              and np.array_equal(k1["eval"], k2["eval"]) for k1, k2 in zip(K, K2))
    hasil["n_kondisi"] = pd.Series([k["kondisi"] for k in K]).value_counts().to_dict()
    cek["jumlah_undian_sesuai"] = hasil["n_kondisi"] == {"e1_plasebo_acak": 50, "c_kalibrasi_campuran_N10": 20, "c_kalibrasi_campuran_N20": 20,
                                                          "d_kalibrasi_angry_N10": 20, "d_kalibrasi_happy_N10": 20, "d_kalibrasi_sad_N10": 20,
                                                          "a_baseline": 1, "b_oracle": 1, "e2_tanda_terbalik": 1, "f_kontrol_non_f0": 1}
    hasil["oracle"] = {p: {"acuan_hz": 2 ** oracle[p], "r": r_or[p], "geser_st": 12 * np.log2(r_or[p])} for p in PENUTUR}
    rows, ok_semua = [], {"identik": True, "valid": True, "skala": True, "nol_tetap": True}
    voiced = X[:, I_F0[0]] > 0
    for k in K:
        Y = terapkan(X, utt, df, k)
        lain = [j for j in range(X.shape[1]) if j not in k["kolom"]]
        identik = np.array_equal(Y[:, lain], X[:, lain])
        sub = Y[:, k["kolom"]] if k["kolom"] else Y[:, I_F0]
        valid = bool(np.isfinite(sub).all() and (sub >= 0).all())
        skala = nol = True
        for p in PENUTUR:
            m = (df.penutur == p).to_numpy()[utt]
            for j in k["kolom"]:
                pos = m & (X[:, j] > 0)
                skala &= bool(np.allclose(Y[pos, j].astype(np.float64) / X[pos, j].astype(np.float64), k["r"][p], rtol=1e-6))
                nol &= bool((Y[m & (X[:, j] == 0), j] == 0).all())
        ok_semua["identik"] &= identik
        ok_semua["valid"] &= valid
        ok_semua["skala"] &= skala
        ok_semua["nol_tetap"] &= nol
        if k["kondisi"] in ("c_kalibrasi_campuran_N10", "c_kalibrasi_campuran_N20") or k["kondisi"].startswith("d_"):
            for p in PENUTUR:
                assert not k["eval"][k["kal"][p]].any(), "ucapan kalibrasi ikut dievaluasi"
                sisa = k["eval"] & (df.penutur == p).to_numpy()
                assert all((df.loc[sisa, "label"] == c).sum() >= 20 for c in KELAS3), "kelas evaluasi terlalu sedikit"
        f0m, f0x = Y[voiced, I_F0[0]], Y[voiced, I_F0[3]]
        pen_seg = df["penutur"].to_numpy()[utt][voiced]
        for p in PENUTUR:
            mp = pen_seg == p
            rows.append({"kondisi": k["kondisi"], "undian": k["undian"], "penutur": p, "r": k["r"][p],
                         "geser_st": 12 * np.log2(k["r"][p]), "kolom": "F0" if k["kolom"] == I_F0 else ("centroid" if k["kolom"] else "-"),
                         "porsi_f0_mean_di_luar_latih": float(np.mean((f0m[mp] < rng_latih[0]) | (f0m[mp] > rng_latih[1]))),
                         "porsi_f0_max_gt_400": float(np.mean(f0x[mp] > 400.0)),
                         "n_eval_ucapan": int((k["eval"] & (df.penutur == p).to_numpy()).sum()),
                         **({"ref_ditarik_hz": 2 ** k["ref_ditarik"][p]} if "ref_ditarik" in k else {})})
    cek |= {"fitur_di_luar_kolom_terubah_identik_semua_kondisi": ok_semua["identik"], "fitur_terubah_tanpa_negatif_nan_inf": ok_semua["valid"],
            "skala_tepat_r_semua_kondisi": ok_semua["skala"], "potongan_tak_bersuara_tetap_nol": ok_semua["nol_tetap"]}
    G = pd.DataFrame(rows)
    # e1: acuan ditarik dari 127 acuan latih; e2 = 1/oracle
    e1 = G[G.kondisi == "e1_plasebo_acak"]
    cek["e1_acuan_dari_127_latih"] = bool(np.isin(np.round(np.log2(e1["ref_ditarik_hz"]), 9), np.round(ref_latih.to_numpy(), 9)).all())
    e2 = G[G.kondisi == "e2_tanda_terbalik"].set_index("penutur")["r"]
    cek["e2_tepat_kebalikan_oracle"] = all(abs(e2[p] * r_or[p] - 1) < 1e-12 for p in PENUTUR)
    bor = G[G.kondisi == "b_oracle"].set_index("penutur")
    cek["geser_oracle_sama_review_r2_dalam_0_5_st"] = bool(np.allclose(
        bor.loc[PENUTUR, "geser_st"].to_numpy(),
        pd.read_csv(OUT / "r2_pergeseran_per_kondisi.csv").set_index("penutur").loc[PENUTUR, "oracle_st"].to_numpy(), atol=0.5))
    # 19. bobot ucapan sama: (i) potongan setiap ucapan digandakan 1-6x secara acak -> acuan TIDAK berubah (tepat);
    #     (ii) implementasi independen (loop eksplisit per ucapan) memberi nilai identik; (iii) dicatat beda terhadap definisi P lama
    rng19 = np.random.default_rng(19)
    ulang = rng19.integers(1, 7, size=len(df))
    idx_dup = np.concatenate([np.repeat(np.flatnonzero(utt == u), ulang[u]) for u in range(len(df))])
    bobot = {}
    for p in PENUTUR:
        m = (df.penutur == p).to_numpy()
        a_u = acuan_penutur(X, utt, m)
        a_dup = acuan_penutur(X[idx_dup], utt[idx_dup], m)
        per = [np.median(np.log2(X[(utt == u) & (X[:, I_F0[0]] > 0), I_F0[0]].astype(np.float64))) for u in np.flatnonzero(m)]
        a_loop = float(np.median(per))
        seg = m[utt] & (X[:, I_F0[0]] > 0)
        a_p = float(np.median(np.log2(X[seg, I_F0[0]].astype(np.float64))))
        bobot[p] = {"acuan_U_hz": 2 ** a_u, "acuan_P_lama_hz": 2 ** a_p, "beda_U_minus_P_st": 12 * (a_u - a_p),
                    "invarian_penggandaan": a_u == a_dup, "sama_implementasi_loop": a_u == a_loop}
    hasil["bobot_ucapan"] = bobot
    cek["bobot_ucapan_sama_invarian_penggandaan_potongan"] = all(v["invarian_penggandaan"] for v in bobot.values())
    cek["bobot_ucapan_sama_implementasi_independen"] = all(v["sama_implementasi_loop"] for v in bobot.values())
    # 21. struktur gerbang (AST): pernyataan pertama bagian_inferensi = panggilan gerbang; tanpa assert; gerbang memeriksa -O dan
    #     SHA fitur; penolakan -O di tingkat modul; gerbang tidak mengimpor joblib/sklearn
    fns = {n.name: n for n in pohon.body if isinstance(n, ast.FunctionDef)}
    g_fn, i_fn = fns.get("periksa_gerbang_inferensi"), fns.get("bagian_inferensi")
    pertama = i_fn.body[0] if i_fn else None
    src_g = ast.get_source_segment(sumber, g_fn) if g_fn else ""
    src_i = ast.get_source_segment(sumber, i_fn) if i_fn else ""
    panggil_i = [ast.unparse(n) for n in ast.walk(i_fn) if isinstance(n, ast.Call)] if i_fn else []
    panggil_g = [ast.unparse(n) for n in ast.walk(g_fn) if isinstance(n, ast.Call)] if g_fn else []
    struktur = {
        "gerbang_cek_input_terpatok": "input_terpatok" in src_g and "GERBANG 6" in src_g,
        "gerbang_cek_blob_head_protokol_dan_skrip": "sama_dengan_head(path, data)" in panggil_g
        and "((PROT_PATH, PROT_BYTES), (SKRIP_PATH, SKRIP_BYTES))" in src_g and ("git_" + "bersih") not in sumber,
        "git_tanpa_env_GIT_dan_tanpa_replace": "startswith(\"GIT_\")" in sumber and "--no-replace-objects" in sumber
        and "git(\"diff\"" not in sumber and "git(\"ls-files\"" not in sumber,
        "pustaka_ml_diverifikasi_sebelum_load": (lambda c: "muat_pustaka_ml()" in c and any(x.startswith("joblib.load(") for x in c)
                                                 and c.index("muat_pustaka_ml()") < [i for i, x in enumerate(c) if x.startswith("joblib.load(")][0])(
            [ast.unparse(n) for n in sorted((n for n in ast.walk(i_fn) if isinstance(n, ast.Call)), key=lambda n: (n.lineno, n.col_offset))] if i_fn else []),
        "modul_termuat_diperiksa_setelah_load": "periksa_modul_termuat(pipe)" in panggil_i,
        "tanpa_impor_app_di_jalur_inferensi": not any(
            (isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "app") or
            (isinstance(n, ast.Import) and any(a.name.split(".")[0] == "app" for a in n.names))
            for f in ("periksa_gerbang_inferensi", "muat_pustaka_ml", "muat_stress_produksi", "periksa_modul_termuat", "bagian_inferensi")
            if f in fns for n in ast.walk(fns[f])) and "muat_stress_produksi()" in sumber,
        "git_dicari_tanpa_cwd_dan_divalidasi": ("shutil." + "which(") not in sumber and "_cari_git()" in sumber
        and "_git_tidak_sah(GIT_EXE)" in sumber,
        "gerbang_cek_cabang_main_origin": "cabang_sah()" in panggil_g,
        "git_tanpa_grafts_dan_shallow": 'env["GIT_GRAFT_FILE"] = str(GRAFT_KOSONG)' in sumber
        and '"--is-shallow-repository"' in sumber and '"info" / "grafts"' in sumber,
        "gerbang_cek_ikatan_audit": "ikatan_audit()" in panggil_g,
        "gerbang_validasi_praujian_ketat": "praujian_tidak_sah(pu, 'pasca_kunci')" in panggil_g,
        "gerbang_cek_keluaran_inferensi": "KELUARAN_INFERENSI" in src_g,
        "gerbang_cek_skrip_terpatok_dan_byte_protokol": "pin_skrip()" in panggil_g and "SHA_SKRIP" in src_g and "PROT_BYTES" in src_g,
        "gerbang_hanya_praujian_terkunci_tercommit": "PRAUJIAN_PASCA" in src_g and "sama_dengan_head(pj, data_pu)" in panggil_g
        and "PRAUJIAN_PRA" not in src_g,
        "fitur_dari_byte_terverifikasi": "muat_fitur(df, data_input['fitur_inesco'])" in panggil_i,
        "inferensi_tanpa_baca_disk_langsung": not any(t in src_i for t in ("read_text(", "read_bytes(", "np.load(", "read_csv(", "PRAUJIAN_JSON")),
        "gerbang_tangani_json_rusak": "JSONDecodeError" in src_g,
        "model_dimuat_dari_byte_terverifikasi": "joblib.load(io.BytesIO(data_input['model']))" in panggil_i
        and sum(c.startswith("joblib.load(") for c in panggil_i) == 1,
        "manifest_dan_cache_dari_byte_terverifikasi": "muat_manifest(data_input['manifest'])" in panggil_i
        and "acuan_latih(data_input['fitur_cache'])" in panggil_i and "muat_manifest()" not in panggil_i and "acuan_latih()" not in panggil_i,
        "pertama_panggil_gerbang": isinstance(pertama, ast.Assign) and isinstance(pertama.value, ast.Call)
        and getattr(pertama.value.func, "id", None) == "periksa_gerbang_inferensi",
        "tanpa_assert_di_gerbang_dan_inferensi": g_fn is not None and not any(isinstance(n, ast.Assert) for f in (g_fn, i_fn) for n in ast.walk(f)),
        "gerbang_cek_optimize": "sys.flags.optimize" in src_g,
        "gerbang_tanpa_impor_model": not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(g_fn)) if g_fn else False,
        "tolak_optimize_tingkat_modul": any(isinstance(n, ast.If) and "sys.flags.optimize" in ast.unparse(n.test) for n in pohon.body)}
    hasil["struktur_gerbang"] = struktur
    cek["gerbang_inferensi_eksplisit_sebelum_model"] = all(struktur.values())
    cek["joblib_sklearn_torch_tidak_diimpor"] = not any(m.split(".")[0] in ("joblib", "sklearn", "torch") for m in sys.modules)
    ring = G.groupby(["kondisi", "penutur"]).agg(undian=("undian", "nunique"), geser_st_rata=("geser_st", "mean"),
                                                 geser_st_min=("geser_st", "min"), geser_st_maks=("geser_st", "max"),
                                                 luar_latih_rata=("porsi_f0_mean_di_luar_latih", "mean"),
                                                 f0max_gt400_rata=("porsi_f0_max_gt_400", "mean"), n_eval_rata=("n_eval_ucapan", "mean")).reset_index()
    for k in list(cek):
        cek[k] = bool(cek[k])
    hasil["daftar_cek_sesuai"] = set(cek) == set(CEK_WAJIB)
    hasil["lulus"] = bool(all(cek.values())) and hasil["daftar_cek_sesuai"]
    hasil |= {"sha256_protokol": SHA_PROT, "sha256_skrip": SHA_SKRIP, "sha256_fitur_npz": hasil["sha256_input"]["fitur_inesco"],
              "git": info_git(),
              "status_protokol": PROT.get("status"), "versi_lingkungan": versi_lingkungan(),
              "detik": round(time.time() - t0, 1), "model_dimuat": False, "inferensi": False}
    PRAUJIAN_DIR.mkdir(exist_ok=True)
    tulis(PRAUJIAN_DIR / "praujian_pergeseran_per_kondisi.csv", G)
    tulis(PRAUJIAN_DIR / "praujian_ringkas_per_kondisi.csv", ring)
    tulis(PRAUJIAN_JSON, hasil)
    pd.set_option("display.width", 230)
    print(json.dumps({k: v for k, v in hasil.items() if k != "oracle"}, indent=1, default=float))
    print(json.dumps(hasil["oracle"], indent=1, default=float))
    print(ring.round(4).to_string())
    print("PRAUJIAN", "LULUS" if hasil["lulus"] else "GAGAL: " + str([k for k, v in cek.items() if not v]))


# ------------------------------------------------ inferensi (HANYA setelah dikunci + disetujui) ------------------------------------------------
def ba_berbobot(y, yhat, w):
    rec = [np.sum(w * ((y == c) & (yhat == c))) / np.sum(w * (y == c)) for c in range(3) if np.sum(w * (y == c)) > 0]
    return float(np.mean(rec))


def metrik(df, p3, mask, w=None):
    """Per penutur: BA, recall per kelas, porsi bias; rata 4 penutur. w = bobot ucapan (bootstrap); default 1."""
    w = np.ones(len(df)) if w is None else w
    yhat, y = p3.argmax(1), df["y3"].to_numpy()
    out = {}
    for p in PENUTUR:
        m = mask & (df.penutur == p).to_numpy() & (w > 0)
        out[p] = {"ba": ba_berbobot(y[m], yhat[m], w[m]),
                  **{f"recall_{c}": float(np.sum(w[m] * ((y[m] == i) & (yhat[m] == i))) / np.sum(w[m] * (y[m] == i))) for i, c in enumerate(KELAS3)}}
        bias = {"fcim": 0, "mbaz": 1}.get(p)
        if bias is not None:
            lain = m & (y != bias)
            out[p]["porsi_bias"] = float(np.sum(w[lain] * (yhat[lain] == bias)) / np.sum(w[lain]))
    out["rata"] = {"ba": float(np.mean([out[p]["ba"] for p in PENUTUR])),
                   **{f"recall_{c}": float(np.mean([out[p][f"recall_{c}"] for p in PENUTUR])) for c in KELAS3}}
    return out


def periksa_gerbang_inferensi():
    """Seluruh syarat inferensi sebagai pemeriksaan EKSPLISIT (raise SystemExit, bukan assert), dijalankan SEBELUM impor
    joblib/sklearn, sebelum data dimuat, dan sebelum model dimuat. Mengembalikan (praujian terverifikasi, byte input
    terverifikasi). Tidak ada berkas yang dibaca ulang setelah gerbang."""
    if sys.flags.optimize:
        raise SystemExit("GERBANG 0 DITOLAK: python -O/-OO terdeteksi (sys.flags.optimize > 0)")
    if not arg.konfirmasi_inferensi:
        raise SystemExit("GERBANG 1 DITOLAK: butuh --konfirmasi-inferensi (persetujuan terpisah pemilik proyek)")
    if not str(PROT.get("status", "")).startswith("dikunci"):
        raise SystemExit("GERBANG 2 DITOLAK: protokol belum berstatus 'dikunci'")
    # GERBANG 3 (B1 + B-P4-1): byte protokol & skrip yang DIPAKAI = blob di commit HEAD repo ini (bukan git diff/status)
    for path, data in ((PROT_PATH, PROT_BYTES), (SKRIP_PATH, SKRIP_BYTES)):
        alasan = sama_dengan_head(path, data)
        if alasan:
            raise SystemExit(f"GERBANG 3 DITOLAK: {alasan}")
    alasan = cabang_sah()                                        # W-P5-1: cabang main = origin/main
    if alasan:
        raise SystemExit(f"GERBANG 3 DITOLAK: {alasan}")
    # GERBANG 4 (B1 + N2): objek PROT = byte protokol yang dibaca saat start = berkas di disk; skrip = skrip_terpatok
    try:
        sama_objek = json.loads(PROT_BYTES.decode("utf-8")) == PROT
    except (json.JSONDecodeError, UnicodeDecodeError):
        sama_objek = False
    if not sama_objek or hashlib.sha256(PROT_BYTES).hexdigest() != SHA_PROT:
        raise SystemExit("GERBANG 4 DITOLAK: objek protokol di memori tidak sama dengan byte protokol yang dibaca saat start")
    if sha(PROT_PATH) != SHA_PROT:
        raise SystemExit("GERBANG 4 DITOLAK: berkas protokol di disk berbeda dari byte yang dibaca saat start")
    harap_skrip = pin_skrip()
    if not hex64(harap_skrip):
        raise SystemExit("GERBANG 4 DITOLAK: skrip_terpatok.sha256 di protokol tidak ada / bukan hex-64 huruf kecil")
    sha_jalan = hashlib.sha256(SKRIP_BYTES).hexdigest()
    if sha_jalan != harap_skrip or SHA_SKRIP != harap_skrip:
        raise SystemExit(f"GERBANG 4 DITOLAK: SHA skrip yang berjalan {sha_jalan[:16]}... != skrip_terpatok {harap_skrip[:16]}...")
    if sha(SKRIP_PATH) != harap_skrip:
        raise SystemExit("GERBANG 4 DITOLAK: berkas skrip di disk berbeda dari skrip_terpatok")
    # GERBANG 5 (B3): HANYA praujian pasca-kunci yang ter-commit; folder pra-kunci / lama tidak diterima
    pj = PRAUJIAN_PASCA / "praujian_e3d1.json"
    if not pj.is_file():
        raise SystemExit(f"GERBANG 5 DITOLAK: praujian pasca-kunci tidak ada ({pj})")
    data_pu = pj.read_bytes()                            # byte INI yang dibandingkan dengan HEAD DAN di-parse
    alasan = sama_dengan_head(pj, data_pu)
    if alasan:
        raise SystemExit(f"GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit (git add -f) tanpa perubahan: {alasan}")
    try:
        pu = json.loads(data_pu.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise SystemExit(f"GERBANG 5 DITOLAK: berkas praujian rusak / bukan JSON valid ({type(e).__name__})")
    alasan = praujian_tidak_sah(pu, "pasca_kunci")              # W-P4-1: isi cek divalidasi, bukan hanya 'lulus'
    if alasan:
        raise SystemExit(f"GERBANG 5 DITOLAK: {alasan}")
    if pu.get("sha256_protokol") != SHA_PROT:
        raise SystemExit("GERBANG 5 DITOLAK: SHA protokol berbeda dari yang divalidasi praujian")
    if pu.get("sha256_skrip") != harap_skrip:
        raise SystemExit("GERBANG 5 DITOLAK: SHA skrip berbeda dari yang divalidasi praujian")
    alasan = ikatan_audit()                                      # B-P5-3: terkunci = diaudit, kecuali status
    if alasan:
        raise SystemExit(f"GERBANG 5 DITOLAK: ikatan audit: {alasan}")
    # GERBANG 6 (W1 + B2): model, manifest, fitur_cache, fitur_inesco terpatok di PROTOKOL (bukan hanya di praujian)
    terpatok = PROT.get("input_terpatok")
    if not isinstance(terpatok, dict):
        raise SystemExit("GERBANG 6 DITOLAK: protokol tidak memuat input_terpatok")
    catatan_pu = pu.get("sha256_input")
    if not isinstance(catatan_pu, dict):
        raise SystemExit("GERBANG 6 DITOLAK: praujian tidak mencatat sha256_input")
    data_input = {}
    for nama, path in INPUT.items():
        harap = terpatok.get(nama, {}).get("sha256") if isinstance(terpatok.get(nama), dict) else None
        if not hex64(harap):
            raise SystemExit(f"GERBANG 6 DITOLAK: SHA {nama} di protokol tidak ada / bukan hex-64 huruf kecil")
        if catatan_pu.get(nama) != harap:
            raise SystemExit(f"GERBANG 6 DITOLAK: SHA {nama} yang dicatat praujian berbeda dari protokol")
        if not path.is_file():
            raise SystemExit(f"GERBANG 6 DITOLAK: berkas {nama} tidak ada ({path})")
        b = path.read_bytes()                            # byte INI yang diverifikasi DAN dipakai
        aktual = hashlib.sha256(b).hexdigest()
        if aktual != harap:
            raise SystemExit(f"GERBANG 6 DITOLAK: SHA {nama} aktual {aktual[:16]}... != terpatok {harap[:16]}...")
        data_input[nama] = b
    # GERBANG 8 (W-P4-3): keluaran inferensi belum ada (ditolak SEBELUM komputasi; ulangan ikut prosedur_pemulihan)
    ada = [str(p.name) for p in KELUARAN_INFERENSI if p.exists()]
    if ada:
        raise SystemExit(f"GERBANG 8 DITOLAK: keluaran inferensi sudah ada {ada}; ikuti prosedur_pemulihan di protokol")
    return pu, data_input


NAMA_PUSTAKA = ("joblib", "sklearn", "threadpoolctl", "scipy", "numpy", "pandas")


def _site_packages() -> list:
    return sorted({Path(sysconfig.get_paths()[k]).resolve() for k in ("purelib", "platlib")})


def _asal_tidak_sah(mod, nama: str, lib: list) -> str | None:
    """Alasan bila modul TIDAK berasal dari berkas di site-packages interpreter ini; None bila sah."""
    f = getattr(mod, "__file__", None)
    spec = getattr(mod, "__spec__", None)
    o = getattr(spec, "origin", None)
    if not isinstance(f, str) or not isinstance(o, str):
        return f"modul {nama} tanpa __file__/__spec__.origin (modul tiruan?)"
    if getattr(spec, "name", None) != nama or _norm(f) != _norm(o) or not Path(f).is_file():
        return f"modul {nama}: __spec__ / __file__ tidak konsisten"
    if not any(_di_dalam(f, l) for l in lib):
        return f"modul {nama} berasal dari {f}, bukan site-packages interpreter ini"
    return None


def _pindai_modul(tahap: str) -> None:
    """Setiap modul di sys.modules harus berasal dari stdlib interpreter dasar, site-packages, atau skrip ini.
    (B-P5-1: paket app TIDAK lagi diimpor, jadi tidak ada pengecualian untuk backend/app.)"""
    akar = [Path(sys.base_prefix).resolve(), *_site_packages()]
    for nama, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None)
        if not isinstance(f, str) or mod is sys.modules.get("__main__"):      # __main__ dan aliasnya (__mp_main__)
            continue
        if any(_di_dalam(f, a) for a in akar) or _norm(f) == _norm(SKRIP_PATH):
            continue
        raise SystemExit(f"GERBANG {tahap} DITOLAK: modul '{nama}' dimuat dari {f} (bukan stdlib/site-packages)")


RUMUS_STRESS = ("def stress_from_probs(probs: dict[str, float]) -> float:\n"
                "    return 100.0 * sum(STRESS_WEIGHT.get(k, 0.3) * p for k, p in probs.items())\n")


def muat_stress_produksi():
    """B-P5-1: skor stress produksi (deskriptif) TANPA mengimpor/mengeksekusi backend/app. Semua .py di backend/app harus
    = blob HEAD (yang tak terlacak/berubah ditolak); STRESS_WEIGHT dibaca ast.literal_eval dari byte app/emotion.py yang
    terverifikasi; rumus stress_from_probs produksi harus identik (AST) dengan RUMUS_STRESS, lalu dihitung di sini dengan
    rumus yang sama. Rumus/perilaku produksi tidak diubah."""
    app_dir = BACKEND / "app"
    byte_app = {}
    for p in sorted(app_dir.rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        b = p.read_bytes()
        alasan = sama_dengan_head(p, b, normalisasi_eol=True)
        if alasan:
            raise SystemExit(f"GERBANG 7 DITOLAK: backend/app: {alasan}")
        byte_app[p.name if p.parent == app_dir else p.relative_to(app_dir).as_posix()] = b.replace(b"\r\n", b"\n")   # = isi blob
    if "emotion.py" not in byte_app:
        raise SystemExit("GERBANG 7 DITOLAK: backend/app/emotion.py tidak ada")
    pohon = ast.parse(byte_app["emotion.py"].decode("utf-8"))
    tugas = [n for n in pohon.body if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "STRESS_WEIGHT" for t in n.targets)]
    fn = [n for n in pohon.body if isinstance(n, ast.FunctionDef) and n.name == "stress_from_probs"]
    jumlah_nama = sum(isinstance(n, ast.Name) and n.id == "STRESS_WEIGHT" for n in ast.walk(pohon))
    if len(tugas) != 1 or len(tugas[0].targets) != 1 or len(fn) != 1 or jumlah_nama != 2:
        raise SystemExit("GERBANG 7 DITOLAK: definisi STRESS_WEIGHT / stress_from_probs di app/emotion.py tidak sesuai pola yang diverifikasi")
    if ast.dump(fn[0]) != ast.dump(ast.parse(RUMUS_STRESS).body[0]):
        raise SystemExit("GERBANG 7 DITOLAK: rumus stress_from_probs produksi berbeda dari RUMUS_STRESS")
    try:
        bobot = ast.literal_eval(tugas[0].value)
    except ValueError:
        raise SystemExit("GERBANG 7 DITOLAK: STRESS_WEIGHT bukan literal")
    if not isinstance(bobot, dict) or not all(isinstance(k, str) and type(v) in (int, float) for k, v in bobot.items()):
        raise SystemExit("GERBANG 7 DITOLAK: STRESS_WEIGHT bukan dict str -> angka")

    def stress_from_probs(probs: dict) -> float:
        return 100.0 * sum(bobot.get(k, 0.3) * p for k, p in probs.items())
    return stress_from_probs


def muat_pustaka_ml():
    """GERBANG 7 (B-P4-2): joblib dan sklearn HARUS berasal dari site-packages interpreter yang berjalan.
    (a) tolak berkas/folder bayangan (joblib.py, sklearn/, threadpoolctl.py, ...) di backend/ dan cwd;
    (b) sys.path dibersihkan PERMANEN menjadi stdlib interpreter dasar + site-packages (backend/, cwd, venv root,
        PYTHONPATH dibuang); backend/ ditambahkan di URUTAN TERAKHIR hanya selama impor paket app, lalu dibuang;
    (c) joblib diverifikasi SEGERA setelah diimpor, lalu sklearn/sklearn.metrics: asal berkas (__file__ = __spec__.origin,
        di site-packages) DAN co_filename fungsi yang benar-benar dipanggil (modul tiruan di sys.modules ditolak);
    (d) seluruh sys.modules dipindai (_pindai_modul)."""
    lib = _site_packages()
    stress_from_probs = muat_stress_produksi()                   # B-P5-1: tanpa impor app
    for d in sorted({BACKEND, Path.cwd().resolve()}):
        for n in NAMA_PUSTAKA:
            calon = [d / f"{n}.py", d / f"{n}.pyc", d / n, *d.glob(f"{n}.*.pyd"), *d.glob(f"{n}.*.so")]
            ada = [str(c) for c in calon if c.exists()]
            if ada:
                raise SystemExit(f"GERBANG 7 DITOLAK: {ada[0]} dapat membayangi pustaka '{n}'")
    dasar = Path(sys.base_prefix).resolve()
    bersih = [p for p in sys.path if p and (_di_dalam(p, dasar) or any(_di_dalam(p, l) for l in lib))]
    sys.path[:] = bersih

    def cek_fungsi(fn, akar, nama):
        kode = getattr(inspect.unwrap(fn), "__code__", None)
        if kode is None or not _di_dalam(kode.co_filename, akar):
            raise SystemExit(f"GERBANG 7 DITOLAK: {nama} tidak berasal dari paket terpasang ({akar})")

    import joblib
    alasan = _asal_tidak_sah(sys.modules.get("joblib"), "joblib", lib)
    if alasan or joblib is not sys.modules["joblib"]:
        raise SystemExit(f"GERBANG 7 DITOLAK: {alasan or 'objek joblib tidak sama dengan sys.modules'}")
    cek_fungsi(joblib.load, Path(joblib.__file__).parent, "joblib.load")
    import sklearn
    import sklearn.metrics
    for nama in ("sklearn", "sklearn.metrics"):
        alasan = _asal_tidak_sah(sys.modules.get(nama), nama, lib)
        if alasan:
            raise SystemExit(f"GERBANG 7 DITOLAK: {alasan}")
    if sklearn.metrics is not sys.modules["sklearn.metrics"]:
        raise SystemExit("GERBANG 7 DITOLAK: objek sklearn.metrics tidak sama dengan sys.modules")
    f1, auc = sklearn.metrics.f1_score, sklearn.metrics.roc_auc_score
    cek_fungsi(f1, Path(sklearn.__file__).parent, "f1_score")
    cek_fungsi(auc, Path(sklearn.__file__).parent, "roc_auc_score")
    _pindai_modul("7")
    return joblib, f1, auc, stress_from_probs


def periksa_modul_termuat(pipe) -> None:
    """GERBANG 7b (setelah unpickle): pindai ulang seluruh sys.modules; kelas pipeline dan setiap langkahnya dari
    site-packages."""
    _pindai_modul("7b")
    lib = _site_packages()
    for o in [pipe, *[langkah for _, langkah in getattr(pipe, "steps", [])]]:
        nama = type(o).__module__
        alasan = _asal_tidak_sah(sys.modules.get(nama), nama, lib)
        if alasan:
            raise SystemExit(f"GERBANG 7b DITOLAK: kelas {type(o).__name__}: {alasan}")


def bagian_inferensi():
    pu, data_input = periksa_gerbang_inferensi()                 # HARUS pernyataan pertama (dicek AST di praujian)
    import io
    joblib, f1_score, roc_auc_score, stress_from_probs = muat_pustaka_ml()    # GERBANG 7: asal pustaka diverifikasi
    bundle = joblib.load(io.BytesIO(data_input["model"]))         # model = byte yang SHA-nya diverifikasi gerbang
    if bundle.get("feature_version") != PROT["model"]["feature_version_wajib"]:
        raise SystemExit("DITOLAK: feature_version model tidak sesuai protokol")
    pipe, labels = bundle["pipeline"], [str(x) for x in bundle["labels"]]
    periksa_modul_termuat(pipe)                                   # GERBANG 7b
    if not set(KELAS3) <= set(labels):
        raise SystemExit(f"DITOLAK: label model tidak memuat {KELAS3}")
    i3 = [labels.index(c) for c in KELAS3]                                   # MENURUT NAMA
    df = muat_manifest(data_input["manifest"])                               # label = byte terverifikasi
    X, utt, rms = muat_fitur(df, data_input["fitur_inesco"])                 # byte terverifikasi (terpatok di protokol)
    pop_hitung, ref_latih, rng_latih = acuan_latih(data_input["fitur_cache"])  # acuan e1 = byte terverifikasi
    pop = PROT["acuan_populasi"]["nilai_terkunci"]["log2"]
    if abs(pop_hitung - pop) >= 1e-6:
        raise SystemExit("DITOLAK: acuan populasi hitung ulang berbeda dari nilai terkunci")
    K, oracle, r_or = rencana_kondisi(df, X, utt, pop, ref_latih)
    # bobot energi per potongan seperti emotion.analyze: w = rms / maks per ucapan; < 0,15 -> 0; semua 0 -> 1
    w = np.zeros(len(rms))
    for u in range(len(df)):
        m = utt == u
        e = rms[m] / (rms[m].max() + 1e-9)
        e = np.where(e < 0.15, 0.0, e)
        w[m] = e if e.sum() > 0 else 1.0

    def p3_dari(Y):
        P = pipe.predict_proba(Y)
        P7 = np.zeros((len(df), P.shape[1]))
        np.add.at(P7, utt, P * w[:, None])
        P7 /= np.bincount(utt, weights=w)[:, None]
        p = P7[:, i3]
        return p / p.sum(1, keepdims=True), P7

    base, base7 = p3_dari(terapkan(X, utt, df, K[0]))
    base_ulang, _ = p3_dari(terapkan(X, utt, df, K[0]))
    G_integritas = bool(np.array_equal(base, base_ulang)) and pu["lulus"] is True        # N1: objek praujian terverifikasi
    hasil_k, prob_k = [], {}
    for k in K:
        p3, _ = (base, None) if k["kondisi"] == "a_baseline" else p3_dari(terapkan(X, utt, df, k))
        prob_k[(k["kondisi"], k["undian"])] = p3
        mk, ma = metrik(df, p3, k["eval"]), metrik(df, base, k["eval"])
        mo = metrik(df, prob_k[("b_oracle", -1)] if ("b_oracle", -1) in prob_k else p3, k["eval"])
        y = df["y3"].to_numpy()
        hasil_k.append({"kondisi": k["kondisi"], "undian": k["undian"], "ba": mk["rata"]["ba"], "ba_baseline_subset": ma["rata"]["ba"],
                        "ba_oracle_subset": mo["rata"]["ba"], "manfaat": mk["rata"]["ba"] - ma["rata"]["ba"],
                        "manfaat_oracle_subset": mo["rata"]["ba"] - ma["rata"]["ba"],
                        **{f"{p}_ba": mk[p]["ba"] for p in PENUTUR}, **{f"{p}_ba_baseline": ma[p]["ba"] for p in PENUTUR},
                        "fcim_porsi_angry": mk["fcim"]["porsi_bias"], "mbaz_porsi_happy": mk["mbaz"]["porsi_bias"],
                        "fcim_porsi_angry_baseline": ma["fcim"]["porsi_bias"], "mbaz_porsi_happy_baseline": ma["mbaz"]["porsi_bias"],
                        **{f"recall_{c}": mk["rata"][f"recall_{c}"] for c in KELAS3}, **{f"recall_{c}_baseline": ma["rata"][f"recall_{c}"] for c in KELAS3},
                        "macro_f1": float(f1_score(y[k["eval"]], p3[k["eval"]].argmax(1), average="macro")),
                        "auc_ovr": float(roc_auc_score(y[k["eval"]], p3[k["eval"]], multi_class="ovr"))})
    H = pd.DataFrame(hasil_k)
    # sekunder deskriptif untuk kondisi tetap: confusion per penutur + skor stress produksi (7 kelas)
    sek = []
    for n in ("a_baseline", "b_oracle", "e2_tanda_terbalik", "f_kontrol_non_f0"):
        kk = next(k for k in K if k["kondisi"] == n)
        _, P7 = p3_dari(terapkan(X, utt, df, kk))
        stress = np.array([stress_from_probs(dict(zip(labels, row))) for row in P7])
        yhat = prob_k[(n, -1)].argmax(1)
        for p in PENUTUR:
            m = (df.penutur == p).to_numpy()
            for i, c in enumerate(KELAS3):
                mm = m & (df["y3"].to_numpy() == i)
                sek.append({"kondisi": n, "penutur": p, "label": c, **{f"pred_{c2}": int((yhat[mm] == j).sum()) for j, c2 in enumerate(KELAS3)},
                            "stress_rata": float(stress[mm].mean())})
    tulis(KELUARAN_INFERENSI[0], pd.DataFrame(sek))
    # bootstrap klaster nomor kalimat, stratifikasi emosi, untuk kondisi tetap b, e2, f
    rngb = np.random.default_rng(20261206)
    kal = df["kalimat_no"].to_numpy()
    per_emosi = {c: np.unique(kal[df.label == c]) for c in KELAS3}
    boot = {n: [] for n in ("b_oracle", "e2_tanda_terbalik", "f_kontrol_non_f0")}
    for _ in range(1000):
        cnt = pd.Series(np.concatenate([rngb.choice(v, len(v), replace=True) for v in per_emosi.values()])).value_counts()
        wb = pd.Series(kal).map(cnt).fillna(0).to_numpy()
        ba_a = metrik(df, base, np.ones(len(df), bool), wb)["rata"]["ba"]
        for n in boot:
            boot[n].append(metrik(df, prob_k[(n, -1)], np.ones(len(df), bool), wb)["rata"]["ba"] - ba_a)
    ci = {n: np.percentile(v, [2.5, 97.5]).tolist() for n, v in boot.items()}
    # kriteria (angka dari protokol)
    Kr = PROT["kriteria"]
    b = H[H.kondisi == "b_oracle"].iloc[0]
    K_oracle = {"ba": b["manfaat"] >= Kr["K_oracle"]["ba_naik_min"],
                "fcim_bias": b["fcim_porsi_angry_baseline"] - b["fcim_porsi_angry"] >= Kr["K_oracle"]["porsi_bias_turun_min"],
                "mbaz_bias": b["mbaz_porsi_happy_baseline"] - b["mbaz_porsi_happy"] >= Kr["K_oracle"]["porsi_bias_turun_min"],
                **{f"{p}_tidak_turun": b[f"{p}_ba"] >= b[f"{p}_ba_baseline"] - Kr["K_oracle"]["penutur_lain_turun_maks"] for p in Kr["K_oracle"]["penutur_lain"]}}
    m_e1 = H[H.kondisi == "e1_plasebo_acak"]["manfaat"].mean()
    m_f = H[H.kondisi == "f_kontrol_non_f0"]["manfaat"].iloc[0]
    K_plasebo = {"vs_e1": b["manfaat"] > Kr["K_plasebo"]["kelipatan"] * m_e1, "vs_f": b["manfaat"] > Kr["K_plasebo"]["kelipatan"] * m_f}
    c10 = H[H.kondisi == "c_kalibrasi_campuran_N10"]
    K_realistis = {"porsi_manfaat": bool(c10["manfaat_oracle_subset"].mean() > 0 and
                                         c10["manfaat"].mean() / c10["manfaat_oracle_subset"].mean() >= Kr["K_realistis"]["porsi_manfaat_oracle_min"])}
    K_satu = {}
    for c in KELAS3:
        d = H[H.kondisi == f"d_kalibrasi_{c}_N10"]
        K_satu[f"{c}_ba"] = d["ba"].mean() >= d["ba_baseline_subset"].mean() - Kr["K_satu_emosi"]["ba_turun_maks"]
        K_satu[f"{c}_recall"] = all(d[f"recall_{k}_baseline"].mean() - d[f"recall_{k}"].mean() <= Kr["K_satu_emosi"]["recall_kelas_turun_maks"] for k in KELAS3)
    lol = {"G_integritas": G_integritas, "K_oracle": all(K_oracle.values()), "K_plasebo": all(K_plasebo.values()),
           "K_realistis": all(K_realistis.values()), "K_satu_emosi": all(K_satu.values())}
    if not lol["G_integritas"]:
        verdict = "berhenti"
    elif not (lol["K_oracle"] and lol["K_plasebo"]):
        verdict = "hentikan_hipotesis"
    elif lol["K_realistis"] and lol["K_satu_emosi"]:
        verdict = "GO_ke_rancangan_training"
    else:
        verdict = "riset_saja"
    tulis(KELUARAN_INFERENSI[1], H)
    tulis(KELUARAN_INFERENSI[2], {"verdict": verdict, "lolos": lol, "K_oracle": K_oracle, "K_plasebo": K_plasebo,
                                      "manfaat_e1_rata": m_e1, "manfaat_f": m_f, "K_realistis": K_realistis, "K_satu_emosi": K_satu,
                                      "ci95_bootstrap_klaster_kalimat": ci, "catatan": "evaluasi subset 3 kelas dari model 7 kelas; INESCO; bukan akurasi pengguna nyata",
                                      "sha256_protokol": SHA_PROT, "sha256_skrip": SHA_SKRIP,              # N3: SHA terverifikasi gerbang
                                      "sha256_input": {n: hashlib.sha256(b).hexdigest() for n, b in data_input.items()},
                                      "praujian": "run/praujian_terkunci/praujian_e3d1.json", "versi_lingkungan": versi_lingkungan(),
                                      "git": info_git()})
    print(verdict, json.dumps(lol))


if __name__ == "__main__":
    {"fitur": bagian_fitur, "praujian": bagian_praujian, "inferensi": bagian_inferensi}[arg.bagian]()
