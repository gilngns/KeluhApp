"""Uji blocker B-P4-1 (git dapat dibutakan) dan B-P4-2 (pembayangan joblib/sklearn) dari AUDIT_INDEPENDEN_E3D1_PUTARAN_4.md.
TANPA memuat model asli, tanpa inferensi.

Sandbox = `git clone` BARU dari repo utama (core.autocrlf=true) di folder temp, ditambah versi kerja e3d1.py, protokol, dan
.gitattributes yang di-commit di sandbox. Penguncian hanya disimulasikan di sandbox.

Semua jalur inferensi dijalankan lewat DRIVER (proses Python nyata, `python -I`): driver memuat e3d1.py, menjalankan
gerbang 0-6 dan GERBANG 7 (muat_pustaka_ml) apa adanya, lalu mengganti HANYA objek joblib yang DIKEMBALIKAN GERBANG 7
dengan proksi yang mencatat SHA byte model lalu berhenti. Jadi model asli tidak pernah di-unpickle, bahkan bila sebuah
uji negatif tak terduga lolos. Praujian (tidak pernah memuat model) dijalankan langsung sebagai skrip.

Dari folder backend repo (venv lab):
    python -I data/eksperimen/ser_inesco/e3d_rencana/uji_blocker_p4/uji_blocker_p4_e3d1.py
"""
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
B = Path.cwd().resolve()
assert (B / "app" / "features.py").exists(), "jalankan dari folder backend"
REPO = B.parent
REL = "backend/data/eksperimen/ser_inesco/e3d_rencana"
E = REPO / REL
PY = sys.executable
OUT = Path(__file__).resolve().parent / "hasil_uji_blocker_p4.json"
H = lambda b: hashlib.sha256(b).hexdigest()
sha = lambda p: H(Path(p).read_bytes())
TMP = Path(tempfile.mkdtemp(prefix="e3d1_uji_p4_")).resolve()
ENV0 = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GIT_", "PYTHON"))}
PROT = json.loads((E / "protokol_e3d1.json").read_bytes())
PIN = {n: v["sha256"] for n, v in PROT["input_terpatok"].items() if isinstance(v, dict)}
PIN_S = PROT["skrip_terpatok"]["sha256"]
R = {"dijalankan": time.strftime("%Y-%m-%d %H:%M:%S"), "kasus": []}
t0 = time.time()
ABAI = ("backend/data/inesco/", "backend/data/fitur_cache.npz")
INPUT_ABAI = ("backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz")


def bukti_lama():
    d = {}
    for p in sorted(E.rglob("*")):
        rel = p.relative_to(E).as_posix()
        if not p.is_file() or "__pycache__" in p.parts or rel in ("e3d1.py", "protokol_e3d1.json", "PERBAIKAN_BLOCKER_E3D1_PUTARAN_4.md") \
                or rel.startswith(("uji_blocker_p4/", "run/praujian_U_v5/", "run/praujian_terkunci/")):
            continue
        d[rel] = sha(p)
    for rel in ("backend/models/emotion.joblib", *INPUT_ABAI):
        d[rel] = sha(REPO / rel)
    return d


SNAP0 = bukti_lama()


def catat(blok, nama, harap, hasil, benar):
    R["kasus"].append({"blok": blok, "kasus": nama, "harap": harap, "hasil": hasil, "benar": bool(benar)})
    print(("OK " if benar else "XX ") + f"[{blok}] {nama} :: {str(hasil)[:190]}", flush=True)


def g(d, *a, cek=True):
    r = subprocess.run(["git", "-C", str(d), "-c", "user.name=uji-p4", "-c", "user.email=uji-p4@sandbox.lokal", *a],
                       capture_output=True, env=ENV0)
    if cek and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr.decode(errors='replace')}")
    return r


def hapus(d):
    shutil.rmtree(d, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))


DRIVER = TMP / "driver_p4.py"
DRIVER.write_text(r'''
import hashlib, importlib.util, sys, types
sys.dont_write_bytecode = True
skrip, opsi = sys.argv[1], sys.argv[2:]
sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
spec = importlib.util.spec_from_file_location("e3d1_driver", skrip)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
if "--sys-path" in opsi:
    sys.path.insert(0, opsi[opsi.index("--sys-path") + 1])
if "--palsu" in opsi:
    jenis = opsi[opsi.index("--palsu") + 1]
    if jenis == "joblib-kosong":
        f = types.ModuleType("joblib"); f.load = lambda b: print("PALSU_LOAD"); sys.modules["joblib"] = f
    elif jenis == "joblib-spec":
        sp = importlib.util.find_spec("joblib")
        f = types.ModuleType("joblib"); f.__file__ = sp.origin; f.__spec__ = sp; f.load = lambda b: print("PALSU_LOAD")
        sys.modules["joblib"] = f
    elif jenis == "sklearn-metrics-spec":
        sp = importlib.util.find_spec("sklearn.metrics")
        f = types.ModuleType("sklearn.metrics"); f.__file__ = sp.origin; f.__spec__ = sp
        f.f1_score = f.roc_auc_score = lambda *a, **k: 0.0
        sys.modules["sklearn.metrics"] = f
        sys.modules["sklearn"].metrics = f
if "--uji-termuat" in opsi:
    j, f1, auc, st = m.muat_pustaka_ml()
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.neural_network import MLPClassifier
    def coba(label, pipe):
        try:
            m.periksa_modul_termuat(pipe); print(label, "LOLOS", flush=True)
        except SystemExit as e:
            print(label, "DITOLAK", str(e)[:140], flush=True)
    coba("TERMUAT_ASLI", Pipeline([("s", StandardScaler()), ("m", MLPClassifier())]))
    luar = opsi[opsi.index("--uji-termuat") + 1]
    sp = importlib.util.spec_from_file_location("modul_luar_uji", luar)
    mod = importlib.util.module_from_spec(sp); sys.modules["modul_luar_uji"] = mod; sp.loader.exec_module(mod)
    coba("TERMUAT_KELAS_LUAR", Pipeline([("s", StandardScaler()), ("x", mod.Langkah())]))
    sys.modules.pop("modul_luar_uji", None)
    sp = importlib.util.spec_from_file_location("modul_backend_uji", str(m.BACKEND / "modul_backend_uji.py"))
    mod2 = importlib.util.module_from_spec(sp); sys.modules["modul_backend_uji"] = mod2; sp.loader.exec_module(mod2)
    coba("TERMUAT_MODUL_BACKEND", Pipeline([("s", StandardScaler()), ("m", MLPClassifier())]))
    raise SystemExit("DRIVER: uji termuat selesai")
asli = m.muat_pustaka_ml
class Proksi:
    def load(self, f):
        print("DRIVER_LOAD", hashlib.sha256(f.getvalue()).hexdigest(), flush=True)
        raise SystemExit("DRIVER: berhenti sebelum unpickle (model tidak dimuat)")
def bungkus():
    j, f1, auc, st = asli()
    print("DRIVER_G7_LOLOS", j.__file__, flush=True)
    return Proksi(), f1, auc, st
m.muat_pustaka_ml = bungkus
m.bagian_inferensi()
''', encoding="utf-8")


def driver(d, *opsi, env=None, flag=("-I",)):
    r = subprocess.run([PY, *flag, "-W", "ignore", str(DRIVER), str(d / REL / "e3d1.py"), *opsi], cwd=d / "backend",
                       capture_output=True, env=env or ENV0)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    ambil = lambda k: next((l.split(maxsplit=1)[1] for l in t if l.startswith(k + " ")), None)
    return {"rc": r.returncode, "akhir": t[-1][:200] if t else "", "g7": ambil("DRIVER_G7_LOLOS"), "load": ambil("DRIVER_LOAD"),
            "teks": t}


def skrip(d, *args, opt=()):
    r = subprocess.run([PY, "-I", *opt, "-W", "ignore", str(d / REL / "e3d1.py"), *args], cwd=d / "backend",
                       capture_output=True, env=ENV0)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    return {"rc": r.returncode, "akhir": t[-1][:200] if t else ""}


def tolak(blok, nama, r, awalan):
    catat(blok, nama, awalan, r["akhir"], r["rc"] != 0 and r["akhir"].startswith(awalan) and r.get("load") is None
          and not any("PALSU_LOAD" in l for l in r.get("teks", [])))


def lolos(blok, nama, r):
    sah = r["g7"] is not None and "site-packages" in r["g7"] and r["load"] == PIN["model"]
    catat(blok, nama, "G0-G7 lolos, load = pin", f"g7={r['g7']} load={str(r['load'])[:16]} :: {r['akhir'][:60]}", sah)


def isi_abaikan(d):
    for rel in INPUT_ABAI:
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, d / rel)


def klon(src, nama):
    d = TMP / nama
    g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(src), str(d))
    isi_abaikan(d)
    return d


def commit(d, pesan, *rel):
    g(d, "add", "-f", *rel)
    g(d, "commit", "-qm", pesan)


STATUS = "dikunci 2026-12-03 (SIMULASI UJI P4); ambang GO/NO-GO tidak diubah"


def kunci(d):
    p = d / REL / "protokol_e3d1.json"
    b = p.read_bytes()
    a = json.dumps(json.loads(b)["status"], ensure_ascii=False).encode()
    assert b.count(a) == 1
    p.write_bytes(b.replace(a, json.dumps(STATUS, ensure_ascii=False).encode()))


def ubah_skrip(p):
    b = p.read_bytes()
    i = b.index(b"# ------------------------------------------------ data dasar")
    p.write_bytes(b[:i + 3] + b"=" + b[i + 4:])


v345 = lambda d: {p.relative_to(d / REL).as_posix(): H(p.read_bytes().replace(b"\r\n", b"\n"))
                  for f in ("praujian_U_v3", "praujian_U_v4") for p in sorted((d / REL / "run" / f).iterdir())}
PJ = lambda d: d / REL / "run/praujian_terkunci/praujian_e3d1.json"
TERKUNCI_FILES = [f"{REL}/run/praujian_terkunci/{f}" for f in
                  ("praujian_e3d1.json", "praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv")]

# ================= repo utama: uji langsung yang aman (protokol belum dikunci) =================
tolak("UTAMA", "tanpa --konfirmasi-inferensi", skrip(REPO, "--bagian", "inferensi"), "GERBANG 1")
tolak("UTAMA", "--konfirmasi-inferensi, protokol belum dikunci", skrip(REPO, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 2")
tolak("UTAMA", "-O", skrip(REPO, "--bagian", "praujian", opt=("-O",)), "DITOLAK: e3d1.py tidak boleh")
tolak("UTAMA", "--bagian fitur (berkas fitur ada)", skrip(REPO, "--bagian", "fitur"), "FITUR DITOLAK")

# ================= sandbox dasar: clone + kandidat P4 + alur kunci =================
D = TMP / "dasar"
g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(REPO), str(D))
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", ".gitattributes"):
    shutil.copyfile(REPO / rel, D / rel)
commit(D, "kandidat perbaikan P4", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", ".gitattributes")
isi_abaikan(D)
V34 = v345(D)
r = skrip(D, "--bagian", "praujian")
pu5 = json.loads((D / REL / "run/praujian_U_v5/praujian_e3d1.json").read_bytes())
catat("ALUR", "1 praujian pra-kunci -> praujian_U_v5, lulus, semua cek, pin skrip", "lulus", f"{r['akhir'][:30]} cek={sum(map(bool, pu5['cek'].values()))}/{len(pu5['cek'])}",
      r["rc"] == 0 and pu5["lulus"] is True and all(pu5["cek"].values()) and pu5["tahap"] == "pra_kunci"
      and pu5["sha256_skrip"] == PIN_S and pu5["sha256_input"] == PIN and pu5["git"]["head"])
R["struktur_gerbang_v5_sandbox"] = pu5.get("struktur_gerbang")
commit(D, "praujian pra-kunci v5", f"{REL}/run/praujian_U_v5")
kunci(D)
tolak("ALUR", "2a dikunci, belum commit: praujian", skrip(D, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK")
tolak("ALUR", "2b dikunci, belum commit: inferensi (driver)", driver(D), "GERBANG 3")
commit(D, "kunci", f"{REL}/protokol_e3d1.json")
tolak("ALUR", "3 belum ada praujian terkunci", driver(D), "GERBANG 5 DITOLAK: praujian pasca-kunci tidak ada")
r = skrip(D, "--bagian", "praujian")
pk = json.loads(PJ(D).read_bytes())
catat("ALUR", "4 praujian pasca-kunci lulus, HEAD = commit kunci dicatat", "lulus", r["akhir"][:40],
      r["rc"] == 0 and pk["lulus"] is True and pk["tahap"] == "pasca_kunci"
      and pk["git"]["head"] == g(D, "rev-parse", "HEAD").stdout.decode().strip())
tolak("ALUR", "5 praujian terkunci belum di-commit", driver(D), "GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit")
commit(D, "bukti praujian terkunci", f"{REL}/run/praujian_terkunci")
lolos("ALUR", "6 KONTROL POSITIF: repo + artefak benar -> G0-G7 lolos (joblib asli dari site-packages), byte model = pin", driver(D))
catat("ALUR", "7 v3/v4 tidak berubah (isi) setelah alur", "sama", "", v345(D) == V34)
SIAP = D
F = klon(SIAP, "klon_segar")
lolos("ALUR", "8 clone segar dari repo terkunci (autocrlf=true): praujian terkunci byte utuh (-text) -> lolos", driver(F))
hapus(F)

# ================= B-P4-1: git tidak bisa dibutakan =================
d = klon(SIAP, "p1_assume_skrip")
ubah_skrip(d / REL / "e3d1.py")
g(d, "update-index", "--assume-unchanged", f"{REL}/e3d1.py")
st = g(d, "status", "--porcelain", "--", f"{REL}/e3d1.py").stdout.decode().strip()
r = driver(d)
tolak("BP41", f"1 skrip 1 byte + assume-unchanged (git status='{st}')", r, "GERBANG 3 DITOLAK: e3d1.py berbeda dari blob")
hapus(d)
d = klon(SIAP, "p1_skipwt")
ubah_skrip(d / REL / "e3d1.py")
g(d, "update-index", "--skip-worktree", f"{REL}/e3d1.py")
tolak("BP41", "1b skrip 1 byte + skip-worktree", driver(d), "GERBANG 3 DITOLAK: e3d1.py berbeda dari blob")
hapus(d)
d = klon(SIAP, "p2_assume_prot")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(b"SIMULASI UJI P4", b"SIMULASI UJI P5"))
g(d, "update-index", "--assume-unchanged", f"{REL}/protokol_e3d1.json")
st = g(d, "status", "--porcelain", "--", f"{REL}/protokol_e3d1.json").stdout.decode().strip()
tolak("BP41", f"2 protokol 1 byte + assume-unchanged (git status='{st}')", driver(d), "GERBANG 3 DITOLAK: protokol_e3d1.json berbeda dari blob")
hapus(d)
d = klon(SIAP, "p2_biasa")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(b'"rng": {', b'"rng":  {'))
tolak("BP41", "2b protokol berubah, belum di-commit (tanpa flag)", driver(d), "GERBANG 3 DITOLAK: protokol_e3d1.json berbeda dari blob")
g(d, "add", "-f", f"{REL}/protokol_e3d1.json")
tolak("BP41", "2c protokol berubah, di-stage tapi belum commit", driver(d), "GERBANG 3 DITOLAK: protokol_e3d1.json berbeda dari blob")
hapus(d)
# 3: skrip + pin protokol diubah bersama, disembunyikan assume-unchanged (skenario bypass audit P4)
d = klon(SIAP, "p3_skrip_pin_assume")
ubah_skrip(d / REL / "e3d1.py")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(PIN_S.encode(), sha(d / REL / "e3d1.py").encode()))
g(d, "update-index", "--assume-unchanged", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TERKUNCI_FILES)
shutil.rmtree(d / REL / "run/praujian_terkunci")
st = [l for l in g(d, "status", "--porcelain").stdout.decode().splitlines()]
tolak("BP41", f"3a skrip+pin diubah + assume-unchanged: praujian pasca-kunci dibuat ulang (git status={st})",
      skrip(d, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK")
tolak("BP41", "3b ... inferensi", driver(d), "GERBANG 3 DITOLAK")
hapus(d)
d = klon(SIAP, "p3_skrip_pin_commit")
ubah_skrip(d / REL / "e3d1.py")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(PIN_S.encode(), sha(d / REL / "e3d1.py").encode()))
commit(d, "ubah skrip + pin di protokol terkunci", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json")
r1 = driver(d)
g(d, "rm", "-rq", f"{REL}/run/praujian_terkunci"); g(d, "commit", "-qm", "lepas praujian")
skrip(d, "--bagian", "praujian"); commit(d, "praujian ulang", f"{REL}/run/praujian_terkunci")
r2 = driver(d)
n = len(g(d, "log", "--oneline", "--", f"{REL}/protokol_e3d1.json").stdout.decode().splitlines())
n0 = len(g(SIAP, "log", "--oneline", "--", f"{REL}/protokol_e3d1.json").stdout.decode().splitlines())
catat("BP41", "3c BATAS (by design): skrip+pin diubah DAN di-commit -> praujian lama ditolak; setelah praujian ulang lolos, "
      "tetapi terlihat sebagai commit tambahan pada protokol terkunci", "terlihat di git",
      f"{r1['akhir'][:50]} | {r2['akhir'][:30]} | commit protokol {n0}->{n}",
      r1["akhir"].startswith("GERBANG 5") and r2["load"] == PIN["model"] and n == n0 + 1)
hapus(d)
# 4: variabel GIT_* diarahkan ke repo lain yang konsisten dengan berkas palsu
L = klon(SIAP, "p4_repo_lain")
ubah_skrip(L / REL / "e3d1.py")
p = L / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(PIN_S.encode(), sha(L / REL / "e3d1.py").encode()))
commit(L, "repo lain: skrip+pin", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json")
g(L, "rm", "-rq", f"{REL}/run/praujian_terkunci"); g(L, "commit", "-qm", "lepas")
skrip(L, "--bagian", "praujian"); commit(L, "praujian repo lain", f"{REL}/run/praujian_terkunci")
lolos("BP41", "4-kontrol repo lain konsisten dengan dirinya sendiri (lolos di repo itu)", driver(L))
d = klon(SIAP, "p4_target")
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TERKUNCI_FILES):
    shutil.copyfile(L / rel, d / rel)
env = dict(ENV0, GIT_DIR=str(L / ".git"), GIT_WORK_TREE=str(L), GIT_INDEX_FILE=str(L / ".git/index"),
           GIT_OBJECT_DIRECTORY=str(L / ".git/objects"), GIT_CEILING_DIRECTORIES=str(TMP))
naif = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", f"{REL}/e3d1.py"], cwd=d, env=env).returncode
tolak("BP41", f"4 GIT_DIR/GIT_WORK_TREE/GIT_INDEX_FILE/GIT_OBJECT_DIRECTORY -> repo lain (git diff naif dengan env itu: rc={naif})",
      driver(d, env=env), "GERBANG 3 DITOLAK")
hapus(d)
# 5: git replace (objek pengganti)
d = klon(SIAP, "p5_replace")
lama_oid = g(d, "rev-parse", f"HEAD:{REL}/e3d1.py").stdout.decode().strip()
ubah_skrip(d / REL / "e3d1.py")
baru_oid = g(d, "hash-object", "-w", f"{REL}/e3d1.py").stdout.decode().strip()
g(d, "replace", lama_oid, baru_oid)
naif = g(d, "cat-file", "blob", f"HEAD:{REL}/e3d1.py").stdout == (d / REL / "e3d1.py").read_bytes()
tolak("BP41", f"5 git replace blob skrip -> blob palsu (cat-file naif tertipu: {naif})", driver(d), "GERBANG 3 DITOLAK")
hapus(d)
# 6: .git dialihkan (berkas gitdir) ke repo lain
d = klon(SIAP, "p6_gitdir")
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TERKUNCI_FILES):
    shutil.copyfile(L / rel, d / rel)
shutil.move(str(d / ".git"), str(TMP / "p6_gitdir_asli"))
(d / ".git").write_text(f"gitdir: {(L / '.git').as_posix()}\n", encoding="utf-8")
tolak("BP41", "6 .git diganti berkas 'gitdir:' yang menunjuk repo lain", driver(d), "GERBANG 3 DITOLAK: direktori .git dialihkan")
hapus(d); hapus(TMP / "p6_gitdir_asli"); hapus(L)
# 7: praujian terkunci diubah + assume-unchanged
d = klon(SIAP, "p7_praujian_assume")
PJ(d).write_bytes(PJ(d).read_bytes().replace(b'"lulus": true', b'"lulus":  true'))
g(d, "update-index", "--assume-unchanged", TERKUNCI_FILES[0])
tolak("BP41", "7 praujian terkunci 1 byte + assume-unchanged", driver(d), "GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit")
hapus(d)
# regresi B1-B3
d = klon(SIAP, "r_skrip_commit")
ubah_skrip(d / REL / "e3d1.py"); commit(d, "ubah skrip", f"{REL}/e3d1.py")
tolak("REG", "skrip 1 byte di-commit (pin tidak diubah)", driver(d), "GERBANG 4 DITOLAK: SHA skrip yang berjalan")
hapus(d)
d = klon(SIAP, "r_fitur")
b = bytearray((d / REL / "run/fitur_inesco_em1.npz").read_bytes()); b[300000] ^= 1
(d / REL / "run/fitur_inesco_em1.npz").write_bytes(bytes(b))
tolak("REG", "fitur 1 byte berubah", driver(d), "GERBANG 6 DITOLAK: SHA fitur_inesco aktual")
b = bytearray((d / "backend/data/inesco/manifest.csv").read_bytes()); b[700] ^= 1
shutil.copyfile(SIAP / REL / "run/fitur_inesco_em1.npz", d / REL / "run/fitur_inesco_em1.npz")
(d / "backend/data/inesco/manifest.csv").write_bytes(bytes(b))
tolak("REG", "manifest 1 byte berubah", driver(d), "GERBANG 6 DITOLAK: SHA manifest aktual")
hapus(d)
d = klon(SIAP, "r_v5")
shutil.copyfile(d / REL / "run/praujian_U_v5/praujian_e3d1.json", PJ(d)); commit(d, "v5 ke terkunci", f"{REL}/run/praujian_terkunci")
tolak("REG", "isi praujian_U_v5 (pra-kunci) disalin ke praujian_terkunci (ter-commit)", driver(d), "GERBANG 5 DITOLAK")
hapus(d)

# ================= B-P4-2: pembayangan pustaka =================
d = klon(SIAP, "q1_joblib_py")
(d / "backend/joblib.py").write_text("print('PALSU_DIIMPOR')\ndef load(f):\n    print('PALSU_LOAD')\n", encoding="utf-8")
tolak("BP42", "1 berkas backend/joblib.py", driver(d), "GERBANG 7 DITOLAK")
(d / "backend/joblib.py").unlink()
(d / "backend/sklearn").mkdir(); (d / "backend/sklearn/__init__.py").write_text("print('PALSU_DIIMPOR')\n", encoding="utf-8")
(d / "backend/sklearn/metrics.py").write_text("def f1_score(*a, **k): return 0.0\ndef roc_auc_score(*a, **k): return 0.0\n", encoding="utf-8")
tolak("BP42", "2 folder backend/sklearn/", driver(d), "GERBANG 7 DITOLAK")
shutil.rmtree(d / "backend/sklearn")
(d / "backend/threadpoolctl.py").write_text("print('PALSU_DIIMPOR')\n", encoding="utf-8")
tolak("BP42", "2b berkas backend/threadpoolctl.py (dependensi sklearn)", driver(d), "GERBANG 7 DITOLAK")
(d / "backend/threadpoolctl.py").unlink()
r = driver(d, "--palsu", "joblib-kosong")
tolak("BP42", "3a modul tiruan joblib (tanpa __file__) sudah ada di sys.modules", r, "GERBANG 7 DITOLAK: modul joblib tanpa __file__")
r = driver(d, "--palsu", "joblib-spec")
tolak("BP42", "3b modul tiruan joblib di sys.modules dengan __file__ & __spec__ ASLI disalin", r, "GERBANG 7 DITOLAK: joblib.load tidak berasal")
(d / "backend/vendor_scipy").mkdir(); (d / "backend/vendor_scipy/scipy").mkdir()
(d / "backend/vendor_scipy/scipy/__init__.py").write_text("print('PALSU_DIIMPOR', flush=True)" + chr(10), encoding="utf-8")
r = driver(d, "--sys-path", str(d / "backend/vendor_scipy"))
catat("BP42", "3d scipy palsu di entri sys.path lain (dependensi app/sklearn) -> diabaikan, scipy asli", "asli",
      f"g7={r['g7']} palsu={any('PALSU' in l for l in r['teks'])}",
      r["g7"] and r["load"] == PIN["model"] and not any("PALSU" in l for l in r["teks"]))
shutil.rmtree(d / "backend/vendor_scipy")
r = driver(d, "--palsu", "sklearn-metrics-spec")
tolak("BP42", "3c modul tiruan sklearn.metrics (spec asli disalin) di sys.modules", r, "GERBANG 7 DITOLAK: f1_score tidak berasal")
luar = TMP / "jalur_palsu"; luar.mkdir()
(luar / "joblib.py").write_text("print('PALSU_DIIMPOR', flush=True)\ndef load(f):\n    print('PALSU_LOAD')\n", encoding="utf-8")
(luar / "sklearn").mkdir(); (luar / "sklearn/__init__.py").write_text("print('PALSU_DIIMPOR', flush=True)\n", encoding="utf-8")
r = driver(d, "--sys-path", str(luar))
catat("BP42", "4a sys.path[0] = folder di luar backend berisi joblib.py & sklearn/ palsu -> diabaikan, pustaka asli dipakai",
      "asli, palsu tak diimpor", f"g7={r['g7']} palsu={any('PALSU' in l for l in r['teks'])}",
      r["g7"] and "site-packages" in r["g7"] and r["load"] == PIN["model"] and not any("PALSU" in l for l in r["teks"]))
(d / "backend/vendor").mkdir(); shutil.copyfile(luar / "joblib.py", d / "backend/vendor/joblib.py")
r = driver(d, "--sys-path", str(d / "backend/vendor"))
catat("BP42", "4b sys.path[0] = backend/vendor/ (subfolder backend) berisi joblib.py -> diabaikan", "asli",
      f"g7={r['g7']}", r["g7"] and "site-packages" in r["g7"] and r["load"] == PIN["model"] and not any("PALSU" in l for l in r["teks"]))
shutil.rmtree(d / "backend/vendor")
env = dict(ENV0, PYTHONPATH=str(luar))
r = driver(d, env=env, flag=())
catat("BP42", "4c PYTHONPATH -> folder palsu, python TANPA -I -> diabaikan", "asli",
      f"g7={r['g7']}", r["g7"] and "site-packages" in r["g7"] and r["load"] == PIN["model"] and not any("PALSU" in l for l in r["teks"]))
lolos("BP42", "5 KONTROL POSITIF: pustaka asli dari site-packages", driver(d))
(TMP / "modul_luar_uji.py").write_text("class Langkah:\n    pass\n", encoding="utf-8")
(d / "backend/modul_backend_uji.py").write_text("X = 1\n", encoding="utf-8")
r = driver(d, "--uji-termuat", str(TMP / "modul_luar_uji.py"))
t = {l.split()[0]: l for l in r["teks"] if l.startswith("TERMUAT_")}
catat("BP42", "6a GERBANG 7b: pipeline sklearn asli -> lolos", "LOLOS", t.get("TERMUAT_ASLI"), "LOLOS" in t.get("TERMUAT_ASLI", ""))
catat("BP42", "6b GERBANG 7b: langkah pipeline dari modul di luar site-packages -> ditolak", "DITOLAK", t.get("TERMUAT_KELAS_LUAR"),
      "DITOLAK" in t.get("TERMUAT_KELAS_LUAR", ""))
catat("BP42", "6c GERBANG 7b: modul dimuat dari backend/ (selain skrip/app) -> ditolak", "DITOLAK", t.get("TERMUAT_MODUL_BACKEND"),
      "DITOLAK" in t.get("TERMUAT_MODUL_BACKEND", "") and "modul_backend_uji" in t.get("TERMUAT_MODUL_BACKEND", ""))
hapus(d)

# ================= akhir =================
catat("BUKTI", "v3/v4 di sandbox tidak berubah (isi)", "sama", "", v345(SIAP) == V34)
SNAP1 = bukti_lama()
catat("BUKTI", "repo utama: bukti lama (run/ termasuk praujian_U_v3/v4/v2/U, laporan .md, uji_* lama, audit_independen_p4, 3 input + model) tidak berubah",
      "SHA sama", f"{len(SNAP1)} berkas", SNAP0 == SNAP1)
R["bukti_lama_sha"] = SNAP1
R["pin"] = {"skrip_terpatok": PIN_S, **PIN}
R["jumlah"], R["benar"] = len(R["kasus"]), sum(k["benar"] for k in R["kasus"])
R["semua_benar"] = R["jumlah"] == R["benar"]
R["detik"] = round(time.time() - t0, 1)
R["model_asli_dimuat"] = False
OUT.write_bytes(json.dumps(R, indent=1, ensure_ascii=False).encode("utf-8"))
hapus(TMP)
print(f"\n{R['benar']}/{R['jumlah']} benar, {R['detik']} dtk -> {OUT.name}")
