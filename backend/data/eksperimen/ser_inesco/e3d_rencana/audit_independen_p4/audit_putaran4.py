"""Audit independen E3-D1 putaran 4 (commit d81d7d9). READ-ONLY terhadap repo utama.
Sandbox = `git clone` BARU dari repo utama (core.autocrlf=true), bukan salinan folder. Input yang di-gitignore (manifest,
fitur_cache) disalin. Stub joblib.py / sklearn/ (tak terlacak) di backend sandbox: joblib.load mencatat SHA byte lalu
berhenti -> model asli TIDAK di-unpickle. Penguncian hanya disimulasikan di sandbox.
Pemakaian: python -I audit_putaran4.py <folder_kerja>"""
import builtins, copy, difflib, ast, hashlib, importlib.util, json, os, pathlib, re, shutil, stat, subprocess, sys, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
REPO = Path(r"C:\Users\NITRO 5\Downloads\echomirror\echomirror")
TARGET = "d81d7d92f4197e73c76d256cec2d4815711703aa"
SEBELUM = "b654e01"
REL = "backend/data/eksperimen/ser_inesco/e3d_rencana"
PY = str(REPO / "backend/data/tts-lab/.venv/Scripts/python.exe")
W = Path(sys.argv[1]).resolve()
if W.exists():
    shutil.rmtree(W, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))
W.mkdir(parents=True)
H = lambda b: hashlib.sha256(b).hexdigest()
sha = lambda p: H(Path(p).read_bytes())
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHON"))}
R = {"kasus": [], "info": {}}
t0 = time.time()


def g(d, *a, cek=True):
    r = subprocess.run(["git", "-C", str(d), "-c", "user.name=auditor4", "-c", "user.email=a4@sandbox.lokal", *a],
                       capture_output=True, env=ENV)
    if cek and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr.decode(errors='replace')}")
    return r


def catat(blok, nama, harap, hasil, benar, catatan=""):
    R["kasus"].append({"blok": blok, "kasus": nama, "harap": harap, "hasil": hasil, "benar": bool(benar), "catatan": catatan})
    print(("PASS " if benar else "FAIL ") + f"[{blok}] {nama} :: {str(hasil)[:170]}", flush=True)


# ---------------- 0. repo utama: kondisi + snapshot SHA (harus identik di akhir) ----------------
def snapshot():
    d = {}
    for p in sorted((REPO / REL).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            d[p.relative_to(REPO).as_posix()] = sha(p)
    for rel in ("backend/models/emotion.joblib", "backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz", ".gitattributes"):
        d[rel] = sha(REPO / rel)
    return d


head = g(REPO, "rev-parse", "HEAD").stdout.decode().strip()
bersih = g(REPO, "status", "--porcelain").stdout.decode().strip() == ""
catat("R", "HEAD repo utama = d81d7d9 dan working tree bersih", "ya", f"{head[:7]} bersih={bersih}", head == TARGET and bersih)
SNAP0 = snapshot()
PROT = json.loads((REPO / REL / "protokol_e3d1.json").read_bytes())
PIN = {n: v["sha256"] for n, v in PROT["input_terpatok"].items() if isinstance(v, dict)}
PIN_S = PROT["skrip_terpatok"]["sha256"]
R["info"]["pin"] = {"skrip": PIN_S, **PIN}

# ---------------- 1. SHA independen di repo utama ----------------
catat("SHA", "e3d1.py = skrip_terpatok", PIN_S[:16], sha(REPO / REL / "e3d1.py")[:16], sha(REPO / REL / "e3d1.py") == PIN_S)
loc = {"model": "backend/models/emotion.joblib", "manifest": "backend/data/inesco/manifest.csv",
       "fitur_cache": "backend/data/fitur_cache.npz", "fitur_inesco": f"{REL}/run/fitur_inesco_em1.npz"}
for n, rel in loc.items():
    catat("SHA", f"{n} aktual = input_terpatok; path protokol = {rel}", PIN[n][:16], sha(REPO / rel)[:16],
          sha(REPO / rel) == PIN[n] and PROT["input_terpatok"][n]["path"] == rel)
pu4 = json.loads((REPO / REL / "run/praujian_U_v4/praujian_e3d1.json").read_bytes())
catat("SHA", "praujian v4: lulus, semua cek true, SHA protokol/skrip/input = aktual, tahap pra_kunci",
      "ya", f"lulus={pu4['lulus']} cek={sum(map(bool, pu4['cek'].values()))}/{len(pu4['cek'])}",
      pu4["lulus"] is True and all(pu4["cek"].values()) and pu4["sha256_protokol"] == sha(REPO / REL / "protokol_e3d1.json")
      and pu4["sha256_skrip"] == PIN_S and pu4["sha256_input"] == PIN and pu4["tahap"] == "pra_kunci")
catat("SHA", "fitur_inesco pin = SHA fitur yang dicatat praujian v3 (berkas tidak berubah sejak ekstraksi)", "sama",
      json.loads((REPO / REL / "run/praujian_U_v3/praujian_e3d1.json").read_bytes())["sha256_fitur_npz"][:16],
      json.loads((REPO / REL / "run/praujian_U_v3/praujian_e3d1.json").read_bytes())["sha256_fitur_npz"] == PIN["fitur_inesco"])

# ---------------- 2. metodologi: b654e01 vs d81d7d9 ----------------
show = lambda rev, rel: g(REPO, "show", f"{rev}:{rel}").stdout
p_lama, p_baru = json.loads(show(SEBELUM, f"{REL}/protokol_e3d1.json")), json.loads(show(TARGET, f"{REL}/protokol_e3d1.json"))
beda = sorted(k for k in set(p_lama) | set(p_baru) if p_lama.get(k) != p_baru.get(k))
catat("MET", "field protokol yang berbeda hanya: gerbang_inferensi, input_terpatok, prosedur_penguncian, rujukan, skrip_terpatok",
      "5 field", beda, beda == ["gerbang_inferensi", "input_terpatok", "prosedur_penguncian", "rujukan", "skrip_terpatok"])
catat("MET", "input_terpatok: model/manifest/fitur_cache identik; hanya fitur_inesco + catatan ditambah/diubah", "ya",
      sorted(k for k in set(p_lama["input_terpatok"]) | set(p_baru["input_terpatok"]) if p_lama["input_terpatok"].get(k) != p_baru["input_terpatok"].get(k)),
      sorted(k for k in set(p_lama["input_terpatok"]) | set(p_baru["input_terpatok"]) if p_lama["input_terpatok"].get(k) != p_baru["input_terpatok"].get(k)) == ["catatan", "fitur_inesco"])
for k in ("kriteria", "rng", "acuan_populasi", "fitur", "evaluasi", "kondisi", "keputusan_pemilik", "revisi_definisi", "model"):
    if k in p_lama:
        catat("MET", f"protokol['{k}'] identik", "identik", "identik" if p_lama[k] == p_baru[k] else "BERBEDA", p_lama[k] == p_baru[k])
s_lama, s_baru = show(SEBELUM, f"{REL}/e3d1.py").decode(), show(TARGET, f"{REL}/e3d1.py").decode()
fl = {n.name: ast.dump(n) for n in ast.parse(s_lama).body if isinstance(n, ast.FunctionDef)}
fb = {n.name: ast.dump(n) for n in ast.parse(s_baru).body if isinstance(n, ast.FunctionDef)}
sama = sorted(n for n in fl if n in fb and fl[n] == fb[n])
ubah = sorted(n for n in fl if n in fb and fl[n] != fb[n])
R["info"]["fungsi_identik_ast"], R["info"]["fungsi_berubah"], R["info"]["fungsi_baru"] = sama, ubah, sorted(set(fb) - set(fl))
wajib_sama = {"acuan_penutur", "rencana_kondisi", "terapkan", "ba_berbobot", "metrik", "pasang_penjaga_impor"}
catat("MET", "fungsi metodologi identik AST: acuan_penutur (definisi U), rencana_kondisi (kondisi+RNG+pembagian), terapkan, "
      "ba_berbobot, metrik", "identik", sorted(wajib_sama & set(sama)), wajib_sama <= set(sama))
# bagian_inferensi: baris yang berubah hanya IO/gerbang/catatan verdict
src = lambda s, n: ast.get_source_segment(s, next(x for x in ast.parse(s).body if isinstance(x, ast.FunctionDef) and x.name == n))
dif = [l for l in difflib.unified_diff(src(s_lama, "bagian_inferensi").splitlines(), src(s_baru, "bagian_inferensi").splitlines(), lineterm="", n=0)
       if l[:1] in "+-" and not l.startswith(("+++", "---"))]
R["info"]["diff_bagian_inferensi"] = dif
izin = ("periksa_gerbang_inferensi()", "muat_fitur(df,", "G_integritas", "sha256_protokol", "sha256_input", "versi_lingkungan")
catat("MET", "diff bagian_inferensi hanya baris gerbang / sumber byte fitur / G_integritas / catatan SHA verdict", "ya",
      f"{len(dif)} baris", all(any(t in l for t in izin) for l in dif))
c3 = [(REPO / REL / f"run/praujian_U_{v}/praujian_{c}_per_kondisi.csv").read_bytes() for v in ("v3", "v4") for c in ("pergeseran", "ringkas")]
catat("MET", "CSV praujian v4 identik byte dengan v3 (kondisi, pergeseran, undian)", "identik", "", c3[0] == c3[2] and c3[1] == c3[3])
pu3 = json.loads((REPO / REL / "run/praujian_U_v3/praujian_e3d1.json").read_bytes())
catat("MET", "oracle, bobot ucapan (definisi U), n_kondisi v4 = v3", "sama", {p: round(v["geser_st"], 4) for p, v in pu4["oracle"].items()},
      pu4["oracle"] == pu3["oracle"] and pu4["bobot_ucapan"] == pu3["bobot_ucapan"] and pu4["n_kondisi"] == pu3["n_kondisi"])
lama_terlacak = [l for l in g(REPO, "diff", "--name-status", SEBELUM, TARGET, "--", REL).stdout.decode().splitlines()]
catat("MET", "b654e01..d81d7d9 di e3d_rencana: hanya M e3d1.py, M protokol, A berkas baru (tidak ada M/D bukti lama)", "ya", lama_terlacak,
      all(l.startswith("A\t") or l.split("\t")[1].endswith(("e3d1.py", "protokol_e3d1.json")) for l in lama_terlacak))


# ---------------- 3. sandbox: git clone baru ----------------
def klon(src, nama):
    d = W / nama
    g(W, "clone", "-q", "-c", "core.autocrlf=true", str(src), str(d))
    for rel in ("backend/data/inesco/manifest.csv", "backend/data/fitur_cache.npz"):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, d / rel)
    (d / "backend/joblib.py").write_text(
        "import hashlib\ndef load(f):\n    print('AUDIT4_STUB_LOAD', hashlib.sha256(f.getvalue()).hexdigest(), flush=True)\n"
        "    raise SystemExit('AUDIT4_STUB: berhenti, model tidak di-unpickle')\n", encoding="utf-8")
    (d / "backend/sklearn").mkdir()
    (d / "backend/sklearn/__init__.py").write_text("", encoding="utf-8")
    (d / "backend/sklearn/metrics.py").write_text("def f1_score(*a, **k): return 0.0\ndef roc_auc_score(*a, **k): return 0.0\n", encoding="utf-8")
    return d


def hapus(d):
    shutil.rmtree(d, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))


def jalan(d, *args, opt=()):
    r = subprocess.run([PY, "-I", *opt, "-W", "ignore", str(d / REL / "e3d1.py"), *args], cwd=d / "backend",
                       capture_output=True, env=ENV)
    t = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip().splitlines()
    stub = [l.split()[1] for l in t if l.startswith("AUDIT4_STUB_LOAD")]
    return {"rc": r.returncode, "akhir": t[-1][:180] if t else "", "stub": stub[0] if stub else None}


INF = ("--bagian", "inferensi", "--konfirmasi-inferensi")
STATUS_KUNCI = "dikunci 2026-12-03 oleh pemilik proyek (SIMULASI AUDIT PUTARAN 4); ambang GO/NO-GO tidak diubah"


def kunci(d, teks=STATUS_KUNCI):
    p = d / REL / "protokol_e3d1.json"
    b = p.read_bytes()
    lama = json.loads(b)["status"]
    a, z = json.dumps(lama, ensure_ascii=False).encode(), json.dumps(teks, ensure_ascii=False).encode()
    assert b.count(a) == 1
    p.write_bytes(b.replace(a, z))
    x, y = json.loads(b), json.loads(p.read_bytes())
    assert {k for k in x if x[k] != y[k]} == {"status"}


def tolak(blok, nama, r, awalan, catatan=""):
    catat(blok, nama, awalan, r["akhir"], r["rc"] != 0 and r["akhir"].startswith(awalan) and r["stub"] is None, catatan)


pj = lambda d, f="praujian_terkunci": (d / REL / "run" / f / "praujian_e3d1.json")
lj = lambda d, f="praujian_terkunci": json.loads(pj(d, f).read_bytes()) if pj(d, f).exists() else None
v34 = lambda d: {p.relative_to(d / REL).as_posix(): sha(p) for f in ("praujian_U_v3", "praujian_U_v4") for p in sorted((d / REL / "run" / f).iterdir())}
V34_REPO = v34(REPO)

A = klon(REPO, "A")
V34_A0 = v34(A)
norm = lambda d: {k: H((d / REL / k).read_bytes().replace(bytes([13, 10]), bytes([10]))) for k in v34(d)}
catat("N4", "v3/v4 di clone baru = repo utama setelah normalisasi akhir baris (berkas teks ini tidak diberi eol=lf; tidak dipatok SHA)",
      "sama", "", norm(A) == norm(REPO))
catat("N4", "clone baru (autocrlf=true): HEAD = d81d7d9; e3d1.py & protokol tanpa CRLF; SHA e3d1.py = pin; SHA protokol = v4",
      "ya", g(A, "rev-parse", "HEAD").stdout.decode().strip()[:7],
      g(A, "rev-parse", "HEAD").stdout.decode().strip() == TARGET and b"\r\n" not in (A / REL / "e3d1.py").read_bytes()
      and b"\r\n" not in (A / REL / "protokol_e3d1.json").read_bytes() and sha(A / REL / "e3d1.py") == PIN_S
      and sha(A / REL / "protokol_e3d1.json") == pu4["sha256_protokol"])
catat("N4", "clone baru: fitur_inesco & model biner utuh (SHA = pin)", "ya", "",
      sha(A / loc["fitur_inesco"]) == PIN["fitur_inesco"] and sha(A / loc["model"]) == PIN["model"])

# ---------------- 4. B3: alur lengkap ----------------
tolak("B3", "1 praujian pra-kunci di clone: v4 sudah ada -> ditolak (bukti tidak ditimpa)", jalan(A, "--bagian", "praujian"), "PRAUJIAN DITOLAK")
tolak("B3", "2 inferensi sebelum kunci", jalan(A, *INF), "GERBANG 2")
kunci(A)
tolak("B3", "3a dikunci tapi belum di-commit: praujian", jalan(A, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK")
tolak("B3", "3b dikunci tapi belum di-commit: inferensi", jalan(A, *INF), "GERBANG 3")
g(A, "add", "-f", f"{REL}/protokol_e3d1.json")
g(A, "commit", "-qm", "kunci protokol (simulasi audit 4)")
sk = A / REL / "e3d1.py"
asli_sk = sk.read_bytes()
sk.write_bytes(asli_sk + b"\n")
tolak("B3", "3c protokol ter-commit tapi skrip punya perubahan lokal: praujian", jalan(A, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK: e3d1.py")
sk.write_bytes(asli_sk)
tolak("B3", "4 inferensi sebelum praujian pasca-kunci (v3/v4 ada)", jalan(A, *INF), "GERBANG 5 DITOLAK: praujian pasca-kunci tidak ada")
r = jalan(A, "--bagian", "praujian")
pk = lj(A)
catat("B3", "5 praujian pasca-kunci -> praujian_terkunci/, lulus, tahap pasca_kunci, SHA protokol TERKUNCI, pin skrip & 4 input", "rc0",
      r["akhir"], r["rc"] == 0 and pk and pk["lulus"] is True and pk["tahap"] == "pasca_kunci" and pk["folder"] == "praujian_terkunci"
      and pk["sha256_protokol"] == sha(A / REL / "protokol_e3d1.json") and pk["sha256_skrip"] == PIN_S and pk["sha256_input"] == PIN
      and all(pk["cek"].values()))
catat("B3", "5b v3 & v4 di clone byte-identik sebelum vs sesudah praujian pasca-kunci", "identik", "", v34(A) == V34_A0)
tolak("B3", "6 praujian terkunci belum di-commit", jalan(A, *INF), "GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit")
r_add = g(A, "add", f"{REL}/run/praujian_terkunci", cek=False)
catat("B3", "7a git add TANPA -f ditolak .gitignore (prosedur memang menulis -f)", "rc!=0", r_add.returncode, r_add.returncode != 0)
g(A, "add", "-f", f"{REL}/run/praujian_terkunci")
g(A, "commit", "-qm", "bukti praujian pasca-kunci (simulasi audit 4)")
tolak("B3", "7b praujian pasca-kunci dijalankan ulang", jalan(A, "--bagian", "praujian"), "PRAUJIAN DITOLAK")
tolak("B3", "8a tanpa --konfirmasi-inferensi", jalan(A, "--bagian", "inferensi"), "GERBANG 1")
tolak("B3", "8b -OO", jalan(A, *INF, opt=("-OO",)), "DITOLAK: e3d1.py tidak boleh")
r = jalan(A, *INF)
catat("B3", "9 semua syarat: G0-G6 lolos tanpa mengedit skrip; joblib.load (stub) menerima byte = pin model", "stub=pin",
      r["akhir"], r["stub"] == PIN["model"] and r["akhir"].startswith("AUDIT4_STUB"))
catat("B3", "9b git status bersih setelah alur (stub & input tak terlacak/ignored saja)", "bersih",
      g(A, "status", "--porcelain").stdout.decode().strip(), all(l[3:].startswith(("backend/joblib.py", "backend/sklearn")) for l in
                                                                    g(A, "status", "--porcelain").stdout.decode().splitlines()))
# konsistensi: alur yang sama di clone baru kedua menghasilkan praujian identik
B2c = klon(REPO, "A2")
kunci(B2c)
g(B2c, "add", "-f", f"{REL}/protokol_e3d1.json"); g(B2c, "commit", "-qm", "kunci")
jalan(B2c, "--bagian", "praujian")
pk2 = lj(B2c)
x1, x2 = ({k: v for k, v in p.items() if k != "detik"} for p in (pk, pk2))
csv_sama = all((A / REL / "run/praujian_terkunci" / f).read_bytes() == (B2c / REL / "run/praujian_terkunci" / f).read_bytes() ==
               (REPO / REL / "run/praujian_U_v3" / f).read_bytes() for f in ("praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv"))
catat("B3", "10 alur diulang di clone independen kedua: JSON praujian identik (kecuali detik), CSV identik satu sama lain dan dengan v3",
      "identik", "", x1 == x2 and csv_sama)
hapus(B2c)


def dari_A(nama):
    return klon(A, nama)


def lepas(d):
    g(d, "rm", "-rq", "--cached", f"{REL}/run/praujian_terkunci"); g(d, "commit", "-qm", "lepas praujian")
    shutil.rmtree(d / REL / "run/praujian_terkunci")


def commit_semua(d, pesan, *rel):
    g(d, "add", "-f", *rel); g(d, "commit", "-qm", pesan)


def ganti_byte_komentar(p):
    b = p.read_bytes()
    i = b.index(b"# ------------------------------------------------ data dasar")
    p.write_bytes(b[:i + 3] + b"=" + b[i + 4:])


# ---------------- 5. B1 ----------------
d = dari_A("b1")
ganti_byte_komentar(d / REL / "e3d1.py")
tolak("B1", "a skrip 1 byte (komentar) berubah, belum commit", jalan(d, *INF), "GERBANG 3 DITOLAK: e3d1.py")
commit_semua(d, "ubah skrip", f"{REL}/e3d1.py")
tolak("B1", "b skrip 1 byte berubah, di-commit", jalan(d, *INF), "GERBANG 4 DITOLAK: SHA skrip yang berjalan")
lepas(d)
r = jalan(d, "--bagian", "praujian")
x = lj(d)
catat("B1", "c + praujian pasca-kunci dibuat ulang -> lulus false", "lulus false", r["akhir"], x and x["lulus"] is False
      and x["cek"]["sha_skrip_sama_protokol"] is False)
commit_semua(d, "praujian ulang", f"{REL}/run/praujian_terkunci")
tolak("B1", "c' inferensi setelah praujian ulang", jalan(d, *INF), "GERBANG 4")
hapus(d)
d = dari_A("b1crlf")
p = d / REL / "e3d1.py"
p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
st = g(d, "status", "--porcelain", "--", f"{REL}/e3d1.py").stdout.decode().strip()
r = jalan(d, *INF)
catat("B1", "d skrip dikonversi CRLF di working tree (isi sama)", "ditolak G3/G4", f"git status='{st}' :: {r['akhir']}",
      r["rc"] != 0 and r["akhir"].startswith(("GERBANG 3", "GERBANG 4")) and r["stub"] is None)
hapus(d)
d = dari_A("b1prot")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(b'"catatan": "SHA-256 byte e3d1.py', b'"catatan": "SHA-256  byte e3d1.py'))
tolak("B1", "e protokol berubah (spasi di catatan), belum commit", jalan(d, *INF), "GERBANG 3 DITOLAK: protokol")
commit_semua(d, "ubah protokol", f"{REL}/protokol_e3d1.json")
tolak("B1", "f protokol berubah, di-commit (praujian terkunci lama)", jalan(d, *INF), "GERBANG 5 DITOLAK: SHA protokol berbeda")
hapus(d)
d = dari_A("b1pin")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(PIN_S.encode(), ("0" * 64).encode()))
commit_semua(d, "pin skrip lain", f"{REL}/protokol_e3d1.json")
tolak("B1", "g pin skrip diganti hex-64 lain (ter-commit)", jalan(d, *INF), "GERBANG 4 DITOLAK: SHA skrip yang berjalan")
hapus(d)
# g2: skrip dijalankan dari salinan di luar repo
d = dari_A("b1luar")
luar = W / "luar_e3d1.py"
shutil.copyfile(d / REL / "e3d1.py", luar)
r = subprocess.run([PY, "-I", "-W", "ignore", str(luar), *INF], cwd=d / "backend", capture_output=True, env=ENV)
t = (r.stdout + r.stderr).decode(errors="replace").strip().splitlines()
catat("B1", "h salinan e3d1.py (identik) dijalankan dari luar repo", "gagal, tanpa stub", t[-1][:150] if t else "",
      r.returncode != 0 and not any("AUDIT4_STUB_LOAD" in l for l in t))
hapus(d)
# BYPASS sengaja: git update-index --assume-unchanged menyembunyikan perubahan skrip + pin + praujian dari git
d = dari_A("b1assume")
ganti_byte_komentar(d / REL / "e3d1.py")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(PIN_S.encode(), sha(d / REL / "e3d1.py").encode()))
files = [f"{REL}/e3d1.py", f"{REL}/protokol_e3d1.json"] + [f"{REL}/run/praujian_terkunci/{f}" for f in
                                                          ("praujian_e3d1.json", "praujian_pergeseran_per_kondisi.csv", "praujian_ringkas_per_kondisi.csv")]
g(d, "update-index", "--assume-unchanged", *files)
shutil.rmtree(d / REL / "run/praujian_terkunci")
r1 = jalan(d, "--bagian", "praujian")
r2 = jalan(d, *INF)
st = [l for l in g(d, "status", "--porcelain").stdout.decode().splitlines() if not l[3:].startswith(("backend/joblib.py", "backend/sklearn"))]
beda_head = H(g(d, "show", f"HEAD:{REL}/e3d1.py").stdout) != sha(d / REL / "e3d1.py")
catat("B1", "i TEMUAN (sengaja): assume-unchanged pada skrip+protokol+praujian -> skrip berbeda dari HEAD lolos G0-G6, git status bersih",
      "dicatat", f"praujian: {r1['akhir'][:40]} | inferensi: {r2['akhir'][:40]} | status={st} | beda_HEAD={beda_head}",
      True, catatan=f"BYPASS={'YA' if r2['stub'] == PIN['model'] and not st and beda_head else 'TIDAK'}")
R["info"]["bypass_assume_unchanged"] = r2["stub"] == PIN["model"] and not st and beda_head
hapus(d)

# ---------------- 6. B2 ----------------
import numpy as np


def ubah_1byte(p, pos):
    b = bytearray(p.read_bytes()); b[pos] ^= 0x01; p.write_bytes(bytes(b))


F = lambda d: d / loc["fitur_inesco"]
d = dari_A("b2")
ubah_1byte(F(d), 300000)
tolak("B2", "a fitur 1 byte berubah (belum commit)", jalan(d, *INF), "GERBANG 6 DITOLAK: SHA fitur_inesco aktual")
commit_semua(d, "fitur berubah", loc["fitur_inesco"])
tolak("B2", "b fitur 1 byte berubah, di-commit", jalan(d, *INF), "GERBANG 6 DITOLAK: SHA fitur_inesco aktual")
hapus(d)
d = dari_A("b2resave")
z = dict(np.load(F(d), allow_pickle=False))
F(d).unlink()
np.savez(F(d), **z)
z2 = dict(np.load(F(d), allow_pickle=False))
isi_sama = all(np.array_equal(z[k], z2[k]) for k in z)
r = jalan(d, *INF)
catat("B2", f"c ekstraksi ulang ISI identik via np.savez (isi_sama={isi_sama}): byte identik (SHA = pin) -> diterima (benar)", "diterima iff SHA=pin",
      f"sha=pin:{sha(F(d)) == PIN['fitur_inesco']} :: {r['akhir'][:40]}", (sha(F(d)) == PIN["fitur_inesco"]) == (r["stub"] == PIN["model"]))
F(d).unlink(); np.savez_compressed(F(d), **z)
tolak("B2", "c' isi identik tetapi format berbeda (savez_compressed) -> byte berbeda", jalan(d, *INF), "GERBANG 6 DITOLAK: SHA fitur_inesco aktual")
z2["X"] = z2["X"].copy(); z2["X"][5, 93] *= np.float32(1.01)
F(d).unlink(); np.savez(F(d), **z2)
commit_semua(d, "fitur ekstraksi ulang (f0 berubah)", loc["fitur_inesco"])
lepas(d)
r = jalan(d, "--bagian", "praujian")
x = lj(d)
catat("B2", "d fitur ekstraksi ulang (f0_mean 1 potongan +1%) + praujian dibuat ulang -> lulus false", "lulus false", r["akhir"],
      x and x["lulus"] is False and x["cek"]["sha_fitur_inesco_sama_protokol"] is False)
x["lulus"] = True; x["cek"] = {k: True for k in x["cek"]}
pj(d).write_bytes(json.dumps(x).encode())
commit_semua(d, "praujian palsu", f"{REL}/run/praujian_terkunci")
tolak("B2", "e + praujian palsu 'lulus' mencatat SHA fitur baru (ter-commit)", jalan(d, *INF),
      "GERBANG 6 DITOLAK: SHA fitur_inesco yang dicatat praujian berbeda dari protokol")
hapus(d)
d = dari_A("b2man")
m = d / loc["manifest"]
baris = m.read_bytes().split(b"\n")
baris[1], baris[2] = baris[2], baris[1]
m.write_bytes(b"\n".join(baris))
tolak("B2", "f manifest: dua baris ditukar (urutan/label bergeser)", jalan(d, *INF), "GERBANG 6 DITOLAK: SHA manifest aktual")
m.unlink()
tolak("B2", "g manifest dihapus", jalan(d, *INF), "GERBANG 6 DITOLAK: berkas manifest tidak ada")
hapus(d)
d = dari_A("b2lain")
ubah_1byte(d / loc["fitur_cache"], 1000)
tolak("B2", "h fitur_cache 1 byte berubah", jalan(d, *INF), "GERBANG 6 DITOLAK: SHA fitur_cache aktual")
shutil.copyfile(REPO / loc["fitur_cache"], d / loc["fitur_cache"])
ubah_1byte(d / loc["model"], 5000)
tolak("B2", "i model 1 byte berubah (model tidak dimuat; stub tidak tercapai)", jalan(d, *INF), "GERBANG 6 DITOLAK: SHA model aktual")
shutil.copyfile(REPO / loc["model"], d / loc["model"])
F(d).unlink()
tolak("B2", "j fitur dihapus -> inferensi", jalan(d, *INF), "GERBANG 6 DITOLAK: berkas fitur_inesco tidak ada")
tolak("B2", "k fitur dihapus -> --bagian fitur saat terkunci", jalan(d, "--bagian", "fitur"), "FITUR DITOLAK: protokol sudah dikunci")
catat("B2", "k' tidak ada berkas fitur baru setelah k", "tidak ada", F(d).exists(), not F(d).exists())
hapus(d)
d = klon(REPO, "b2unlocked")
tolak("B2", "l belum dikunci, fitur ada -> --bagian fitur", jalan(d, "--bagian", "fitur"), "FITUR DITOLAK: fitur sudah diekstrak")
F(d).unlink()
ubah_1byte(d / loc["manifest"], 700)
tolak("B2", "m belum dikunci, fitur dihapus, manifest berubah -> --bagian fitur", jalan(d, "--bagian", "fitur"), "FITUR DITOLAK: SHA manifest")
hapus(d)
# batas: pin fitur di protokol terkunci ikut diganti -> butuh commit protokol terkunci (terlihat)
d = dari_A("b2pin")
z2 = dict(np.load(F(d), allow_pickle=False)); z2["X"] = z2["X"].copy(); z2["X"][5, 0] *= np.float32(1.01)   # kolom MFCC (non-F0)
F(d).unlink(); np.savez(F(d), **z2)
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(PIN["fitur_inesco"].encode(), sha(F(d)).encode()))
commit_semua(d, "ganti fitur + pin di protokol terkunci", f"{REL}/protokol_e3d1.json", loc["fitur_inesco"])
r1 = jalan(d, *INF)
lepas(d); jalan(d, "--bagian", "praujian"); commit_semua(d, "praujian ulang", f"{REL}/run/praujian_terkunci")
r2 = jalan(d, *INF)
n_commit = len(g(d, "log", "--oneline", "--", f"{REL}/protokol_e3d1.json").stdout.decode().splitlines())
n_commit_A = len(g(A, "log", "--oneline", "--", f"{REL}/protokol_e3d1.json").stdout.decode().splitlines())
catat("B2", "n BATAS: fitur + pin di protokol terkunci diganti bersama -> praujian lama ditolak; setelah praujian ulang lolos, "
      "tetapi ada commit tambahan pada protokol terkunci", "terlihat di git", f"{r1['akhir'][:45]} | {r2['akhir'][:30]} | commit protokol {n_commit_A}->{n_commit}",
      r1["akhir"].startswith("GERBANG 5") and r2["stub"] == PIN["model"] and n_commit == n_commit_A + 1)
hapus(d)

# ---------------- 7. B3 negatif ----------------
for nama, sumber in (("v4", "praujian_U_v4"), ("v3", "praujian_U_v3")):
    d = dari_A("b3" + nama)
    shutil.copyfile(pj(d, sumber), pj(d))
    commit_semua(d, f"isi {nama} ke terkunci", f"{REL}/run/praujian_terkunci")
    tolak("B3", f"n1 isi praujian_U_{nama} disalin ke praujian_terkunci (ter-commit)", jalan(d, *INF), "GERBANG 5 DITOLAK")
    hapus(d)
d = dari_A("b3relock")
kunci(d, STATUS_KUNCI + " (teks kunci diubah)")
commit_semua(d, "kunci ulang teks lain", f"{REL}/protokol_e3d1.json")
tolak("B3", "n2 status kunci diubah & di-commit setelah praujian terkunci", jalan(d, *INF), "GERBANG 5 DITOLAK: SHA protokol berbeda")
hapus(d)
d = dari_A("b3untrack")
g(d, "rm", "-q", "--cached", f"{REL}/run/praujian_terkunci/praujian_e3d1.json"); g(d, "commit", "-qm", "untrack")
tolak("B3", "n3 praujian terkunci ada di disk tetapi tidak terlacak git", jalan(d, *INF), "GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit")
hapus(d)
d = dari_A("b3stage")
pj(d).write_bytes(pj(d).read_bytes().replace(b'"lulus": true', b'"lulus":  true'))
g(d, "add", "-f", f"{REL}/run/praujian_terkunci/praujian_e3d1.json")
tolak("B3", "n4 praujian terkunci diubah & di-stage (belum commit)", jalan(d, *INF), "GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit")
hapus(d)
d = dari_A("b3csv")
pj(d).unlink()
tolak("B3", "n5 hanya CSV praujian terkunci, JSON hilang", jalan(d, *INF), "GERBANG 5 DITOLAK: praujian pasca-kunci tidak ada")
hapus(d)
# temuan: gerbang tidak menghitung ulang cek praujian; JSON palsu (lulus true, cek false) ter-commit diterima
d = dari_A("b3palsu")
x = lj(d); x["cek"]["ambang_sama_dengan_AUDIT"] = False
pj(d).write_bytes(json.dumps(x).encode()); commit_semua(d, "praujian: satu cek false tapi lulus true", f"{REL}/run/praujian_terkunci")
r = jalan(d, *INF)
catat("B3", "n6 TEMUAN: praujian ter-commit dengan satu cek false tetapi lulus=true -> gerbang hanya membaca 'lulus'", "dicatat",
      r["akhir"], True, catatan=f"DITERIMA={'YA' if r['stub'] == PIN['model'] else 'TIDAK'}")
R["info"]["praujian_tidak_konsisten_diterima"] = r["stub"] == PIN["model"]
hapus(d)


# ---------------- 8. N1 / N2 dalam proses ----------------
def impor(d, nama):
    os.chdir(d / "backend")
    sys.argv = ["e3d1.py", *INF]
    spec = importlib.util.spec_from_file_location(nama, d / REL / "e3d1.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def gerbang(mod):
    try:
        mod.periksa_gerbang_inferensi(); return "LOLOS"
    except SystemExit as e:
        return str(e)[:150]


d = dari_A("n2")
mod = impor(d, "a4_n2a")
catat("N2", "a kontrol dalam proses", "LOLOS", gerbang(mod), gerbang(mod) == "LOLOS")
mod.PROT["rng"]["bootstrap"] = "default_rng(1)"
catat("N2", "b PROT di memori diubah (rng.bootstrap)", "GERBANG 4", gerbang(mod), gerbang(mod).startswith("GERBANG 4 DITOLAK: objek protokol"))
mod.PROT = json.loads(mod.PROT_BYTES)
catat("N2", "b' PROT dipulihkan dari byte -> lolos", "LOLOS", gerbang(mod), gerbang(mod) == "LOLOS")
p = d / REL / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(b"SIMULASI AUDIT PUTARAN 4", b"SIMULASI AUDIT PUTARAN 4b"))
commit_semua(d, "protokol diganti setelah start", f"{REL}/protokol_e3d1.json")
catat("N2", "c protokol diganti + di-commit SETELAH start", "GERBANG 4", gerbang(mod), gerbang(mod).startswith("GERBANG 4 DITOLAK: berkas protokol"))
hapus_mod = None
d2 = dari_A("n2s")
mod2 = impor(d2, "a4_n2s")
ganti_byte_komentar(d2 / REL / "e3d1.py"); commit_semua(d2, "skrip diganti setelah start", f"{REL}/e3d1.py")
catat("N2", "d skrip diganti + di-commit SETELAH start", "GERBANG 4", gerbang(mod2), gerbang(mod2).startswith("GERBANG 4 DITOLAK: berkas skrip"))

d3 = dari_A("n1")
mod3 = impor(d3, "a4_n1")


class Henti(Exception):
    pass


class Pipa:
    def predict_proba(self, Y):
        return np.full((len(Y), 7), 1 / 7)


DIT = {}
sj = type(sys)("joblib")
sj.load = lambda f: (DIT.__setitem__("model", H(f.getvalue())), {"feature_version": "em-feat-v1", "pipeline": Pipa(),
                     "labels": ["angry", "disgust", "fear", "happy", "neutral", "sad", "surprise"]})[1]
sys.modules["joblib"] = sj
LOG, aktif = [], [False]
asli_g = mod3.periksa_gerbang_inferensi


def g_lalu_hapus():
    out = asli_g()
    for q in list(mod3.INPUT.values()) + [mod3.PRAUJIAN_PASCA / "praujian_e3d1.json", mod3.PROT_PATH, mod3.SKRIP_PATH]:
        q.unlink()
    aktif[0] = True
    return out


mod3.periksa_gerbang_inferensi = g_lalu_hapus
mod3.tulis = lambda *a, **k: (_ for _ in ()).throw(Henti("tulis pertama"))
_o, _rb, _rt = builtins.open, pathlib.Path.read_bytes, pathlib.Path.read_text
_npl, _rc = np.load, None
import pandas as pd
_rc = pd.read_csv


def spy(x):
    if aktif[0] and isinstance(x, (str, os.PathLike)):
        LOG.append(str(x))


builtins.open = lambda f, *a, **k: (spy(f), _o(f, *a, **k))[1]
pathlib.Path.read_bytes = lambda s: (spy(s), _rb(s))[1]
pathlib.Path.read_text = lambda s, *a, **k: (spy(s), _rt(s, *a, **k))[1]
np.load = lambda f, *a, **k: (spy(f), _npl(f, *a, **k))[1]
pd.read_csv = lambda f, *a, **k: (spy(f), _rc(f, *a, **k))[1]
try:
    mod3.bagian_inferensi(); akhir = "selesai?"
except Henti as e:
    akhir = str(e)
except BaseException as e:
    akhir = f"{type(e).__name__}: {e}"[:150]
finally:
    builtins.open, pathlib.Path.read_bytes, pathlib.Path.read_text, np.load, pd.read_csv = _o, _rb, _rt, _npl, _rc
sys.modules.pop("joblib", None)
dalam = [x for x in LOG if str(d3) in str(Path(x).resolve())]
catat("N1", "input, praujian, protokol, skrip DIHAPUS tepat setelah gerbang; analisis (pipeline palsu) sampai tulis pertama tanpa "
      "membaca berkas sandbox; model palsu menerima byte = pin", "tulis pertama", f"{akhir} | baca_sandbox={dalam} | baca_lain={LOG[:3]}",
      akhir == "tulis pertama" and not dalam and DIT.get("model") == PIN["model"])
os.chdir(W)

# ---------------- 9. statis: N3, N5, joblib dibayangi ----------------
pohon = ast.parse(s_baru)
fi = next(x for x in pohon.body if isinstance(x, ast.FunctionDef) and x.name == "bagian_inferensi")
vsrc = ast.get_source_segment(s_baru, fi)
catat("N3", "verdict mencatat SHA_PROT, SHA_SKRIP, sha256_input dari data_input (byte terverifikasi), versi_lingkungan", "ya", "",
      '"sha256_protokol": SHA_PROT' in vsrc and '"sha256_skrip": SHA_SKRIP' in vsrc and "for n, b in data_input.items()" in vsrc
      and "versi_lingkungan()" in vsrc and "sha(PROT_PATH)" not in vsrc)
catat("N5", "praujian v4 mencatat versi python, numpy, scikit-learn, joblib (dicatat, tidak ditegakkan)", "ya", pu4["versi_lingkungan"],
      all(pu4["versi_lingkungan"].get(k) for k in ("python", "numpy", "scikit-learn", "joblib")))
catat("INFO", "sys.path.insert(0, BACKEND) -> joblib/sklearn diimpor SETELAH sisipan; berkas backend/joblib.py tak terlacak membayangi paket asli "
      "(dibuktikan stub audit ini)", "dicatat", "", True, catatan="WARNING")

# ---------------- 10. repo utama tidak berubah ----------------
os.chdir(W)
SNAP1 = snapshot()
catat("R", "repo utama: semua SHA e3d_rencana + input + .gitattributes identik sebelum/sesudah; git status bersih", "identik",
      f"{len(SNAP1)} berkas", SNAP0 == SNAP1 and g(REPO, "status", "--porcelain").stdout.decode().strip() == ""
      and not any((REPO / REL).rglob("__pycache__")))
R["info"]["detik"] = round(time.time() - t0, 1)
R["info"]["lulus"] = sum(k["benar"] for k in R["kasus"])
R["info"]["jumlah"] = len(R["kasus"])
(W.parent / "hasil_audit_putaran4.json").write_bytes(json.dumps(R, indent=1, ensure_ascii=False, default=str).encode())
hapus(A)
print(f"\n{R['info']['lulus']}/{R['info']['jumlah']} PASS, {R['info']['detik']} dtk; bypass_assume_unchanged={R['info']['bypass_assume_unchanged']}; "
      f"praujian_tidak_konsisten_diterima={R['info']['praujian_tidak_konsisten_diterima']}")
