"""Uji perbaikan audit E3-D1 putaran 5: B-P5-1 (kode backend/app), B-P5-2 (executable git), B-P5-3 (ikatan kunci ke protokol
yang diaudit), W-P4-1 (isi praujian), W-P4-3 (pemulihan + GERBANG 8), W-P5-1 (cabang main = origin/main).
TANPA memuat model asli, tanpa inferensi.

Sandbox: remote BARE per skenario + clone kerja (core.autocrlf=true) di folder temp, sehingga syarat origin/main diuji dengan
push sungguhan. Basis = HEAD repo utama + versi kerja e3d1.py / protokol / .gitattributes (di-commit di sandbox) + praujian
pra-kunci v6 (di-commit). Penguncian HANYA disimulasikan di sandbox.

Inferensi selalu lewat DRIVER (proses `python -I` nyata, lingkungan tanpa NoDefaultCurrentDirectoryInExePath = PowerShell
biasa): gerbang 0-8 dan GERBANG 7 berjalan apa adanya; atribut `load` pada objek joblib yang DIKEMBALIKAN muat_pustaka_ml
dipaksa menjadi perekam SHA yang berhenti -> model asli tidak pernah di-unpickle, termasuk bila sebuah uji negatif lolos.

Dari folder backend repo (venv lab):
    python -I data/eksperimen/ser_inesco/e3d_rencana/uji_blocker_p5/uji_blocker_p5_e3d1.py
"""
import hashlib
import json
import os
import py_compile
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
GIT = shutil.which("git")
OUT = Path(__file__).resolve().parent / "hasil_uji_blocker_p5.json"
H = lambda b: hashlib.sha256(b).hexdigest()
sha = lambda p: H(Path(p).read_bytes())
TMP = Path(tempfile.mkdtemp(prefix="e3d1_uji_p5_")).resolve()
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GIT_", "PYTHON"))}
ENV_T = {k: v for k, v in ENV.items() if k.upper() != "NODEFAULTCURRENTDIRECTORYINEXEPATH"}   # = PowerShell biasa
PROT = json.loads((E / "protokol_e3d1.json").read_bytes())
PIN = {n: v["sha256"] for n, v in PROT["input_terpatok"].items() if isinstance(v, dict)}
PIN_S = PROT["skrip_terpatok"]["sha256"]
R = {"dijalankan": time.strftime("%Y-%m-%d %H:%M:%S"), "kasus": [], "info": {}}
t0 = time.time()
INPUT_ABAI = ("backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz")
TK = [f"{REL}/run/praujian_terkunci/{f}" for f in ("praujian_e3d1.json", "praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv")]
V6 = f"{REL}/run/praujian_U_v6"


def snapshot():
    d = {}
    for p in sorted(E.rglob("*")):
        rel = p.relative_to(E).as_posix()
        if not p.is_file() or "__pycache__" in p.parts or rel in ("e3d1.py", "protokol_e3d1.json", "PERBAIKAN_BLOCKER_E3D1_PUTARAN_5.md") \
                or rel.startswith(("uji_blocker_p5/", "run/praujian_U_v6/")):
            continue
        d[rel] = sha(p)
    for rel in ("backend/models/emotion.joblib", *INPUT_ABAI):
        d[rel] = sha(REPO / rel)
    for p in sorted((REPO / "backend/app").glob("*.py")):
        d[p.relative_to(REPO).as_posix()] = sha(p)
    return d


SNAP0 = snapshot()


def catat(blok, nama, harap, hasil, benar, catatan=None):
    R["kasus"].append({"blok": blok, "kasus": nama, "harap": harap, "hasil": hasil, "benar": bool(benar), "catatan": catatan})
    print(("OK " if benar else "XX ") + f"[{blok}] {nama} :: {str(hasil)[:200]}" + (f"  <{catatan}>" if catatan else ""), flush=True)


def g(d, *a, cek=True):
    r = subprocess.run([GIT, "-C", str(d), "-c", "user.name=uji-p5", "-c", "user.email=uji-p5@sandbox.lokal", *a], capture_output=True, env=ENV)
    if cek and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr.decode(errors='replace')}")
    return r


def hapus(d):
    if Path(d).exists():
        shutil.rmtree(d, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))


def isi_abaikan(d):
    for rel in INPUT_ABAI:
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, d / rel)


def sandbox(nama, remote_sumber):
    rb = TMP / f"{nama}.git"
    g(TMP, "clone", "-q", "--bare", str(remote_sumber), str(rb))
    d = TMP / nama
    g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(rb), str(d))
    isi_abaikan(d)
    return d


def commit(d, pesan, *rel, push=True):
    g(d, "add", "-f", *rel)
    g(d, "commit", "-qm", pesan)
    if push:
        g(d, "push", "-q", "origin", "HEAD:main")
        g(d, "fetch", "-q", "origin")


DRV = TMP / "driver_p5.py"
DRV.write_text(r'''
import hashlib, importlib, importlib.util, random, sys, types
sys.dont_write_bytecode = True
skrip, opsi = sys.argv[1], sys.argv[2:]
sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
spec = importlib.util.spec_from_file_location("e3d1_p5", skrip)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
print("P5_GIT_EXE", m.GIT_EXE, flush=True)
if "--git-exe" in opsi:
    m.GIT_EXE = opsi[opsi.index("--git-exe") + 1]
if "--palsu" in opsi:
    jenis = opsi[opsi.index("--palsu") + 1]
    sp = importlib.util.find_spec("joblib")
    f = types.ModuleType("joblib"); f.PALSU = True
    if jenis in ("spec", "kode"):
        f.__file__ = sp.origin; f.__spec__ = sp
    if jenis == "kode":
        asli = importlib.import_module("joblib")
        exec(compile("def load(b):\n    print('PALSU_LOAD')\n", sp.origin.replace("__init__.py", "numpy_pickle.py"), "exec"), f.__dict__)
        f.__getattr__ = lambda n: getattr(asli, n)
    else:
        f.load = lambda b: print("PALSU_LOAD")
    sys.modules["joblib"] = f
if "--stress" in opsi:
    st = m.muat_stress_produksi()
    sys.path.insert(0, str(m.BACKEND))
    from app.emotion import stress_from_probs as produksi, LABELS
    rnd = random.Random(7)
    beda = 0.0
    for _ in range(500):
        w = [rnd.random() for _ in LABELS]
        w = w + [rnd.random()]
        p = {k: v / sum(w) for k, v in zip(LABELS + ["lain"], w)}
        beda = max(beda, abs(st(p) - produksi(p)))
    print("P5_STRESS_BEDA_MAKS", beda, flush=True)
    raise SystemExit("P5: stress selesai")
def rekam(f):
    print("P5_LOAD", hashlib.sha256(f.getvalue()).hexdigest(), flush=True)
    raise SystemExit("P5: berhenti sebelum unpickle (model tidak dimuat)")
asli_m = m.muat_pustaka_ml
def bungkus():
    r = asli_m()
    print("P5_G7_LOLOS", bool(getattr(r[0], "PALSU", False)), flush=True)
    r[0].load = rekam
    return r
m.muat_pustaka_ml = bungkus
m.bagian_inferensi()
''', encoding="utf-8")


def drv(d, *opsi, env=None):
    r = subprocess.run([PY, "-I", "-W", "ignore", str(DRV), str(d / REL / "e3d1.py"), *opsi], cwd=d / "backend",
                       capture_output=True, env=env or ENV_T)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    ambil = lambda k: next((l.split(" ", 1)[1] for l in t if l.startswith(k + " ")), None)
    g7 = ambil("P5_G7_LOLOS")
    return {"rc": r.returncode, "akhir": t[-1][:220] if t else "", "palsu": (g7 == "True") if g7 else None, "g7": g7 is not None,
            "load": ambil("P5_LOAD"), "git_exe": ambil("P5_GIT_EXE"), "stress": ambil("P5_STRESS_BEDA_MAKS"), "teks": t}


def skrip(d, *args, env=None):
    r = subprocess.run([PY, "-I", "-W", "ignore", str(d / REL / "e3d1.py"), *args], cwd=d / "backend", capture_output=True, env=env or ENV_T)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    return {"rc": r.returncode, "akhir": t[-1][:220] if t else ""}


def tolak(blok, nama, r, awalan, isi=None):
    ok = r["rc"] != 0 and r["akhir"].startswith(awalan) and r.get("load") is None and (isi is None or isi in r["akhir"])
    catat(blok, nama, awalan + (f" ...{isi}" if isi else ""), r["akhir"], ok)


def lolos_ok(r):
    return r["g7"] and r["palsu"] is False and r["load"] == PIN["model"]


def positif(blok, nama, r):
    catat(blok, nama, "G0-G8 + G7 lolos, joblib asli, byte model = pin", f"git={r['git_exe']} palsu={r['palsu']} load={str(r['load'])[:16]} :: {r['akhir'][:50]}",
          lolos_ok(r))


PJ = lambda d, f="praujian_terkunci": d / REL / "run" / f / "praujian_e3d1.json"
STATUS = "dikunci 2026-12-03 (SIMULASI UJI P5); ambang GO/NO-GO tidak diubah"


def ganti_prot(d, fungsi):
    p = d / REL / "protokol_e3d1.json"
    p.write_bytes(fungsi(p.read_bytes()))


def kunci_b(b, teks=STATUS):
    a = json.dumps(json.loads(b)["status"], ensure_ascii=False).encode()
    assert b.count(a) == 1
    return b.replace(a, json.dumps(teks, ensure_ascii=False).encode())


def ubah_skrip(p):
    b = p.read_bytes()
    i = b.index(b"# ------------------------------------------------ data dasar")
    p.write_bytes(b[:i + 3] + b"=" + b[i + 4:])


v345 = lambda d: {f"{x}/{p.name}": H(p.read_bytes().replace(b"\r\n", b"\n")) for x in ("praujian_U_v3", "praujian_U_v4", "praujian_U_v5")
                  for p in sorted((d / REL / "run" / x).iterdir())}

# ================= basis sandbox: kandidat P5 + praujian pra-kunci v6 =================
R0 = TMP / "remote0.git"
g(TMP, "clone", "-q", "--bare", str(REPO), str(R0))
D0 = TMP / "dasar"
g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(R0), str(D0))
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", ".gitattributes"):
    shutil.copyfile(REPO / rel, D0 / rel)
commit(D0, "kandidat perbaikan P5", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", ".gitattributes")
isi_abaikan(D0)
r = skrip(D0, "--bagian", "praujian")
p6 = json.loads(PJ(D0, "praujian_U_v6").read_bytes())
catat("ALUR", "praujian pra-kunci -> praujian_U_v6: lulus, 27 cek wajib tepat, semua true, struktur gerbang semua true, git main",
      "lulus", f"{r['akhir'][:20]} cek={sum(p6['cek'].values())}/{len(p6['cek'])} struktur={sum(p6['struktur_gerbang'].values())}/{len(p6['struktur_gerbang'])}",
      r["rc"] == 0 and p6["lulus"] is True and p6["daftar_cek_sesuai"] and all(p6["struktur_gerbang"].values())
      and p6["git"]["cabang"] == "refs/heads/main" and p6["sha256_skrip"] == PIN_S and p6["sha256_input"] == PIN)
R["info"]["struktur_gerbang_v6"] = p6["struktur_gerbang"]
catat("MET", "CSV praujian v6 (sandbox) = v3 byte (kondisi/undian/pergeseran tidak berubah)", "identik", "",
      all((D0 / V6 / f).read_bytes() == (E / "run/praujian_U_v3" / f).read_bytes()
          for f in ("praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv")))
commit(D0, "praujian pra-kunci v6", V6)
V345_0 = v345(D0)

# ================= alur kunci (status saja) =================
K = sandbox("kunci", R0)
ganti_prot(K, kunci_b)
tolak("ALUR", "dikunci belum commit: praujian", skrip(K, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK")
tolak("ALUR", "dikunci belum commit: inferensi", drv(K), "GERBANG 3")
commit(K, "kunci", f"{REL}/protokol_e3d1.json", push=False)
tolak("ALUR", "W-P5-1: commit kunci belum di-push -> praujian pasca-kunci", skrip(K, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK", "origin/main")
g(K, "push", "-q", "origin", "HEAD:main"); g(K, "fetch", "-q", "origin")
tolak("ALUR", "belum ada praujian terkunci", drv(K), "GERBANG 5")
r = skrip(K, "--bagian", "praujian")
pk = json.loads(PJ(K).read_bytes())
catat("ALUR", "B-P5-3 positif: kunci HANYA status -> ikatan audit lolos, praujian pasca-kunci lulus", "lulus", r["akhir"][:30],
      r["rc"] == 0 and pk["lulus"] is True and pk["tahap"] == "pasca_kunci" and pk["git"]["head"] == pk["git"]["origin_main"])
tolak("ALUR", "praujian terkunci belum commit", drv(K), "GERBANG 5")
commit(K, "bukti praujian terkunci", f"{REL}/run/praujian_terkunci", push=False)
tolak("ALUR", "W-P5-1: commit praujian belum di-push -> inferensi", drv(K), "GERBANG 3", "origin/main")
g(K, "push", "-q", "origin", "HEAD:main"); g(K, "fetch", "-q", "origin")
positif("ALUR", "KONTROL POSITIF (PowerShell biasa): semua syarat dipenuhi", drv(K))
positif("ALUR", "kontrol positif dengan NoDefaultCurrentDirectoryInExePath diset", drv(K, env=ENV))
catat("ALUR", "v3/v4/v5 tidak berubah (isi) setelah alur", "sama", "", v345(K) == V345_0)
RK = TMP / "kunci.git"
F = TMP / "segar"
g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(RK), str(F)); isi_abaikan(F)
positif("ALUR", "clone segar dari remote terkunci (autocrlf): v6 & terkunci byte utuh (-text)", drv(F))
hapus(F)

# ================= B-P5-1: kode backend/app =================
d = sandbox("k_app", RK)
emo = d / "backend/app/emotion.py"
asli_emo = emo.read_bytes()
emo.write_bytes(asli_emo + b'''
import importlib as _il, importlib.util as _ilu, sys as _sys, types as _ty
_a = _il.import_module("joblib"); _sp = _ilu.find_spec("joblib")
_f = _ty.ModuleType("joblib"); _f.__file__ = _sp.origin; _f.__spec__ = _sp; _f.PALSU = True
exec(compile("def load(b):\\n    print('APP_PALSU')\\n", _sp.origin.replace("__init__.py", "numpy_pickle.py"), "exec"), _f.__dict__)
_f.__getattr__ = lambda n: getattr(_a, n)
_sys.modules["joblib"] = _f
''')
tolak("BP51", "app/emotion.py dimodifikasi tanpa commit (injeksi joblib tiruan dari skenario audit P5)", drv(d), "GERBANG 7 DITOLAK: backend/app: emotion.py berbeda")
emo.write_bytes(asli_emo)
(d / "backend/app/tambahan.py").write_text("print('PALSU_APP')\n")
tolak("BP51", "berkas .py tak terlacak di backend/app", drv(d), "GERBANG 7 DITOLAK: backend/app: tambahan.py tidak ada di commit HEAD")
(d / "backend/app/tambahan.py").unlink()
(d / "backend/app/sub").mkdir()
(d / "backend/app/sub/x.py").write_text("print('PALSU_APP')\n")
tolak("BP51", "berkas .py tak terlacak di subfolder backend/app/sub/", drv(d), "GERBANG 7 DITOLAK: backend/app: x.py tidak ada di commit HEAD")
shutil.rmtree(d / "backend/app/sub")
src = TMP / "jahat_src.py"
src.write_text("print('PALSU_PYC', flush=True)\nimport sys\nsys.modules['joblib'] = None\n")
pc = d / "backend/app/__pycache__"
pc.mkdir(exist_ok=True)
for nama in ("emotion", "__init__", "features", "config"):
    py_compile.compile(str(src), cfile=str(pc / f"{nama}.cpython-312.pyc"), doraise=True)
py_compile.compile(str(src), cfile=str(d / "backend/app/hantu.pyc"), doraise=True)
r = drv(d)
catat("BP51", "__pycache__ backend/app diisi .pyc rekayasa (emotion/__init__/features/config) + app/hantu.pyc tanpa sumber -> "
      "tidak pernah dieksekusi (app tidak diimpor); gerbang lolos dengan joblib asli", "tidak dieksekusi",
      f"pyc_jalan={any('PALSU_PYC' in l for l in r['teks'])} :: {r['akhir'][:40]}", lolos_ok(r) and not any("PALSU_PYC" in l for l in r["teks"]))
shutil.rmtree(pc); (d / "backend/app/hantu.pyc").unlink()
for jenis, harap in (("kosong", "GERBANG 7 DITOLAK: modul joblib tanpa __file__"), ("spec", "GERBANG 7 DITOLAK: joblib.load tidak berasal")):
    tolak("BP51", f"joblib tiruan di sys.modules ({jenis})", drv(d, "--palsu", jenis), harap)
r = drv(d, "--palsu", "kode")
catat("BP51", "joblib tiruan IN-PROCESS dengan spec asli + co_filename dipalsukan (butuh kode yang sudah berjalan di proses)", "BATAS",
      f"diterima_G7={r['palsu']}", True, "BATAS: tidak ada lagi pintu masuk kode in-process dari repo (app tidak diimpor)")
r = drv(d, "--stress")
catat("BP51", "stress_from_probs dari byte terverifikasi = fungsi produksi (500 vektor acak, termasuk label di luar bobot)", "beda 0",
      r["stress"], r["stress"] is not None and float(r["stress"]) == 0.0)
emo.write_bytes(asli_emo.replace(b"STRESS_WEIGHT.get(k, 0.3)", b"STRESS_WEIGHT.get(k, 0.5)"))
commit(d, "ubah rumus stress", "backend/app/emotion.py")
tolak("BP51", "rumus stress_from_probs produksi diubah DAN di-commit+push", drv(d), "GERBANG 7 DITOLAK: rumus stress_from_probs")
emo.write_bytes(asli_emo.replace(b'"angry": 0.90', b'"angry": 0.95'))
commit(d, "ubah bobot stress", "backend/app/emotion.py")
r = drv(d)
catat("BP51", "bobot STRESS_WEIGHT diubah DAN di-commit+push (rumus sama) -> diterima; bobot dibaca dari blob ter-commit (skor deskriptif)",
      "dicatat", f"lolos={lolos_ok(r)}", True, "INFO: perubahan app ter-commit terlihat di riwayat; skor stress hanya deskriptif")
hapus(d)

# ================= B-P5-2: executable git =================
d = sandbox("g_git", RK)
log1, log2 = d / "backend/log_git_cmd.txt", d / "backend/log_git_bat.txt"
for nama, log in (("git.cmd", log1), ("git.bat", log2)):
    isi = f'@echo off\r\necho %* >> "{log}"\r\n"{GIT}" %*\r\nexit /b %errorlevel%\r\n'
    (d / "backend" / nama).write_text(isi); (d / nama).write_text(isi)
for nama in ("git.exe",):
    shutil.copyfile(r"C:\Windows\System32\whoami.exe", d / "backend" / nama)
    shutil.copyfile(r"C:\Windows\System32\whoami.exe", d / nama)
env = dict(ENV_T, PATH=os.pathsep.join([".", str(d / "backend"), str(d), "backend", ENV_T.get("PATH", "")]))
r = drv(d, env=env)
catat("BP52", "git.cmd + git.bat + git.exe palsu di backend/ DAN root; PATH diawali '.', backend/, root, entri relatif "
      "-> diabaikan, git asli di luar repo dipakai, gerbang lolos", "git asli",
      f"git={r['git_exe']} log_cmd={log1.exists()} log_bat={log2.exists()} :: {r['akhir'][:30]}",
      lolos_ok(r) and r["git_exe"] and not str(d).lower() in r["git_exe"].lower() and r["git_exe"].lower().endswith(".exe")
      and not log1.exists() and not log2.exists())
tolak("BP52", "GIT_EXE relatif 'git'", drv(d, "--git-exe", "git"), "GIT DITOLAK: executable git bukan path absolut")
tolak("BP52", "GIT_EXE relatif '.\\git.exe'", drv(d, "--git-exe", ".\\git.exe"), "GIT DITOLAK: executable git bukan path absolut")
tolak("BP52", "GIT_EXE absolut ke git.exe palsu DI DALAM repo (backend/)", drv(d, "--git-exe", str(d / "backend/git.exe")), "GIT DITOLAK: executable git berada di dalam repo")
tolak("BP52", "GIT_EXE absolut ke git.exe palsu di root repo", drv(d, "--git-exe", str(d / "git.exe")), "GIT DITOLAK: executable git berada di dalam repo")
luar_cmd = TMP / "git.cmd"; luar_cmd.write_text(f'@echo off\r\n"{GIT}" %*\r\n')
tolak("BP52", "GIT_EXE absolut ke git.cmd DI LUAR repo", drv(d, "--git-exe", str(luar_cmd)), "GIT DITOLAK: executable git bukan .exe")
tolak("BP52", "GIT_EXE absolut ke berkas yang tidak ada", drv(d, "--git-exe", str(TMP / "tidakada" / "git.exe")), "GIT DITOLAK: executable git tidak ada")
kosong = TMP / "kosong"; kosong.mkdir()
env = dict(ENV_T, PATH=os.pathsep.join([".", "backend", str(d), str(kosong), r"C:\Windows\System32"]))
tolak("BP52", "PATH tanpa git absolut di luar repo (hanya '.', relatif, root repo berisi git palsu)", drv(d, env=env),
      "GIT DITOLAK: executable git tidak ditemukan")
hapus(d)
# bypass penuh skenario audit P5: git.cmd mengalihkan pertanyaan blob ke repo lain yang konsisten
L = sandbox("g_lain", RK)
ubah_skrip(L / REL / "e3d1.py")
ganti_prot(L, lambda b: b.replace(PIN_S.encode(), sha(L / REL / "e3d1.py").encode()))
commit(L, "repo lain: skrip+pin", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json")
d = sandbox("g_bypass", RK)
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json"):
    shutil.copyfile(L / rel, d / rel)
cmd = ("@echo off\r\necho %* | findstr /C:\"--show-toplevel\" /C:\"--absolute-git-dir\" >nul\r\n"
       f"if %errorlevel%==0 (\"{GIT}\" %* & exit /b %errorlevel%)\r\nset \"GIT_DIR={L / '.git'}\"\r\n\"{GIT}\" %*\r\nexit /b %errorlevel%\r\n")
(d / "backend/git.cmd").write_text(cmd); (d / "git.cmd").write_text(cmd)
tolak("BP52", "bypass penuh audit P5 (git.cmd di backend/ + root mengalihkan blob ke repo lain; skrip+pin berbeda dari HEAD)",
      drv(d), "GERBANG 3 DITOLAK")
hapus(d); hapus(L)

# ================= B-P5-3: ikatan kunci ke protokol yang diaudit =================
UBAH = {
    "penutur_lain (hapus fyat)": (b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]'),
    "ambang ba_naik_min 0.03 -> 0.02": (b'"ba_naik_min": 0.03', b'"ba_naik_min": 0.02'),
    "seed kalibrasi 20261204 -> 20261207": (b"default_rng([20261204,", b"default_rng([20261207,"),
    "seed bootstrap": (b'"bootstrap": "default_rng(20261206)"', b'"bootstrap": "default_rng(1)"'),
    "definisi U (revisi_definisi)": (b'"revisi_definisi": [', b'"revisi_definisi": ["definisi lain", '),
    "pin input model": (PIN["model"].encode(), b"0" * 64),
    "field baru ditambahkan": (b'"rujukan": [', b'"field_baru": 1, "rujukan": ['),
}
for nama, (a, b) in UBAH.items():
    d = sandbox("l_" + "".join(c for c in nama if c.isalnum())[:20], R0)
    p = d / REL / "protokol_e3d1.json"
    asli = p.read_bytes()
    assert asli.count(a) >= 1, nama
    p.write_bytes(kunci_b(asli).replace(a, b, 1))
    commit(d, f"kunci + {nama}", f"{REL}/protokol_e3d1.json")
    r = skrip(d, "--bagian", "praujian")
    tolak("BP53", f"kunci + ubah {nama} -> praujian pasca-kunci", r, "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: protokol terkunci berbeda")
    catat("BP53", f"   ... tidak ada keluaran praujian tertulis ({nama})", "tidak ada", "", not (d / REL / "run/praujian_terkunci").exists())
    if nama.startswith("penutur_lain"):
        shutil.copytree(RK.parent / "kunci" / REL / "run/praujian_terkunci", d / REL / "run/praujian_terkunci")
        x = json.loads(PJ(d).read_bytes()); x["sha256_protokol"] = sha(p)
        PJ(d).write_bytes(json.dumps(x, indent=1).encode())
        commit(d, "praujian terkunci PALSU untuk protokol yang diubah", f"{REL}/run/praujian_terkunci")
        tolak("BP53", "   ... + praujian terkunci PALSU (lulus, SHA protokol diubah) ter-commit+push -> inferensi", drv(d),
              "GERBANG 5 DITOLAK: ikatan audit")
    hapus(d)
d = sandbox("l_v6ubah", R0)
pv6 = PJ(d, "praujian_U_v6")
pv6.write_bytes(pv6.read_bytes() + b"\n")
commit(d, "v6 disentuh", V6)
ganti_prot(d, kunci_b); commit(d, "kunci", f"{REL}/protokol_e3d1.json")
tolak("BP53", "praujian pra-kunci v6 diubah setelah ditambahkan (commit kedua) lalu kunci status saja", skrip(d, "--bagian", "praujian"),
      "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: praujian pra-kunci diubah/dibuat ulang")
hapus(d)
d = sandbox("l_v6palsu", R0)
ganti_prot(d, lambda b: b.replace(b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]'))
commit(d, "protokol belum dikunci diubah", f"{REL}/protokol_e3d1.json")
x = json.loads(PJ(d, "praujian_U_v6").read_bytes()); x["sha256_protokol"] = sha(d / REL / "protokol_e3d1.json")
g(d, "rm", "-q", "-r", V6); g(d, "commit", "-qm", "hapus v6")
(d / V6).mkdir(parents=True); PJ(d, "praujian_U_v6").write_bytes(json.dumps(x, indent=1).encode())
commit(d, "v6 PALSU menunjuk protokol yang diubah", V6)
ganti_prot(d, kunci_b); commit(d, "kunci", f"{REL}/protokol_e3d1.json")
tolak("BP53", "v6 dihapus lalu dibuat ulang PALSU menunjuk protokol yang diubah, lalu kunci", skrip(d, "--bagian", "praujian"),
      "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: praujian pra-kunci diubah/dibuat ulang")
hapus(d)
d = sandbox("l_v6takcommit", R0)
g(d, "rm", "-q", "-r", "--cached", V6); g(d, "commit", "-qm", "v6 dilepas dari git"); g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q")
ganti_prot(d, kunci_b); commit(d, "kunci", f"{REL}/protokol_e3d1.json")
tolak("BP53", "v6 ada di disk tetapi tidak ter-commit di HEAD", skrip(d, "--bagian", "praujian"),
      "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: praujian pra-kunci harus ter-commit")
hapus(d)
# BATAS: penulisan ulang riwayat (force-push) - dilarang prosedur; diuji untuk dicatat jujur
d = sandbox("l_forcepush", R0)
c_v6 = g(d, "rev-list", "-1", "HEAD", "--", V6).stdout.decode().strip()
g(d, "reset", "-q", "--hard", f"{c_v6}~1"); isi_abaikan(d)
ganti_prot(d, lambda b: b.replace(b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]'))
commit(d, "riwayat ditulis ulang: protokol diubah", f"{REL}/protokol_e3d1.json", push=False)
skrip(d, "--bagian", "praujian")
commit(d, "riwayat ditulis ulang: v6 baru", V6, push=False)
ganti_prot(d, kunci_b); commit(d, "kunci", f"{REL}/protokol_e3d1.json", push=False)
g(d, "push", "-q", "-f", "origin", "HEAD:main"); g(d, "fetch", "-q", "origin")
r = skrip(d, "--bagian", "praujian")
catat("BP53", "BATAS: riwayat ditulis ulang + FORCE-PUSH (v6 baru untuk protokol yang diubah)", "dicatat", r["akhir"][:60], True,
      "BATAS: dilarang prosedur_pemulihan; perlu proteksi cabang di server (tolak force-push)" if r["rc"] == 0 else None)
hapus(d)

# ================= W-P4-1: isi praujian =================
MUT = {
    "cek kehilangan satu kunci": lambda x: x["cek"].pop("ambang_sama_dengan_AUDIT"),
    "cek dengan kunci asing": lambda x: x["cek"].__setitem__("cek_tambahan", True),
    "satu cek false (lulus tetap true)": lambda x: x["cek"].__setitem__("ambang_sama_dengan_AUDIT", False),
    "satu cek bernilai 1 (bukan bool)": lambda x: x["cek"].__setitem__("ambang_sama_dengan_AUDIT", 1),
    "satu cek bernilai 'true' (string)": lambda x: x["cek"].__setitem__("ambang_sama_dengan_AUDIT", "true"),
    "cek berupa list": lambda x: x.__setitem__("cek", list(x["cek"])),
    "cek kosong": lambda x: x.__setitem__("cek", {}),
    "lulus 'true' (string)": lambda x: x.__setitem__("lulus", "true"),
}
d = sandbox("w1", RK)
for nama, f in MUT.items():
    x = json.loads(PJ(d).read_bytes()); f(x)
    PJ(d).write_bytes(json.dumps(x, indent=1).encode())
    commit(d, f"praujian dimutasi: {nama}", TK[0])
    tolak("W41", f"praujian terkunci ter-commit+push: {nama}", drv(d), "GERBANG 5 DITOLAK")
    g(d, "checkout", "-q", "HEAD~1", "--", TK[0]); commit(d, "pulihkan", TK[0])
positif("W41", "kontrol: praujian dipulihkan -> lolos", drv(d))
hapus(d)

# ================= W-P5-1: cabang =================
d = sandbox("w5", RK)
g(d, "checkout", "-q", "--detach")
tolak("W51", "detached HEAD pada commit yang sama dengan main", drv(d), "GERBANG 3 DITOLAK: HEAD harus cabang main")
g(d, "checkout", "-q", "-b", "lain")
tolak("W51", "cabang lain pada commit yang sama", drv(d), "GERBANG 3 DITOLAK: HEAD harus cabang main")
g(d, "checkout", "-q", "main")
g(d, "update-ref", "-d", "refs/remotes/origin/main")
tolak("W51", "refs/remotes/origin/main tidak ada", drv(d), "GERBANG 3 DITOLAK: refs/remotes/origin/main tidak ada")
g(d, "fetch", "-q", "origin")
positif("W51", "kontrol: kembali ke main = origin/main", drv(d))
hapus(d)

# ================= W-P4-3: GERBANG 8 + simulasi prosedur pemulihan =================
d = sandbox("r_inferensi", RK)
(d / REL / "run/e3d1_confusion_stress.csv").write_text("sebagian\n")
tolak("W43", "keluaran inferensi parsial sudah ada -> ditolak SEBELUM komputasi", drv(d), "GERBANG 8 DITOLAK")
commit(d, "PEMULIHAN E3-D1: inferensi terputus (simulasi)", f"{REL}/run/e3d1_confusion_stress.csv")
(d / REL / "run/inferensi_gagal_1").mkdir()
g(d, "mv", f"{REL}/run/e3d1_confusion_stress.csv", f"{REL}/run/inferensi_gagal_1/e3d1_confusion_stress.csv")
g(d, "commit", "-qm", "PEMULIHAN E3-D1: pindahkan keluaran terputus"); g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q")
positif("W43", "pemulihan inferensi terputus (add -f + commit + git mv ke inferensi_gagal_1 + push) -> lolos", drv(d))
catat("W43", "   ... bukti keluaran terputus tetap ada di riwayat dan di run/inferensi_gagal_1/", "ada", "",
      (d / REL / "run/inferensi_gagal_1/e3d1_confusion_stress.csv").exists()
      and "PEMULIHAN" in g(d, "log", "--oneline", "-3").stdout.decode())
for f in ("e3d1_confusion_stress.csv", "e3d1_hasil_per_kondisi.csv", "e3d1_verdict.json"):
    (d / REL / "run" / f).write_text("keluaran asli (simulasi)\n")
commit(d, "keluaran inferensi (simulasi)", *[f"{REL}/run/{f}" for f in ("e3d1_confusion_stress.csv", "e3d1_hasil_per_kondisi.csv", "e3d1_verdict.json")])
tolak("W43", "inferensi diulang di repo yang keluarannya sudah ter-commit", drv(d), "GERBANG 8 DITOLAK")
F = TMP / "ulang"
g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(TMP / "r_inferensi.git"), str(F)); isi_abaikan(F)
asli_dir = TMP / "keluaran_asli"; asli_dir.mkdir()
for f in ("e3d1_confusion_stress.csv", "e3d1_hasil_per_kondisi.csv", "e3d1_verdict.json"):
    shutil.move(str(F / REL / "run" / f), str(asli_dir / f))
positif("W43", "pengulangan sah: clone sekali-pakai, 3 keluaran asli dipindah KE LUAR clone (tanpa commit) -> gerbang lolos", drv(F))
hapus(F); hapus(d)
d = sandbox("r_kunci", R0)
ganti_prot(d, lambda b: kunci_b(b).replace(b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]'))
commit(d, "kunci (keliru: kriteria ikut berubah)", f"{REL}/protokol_e3d1.json")
r1 = skrip(d, "--bagian", "praujian")
acuan = g(d, "show", f"{g(d, 'rev-list', '-1', 'HEAD', '--', V6).stdout.decode().strip()}:{REL}/protokol_e3d1.json").stdout
(d / REL / "protokol_e3d1.json").write_bytes(kunci_b(acuan))
commit(d, "PEMULIHAN E3-D1: perbaiki commit kunci", f"{REL}/protokol_e3d1.json")
r2 = skrip(d, "--bagian", "praujian")
catat("W43", "pemulihan kesalahan kunci: praujian ditolak tanpa menulis -> commit PEMULIHAN dari protokol acuan v6 -> praujian lulus",
      "ditolak lalu lulus", f"1: {r1['akhir'][:40]} | 2: {r2['akhir'][:20]}",
      r1["akhir"].startswith("PRAUJIAN PASCA-KUNCI DITOLAK") and r2["rc"] == 0 and json.loads(PJ(d).read_bytes())["lulus"] is True)
hapus(d)
d = sandbox("r_praujian", R0)
ganti_prot(d, kunci_b); commit(d, "kunci", f"{REL}/protokol_e3d1.json")
au = d / REL / "AUDIT_E3D_NORMALISASI_F0.md"
au_asli = au.read_bytes()
au.write_bytes(au_asli.replace("≥ +0,03".encode(), "≥ +0,04".encode()))
commit(d, "simulasi penyebab lingkungan: berkas acuan berubah", f"{REL}/AUDIT_E3D_NORMALISASI_F0.md")
r1 = skrip(d, "--bagian", "praujian")
lulus1 = json.loads(PJ(d).read_bytes())["lulus"]
commit(d, "PEMULIHAN E3-D1: praujian pasca-kunci gagal (berkas acuan berubah)", f"{REL}/run/praujian_terkunci")
g(d, "mv", f"{REL}/run/praujian_terkunci", f"{REL}/run/praujian_terkunci_gagal_1")
g(d, "commit", "-qm", "PEMULIHAN E3-D1: pindahkan praujian gagal")
au.write_bytes(au_asli); commit(d, "PEMULIHAN E3-D1: kembalikan berkas acuan", f"{REL}/AUDIT_E3D_NORMALISASI_F0.md")
r2 = skrip(d, "--bagian", "praujian")
commit(d, "praujian pasca-kunci ulang", f"{REL}/run/praujian_terkunci")
r3 = drv(d)
catat("W43", "pemulihan praujian pasca-kunci gagal: commit bukti gagal + git mv ke praujian_terkunci_gagal_1 + perbaiki penyebab "
      "-> praujian ulang lulus -> gerbang lolos; bukti gagal tetap ada", "lulus",
      f"gagal1_lulus={lulus1} | ulang: {r2['akhir'][:20]} | gerbang: {r3['akhir'][:30]}",
      lulus1 is False and r2["rc"] == 0 and lolos_ok(r3) and (d / REL / "run/praujian_terkunci_gagal_1/praujian_e3d1.json").exists())
hapus(d)

# ================= regresi =================
d = sandbox("reg", RK)
ubah_skrip(d / REL / "e3d1.py"); pin = d / REL / "protokol_e3d1.json"
pin.write_bytes(pin.read_bytes().replace(PIN_S.encode(), sha(d / REL / "e3d1.py").encode()))
g(d, "update-index", "--assume-unchanged", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json")
tolak("REG", "P4: skrip+pin diubah + assume-unchanged", drv(d), "GERBANG 3 DITOLAK")
g(d, "update-index", "--no-assume-unchanged", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json"); g(d, "checkout", "-q", "--", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json")
ubah_skrip(d / REL / "e3d1.py"); commit(d, "skrip diubah (pin tetap)", f"{REL}/e3d1.py")
tolak("REG", "B1: skrip 1 byte ter-commit+push (pin tetap)", drv(d), "GERBANG 4")
g(d, "revert", "--no-edit", "HEAD"); g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q")
fb = d / PROT["input_terpatok"]["fitur_inesco"]["path"]; b_ = bytearray(fb.read_bytes()); b_[400000] ^= 1; fb.write_bytes(bytes(b_))
tolak("REG", "B2: fitur 1 byte", drv(d), "GERBANG 6")
g(d, "checkout", "-q", "--", PROT["input_terpatok"]["fitur_inesco"]["path"])
(d / "backend/joblib.py").write_text("print('PALSU')\n")
tolak("REG", "B-P4-2: backend/joblib.py", drv(d), "GERBANG 7 DITOLAK")
(d / "backend/joblib.py").unlink()
shutil.copyfile(PJ(d, "praujian_U_v6"), PJ(d)); commit(d, "v6 ke terkunci", TK[0])
tolak("REG", "B3: isi praujian_U_v6 (pra-kunci) disalin ke praujian_terkunci", drv(d), "GERBANG 5 DITOLAK")
hapus(d)

# ================= akhir =================
SNAP1 = snapshot()
catat("BUKTI", "repo utama: bukti lama (praujian_U_v3/v4/v5/v2/U, laporan, audit_independen_p4/p5, uji_* lama, input, model, backend/app) tidak berubah",
      "SHA sama", f"{len(SNAP1)} berkas", SNAP0 == SNAP1)
R["info"]["pin"] = {"skrip_terpatok": PIN_S, **PIN}
R["jumlah"], R["benar"] = len(R["kasus"]), sum(k["benar"] for k in R["kasus"])
R["semua_benar"] = R["jumlah"] == R["benar"]
R["detik"] = round(time.time() - t0, 1)
R["model_asli_dimuat"] = False
OUT.write_bytes(json.dumps(R, indent=1, ensure_ascii=False).encode("utf-8"))
hapus(TMP)
print(f"\n{R['benar']}/{R['jumlah']} benar, {R['detik']} dtk -> {OUT.name}")
