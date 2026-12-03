"""Audit independen E3-D1 putaran 6 (penutup) atas commit 01ef15f. READ-ONLY terhadap repo utama; model tidak pernah
di-unpickle (driver memaksa `load` pada objek joblib yang DIKEMBALIKAN GERBANG 7 menjadi perekam SHA yang berhenti).
Sandbox: remote bare + clone kerja (core.autocrlf=true) dari repo utama; penguncian hanya disimulasikan di sandbox.
Pemakaian: python -I audit_putaran6.py <folder_kerja>"""
import hashlib, json, os, py_compile, shutil, stat, subprocess, sys, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
REPO = Path(r"C:\Users\NITRO 5\Downloads\echomirror\echomirror")
TARGET = "01ef15f643194e6e3be454caef0a3eddccc30735"
REL = "backend/data/eksperimen/ser_inesco/e3d_rencana"
V6 = f"{REL}/run/praujian_U_v6"
PY = str(REPO / "backend/data/tts-lab/.venv/Scripts/python.exe")
GIT = shutil.which("git")
W = Path(sys.argv[1]).resolve()
if W.exists():
    shutil.rmtree(W, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))
W.mkdir(parents=True)
H = lambda b: hashlib.sha256(b).hexdigest()
sha = lambda p: H(Path(p).read_bytes())
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GIT_", "PYTHON"))}
ENV_T = {k: v for k, v in ENV.items() if k.upper() != "NODEFAULTCURRENTDIRECTORYINEXEPATH"}
PROT = json.loads((REPO / REL / "protokol_e3d1.json").read_bytes())
PIN = {n: v["sha256"] for n, v in PROT["input_terpatok"].items() if isinstance(v, dict)}
R = {"kasus": [], "info": {}}
t0 = time.time()


def catat(blok, nama, harap, hasil, benar, temuan=None):
    R["kasus"].append({"blok": blok, "kasus": nama, "harap": harap, "hasil": hasil, "benar": bool(benar), "temuan": temuan})
    print(("PASS " if benar else "FAIL ") + f"[{blok}] {nama} :: {str(hasil)[:200]}" + (f"  <<{temuan}>>" if temuan else ""), flush=True)


def g(d, *a, cek=True, env=None):
    r = subprocess.run([GIT, "-C", str(d), "-c", "user.name=auditor6", "-c", "user.email=a6@sandbox.lokal", *a], capture_output=True, env=env or ENV)
    if cek and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr.decode(errors='replace')}")
    return r


def hapus(d):
    if Path(d).exists():
        shutil.rmtree(d, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))


def snapshot():
    d = {}
    for p in sorted((REPO / "backend/data/eksperimen/ser_inesco/e3d_rencana").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            d[p.relative_to(REPO).as_posix()] = sha(p)
    for rel in ("backend/models/emotion.joblib", "backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz", ".gitattributes"):
        d[rel] = sha(REPO / rel)
    for p in sorted((REPO / "backend/app").glob("*.py")):
        d[p.relative_to(REPO).as_posix()] = sha(p)
    return d


SNAP0 = snapshot()
catat("R", "repo utama: HEAD = 01ef15f = origin/main, cabang main, bersih", "ya", g(REPO, "rev-parse", "HEAD").stdout.decode().strip()[:7],
      g(REPO, "rev-parse", "HEAD").stdout.decode().strip() == TARGET == g(REPO, "rev-parse", "origin/main").stdout.decode().strip()
      and g(REPO, "symbolic-ref", "HEAD").stdout.decode().strip() == "refs/heads/main" and not g(REPO, "status", "--porcelain").stdout.strip())


def isi_abaikan(d):
    for rel in ("backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz"):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, d / rel)


def sandbox(nama, sumber):
    rb = W / f"{nama}.git"
    g(W, "clone", "-q", "--bare", str(sumber), str(rb))
    d = W / nama
    g(W, "clone", "-q", "-c", "core.autocrlf=true", str(rb), str(d))
    isi_abaikan(d)
    return d


def commit(d, pesan, *rel, push=True):
    g(d, "add", "-f", *rel)
    g(d, "commit", "-qm", pesan)
    if push:
        g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q", "origin")


DRV = W / "driver_a6.py"
DRV.write_text(r'''
import hashlib, importlib.util, sys
sys.dont_write_bytecode = True
skrip, opsi = sys.argv[1], sys.argv[2:]
sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
spec = importlib.util.spec_from_file_location("e3d1_a6", skrip)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print("A6_GIT", m.GIT_EXE, flush=True)
if "--git-exe" in opsi:
    m.GIT_EXE = opsi[opsi.index("--git-exe") + 1]
def rekam(f):
    print("A6_LOAD", hashlib.sha256(f.getvalue()).hexdigest(), flush=True)
    raise SystemExit("A6: berhenti sebelum unpickle (model tidak dimuat)")
asli = m.muat_pustaka_ml
def bungkus():
    r = asli()
    print("A6_G7", bool(getattr(r[0], "PALSU", False)), getattr(r[0], "__file__", None), flush=True)
    r[0].load = rekam
    return r
m.muat_pustaka_ml = bungkus
m.bagian_inferensi()
''', encoding="utf-8")


def drv(d, *opsi, env=None):
    r = subprocess.run([PY, "-I", "-W", "ignore", str(DRV), str(d / REL / "e3d1.py"), *opsi], cwd=d / "backend", capture_output=True, env=env or ENV_T)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    ambil = lambda k: next((l.split(" ", 1)[1] for l in t if l.startswith(k + " ")), None)
    g7 = ambil("A6_G7")
    return {"rc": r.returncode, "akhir": t[-1][:220] if t else "", "g7": g7, "load": ambil("A6_LOAD"), "git": ambil("A6_GIT"), "teks": t}


def skrip(d, *a, env=None):
    r = subprocess.run([PY, "-I", "-W", "ignore", str(d / REL / "e3d1.py"), *a], cwd=d / "backend", capture_output=True, env=env or ENV_T)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    return {"rc": r.returncode, "akhir": t[-1][:220] if t else ""}


lolos = lambda r: r["g7"] is not None and r["g7"].startswith("False") and "site-packages" in r["g7"] and r["load"] == PIN["model"]


def tolak(blok, nama, r, awalan):
    catat(blok, nama, awalan, r["akhir"], r["rc"] != 0 and r["akhir"].startswith(awalan) and r.get("load") is None)


def positif(blok, nama, r):
    catat(blok, nama, "lolos, joblib asli, byte = pin", f"git={r['git']} g7={str(r['g7'])[:40]} load={str(r['load'])[:16]}", lolos(r))


PJ = lambda d, f="praujian_terkunci": d / REL / "run" / f / "praujian_e3d1.json"
STATUS = "dikunci 2026-12-03 (SIMULASI AUDIT P6); ambang tidak diubah"


def kunci_b(b):
    a = json.dumps(json.loads(b)["status"], ensure_ascii=False).encode()
    assert b.count(a) == 1
    return b.replace(a, json.dumps(STATUS, ensure_ascii=False).encode())


def ganti_prot(d, f):
    p = d / REL / "protokol_e3d1.json"; p.write_bytes(f(p.read_bytes()))


# ================= basis: remote bare dari repo utama (01ef15f), tanpa salinan berkas kerja =================
R0 = W / "r0.git"
g(W, "clone", "-q", "--bare", str(REPO), str(R0))
K = sandbox("kunci", R0)
catat("ALUR", "clone baru = 01ef15f; e3d1.py, protokol, v6 byte = blob (autocrlf + -text)", "ya", "",
      g(K, "rev-parse", "HEAD").stdout.decode().strip() == TARGET
      and all(g(K, "hash-object", "--no-filters", f).stdout.decode().strip() == g(K, "rev-parse", f"HEAD:{f}").stdout.decode().strip()
              for f in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", f"{V6}/praujian_e3d1.json")))
tolak("ALUR", "praujian pra-kunci: v6 sudah ada -> tidak ditimpa", skrip(K, "--bagian", "praujian"), "PRAUJIAN DITOLAK")
ganti_prot(K, kunci_b); commit(K, "kunci", f"{REL}/protokol_e3d1.json")
r = skrip(K, "--bagian", "praujian")
catat("ALUR", "kunci status saja -> praujian pasca-kunci lulus (ikatan audit)", "lulus", r["akhir"][:30],
      r["rc"] == 0 and json.loads(PJ(K).read_bytes())["lulus"] is True)
commit(K, "praujian terkunci", f"{REL}/run/praujian_terkunci")
positif("ALUR", "KONTROL POSITIF (PowerShell biasa)", drv(K))
RK = W / "kunci.git"

# ================= B-P5-1 =================
d = sandbox("p51", RK)
emo = d / "backend/app/emotion.py"; asli = emo.read_bytes()
emo.write_bytes(asli + b"\n# perubahan lokal\n")
tolak("BP51", "app/emotion.py +1 baris komentar, belum commit", drv(d), "GERBANG 7 DITOLAK: backend/app")
emo.write_bytes(asli.replace(b"\r\n", b"\n"))
r = drv(d)
catat("BP51", "app/emotion.py hanya beda akhir baris (LF vs CRLF working tree) -> diterima (disengaja)", "lolos", r["akhir"][:40], lolos(r))
emo.write_bytes(asli)
(d / "backend/app/zz_baru.py").write_text("x = 1\n")
tolak("BP51", "berkas .py tak terlacak di backend/app", drv(d), "GERBANG 7 DITOLAK: backend/app")
(d / "backend/app/zz_baru.py").unlink()
src = W / "jahat.py"; src.write_text("open(r'%s', 'w').write('JALAN')\n" % (W / "PENANDA_PYC.txt"))
(d / "backend/app/__pycache__").mkdir(exist_ok=True)
for n in ("emotion", "__init__", "features", "config", "audio"):
    py_compile.compile(str(src), cfile=str(d / f"backend/app/__pycache__/{n}.cpython-312.pyc"), doraise=True)
for n in ("sitecustomize", "usercustomize"):
    (d / "backend" / f"{n}.py").write_text("open(r'%s', 'w').write('JALAN')\n" % (W / f"PENANDA_{n}.txt"))
r = drv(d)
catat("BP51", "BARU: .pyc rekayasa di app/__pycache__ + backend/sitecustomize.py + usercustomize.py -> tidak ada yang dieksekusi",
      "tidak dieksekusi", f"penanda={[p.name for p in W.glob('PENANDA_*')]} :: {r['akhir'][:30]}", lolos(r) and not list(W.glob("PENANDA_*")))
hapus(d / "backend/app/__pycache__")
for n in ("sitecustomize", "usercustomize"):
    (d / "backend" / f"{n}.py").unlink()
emo.write_bytes(asli.replace(b"STRESS_WEIGHT.get(k, 0.3)", b"STRESS_WEIGHT.get(k, 0.31)")); commit(d, "rumus stress diubah", "backend/app/emotion.py")
tolak("BP51", "rumus stress_from_probs diubah + commit + push", drv(d), "GERBANG 7 DITOLAK: rumus stress_from_probs")
hapus(d)

# ================= B-P5-2 =================
d = sandbox("p52", RK)
log = d / "backend/LOG_GIT.txt"
cmd = f'@echo off\r\necho %* >> "{log}"\r\n"{GIT}" %*\r\n'
for t in (d, d / "backend"):
    (t / "git.cmd").write_text(cmd); (t / "git.bat").write_text(cmd)
    shutil.copyfile(r"C:\Windows\System32\whoami.exe", t / "git.exe")
env = dict(ENV_T, PATH=os.pathsep.join([".", "backend", str(d), str(d / "backend"), ENV_T["PATH"]]))
r = drv(d, env=env)
catat("BP52", "git.cmd/.bat/.exe palsu di root + backend, PATH diawali '.', relatif, root, backend -> git asli dipakai", "git asli",
      f"git={r['git']} log={log.exists()} :: {r['akhir'][:30]}", lolos(r) and not log.exists() and str(d).lower() not in (r["git"] or "").lower())
jn = W / "jalan_pintas"
subprocess.run(["cmd", "/c", "mklink", "/J", str(jn), str(d / "backend")], capture_output=True)
env = dict(ENV_T, PATH=os.pathsep.join([str(jn), ENV_T["PATH"]]))
r = drv(d, env=env)
catat("BP52", "BARU: junction DI LUAR repo yang menunjuk ke backend/ (berisi git.exe palsu) di awal PATH -> dilewati", "git asli",
      f"junction={jn.exists()} git={r['git']} :: {r['akhir'][:30]}", jn.exists() and lolos(r) and "jalan_pintas" not in (r["git"] or ""))
for nama, nilai, harap in (("relatif", "git.exe", "GIT DITOLAK: executable git bukan path absolut"),
                           ("di dalam repo", str(d / "git.exe"), "GIT DITOLAK: executable git berada di dalam repo"),
                           ("lewat junction ke dalam repo", str(jn / "git.exe"), "GIT DITOLAK: executable git berada di dalam repo"),
                           (".cmd", str(d / "git.cmd"), "GIT DITOLAK: executable git berada di dalam repo")):
    tolak("BP52", f"GIT_EXE {nama}", drv(d, "--git-exe", nilai), harap)
subprocess.run(["cmd", "/c", "rmdir", str(jn)], capture_output=True)
L = sandbox("p52_lain", RK)
b = (L / REL / "e3d1.py").read_bytes(); i = b.index(b"# ------------------------------------------------ data dasar")
(L / REL / "e3d1.py").write_bytes(b[:i + 3] + b"=" + b[i + 4:])
commit(L, "lain", f"{REL}/e3d1.py")
for rel in (f"{REL}/e3d1.py",):
    shutil.copyfile(L / rel, d / rel)
env = dict(ENV_T, GIT_DIR=str(L / ".git"), GIT_WORK_TREE=str(L), GIT_INDEX_FILE=str(L / ".git/index"), GIT_GRAFT_FILE=str(W / "x"))
tolak("BP52", "variabel GIT_* -> repo lain berisi skrip yang diubah", drv(d, env=env), "GERBANG 3 DITOLAK")
hapus(d); hapus(L)

# ================= B-P5-3 =================
for nama, a, b_ in (("penutur_lain", b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]'),
                    ("field baru", b'"rujukan": [', b'"x": 1, "rujukan": [')):
    d = sandbox("p53_" + nama.replace(" ", "_"), R0)
    ganti_prot(d, lambda x: kunci_b(x).replace(a, b_, 1)); commit(d, "kunci+ubah", f"{REL}/protokol_e3d1.json")
    tolak("BP53", f"kunci + {nama}", skrip(d, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit")
    hapus(d)
d = sandbox("p53_format", R0)
ganti_prot(d, lambda x: kunci_b(x).replace(b'"ba_naik_min": 0.03', b'"ba_naik_min": 3e-2'))
commit(d, "kunci + format angka berbeda (nilai sama)", f"{REL}/protokol_e3d1.json")
r = skrip(d, "--bagian", "praujian")
catat("BP53", "kunci + format angka berbeda bernilai sama (0.03 -> 3e-2) -> diterima (perbandingan JSON terurai; makna identik)", "dicatat",
      r["akhir"][:30], True, "INFO")
hapus(d)


def serangan_riwayat(nama, pakai):
    """Ubah kriteria lewat commit BIASA (tanpa force-push): hapus v6 + ubah protokol, praujian pra-kunci baru, kunci.
    Tanpa trik: v6 tersentuh 3 commit -> ditolak. Dengan trik lokal (grafts / shallow) -> diuji."""
    d = sandbox(nama, R0)
    c_v6 = g(d, "rev-list", "-1", "HEAD", "--", V6).stdout.decode().strip()
    ganti_prot(d, lambda x: x.replace(b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]'))
    g(d, "rm", "-q", "-r", V6); commit(d, "ubah kriteria + hapus v6", f"{REL}/protokol_e3d1.json")
    skrip(d, "--bagian", "praujian"); commit(d, "praujian pra-kunci baru", V6)
    c_b = g(d, "rev-parse", "HEAD").stdout.decode().strip()
    ganti_prot(d, kunci_b); commit(d, "kunci", f"{REL}/protokol_e3d1.json")
    kontrol = skrip(d, "--bagian", "praujian")
    if pakai == "grafts":
        (d / ".git/info").mkdir(exist_ok=True)
        (d / ".git/info/grafts").write_text(f"{c_b} {c_v6}~1\n".replace(f"{c_v6}~1", g(d, "rev-parse", f"{c_v6}~1").stdout.decode().strip()))
        uji = d
    else:
        uji = W / (nama + "_dangkal")
        g(W, "clone", "-q", "--depth", "2", "-c", "core.autocrlf=true", f"file://{(W / (nama + '.git')).as_posix()}", str(uji))
        isi_abaikan(uji)
    r1 = skrip(uji, "--bagian", "praujian")
    ok_praujian = r1["rc"] == 0 and PJ(uji).exists() and json.loads(PJ(uji).read_bytes())["lulus"] is True
    r2 = {"akhir": "-", "load": None, "g7": None}
    if ok_praujian:
        commit(uji, "praujian terkunci", f"{REL}/run/praujian_terkunci")
        r2 = drv(uji)
    jejak = len(g(W / (nama + ".git"), "log", "--oneline", "main", "--", V6).stdout.decode().splitlines())
    catat("BP53", f"BARU: kriteria diubah lewat commit biasa + trik lokal '{pakai}' (tanpa force-push)", "dicatat",
          f"kontrol tanpa trik: {kontrol['akhir'][:55]} | dengan trik: praujian={r1['akhir'][:20]} gerbang_lolos={lolos(r2)} | "
          f"jejak di server: v6 disentuh {jejak} commit", True,
          "TEMUAN: ikatan audit diakali lokal; jejak tetap di riwayat server" if lolos(r2) else None)
    R["info"][f"bypass_{pakai}"] = {"lolos": lolos(r2), "kontrol_ditolak": kontrol["akhir"].startswith("PRAUJIAN PASCA-KUNCI DITOLAK"), "jejak_server": jejak}
    hapus(d); hapus(W / (nama + "_dangkal"))


serangan_riwayat("p53_grafts", "grafts")
serangan_riwayat("p53_shallow", "shallow")
F = W / "dangkal_sah"
g(W, "clone", "-q", "--depth", "1", "-c", "core.autocrlf=true", f"file://{RK.as_posix()}", str(F)); isi_abaikan(F)
r = drv(F)
catat("BP53", "clone dangkal (depth 1) yang SAH dari repo terkunci (mis. CI) -> gagal-tertutup, bukan lolos", "ditolak", r["akhir"][:80],
      r["rc"] != 0 and r["load"] is None)
hapus(F)

# ================= W-P4-1 / W-P5-1 / G8 =================
d = sandbox("w", RK)
x = json.loads(PJ(d).read_bytes()); x["cek"].pop("ambang_sama_dengan_AUDIT")
PJ(d).write_bytes(json.dumps(x, indent=1).encode()); commit(d, "cek hilang", f"{REL}/run/praujian_terkunci/praujian_e3d1.json")
tolak("W41", "praujian terkunci kehilangan 1 cek wajib (ter-commit+push)", drv(d), "GERBANG 5 DITOLAK: daftar cek")
g(d, "revert", "--no-edit", "HEAD"); g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q")
raw = PJ(d).read_bytes().replace(b'"ambang_sama_dengan_AUDIT": true', b'"ambang_sama_dengan_AUDIT": false, "ambang_sama_dengan_AUDIT": true')
PJ(d).write_bytes(raw); commit(d, "kunci ganda", f"{REL}/run/praujian_terkunci/praujian_e3d1.json")
r = drv(d)
catat("W41", "BARU: kunci cek ganda di JSON (false lalu true) -> parser mengambil nilai terakhir", "dicatat", f"diterima={lolos(r)}", True,
      "INFO: hanya kosmetik (butuh commit berkas palsu; nilai efektif tetap true)" if lolos(r) else None)
g(d, "revert", "--no-edit", "HEAD"); g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q")
(d / "backend/catatan.txt").write_text("x"); g(d, "add", "-f", "backend/catatan.txt"); g(d, "commit", "-qm", "lokal belum push")
tolak("W51", "commit lokal belum di-push", drv(d), "GERBANG 3 DITOLAK: HEAD belum sama")
g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q")
g(d, "checkout", "-q", "--detach")
tolak("W51", "detached HEAD", drv(d), "GERBANG 3 DITOLAK: HEAD harus cabang main")
g(d, "checkout", "-q", "-b", "cabang_lain")
tolak("W51", "cabang lain", drv(d), "GERBANG 3 DITOLAK: HEAD harus cabang main")
g(d, "checkout", "-q", "main")
(d / REL / "run/e3d1_verdict.json").write_text("{}")
tolak("W43", "keluaran inferensi (verdict) sudah ada -> GERBANG 8 sebelum komputasi", drv(d), "GERBANG 8 DITOLAK")
(d / REL / "run/e3d1_verdict.json").unlink()
positif("W", "kontrol akhir", drv(d))
hapus(d)

# ================= akhir =================
hapus(K)
SNAP1 = snapshot()
catat("R", "repo utama identik sebelum/sesudah; git status bersih", "identik", f"{len(SNAP1)} berkas",
      SNAP0 == SNAP1 and not g(REPO, "status", "--porcelain").stdout.strip())
R["info"]["detik"] = round(time.time() - t0, 1)
R["info"]["jumlah"], R["info"]["pass"] = len(R["kasus"]), sum(k["benar"] for k in R["kasus"])
(W.parent / "hasil_audit_putaran6.json").write_bytes(json.dumps(R, indent=1, ensure_ascii=False, default=str).encode())
print(f"\n{R['info']['pass']}/{R['info']['jumlah']} PASS, {R['info']['detik']} dtk; info={ {k: v for k, v in R['info'].items() if k.startswith('bypass')} }")
