"""Verifikasi terarah perbaikan B-P6-1 (grafts / GIT_GRAFT_FILE / shallow) + regresi singkat. TANPA memuat model, tanpa
inferensi. Sandbox: remote bare + clone kerja (core.autocrlf=true) dari HEAD repo utama, ditambah versi kerja e3d1.py,
protokol, .gitattributes, dan praujian pra-kunci v7 (di-commit di sandbox). Penguncian hanya disimulasikan.
Inferensi lewat driver (python -I nyata, lingkungan tanpa NoDefaultCurrentDirectoryInExePath): gerbang berjalan apa
adanya; `load` pada objek joblib yang DIKEMBALIKAN GERBANG 7 dipaksa menjadi perekam SHA yang berhenti.

Dari folder backend repo (venv lab):
    python -I data/eksperimen/ser_inesco/e3d_rencana/uji_blocker_p6/uji_blocker_p6_e3d1.py
"""
import hashlib, json, os, shutil, stat, subprocess, sys, tempfile, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
B = Path.cwd().resolve()
assert (B / "app" / "features.py").exists(), "jalankan dari folder backend"
REPO = B.parent
REL = "backend/data/eksperimen/ser_inesco/e3d_rencana"
E = REPO / REL
V7 = f"{REL}/run/praujian_U_v7"
PY = sys.executable
GIT = shutil.which("git")
OUT = Path(__file__).resolve().parent / "hasil_uji_blocker_p6.json"
H = lambda b: hashlib.sha256(b).hexdigest()
sha = lambda p: H(Path(p).read_bytes())
TMP = Path(tempfile.mkdtemp(prefix="e3d1_uji_p6_")).resolve()
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GIT_", "PYTHON"))}
ENV_T = {k: v for k, v in ENV.items() if k.upper() != "NODEFAULTCURRENTDIRECTORYINEXEPATH"}
PROT = json.loads((E / "protokol_e3d1.json").read_bytes())
PIN = {n: v["sha256"] for n, v in PROT["input_terpatok"].items() if isinstance(v, dict)}
PIN_S = PROT["skrip_terpatok"]["sha256"]
R = {"dijalankan": time.strftime("%Y-%m-%d %H:%M:%S"), "kasus": [], "info": {}}
t0 = time.time()
ABAI = ("backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz")


def snapshot():
    d = {}
    for p in sorted(E.rglob("*")):
        rel = p.relative_to(E).as_posix()
        if not p.is_file() or "__pycache__" in p.parts or rel in ("e3d1.py", "protokol_e3d1.json", "PERBAIKAN_BLOCKER_P6_DAN_VERIFIKASI_TERARAH.md") \
                or rel.startswith(("uji_blocker_p6/", "run/praujian_U_v7/")):
            continue
        d[rel] = sha(p)
    for rel in ("backend/models/emotion.joblib", *ABAI):
        d[rel] = sha(REPO / rel)
    return d


SNAP0 = snapshot()


def catat(blok, nama, harap, hasil, benar):
    R["kasus"].append({"blok": blok, "kasus": nama, "harap": harap, "hasil": hasil, "benar": bool(benar)})
    print(("OK " if benar else "XX ") + f"[{blok}] {nama} :: {str(hasil)[:220]}", flush=True)


def g(d, *a, cek=True, env=None):
    r = subprocess.run([GIT, "-C", str(d), "-c", "user.name=uji-p6", "-c", "user.email=uji-p6@sandbox.lokal", *a], capture_output=True, env=env or ENV)
    if cek and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr.decode(errors='replace')}")
    return r


def hapus(d):
    if Path(d).exists():
        shutil.rmtree(d, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))


def isi_abaikan(d):
    for rel in ABAI:
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, d / rel)


def sandbox(nama, sumber):
    rb = TMP / f"{nama}.git"
    g(TMP, "clone", "-q", "--bare", str(sumber), str(rb))
    d = TMP / nama
    g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(rb), str(d))
    isi_abaikan(d)
    return d


def commit(d, pesan, *rel):
    g(d, "add", "-f", *rel)
    g(d, "commit", "-qm", pesan)
    g(d, "push", "-q", "origin", "HEAD:main"); g(d, "fetch", "-q", "origin")


DRV = TMP / "driver_p6.py"
DRV.write_text(r'''
import hashlib, importlib.util, sys
sys.dont_write_bytecode = True
skrip = sys.argv[1]
sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
spec = importlib.util.spec_from_file_location("e3d1_p6", skrip)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def rekam(f):
    print("P6_LOAD", hashlib.sha256(f.getvalue()).hexdigest(), flush=True)
    raise SystemExit("P6: berhenti sebelum unpickle (model tidak dimuat)")
asli = m.muat_pustaka_ml
def bungkus():
    r = asli()
    print("P6_G7", bool(getattr(r[0], "PALSU", False)), getattr(r[0], "__file__", ""), flush=True)
    r[0].load = rekam
    return r
m.muat_pustaka_ml = bungkus
m.bagian_inferensi()
''', encoding="utf-8")


def drv(d, env=None):
    r = subprocess.run([PY, "-I", "-W", "ignore", str(DRV), str(d / REL / "e3d1.py")], cwd=d / "backend", capture_output=True, env=env or ENV_T)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    ambil = lambda k: next((l.split(" ", 1)[1] for l in t if l.startswith(k + " ")), None)
    return {"rc": r.returncode, "akhir": t[-1][:220] if t else "", "g7": ambil("P6_G7"), "load": ambil("P6_LOAD")}


def skrip(d, *a, env=None):
    r = subprocess.run([PY, "-I", "-W", "ignore", str(d / REL / "e3d1.py"), *a], cwd=d / "backend", capture_output=True, env=env or ENV_T)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    return {"rc": r.returncode, "akhir": t[-1][:220] if t else ""}


lolos = lambda r: r["g7"] is not None and r["g7"].startswith("False") and "site-packages" in r["g7"] and r["load"] == PIN["model"]


def tolak(blok, nama, r, awalan, isi=None):
    catat(blok, nama, awalan + (f" ...{isi}" if isi else ""), r["akhir"],
          r["rc"] != 0 and r["akhir"].startswith(awalan) and r.get("load") is None and (isi is None or isi in r["akhir"]))


PJ = lambda d, f="praujian_terkunci": d / REL / "run" / f / "praujian_e3d1.json"
STATUS = "dikunci 2026-12-03 (SIMULASI UJI P6); ambang GO/NO-GO tidak diubah"


def kunci(d, ubah=None):
    p = d / REL / "protokol_e3d1.json"
    b = p.read_bytes()
    a = json.dumps(json.loads(b)["status"], ensure_ascii=False).encode()
    assert b.count(a) == 1
    b = b.replace(a, json.dumps(STATUS, ensure_ascii=False).encode())
    p.write_bytes(ubah(b) if ubah else b)


PENUTUR = (b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]')

# ================= basis =================
R0 = TMP / "r0.git"
g(TMP, "clone", "-q", "--bare", str(REPO), str(R0))
D0 = TMP / "dasar"
g(TMP, "clone", "-q", "-c", "core.autocrlf=true", str(R0), str(D0))
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", ".gitattributes"):
    shutil.copyfile(REPO / rel, D0 / rel)
commit(D0, "kandidat perbaikan P6", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", ".gitattributes")
isi_abaikan(D0)
r = skrip(D0, "--bagian", "praujian")
p7 = json.loads(PJ(D0, "praujian_U_v7").read_bytes())
catat("V7", "praujian pra-kunci sandbox -> praujian_U_v7 lulus, 27 cek tepat, struktur semua true (termasuk git_tanpa_grafts_dan_shallow)",
      "lulus", f"{r['akhir'][:20]} cek={sum(p7['cek'].values())}/{len(p7['cek'])} struktur={sum(p7['struktur_gerbang'].values())}/{len(p7['struktur_gerbang'])}",
      r["rc"] == 0 and p7["lulus"] is True and p7["daftar_cek_sesuai"] and all(p7["struktur_gerbang"].values())
      and p7["struktur_gerbang"].get("git_tanpa_grafts_dan_shallow") is True and p7["sha256_skrip"] == PIN_S)
catat("V7", "CSV praujian v7 (sandbox) = CSV v6 (byte)", "identik", "",
      all((D0 / V7 / f).read_bytes() == (E / "run/praujian_U_v6" / f).read_bytes()
          for f in ("praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv")))
commit(D0, "praujian pra-kunci v7", V7)

# ================= repo normal (kontrol positif) =================
K = sandbox("normal", R0)
kunci(K); commit(K, "kunci", f"{REL}/protokol_e3d1.json")
r = skrip(K, "--bagian", "praujian")
catat("NORMAL", "repo normal (tanpa graft, tidak shallow): kunci status saja -> praujian pasca-kunci lulus", "lulus", r["akhir"][:30],
      r["rc"] == 0 and json.loads(PJ(K).read_bytes())["lulus"] is True)
commit(K, "praujian terkunci", f"{REL}/run/praujian_terkunci")
r = drv(K)
catat("NORMAL", "repo normal: G0-G8 + G7 lolos, joblib asli, byte model = pin", "lolos", f"g7={str(r['g7'])[:30]} load={str(r['load'])[:16]}", lolos(r))
RK = TMP / "normal.git"

# ================= serangan riwayat B-P6-1 =================
A = sandbox("serang", R0)
c_v7 = g(A, "rev-list", "-1", "HEAD", "--", V7).stdout.decode().strip()
induk_asli = g(A, "rev-parse", f"{c_v7}~1").stdout.decode().strip()
(A / REL / "protokol_e3d1.json").write_bytes((A / REL / "protokol_e3d1.json").read_bytes().replace(*PENUTUR))
g(A, "rm", "-q", "-r", V7); commit(A, "ubah kriteria + hapus v7", f"{REL}/protokol_e3d1.json")
skrip(A, "--bagian", "praujian"); commit(A, "praujian pra-kunci v7 baru untuk protokol yang diubah", V7)
c_baru = g(A, "rev-parse", "HEAD").stdout.decode().strip()
kunci(A); commit(A, "kunci", f"{REL}/protokol_e3d1.json")
tolak("GRAFT", "kontrol tanpa trik: riwayat v7 tersentuh 3 commit -> praujian pasca-kunci", skrip(A, "--bagian", "praujian"),
      "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: praujian pra-kunci diubah/dibuat ulang")
graft = f"{c_baru} {induk_asli}\n"
naif = lambda env=None: len(subprocess.run([GIT, "-C", str(A), "--no-replace-objects", "rev-list", "HEAD", "--", V7], capture_output=True,
                                           env=env or ENV).stdout.decode().split())
(A / ".git/info").mkdir(exist_ok=True)
(A / ".git/info/grafts").write_text(graft)
R["info"]["naif_dengan_grafts_info"] = naif()
tolak("GRAFT", f"1 .git/info/grafts lokal (git naif + --no-replace-objects melihat v7 disentuh {naif()} commit) -> praujian pasca-kunci",
      skrip(A, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK", "grafts")
tolak("GRAFT", "1b ... inferensi (driver)", drv(A), "GERBANG 3 DITOLAK", "grafts")
catat("GRAFT", "1c ... tidak ada keluaran praujian terkunci tertulis", "tidak ada", "", not (A / REL / "run/praujian_terkunci").exists())
(A / ".git/info/grafts").unlink()
gf = TMP / "graft_luar.txt"; gf.write_text(graft)
env = dict(ENV_T, GIT_GRAFT_FILE=str(gf))
R["info"]["naif_dengan_env_GIT_GRAFT_FILE"] = naif(dict(ENV, GIT_GRAFT_FILE=str(gf)))
tolak("GRAFT", f"2 GIT_GRAFT_FILE dari lingkungan -> berkas graft di luar repo (git naif melihat {R['info']['naif_dengan_env_GIT_GRAFT_FILE']} commit) "
      "-> dinetralkan, riwayat asli terlihat -> praujian pasca-kunci", skrip(A, "--bagian", "praujian", env=env),
      "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: praujian pra-kunci diubah/dibuat ulang")
tolak("GRAFT", "2b ... inferensi (driver) dengan GIT_GRAFT_FILE berbahaya", drv(A, env=env), "GERBANG 5 DITOLAK")
catat("GRAFT", "2c ... tidak ada keluaran praujian terkunci tertulis", "tidak ada", "", not (A / REL / "run/praujian_terkunci").exists())
S = TMP / "dangkal"
g(TMP, "clone", "-q", "--depth", "2", "-c", "core.autocrlf=true", f"file://{(TMP / 'serang.git').as_posix()}", str(S)); isi_abaikan(S)
R["info"]["naif_shallow"] = len(g(S, "rev-list", "HEAD", "--", V7).stdout.decode().split())
tolak("SHALLOW", f"3 clone --depth 2 dari riwayat serangan (git naif melihat v7 disentuh {R['info']['naif_shallow']} commit) -> praujian pasca-kunci",
      skrip(S, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK", "shallow")
tolak("SHALLOW", "3b ... inferensi (driver)", drv(S), "GERBANG 3 DITOLAK", "shallow")
hapus(S)
S = TMP / "dangkal_sah"
g(TMP, "clone", "-q", "--depth", "1", "-c", "core.autocrlf=true", f"file://{RK.as_posix()}", str(S)); isi_abaikan(S)
tolak("SHALLOW", "4 clone --depth 1 dari repo terkunci yang SAH (mis. CI) -> ditolak dengan pesan jelas", drv(S), "GERBANG 3 DITOLAK", "shallow")
g(S, "fetch", "-q", "--unshallow", "origin")
r = drv(S)
catat("SHALLOW", "4b ... setelah git fetch --unshallow -> lolos", "lolos", f"g7={str(r['g7'])[:20]} load={str(r['load'])[:16]}", lolos(r))
hapus(S); hapus(A)

# ================= regresi singkat =================
d = sandbox("reg", RK)
b = (d / REL / "e3d1.py").read_bytes(); i = b.index(b"# ------------------------------------------------ data dasar")
(d / REL / "e3d1.py").write_bytes(b[:i + 3] + b"=" + b[i + 4:])
g(d, "update-index", "--assume-unchanged", f"{REL}/e3d1.py")
tolak("REG", "skrip 1 byte + assume-unchanged (P4)", drv(d), "GERBANG 3 DITOLAK: e3d1.py berbeda")
g(d, "update-index", "--no-assume-unchanged", f"{REL}/e3d1.py"); g(d, "checkout", "-q", "--", f"{REL}/e3d1.py")
emo = d / "backend/app/emotion.py"; asli = emo.read_bytes(); emo.write_bytes(asli + b"\n# lokal\n")
tolak("REG", "backend/app/emotion.py diubah tanpa commit (P5)", drv(d), "GERBANG 7 DITOLAK: backend/app")
emo.write_bytes(asli)
cmd = f'@echo off\r\necho %* >> "{d / "LOG_GIT.txt"}"\r\n"{GIT}" %*\r\n'
for t in (d, d / "backend"):
    (t / "git.cmd").write_text(cmd)
r = drv(d)
catat("REG", "git.cmd di root + backend (P5) -> git asli dipakai, gerbang lolos", "lolos", f"log={(d / 'LOG_GIT.txt').exists()} load={str(r['load'])[:16]}",
      lolos(r) and not (d / "LOG_GIT.txt").exists())
(d / "git.cmd").unlink(); (d / "backend/git.cmd").unlink()
(d / REL / "run/e3d1_verdict.json").write_text("{}")
tolak("REG", "keluaran inferensi sudah ada -> GERBANG 8 (P5)", drv(d), "GERBANG 8 DITOLAK")
hapus(d)
d = sandbox("reg_kunci", R0)
kunci(d, lambda b: b.replace(*PENUTUR)); commit(d, "kunci + kriteria diubah", f"{REL}/protokol_e3d1.json")
tolak("REG", "kunci + penutur_lain diubah (P5)", skrip(d, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK: ikatan audit: protokol terkunci berbeda")
hapus(d)

# ================= akhir =================
SNAP1 = snapshot()
catat("BUKTI", "repo utama: bukti lama (praujian_U_v3..v6, laporan, audit_independen_p4..p6, uji_* lama, input, model) tidak berubah",
      "SHA sama", f"{len(SNAP1)} berkas", SNAP0 == SNAP1)
R["pin"] = {"skrip_terpatok": PIN_S, **PIN}
R["jumlah"], R["benar"] = len(R["kasus"]), sum(k["benar"] for k in R["kasus"])
R["semua_benar"] = R["jumlah"] == R["benar"]
R["detik"] = round(time.time() - t0, 1)
R["model_asli_dimuat"] = False
OUT.write_bytes(json.dumps(R, indent=1, ensure_ascii=False).encode("utf-8"))
hapus(TMP)
print(f"\n{R['benar']}/{R['jumlah']} benar, {R['detik']} dtk -> {OUT.name}")
