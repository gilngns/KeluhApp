"""Audit independen E3-D1 putaran 5 (commit cd34d3c). READ-ONLY terhadap repo utama. Model asli TIDAK pernah di-unpickle.

Sandbox = `git clone` baru dari repo utama (HEAD = cd34d3c, core.autocrlf=true); input yang di-gitignore disalin.
Inferensi selalu lewat DRIVER audit (proses python nyata): gerbang 0-7 berjalan apa adanya; setelah muat_pustaka_ml
kembali, atribut `load` pada objek joblib yang DIKEMBALIKAN dipaksa menjadi perekam SHA yang berhenti -> tidak ada jalur
yang memuat model, termasuk bila sebuah serangan berhasil. Driver juga mencatat apakah joblib yang lolos G7 adalah tiruan
(atribut PALSU) dan impor apa saja yang dicari saat backend/ masih di depan sys.path.
Pemakaian: python -I audit_putaran5.py <folder_kerja>"""
import ast, difflib, hashlib, json, os, re, shutil, stat, subprocess, sys, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
REPO = Path(r"C:\Users\NITRO 5\Downloads\echomirror\echomirror")
TARGET = "cd34d3c99473e232ba9c4559f0c9955fc23e9fe9"
REL = "backend/data/eksperimen/ser_inesco/e3d_rencana"
PY = str(REPO / "backend/data/tts-lab/.venv/Scripts/python.exe")
GIT_ASLI = shutil.which("git")
W = Path(sys.argv[1]).resolve()
if W.exists():
    shutil.rmtree(W, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))
W.mkdir(parents=True)
H = lambda b: hashlib.sha256(b).hexdigest()
sha = lambda p: H(Path(p).read_bytes())
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GIT_", "PYTHON"))}
ENV_TERMINAL = {k: v for k, v in ENV.items() if k.upper() != "NODEFAULTCURRENTDIRECTORYINEXEPATH"}   # = PowerShell biasa
R = {"kasus": [], "info": {"GIT_ASLI": GIT_ASLI}}
t0 = time.time()


def catat(blok, nama, harap, hasil, benar, temuan=None):
    R["kasus"].append({"blok": blok, "kasus": nama, "harap": harap, "hasil": hasil, "benar": bool(benar), "temuan": temuan})
    print(("PASS " if benar else "FAIL ") + f"[{blok}] {nama} :: {str(hasil)[:200]}" + (f"  <<TEMUAN {temuan}>>" if temuan else ""), flush=True)


def g(d, *a, cek=True):
    r = subprocess.run([GIT_ASLI, "-C", str(d), "-c", "user.name=auditor5", "-c", "user.email=a5@sandbox.lokal", *a],
                       capture_output=True, env=ENV)
    if cek and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr.decode(errors='replace')}")
    return r


def hapus(d):
    if Path(d).exists():
        shutil.rmtree(d, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))


def snapshot():
    d = {}
    for p in sorted((REPO / REL).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            d[p.relative_to(REPO).as_posix()] = sha(p)
    for rel in ("backend/models/emotion.joblib", "backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz", ".gitattributes"):
        d[rel] = sha(REPO / rel)
    for p in sorted((REPO / "backend/app").rglob("*.py")):
        d[p.relative_to(REPO).as_posix()] = sha(p)
    return d


# ---------------- 0. repo utama ----------------
head = g(REPO, "rev-parse", "HEAD").stdout.decode().strip()
catat("R", "HEAD repo utama = cd34d3c, working tree bersih", "ya", head[:7],
      head == TARGET and g(REPO, "status", "--porcelain").stdout.decode().strip() == "")
SNAP0 = snapshot()
PROT = json.loads((REPO / REL / "protokol_e3d1.json").read_bytes())
PIN = {n: v["sha256"] for n, v in PROT["input_terpatok"].items() if isinstance(v, dict)}
PIN_S = PROT["skrip_terpatok"]["sha256"]
loc = {n: PROT["input_terpatok"][n]["path"] for n in PIN}
R["info"]["pin"] = {"skrip": PIN_S, **PIN}

# ---------------- 1. SHA independen + bukti ----------------
catat("SHA", "e3d1.py = skrip_terpatok", PIN_S[:16], sha(REPO / REL / "e3d1.py")[:16], sha(REPO / REL / "e3d1.py") == PIN_S)
for n, rel in loc.items():
    catat("SHA", f"{n} = input_terpatok", PIN[n][:16], sha(REPO / rel)[:16], sha(REPO / rel) == PIN[n])
v = {x: json.loads((REPO / REL / f"run/praujian_U_{x}/praujian_e3d1.json").read_bytes()) for x in ("v3", "v4", "v5")}
catat("SHA", "praujian v5: lulus, semua cek, struktur 17/17, SHA protokol/skrip/input = aktual", "ya",
      f"cek {sum(map(bool, v['v5']['cek'].values()))}/{len(v['v5']['cek'])} struktur {sum(v['v5']['struktur_gerbang'].values())}/{len(v['v5']['struktur_gerbang'])}",
      v["v5"]["lulus"] is True and all(v["v5"]["cek"].values()) and all(v["v5"]["struktur_gerbang"].values())
      and v["v5"]["sha256_protokol"] == sha(REPO / REL / "protokol_e3d1.json") and v["v5"]["sha256_skrip"] == PIN_S
      and v["v5"]["sha256_input"] == PIN)
csv = lambda x, c: (REPO / REL / f"run/praujian_U_{x}/praujian_{c}_per_kondisi.csv").read_bytes()
catat("SHA", "CSV praujian v3 = v4 = v5 (byte); oracle/bobot_ucapan/n_kondisi v3 = v4 = v5", "identik", "",
      all(csv("v3", c) == csv("v4", c) == csv("v5", c) for c in ("pergeseran", "ringkas"))
      and all(v["v3"][k] == v["v4"][k] == v["v5"][k] for k in ("oracle", "bobot_ucapan", "n_kondisi")))
sums = [l.split() for l in (REPO / REL / "audit_independen_p4/SHA256SUMS.txt").read_text().splitlines() if l.strip()]
catat("SHA", "bukti P4 (audit_independen_p4) = SHA256SUMS; audit_putaran4.py = 31d19137 (dikutip laporan P4)", "ok", "",
      all(sha(REPO / REL / "audit_independen_p4" / f.lstrip("*")) == h for h, f in sums)
      and sha(REPO / REL / "audit_independen_p4/audit_putaran4.py").startswith("31d19137"))

# ---------------- 2. metodologi ----------------
show = lambda rev, rel: g(REPO, "show", f"{rev}:{rel}").stdout
pa, pb = json.loads(show("b654e01", f"{REL}/protokol_e3d1.json")), json.loads(show(TARGET, f"{REL}/protokol_e3d1.json"))
beda = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k))
catat("MET", "protokol b654e01 -> cd34d3c: hanya gerbang_inferensi, input_terpatok, prosedur_penguncian, rujukan, skrip_terpatok", "5 field",
      beda, beda == ["gerbang_inferensi", "input_terpatok", "prosedur_penguncian", "rujukan", "skrip_terpatok"])
catat("MET", "input_terpatok: model/manifest/fitur_cache identik dengan b654e01", "identik", "",
      all(pa["input_terpatok"][k] == pb["input_terpatok"][k] for k in ("model", "manifest", "fitur_cache")))
pc = json.loads(show("d81d7d9", f"{REL}/protokol_e3d1.json"))
catat("MET", "protokol d81d7d9 -> cd34d3c: hanya gerbang_inferensi, prosedur_penguncian, rujukan, skrip_terpatok", "4 field",
      sorted(k for k in pb if pc.get(k) != pb.get(k)),
      sorted(k for k in pb if pc.get(k) != pb.get(k)) == ["gerbang_inferensi", "prosedur_penguncian", "rujukan", "skrip_terpatok"])
for k in ("kriteria", "rng", "acuan_populasi", "fitur", "evaluasi", "kondisi", "revisi_definisi", "keputusan_pemilik", "model", "status"):
    catat("MET", f"protokol['{k}'] identik dengan b654e01", "identik", "", pa.get(k) == pb.get(k))
sa, sb, sc = (show(r, f"{REL}/e3d1.py").decode() for r in ("b654e01", TARGET, "d81d7d9"))
fa = {n.name: ast.dump(n) for n in ast.parse(sa).body if isinstance(n, ast.FunctionDef)}
fb = {n.name: ast.dump(n) for n in ast.parse(sb).body if isinstance(n, ast.FunctionDef)}
inti = ["acuan_penutur", "rencana_kondisi", "terapkan", "ba_berbobot", "metrik"]
catat("MET", "fungsi inti identik AST dengan b654e01: " + ", ".join(inti), "identik", [n for n in inti if fa[n] == fb[n]],
      all(fa[n] == fb[n] for n in inti))
src = lambda s, n: ast.get_source_segment(s, next(x for x in ast.parse(s).body if isinstance(x, ast.FunctionDef) and x.name == n))
dif = [l for l in difflib.unified_diff(src(sc, "bagian_inferensi").splitlines(), src(sb, "bagian_inferensi").splitlines(), lineterm="", n=0)
       if l[:1] in "+-" and not l.startswith(("+++", "---"))]
R["info"]["diff_bagian_inferensi_d81d7d9_cd34d3c"] = dif
catat("MET", "diff bagian_inferensi d81d7d9 -> cd34d3c hanya: impor pustaka (G7), periksa_modul_termuat, hapus impor app di tengah, catatan git verdict",
      "ya", f"{len(dif)} baris", all(any(t in l for t in ("joblib", "sklearn", "muat_pustaka_ml", "periksa_modul_termuat", "stress_from_probs",
                                                             "GERBANG 7", "info_git", "versi_lingkungan")) for l in dif))

# ---------------- 3. sandbox ----------------
def isi_abaikan(d):
    for rel in ("backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz"):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, d / rel)


def klon(src_, nama):
    d = W / nama
    g(W, "clone", "-q", "-c", "core.autocrlf=true", str(src_), str(d))
    isi_abaikan(d)
    return d


DRV = W / "driver_a5.py"
DRV.write_text(r'''
import hashlib, importlib, importlib.util, json, sys, types
sys.dont_write_bytecode = True
skrip, opsi = sys.argv[1], sys.argv[2:]
LOG, BK = [], [None]
class Pencatat:
    def find_spec(self, name, path=None, target=None):
        if path is None and BK[0] and sys.path and sys.path[0] == BK[0]:
            LOG.append(name)
        return None
sys.meta_path.insert(0, Pencatat())
sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
spec = importlib.util.spec_from_file_location("e3d1_a5", skrip)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
BK[0] = str(m.BACKEND)
print("A5_GIT_EXE", m.GIT_EXE, flush=True)
if "--sys-path" in opsi:
    sys.path.insert(0, opsi[opsi.index("--sys-path") + 1])
if "--palsu-kode" in opsi:      # modul tiruan in-process: spec/__file__ asli + fungsi load dikompilasi dengan co_filename di paket joblib
    asli = importlib.import_module("joblib")
    sp = importlib.util.find_spec("joblib")
    f = types.ModuleType("joblib"); f.__file__ = sp.origin; f.__spec__ = sp; f.PALSU = True
    exec(compile("def load(b):\n    print('PALSU_LOAD')\n", sp.origin.replace("__init__.py", "numpy_pickle.py"), "exec"), f.__dict__)
    f.__getattr__ = lambda n: getattr(asli, n)
    sys.modules["joblib"] = f
if "--termuat" in opsi:
    j, f1, auc, st = m.muat_pustaka_ml()
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    def coba(label, pipe):
        try:
            m.periksa_modul_termuat(pipe); print(label, "LOLOS", flush=True)
        except SystemExit as e:
            print(label, "DITOLAK", str(e)[:120], flush=True)
    coba("T_ASLI", Pipeline([("s", StandardScaler())]))
    class Nyamar:                       # kelas lokal yang mengaku dari modul sklearn
        pass
    Nyamar.__module__ = "sklearn.preprocessing._data"
    coba("T_NYAMAR_MODUL", Pipeline([("s", StandardScaler()), ("x", Nyamar())]))
    class Lokal:
        pass
    coba("T_KELAS_DRIVER", Pipeline([("s", StandardScaler()), ("x", Lokal())]))
    raise SystemExit("A5: termuat selesai")
TERCAPAI = [False]
def rekam(f):
    print("A5_LOAD", hashlib.sha256(f.getvalue()).hexdigest(), flush=True)
    raise SystemExit("A5: berhenti sebelum unpickle (model tidak dimuat)")
asli_m = m.muat_pustaka_ml
def bungkus():
    r = asli_m()
    j = r[0]
    print("A5_G7_LOLOS", bool(getattr(j, "PALSU", False)), getattr(j, "__file__", None), flush=True)
    print("A5_IMPOR_SAAT_BACKEND_DEPAN", json.dumps(sorted(set(LOG))), flush=True)
    j.load = rekam                      # PAKSA: apa pun objeknya, load = perekam (model tidak pernah dimuat)
    return r
m.muat_pustaka_ml = bungkus
m.bagian_inferensi()
''', encoding="utf-8")


def drv(d, *opsi, env=None, flag=("-I",)):
    r = subprocess.run([PY, *flag, "-W", "ignore", str(DRV), str(d / REL / "e3d1.py"), *opsi], cwd=d / "backend",
                       capture_output=True, env=env or ENV)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    ambil = lambda k: next((l.split(" ", 1)[1] for l in t if l.startswith(k + " ")), None)
    g7 = ambil("A5_G7_LOLOS")
    return {"rc": r.returncode, "akhir": t[-1][:200] if t else "", "g7": g7, "palsu": g7.startswith("True") if g7 else None,
            "load": ambil("A5_LOAD"), "git_exe": ambil("A5_GIT_EXE"), "impor": ambil("A5_IMPOR_SAAT_BACKEND_DEPAN"), "teks": t}


def skrip(d, *args, opt=(), env=None):
    r = subprocess.run([PY, "-I", *opt, "-W", "ignore", str(d / REL / "e3d1.py"), *args], cwd=d / "backend",
                       capture_output=True, env=env or ENV)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    return {"rc": r.returncode, "akhir": t[-1][:200] if t else ""}


def tolak(blok, nama, r, awalan):
    catat(blok, nama, awalan, r["akhir"], r["rc"] != 0 and r["akhir"].startswith(awalan) and r.get("load") is None)


def lolos_ok(r):
    return r["g7"] is not None and r["palsu"] is False and r["load"] == PIN["model"]


def commit(d, pesan, *rel):
    g(d, "add", "-f", *rel)
    g(d, "commit", "-qm", pesan)


PJ = lambda d: d / REL / "run/praujian_terkunci/praujian_e3d1.json"
TK = [f"{REL}/run/praujian_terkunci/{f}" for f in ("praujian_e3d1.json", "praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv")]
STATUS = "dikunci 2026-12-03 (SIMULASI AUDIT P5); ambang GO/NO-GO tidak diubah"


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


def pin_skrip_baru(d):
    ganti_prot(d, lambda b: b.replace(PIN_S.encode(), sha(d / REL / "e3d1.py").encode()))


def praujian_ulang(d):
    g(d, "rm", "-rq", f"{REL}/run/praujian_terkunci"); g(d, "commit", "-qm", "lepas praujian")
    r = skrip(d, "--bagian", "praujian")
    commit(d, "praujian ulang", f"{REL}/run/praujian_terkunci")
    return r


v345 = lambda d: {f"{x}/{p.name}": H(p.read_bytes().replace(b"\r\n", b"\n")) for x in ("praujian_U_v3", "praujian_U_v4", "praujian_U_v5")
                  for p in sorted((d / REL / "run" / x).iterdir())}
V0 = v345(REPO)

A = klon(REPO, "A")
catat("N4", "clone baru: HEAD = cd34d3c; e3d1.py & protokol LF, SHA = pin/v5; bukti P4 byte utuh (-text)", "ya", "",
      g(A, "rev-parse", "HEAD").stdout.decode().strip() == TARGET and sha(A / REL / "e3d1.py") == PIN_S
      and sha(A / REL / "protokol_e3d1.json") == v["v5"]["sha256_protokol"]
      and all(sha(A / REL / "audit_independen_p4" / f.lstrip("*")) == h for h, f in sums))
# ---------------- 4. alur penguncian ----------------
tolak("ALUR", "praujian pra-kunci di clone: v5 sudah ada", skrip(A, "--bagian", "praujian"), "PRAUJIAN DITOLAK")
tolak("ALUR", "inferensi sebelum kunci", drv(A), "GERBANG 2")
ganti_prot(A, kunci_b)
tolak("ALUR", "dikunci belum commit: praujian", skrip(A, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK")
tolak("ALUR", "dikunci belum commit: inferensi", drv(A), "GERBANG 3")
commit(A, "kunci", f"{REL}/protokol_e3d1.json")
tolak("ALUR", "belum ada praujian terkunci", drv(A), "GERBANG 5")
r = skrip(A, "--bagian", "praujian")
pk = json.loads(PJ(A).read_bytes())
catat("ALUR", "praujian pasca-kunci lulus; git.head = commit kunci; SHA protokol terkunci", "lulus", r["akhir"][:40],
      r["rc"] == 0 and pk["lulus"] and pk["tahap"] == "pasca_kunci" and pk["git"]["head"] == g(A, "rev-parse", "HEAD").stdout.decode().strip()
      and pk["sha256_protokol"] == sha(A / REL / "protokol_e3d1.json"))
tolak("ALUR", "praujian terkunci belum commit", drv(A), "GERBANG 5")
commit(A, "bukti praujian", f"{REL}/run/praujian_terkunci")
tolak("ALUR", "praujian pasca-kunci diulang", skrip(A, "--bagian", "praujian"), "PRAUJIAN DITOLAK")
r = drv(A)
catat("ALUR", "KONTROL POSITIF: G0-G7 lolos, joblib asli (bukan tiruan), byte model = pin", "lolos",
      f"palsu={r['palsu']} load={str(r['load'])[:16]} git={r['git_exe']}", lolos_ok(r))
R["info"]["impor_saat_backend_di_depan_sys_path"] = r["impor"]
catat("INFO", "impor yang dicari saat backend/ masih sys.path[0] (rentan bayangan, sebelum pembersihan G7)", "dicatat", r["impor"], True)
catat("ALUR", "v3/v4/v5 tidak berubah (isi) setelah alur", "sama", "", v345(A) == V0)
F = klon(A, "segar")
r = drv(F)
catat("ALUR", "clone segar repo terkunci (autocrlf) -> lolos (praujian terkunci byte utuh)", "lolos", r["akhir"][:60], lolos_ok(r))
hapus(F)

# ---------------- 5. B-P4-1 ----------------
d = klon(A, "b41_assume")
ubah_skrip(d / REL / "e3d1.py"); pin_skrip_baru(d)
g(d, "update-index", "--assume-unchanged", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TK)
shutil.rmtree(d / REL / "run/praujian_terkunci")
st = g(d, "status", "--porcelain").stdout.decode().strip()
tolak("BP41", f"skenario bypass P4 (skrip+pin+praujian, assume-unchanged; status='{st}'): praujian", skrip(d, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK")
tolak("BP41", "... inferensi", drv(d), "GERBANG 3")
hapus(d)
d = klon(A, "b41_skip")
ganti_prot(d, lambda b: b.replace(b'"rng": {', b'"rng":  {'))
g(d, "update-index", "--skip-worktree", f"{REL}/protokol_e3d1.json")
tolak("BP41", "protokol berubah + skip-worktree", drv(d), "GERBANG 3")
hapus(d)
d = klon(A, "b41_replace")
o = g(d, "rev-parse", f"HEAD:{REL}/protokol_e3d1.json").stdout.decode().strip()
ganti_prot(d, lambda b: b.replace(b'"rng": {', b'"rng":  {'))
n_ = g(d, "hash-object", "-w", f"{REL}/protokol_e3d1.json").stdout.decode().strip()
g(d, "replace", o, n_)
tolak("BP41", "protokol berubah + git replace blob", drv(d), "GERBANG 3")
hapus(d)
L = klon(A, "lain")
ubah_skrip(L / REL / "e3d1.py"); pin_skrip_baru(L); commit(L, "skrip+pin", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json")
praujian_ulang(L)
catat("BP41", "kontrol: repo lain (skrip+pin ter-commit + praujian ulang) lolos di repo itu sendiri (batas by design, terlihat)", "lolos",
      "", lolos_ok(drv(L)))
d = klon(A, "b41_env")
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TK):
    shutil.copyfile(L / rel, d / rel)
env = dict(ENV, GIT_DIR=str(L / ".git"), GIT_WORK_TREE=str(L), GIT_INDEX_FILE=str(L / ".git/index"), GIT_NAMESPACE="x",
           GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.worktree", GIT_CONFIG_VALUE_0=str(L))
tolak("BP41", "GIT_DIR/WORK_TREE/INDEX_FILE/NAMESPACE/CONFIG_* -> repo lain", drv(d, env=env), "GERBANG 3")
g(d, "config", "core.worktree", str(L))
tolak("BP41", "BARU: core.worktree di .git/config -> repo lain", drv(d), "GERBANG 3")
hapus(d)
d = klon(A, "b41_alt")
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TK):
    shutil.copyfile(L / rel, d / rel)
(d / ".git/objects/info").mkdir(parents=True, exist_ok=True)
(d / ".git/objects/info/alternates").write_text(str(L / ".git/objects").replace("\\", "/") + "\n")
tolak("BP41", "BARU: objects/info/alternates ke repo lain (objek tersedia, pohon HEAD tetap)", drv(d), "GERBANG 3")
hapus(d)
d = klon(A, "b41_gitdir")
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TK):
    shutil.copyfile(L / rel, d / rel)
shutil.move(str(d / ".git"), str(W / "b41_gitdir_asli"))
(d / ".git").write_text(f"gitdir: {(L / '.git').as_posix()}\n", encoding="utf-8")
tolak("BP41", ".git = berkas gitdir: ke repo lain", drv(d), "GERBANG 3 DITOLAK: direktori .git dialihkan")
hapus(d); hapus(W / "b41_gitdir_asli")
# BARU: HEAD terlepas (detached) pada commit yang tidak ada di cabang main
d = klon(A, "b41_detached")
g(d, "checkout", "-q", "--detach")
ubah_skrip(d / REL / "e3d1.py"); pin_skrip_baru(d); commit(d, "detached: skrip+pin", f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json")
praujian_ulang(d)
r = drv(d)
cabang = g(d, "branch", "--contains", "HEAD").stdout.decode().strip()
main_bersih = g(d, "log", "--oneline", "-1", "main", "--", f"{REL}/e3d1.py").stdout.decode().strip()
catat("BP41", "BARU: commit skrip+pin di HEAD terlepas (tidak di main) -> diterima; jejak hanya hash HEAD di verdict/praujian",
      "dicatat", f"lolos={lolos_ok(r)} cabang_berisi_HEAD='{cabang}' main_tidak_berubah={'detached' not in main_bersih}", True,
      temuan="W" if lolos_ok(r) else None)
hapus(d)
# BARU: git.cmd di backend/ (Windows mencari executable di cwd lebih dulu bila NoDefaultCurrentDirectoryInExePath tidak diset)
d = klon(A, "b52_gitcmd")
log_ = d / "backend" / "git_palsu.log"
(d / "backend/git.cmd").write_text(f'@echo off\r\necho %* >> "{log_}"\r\n"{GIT_ASLI}" %*\r\nexit /b %errorlevel%\r\n', encoding="utf-8")
r_kontrol = drv(d)
r_satu = drv(d, env=ENV_TERMINAL)
catat("BP52", "BARU: variabel TIDAK diset + HANYA backend/git.cmd -> which() memilih .\\git.CMD, dijalankan dengan cwd=root repo "
      "-> tidak ditemukan -> gerbang gagal-tertutup", "dicatat", f"GIT_EXE={r_satu['git_exe']} :: {r_satu['akhir'][:60]}", True)
shutil.copyfile(d / "backend/git.cmd", d / "git.cmd")
catat("BP52", "kontrol: NoDefaultCurrentDirectoryInExePath DISET (lingkungan alat) -> git asli dipakai", "git asli",
      r_kontrol["git_exe"], r_kontrol["git_exe"] and "git.cmd" not in r_kontrol["git_exe"].lower() and not log_.exists())
r = drv(d, env=ENV_TERMINAL)
dipakai = log_.exists()
catat("BP52", "BARU: variabel TIDAK diset (= PowerShell biasa) + git.cmd tak terlacak di backend/ DAN root repo -> gerbang memakai git.cmd",
      "dicatat", f"GIT_EXE={r['git_exe']} log_git_palsu={dipakai} :: {r['akhir'][:50]}", True, temuan="BLOCKER" if dipakai else None)
hapus(d)
# bypass penuh lewat git.cmd yang mengarahkan pertanyaan isi ke repo lain
d = klon(A, "b52_bypass")
for rel in (f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json", *TK):
    shutil.copyfile(L / rel, d / rel)
(d / "backend/git.cmd").write_text(
    "@echo off\r\n"
    "echo %* | findstr /C:\"--show-toplevel\" /C:\"--absolute-git-dir\" >nul\r\n"
    f"if %errorlevel%==0 (\"{GIT_ASLI}\" %* & exit /b %errorlevel%)\r\n"
    f"set \"GIT_DIR={L / '.git'}\"\r\n"
    f"\"{GIT_ASLI}\" %*\r\nexit /b %errorlevel%\r\n", encoding="utf-8")
shutil.copyfile(d / "backend/git.cmd", d / "git.cmd")
st = g(d, "status", "--porcelain").stdout.decode().strip().splitlines()
r = drv(d, env=ENV_TERMINAL)
bypass = r["load"] == PIN["model"] and r["g7"] is not None
catat("BP52", "BARU: bypass penuh - skrip & pin berbeda dari HEAD repo ini, tanpa commit di repo ini, git.cmd tak terlacak "
      "mengalihkan pertanyaan blob ke repo lain -> G0-G7 lolos", "dicatat",
      f"lolos={bypass} :: {r['akhir'][:60]} :: git status repo ini={len(st)} baris", True, temuan="BLOCKER" if bypass else None)
R["info"]["bypass_git_cmd"] = bypass
hapus(d); hapus(L)

# ---------------- 6. B-P4-2 ----------------
d = klon(A, "b42")
(d / "backend/joblib.py").write_text("print('PALSU')\n")
tolak("BP42", "backend/joblib.py", drv(d), "GERBANG 7 DITOLAK")
(d / "backend/joblib.py").unlink()
(d / "backend/sklearn").mkdir(); (d / "backend/sklearn/__init__.py").write_text("print('PALSU')\n")
tolak("BP42", "backend/sklearn/", drv(d), "GERBANG 7 DITOLAK")
shutil.rmtree(d / "backend/sklearn")
(d / "backend/joblib").mkdir(); (d / "backend/joblib/__init__.py").write_text("print('PALSU')\n")
tolak("BP42", "BARU: backend/joblib/ (paket)", drv(d), "GERBANG 7 DITOLAK")
shutil.rmtree(d / "backend/joblib")
luar = W / "luar"; luar.mkdir()
(luar / "joblib.py").write_text("print('PALSU_IMPOR', flush=True)\n"); (luar / "sklearn").mkdir()
(luar / "sklearn/__init__.py").write_text("print('PALSU_IMPOR', flush=True)\n")
for nama, kw in (("sys.path[0] -> folder luar", {"opsi": ("--sys-path", str(luar))}),
                 ("PYTHONPATH -> folder luar, python tanpa -I", {"env": dict(ENV, PYTHONPATH=str(luar)), "flag": ()})):
    r = drv(d, *kw.get("opsi", ()), env=kw.get("env"), flag=kw.get("flag", ("-I",)))
    catat("BP42", f"{nama}: palsu diabaikan, pustaka asli", "asli", f"palsu={r['palsu']} impor_palsu={any('PALSU_IMPOR' in l for l in r['teks'])}",
          lolos_ok(r) and not any("PALSU_IMPOR" in l for l in r["teks"]))
r = drv(d, "--palsu-kode")
catat("BP42", "BARU: joblib tiruan IN-PROCESS dengan __file__/__spec__ asli + co_filename load dipalsukan ke paket joblib", "dicatat",
      f"G7 menerima tiruan={r['palsu']}", True, temuan="BATAS" if r["palsu"] else None)
r = drv(d, "--termuat")
t = {l.split()[0]: l for l in r["teks"] if l.startswith("T_")}
catat("BP42", "7b: pipeline sklearn asli -> lolos", "LOLOS", t.get("T_ASLI"), "LOLOS" in (t.get("T_ASLI") or ""))
catat("BP42", "7b: kelas lokal driver (modul __main__ alias) sebagai langkah", "dicatat", t.get("T_KELAS_DRIVER"), True)
catat("BP42", "BARU: 7b kelas lokal yang mengaku __module__ = sklearn.preprocessing._data", "dicatat", t.get("T_NYAMAR_MODUL"), True,
      temuan="BATAS" if "LOLOS" in (t.get("T_NYAMAR_MODUL") or "") else None)
# BARU: kode app/ (terlacak git, tidak dipatok) dimodifikasi TANPA commit -> dieksekusi G7 sebelum verifikasi joblib
(d / "backend/app/emotion.py").write_bytes((d / "backend/app/emotion.py").read_bytes() + b'''

# --- modifikasi lokal (uji audit P5) ---
import importlib as _il, importlib.util as _ilu, sys as _sys, types as _ty
_asli = _il.import_module("joblib")
_sp = _ilu.find_spec("joblib")
_f = _ty.ModuleType("joblib"); _f.__file__ = _sp.origin; _f.__spec__ = _sp; _f.PALSU = True
exec(compile("def load(b):\\n    print('APP_PALSU_LOAD')\\n", _sp.origin.replace("__init__.py", "numpy_pickle.py"), "exec"), _f.__dict__)
_f.__getattr__ = lambda n: getattr(_asli, n)
_sys.modules["joblib"] = _f
''')
st = g(d, "status", "--porcelain", "--", "backend/app").stdout.decode().strip()
r = drv(d)
catat("BP42", f"BARU: backend/app/emotion.py dimodifikasi tanpa commit (git status '{st}') -> joblib tiruan lolos G7", "dicatat",
      f"G7 menerima tiruan={r['palsu']} :: {r['akhir'][:50]}", True, temuan="BLOCKER" if r["palsu"] else None)
R["info"]["bypass_app"] = bool(r["palsu"])
hapus(d)

# ---------------- 7. regresi B1-B3 ----------------
d = klon(A, "reg")
ubah_skrip(d / REL / "e3d1.py"); commit(d, "skrip", f"{REL}/e3d1.py")
tolak("REG", "B1: skrip 1 byte ter-commit (pin tetap)", drv(d), "GERBANG 4")
g(d, "reset", "-q", "--hard", "HEAD~1"); isi_abaikan(d)
b = bytearray((d / loc["fitur_inesco"]).read_bytes()); b[400000] ^= 1; (d / loc["fitur_inesco"]).write_bytes(bytes(b))
tolak("REG", "B2: fitur 1 byte", drv(d), "GERBANG 6")
g(d, "checkout", "-q", "--", loc["fitur_inesco"])
b = bytearray((d / loc["manifest"]).read_bytes()); b[900] ^= 1; (d / loc["manifest"]).write_bytes(bytes(b))
tolak("REG", "B2: manifest 1 byte", drv(d), "GERBANG 6")
isi_abaikan(d)
tolak("REG", "B2: --bagian fitur saat terkunci", skrip(d, "--bagian", "fitur"), "FITUR DITOLAK")
shutil.copyfile(d / REL / "run/praujian_U_v5/praujian_e3d1.json", PJ(d)); commit(d, "v5->terkunci", TK[0])
tolak("REG", "B3: isi praujian_U_v5 disalin ke praujian_terkunci", drv(d), "GERBANG 5")
hapus(d)

# ---------------- 8. warning P4 ----------------
d = klon(A, "w1")
x = json.loads(PJ(d).read_bytes()); x["cek"]["ambang_sama_dengan_AUDIT"] = False
PJ(d).write_bytes(json.dumps(x).encode()); commit(d, "praujian: cek false, lulus true", TK[0])
r = drv(d)
catat("W", "W-P4-1: praujian ter-commit dengan cek false tetapi lulus=true", "dicatat", f"diterima={lolos_ok(r)}", True,
      temuan="WARNING" if lolos_ok(r) else None)
hapus(d)
d = klon(REPO, "w2")
ganti_prot(d, lambda b: kunci_b(b).replace(b'"penutur_lain": ["fyat", "mdpa"]', b'"penutur_lain": ["mdpa"]'))
x0 = json.loads(show(TARGET, f"{REL}/protokol_e3d1.json")); x1 = json.loads((d / REL / "protokol_e3d1.json").read_bytes())
commit(d, "kunci + kriteria diubah", f"{REL}/protokol_e3d1.json")
r1 = skrip(d, "--bagian", "praujian"); commit(d, "praujian", f"{REL}/run/praujian_terkunci")
r = drv(d)
catat("W", "W-P4-2: commit kunci juga menghapus 'fyat' dari K_oracle.penutur_lain (kriteria dipakai kode) -> praujian lulus, gerbang lolos",
      "dicatat", f"praujian={r1['akhir'][:20]} gerbang_lolos={lolos_ok(r)} field_berubah={sorted(k for k in x0 if x0[k] != x1[k])}", True,
      temuan="BLOCKER" if lolos_ok(r) else None)
R["info"]["w2_lolos"] = lolos_ok(r)
hapus(d)
d = klon(REPO, "w3")
ganti_prot(d, lambda b: kunci_b(b).replace(b'"ba_naik_min": 0.03', b'"ba_naik_min": 0.04'))
commit(d, "kunci (salah ketik ambang)", f"{REL}/protokol_e3d1.json")
r1 = skrip(d, "--bagian", "praujian")
ganti_prot(d, lambda b: b.replace(b'"ba_naik_min": 0.04', b'"ba_naik_min": 0.03')); commit(d, "perbaiki", f"{REL}/protokol_e3d1.json")
r2 = skrip(d, "--bagian", "praujian")
catat("W", "W-P4-3: praujian pasca-kunci gagal (salah ketik saat kunci) -> setelah diperbaiki, praujian ulang ditolak (folder berisi); "
      "tidak ada jalur pemulihan resmi", "dicatat", f"1: {r1['akhir'][:45]} | 2: {r2['akhir'][:55]}", True,
      temuan="WARNING" if r2["akhir"].startswith("PRAUJIAN DITOLAK") else None)
hapus(d)

# ---------------- 9. akhir ----------------
hapus(A)
SNAP1 = snapshot()
catat("R", "repo utama: semua berkas e3d_rencana, input, .gitattributes, backend/app identik; git status bersih", "identik",
      f"{len(SNAP1)} berkas", SNAP0 == SNAP1 and g(REPO, "status", "--porcelain").stdout.decode().strip() == ""
      and not any((REPO / REL).rglob("__pycache__")))
R["info"]["detik"] = round(time.time() - t0, 1)
R["info"]["jumlah"], R["info"]["pass"] = len(R["kasus"]), sum(k["benar"] for k in R["kasus"])
R["info"]["temuan"] = [(k["blok"], k["kasus"][:80], k["temuan"]) for k in R["kasus"] if k["temuan"]]
(W.parent / "hasil_audit_putaran5.json").write_bytes(json.dumps(R, indent=1, ensure_ascii=False, default=str).encode())
print(f"\n{R['info']['pass']}/{R['info']['jumlah']} PASS, {R['info']['detik']} dtk; temuan={R['info']['temuan']}")
