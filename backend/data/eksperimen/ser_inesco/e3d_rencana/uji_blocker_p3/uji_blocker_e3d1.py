"""Uji blocker B1-B3 (+ N1, N2) dari AUDIT_INDEPENDEN_E3D1_PUTARAN_3.md. TANPA memuat model asli, tanpa inferensi.

Semua proses nyata berjalan di SANDBOX (folder temp di luar repo): salinan skrip, protokol, input, dan bukti v3, repo git
NYATA (init + commit), protokol dikunci SECARA SIMULASI di sandbox. Stub joblib.py / sklearn/ di folder backend sandbox
membayangi paket asli: stub joblib.load mencatat SHA byte yang diterimanya lalu berhenti (model tidak di-unpickle).
Repo asli hanya dibaca (SHA bukti lama dicatat sebelum dan sesudah).

Dari folder backend repo (venv lab):
    python -I data/eksperimen/ser_inesco/e3d_rencana/uji_blocker_p3/uji_blocker_e3d1.py
"""
import builtins
import copy
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
B = Path.cwd().resolve()
assert (B / "app" / "features.py").exists(), "jalankan dari folder backend"
E = B / "data" / "eksperimen" / "ser_inesco" / "e3d_rencana"
REL_E = "backend/data/eksperimen/ser_inesco/e3d_rencana"
PY = sys.executable
OUT = Path(__file__).resolve().parent / "hasil_uji_blocker.json"
H = lambda b: hashlib.sha256(b).hexdigest()
sha = lambda p: H(Path(p).read_bytes())
TMP = Path(tempfile.mkdtemp(prefix="e3d1_uji_blocker_")).resolve()
HASIL = {"dijalankan": time.strftime("%Y-%m-%d %H:%M:%S"), "kasus": []}
PROT_REPO = json.loads((E / "protokol_e3d1.json").read_bytes())
PIN = {n: v["sha256"] for n, v in PROT_REPO["input_terpatok"].items() if isinstance(v, dict)}
PIN_SKRIP = PROT_REPO["skrip_terpatok"]["sha256"]


def bukti_lama():
    """SHA seluruh bukti lama di repo asli (tidak boleh berubah)."""
    d = {}
    for p in sorted((E / "run").rglob("*")):
        if p.is_file() and "praujian_U_v4" not in p.parts and "praujian_terkunci" not in p.parts:
            d[p.relative_to(E).as_posix()] = sha(p)
    for p in sorted(E.glob("*.md")) + sorted(E.glob("uji_gerbang/*")) + sorted(E.glob("uji_integritas_input/*")):
        if p.is_file():
            d[p.relative_to(E).as_posix()] = sha(p)
    for p in (B / "models/emotion.joblib", B / "data/inesco/manifest.csv", B / "data/fitur_cache.npz"):
        d[p.relative_to(B).as_posix()] = sha(p)
    return d


BUKTI_SEBELUM = bukti_lama()


# ------------------------------------------------ sandbox ------------------------------------------------
def gitc(sb, *a, cek=True):
    r = subprocess.run(["git", "-C", str(sb), "-c", "user.name=uji", "-c", "user.email=uji@sandbox.lokal", *a],
                       capture_output=True, text=True)
    if cek and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr}")
    return r


def bangun_dasar():
    sb = TMP / "dasar"
    bb, be = sb / "backend", sb / REL_E
    shutil.copytree(B / "app", bb / "app", ignore=shutil.ignore_patterns("__pycache__"))
    for rel in ("models/emotion.joblib", "data/inesco/manifest.csv", "data/fitur_cache.npz"):
        (bb / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(B / rel, bb / rel)
    be.mkdir(parents=True, exist_ok=True)
    for f in ("e3d1.py", "protokol_e3d1.json", "AUDIT_E3D_NORMALISASI_F0.md", "r1_cache_per_penutur.csv",
              "f0_produksi_per_ucapan.csv", "r2_pergeseran_per_kondisi.csv"):
        shutil.copyfile(E / f, be / f)
    (be / "run").mkdir()
    shutil.copyfile(E / "run/fitur_inesco_em1.npz", be / "run/fitur_inesco_em1.npz")
    shutil.copytree(E / "run/praujian_U_v3", be / "run/praujian_U_v3")
    shutil.copyfile(B.parent / ".gitattributes", sb / ".gitattributes")
    (bb / "joblib.py").write_text(
        "import hashlib\n"
        "def load(f):\n"
        "    print('STUB_JOBLIB_LOAD', hashlib.sha256(f.getvalue()).hexdigest(), flush=True)\n"
        "    raise SystemExit('STUB: berhenti sebelum prediksi (model tidak di-unpickle)')\n", encoding="utf-8")
    (bb / "sklearn").mkdir()
    (bb / "sklearn/__init__.py").write_text("", encoding="utf-8")
    (bb / "sklearn/metrics.py").write_text("def f1_score(*a, **k):\n    return 0.0\n\ndef roc_auc_score(*a, **k):\n    return 0.0\n",
                                           encoding="utf-8")
    gitc(sb, "init", "-q")
    gitc(sb, "config", "core.autocrlf", "true")                 # sama dengan repo asli
    gitc(sb, "add", "-A")
    gitc(sb, "commit", "-qm", "dasar: protokol belum dikunci")
    return sb


def klon(sumber, nama):
    t = TMP / nama
    shutil.copytree(sumber, t)
    return t


def jalan(sb, *args, opt=()):
    r = subprocess.run([PY, "-I", *opt, "-W", "ignore", str(sb / REL_E / "e3d1.py"), *args], cwd=sb / "backend",
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    teks = (r.stdout + r.stderr).strip().splitlines()
    stub = [l.split()[1] for l in teks if l.startswith("STUB_JOBLIB_LOAD")]
    return {"rc": r.returncode, "akhir": teks[-1][:200] if teks else "", "stub_sha_model": stub[0] if stub else None}


def kunci(sb):
    p = sb / REL_E / "protokol_e3d1.json"
    s = p.read_bytes().decode("utf-8")
    s2, n = re.subn(r'^ "status": "[^"]*",$', ' "status": "dikunci 2026-12-03 (SIMULASI SANDBOX uji blocker); ambang tidak diubah",',
                    s, flags=re.M)
    assert n == 1
    p.write_bytes(s2.encode("utf-8"))


def ubah_byte(p, pos=None, baru=None):
    b = bytearray(p.read_bytes())
    if pos is None:                                   # skrip: ganti satu karakter di baris docstring pertama ("E3-D1" -> "E3-D2")
        pos = b.index(b"E3-D1") + 4
        baru = ord("2")
    b[pos] = baru if baru is not None else b[pos] ^ 1
    p.write_bytes(bytes(b))


def commit(sb, pesan, *paths):
    gitc(sb, "add", "-A", *paths)
    gitc(sb, "commit", "-qm", pesan)


def praujian_json(sb, folder="praujian_terkunci"):
    p = sb / REL_E / "run" / folder / "praujian_e3d1.json"
    return json.loads(p.read_bytes()) if p.exists() else None


def tulis_praujian_palsu(sb, pu):
    d = sb / REL_E / "run/praujian_terkunci"
    d.mkdir(exist_ok=True)
    (d / "praujian_e3d1.json").write_bytes(json.dumps(pu, indent=1).encode())


def kasus(blok, nama, harap, hasil, benar):
    HASIL["kasus"].append({"blok": blok, "kasus": nama, "harap": harap, "hasil": hasil, "benar": bool(benar)})
    print(("OK " if benar else "XX ") + f"[{blok}] {nama} -> {hasil.get('akhir', hasil) if isinstance(hasil, dict) else hasil}", flush=True)


def harap_tolak(blok, nama, r, awalan):
    kasus(blok, nama, awalan, r, r["rc"] != 0 and r["akhir"].startswith(awalan) and r["stub_sha_model"] is None)


sha_v3 = lambda sb: {p.name: sha(p) for p in sorted((sb / REL_E / "run/praujian_U_v3").iterdir())}

t0 = time.time()
DASAR = bangun_dasar()
V3_ASLI = sha_v3(DASAR)

# ================= P: alur resmi (persiapan -> kunci -> commit -> praujian pasca-kunci -> commit -> gerbang) =================
A = klon(DASAR, "alur")
r = jalan(A, "--bagian", "praujian")
pu4 = praujian_json(A, "praujian_U_v4")
kasus("P", "1 praujian pra-kunci -> run/praujian_U_v4, lulus, tahap pra_kunci", "rc 0", r,
      r["rc"] == 0 and pu4 and pu4["lulus"] is True and pu4["tahap"] == "pra_kunci" and praujian_json(A) is None)
V4 = {p.name: sha(p) for p in (A / REL_E / "run/praujian_U_v4").iterdir()}
harap_tolak("P", "2 inferensi sebelum kunci", jalan(A, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 2")
kunci(A)
harap_tolak("P", "3a praujian setelah kunci, protokol BELUM di-commit", jalan(A, "--bagian", "praujian"), "PRAUJIAN PASCA-KUNCI DITOLAK")
harap_tolak("P", "3b inferensi setelah kunci, protokol BELUM di-commit", jalan(A, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 3")
commit(A, "kunci protokol")
harap_tolak("P", "4 inferensi: hanya praujian_U_v4/v3 ada (belum ada praujian_terkunci)",
            jalan(A, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 5 DITOLAK: praujian pasca-kunci tidak ada")
r = jalan(A, "--bagian", "praujian")
puk = praujian_json(A)
kasus("P", "5 praujian pasca-kunci -> run/praujian_terkunci, lulus, tahap pasca_kunci, SHA protokol terkunci", "rc 0", r,
      r["rc"] == 0 and puk and puk["lulus"] is True and puk["tahap"] == "pasca_kunci"
      and puk["sha256_protokol"] == sha(A / REL_E / "protokol_e3d1.json") and puk["sha256_skrip"] == PIN_SKRIP
      and puk["sha256_input"] == PIN)
kasus("P", "5b bukti v3 dan v4 tidak berubah setelah praujian pasca-kunci", "SHA sama", {"akhir": "dibandingkan"},
      sha_v3(A) == V3_ASLI and {p.name: sha(p) for p in (A / REL_E / "run/praujian_U_v4").iterdir()} == V4)
harap_tolak("P", "6 inferensi: praujian_terkunci belum di-commit", jalan(A, "--bagian", "inferensi", "--konfirmasi-inferensi"),
            "GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit")
harap_tolak("P", "7 praujian pasca-kunci dijalankan ulang (tidak menimpa)", jalan(A, "--bagian", "praujian"), "PRAUJIAN DITOLAK")
commit(A, "bukti praujian pasca-kunci")
harap_tolak("P", "8a tanpa --konfirmasi-inferensi", jalan(A, "--bagian", "inferensi"), "GERBANG 1")
harap_tolak("P", "8b python -O", jalan(A, "--bagian", "inferensi", "--konfirmasi-inferensi", opt=("-O",)), "DITOLAK: e3d1.py tidak boleh")
r = jalan(A, "--bagian", "inferensi", "--konfirmasi-inferensi")
kasus("P", "9 semua syarat dipenuhi: gerbang 0-6 lolos, joblib.load (STUB) menerima byte = pin model", "STUB", r,
      r["stub_sha_model"] == PIN["model"] and r["akhir"].startswith("STUB:"))
SIAP = klon(A, "siap")                                     # keadaan siap-inferensi; titik awal semua uji negatif


def lepas_praujian(sb):
    gitc(sb, "rm", "-rq", f"{REL_E}/run/praujian_terkunci")
    gitc(sb, "commit", "-qm", "hapus praujian_terkunci (uji)")


# ================= B1: skrip =================
S = klon(SIAP, "b1a")
ubah_byte(S / REL_E / "e3d1.py")
harap_tolak("B1", "a skrip berubah 1 byte (belum di-commit)", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 3")
commit(S, "ubah skrip")
harap_tolak("B1", "b skrip berubah 1 byte, di-commit", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 4")
lepas_praujian(S)
r = jalan(S, "--bagian", "praujian")
pu = praujian_json(S)
kasus("B1", "c praujian DIBUAT ULANG dengan skrip berubah -> lulus false (sha_skrip_sama_protokol false)", "lulus false", r,
      r["rc"] == 0 and pu and pu["lulus"] is False and pu["cek"]["sha_skrip_sama_protokol"] is False)
commit(S, "praujian ulang")
harap_tolak("B1", "c' inferensi setelah praujian ulang (skrip berubah)", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 4")
S = klon(SIAP, "b1d")
ubah_byte(S / REL_E / "e3d1.py")
pu = praujian_json(S)
pu["sha256_skrip"] = sha(S / REL_E / "e3d1.py")
tulis_praujian_palsu(S, pu)
commit(S, "skrip berubah + praujian palsu konsisten")
harap_tolak("B1", "d skrip berubah + praujian palsu mencatat SHA skrip baru (ter-commit)",
            jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 4")
for nama, nilai in (("hilang", None), ("huruf besar", PIN_SKRIP.upper()), ("63 karakter", PIN_SKRIP[:63])):
    S = klon(SIAP, f"b1e_{nama.replace(' ', '_')}")
    p = S / REL_E / "protokol_e3d1.json"
    s = p.read_bytes().decode()
    s = s.replace(f'"sha256": "{PIN_SKRIP}"', '"sha256": null' if nilai is None else f'"sha256": "{nilai}"')
    p.write_bytes(s.encode())
    commit(S, "pin skrip rusak")
    harap_tolak("B1", f"e skrip_terpatok {nama} (ter-commit)", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
                "GERBANG 4 DITOLAK: skrip_terpatok")
# batas (by design): skrip diubah DAN pin protokol terkunci ikut diubah -> lolos, tetapi terlihat di riwayat git
S = klon(SIAP, "b1f")
ubah_byte(S / REL_E / "e3d1.py")
p = S / REL_E / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(PIN_SKRIP.encode(), sha(S / REL_E / "e3d1.py").encode()))
commit(S, "ubah skrip + pin di protokol terkunci")
r1 = jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi")
lepas_praujian(S)
jalan(S, "--bagian", "praujian")
commit(S, "praujian ulang")
r2 = jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi")
log = gitc(S, "log", "--oneline", "--", f"{REL_E}/protokol_e3d1.json").stdout.strip().splitlines()
kasus("B1", "f BATAS: skrip + pin protokol terkunci sama-sama diubah -> praujian lama ditolak (GERBANG 5); setelah praujian "
      "ulang lolos, TETAPI protokol terkunci punya commit tambahan di riwayat git", "terlihat di git",
      {"akhir": f"{r1['akhir'][:60]} | lalu: {r2['akhir'][:40]} | commit protokol: {len(log)}"},
      r1["akhir"].startswith("GERBANG 5") and r2["stub_sha_model"] == PIN["model"] and len(log) == 3)

# ================= B2: fitur INESCO =================
S = klon(SIAP, "b2a")
ubah_byte(S / REL_E / "run/fitur_inesco_em1.npz", pos=200000)
harap_tolak("B2", "a fitur berubah 1 byte di disk (belum di-commit)", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
            "GERBANG 6 DITOLAK: SHA fitur_inesco aktual")
commit(S, "ubah fitur")
harap_tolak("B2", "b fitur berubah 1 byte, di-commit", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
            "GERBANG 6 DITOLAK: SHA fitur_inesco aktual")


def ekstraksi_ulang_palsu(p):
    """Simulasi ekstraksi ulang: npz valid dengan isi hampir sama (1 nilai X berubah 1 ulp), format sama."""
    import numpy as np
    z = dict(np.load(p, allow_pickle=False))
    z["X"] = z["X"].copy()
    z["X"][0, 0] = np.nextafter(z["X"][0, 0], np.float32(np.inf))
    p.unlink()
    np.savez(p, **z)


S = klon(SIAP, "b2c")
ekstraksi_ulang_palsu(S / REL_E / "run/fitur_inesco_em1.npz")
commit(S, "fitur diekstraksi ulang")
lepas_praujian(S)
r = jalan(S, "--bagian", "praujian")
pu = praujian_json(S)
kasus("B2", "c fitur diekstraksi ulang + praujian DIBUAT ULANG -> lulus false (sha_fitur_inesco_sama_protokol false)", "lulus false",
      r, r["rc"] == 0 and pu and pu["lulus"] is False and pu["cek"]["sha_fitur_inesco_sama_protokol"] is False)
commit(S, "praujian ulang")
harap_tolak("B2", "c' inferensi setelah ekstraksi ulang + praujian ulang", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
            "GERBANG 5 DITOLAK: praujian tidak lulus")
pu = praujian_json(S)
pu["lulus"] = True
for k in pu["cek"]:
    pu["cek"][k] = True
tulis_praujian_palsu(S, pu)                            # praujian PALSU: lulus, mencatat SHA fitur baru
commit(S, "praujian palsu")
harap_tolak("B2", "d fitur ekstraksi ulang + praujian palsu 'lulus' mencatat SHA fitur baru (ter-commit)",
            jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 6 DITOLAK: SHA fitur_inesco yang dicatat praujian")
S = klon(SIAP, "b2e")
(S / REL_E / "run/fitur_inesco_em1.npz").unlink()
harap_tolak("B2", "e fitur hilang", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 6 DITOLAK: berkas fitur_inesco")
for nama, mut in (("hilang", lambda s: re.sub(r',\n  "fitur_inesco": \{[^}]*\}', "", s)),
                  ("non-hex", lambda s: s.replace(PIN["fitur_inesco"], "g" + PIN["fitur_inesco"][1:]))):
    S = klon(SIAP, f"b2f_{nama}")
    p = S / REL_E / "protokol_e3d1.json"
    s2 = mut(p.read_bytes().decode())
    assert s2 != p.read_bytes().decode()
    p.write_bytes(s2.encode())
    commit(S, "pin fitur rusak")
    lepas_praujian(S)
    jalan(S, "--bagian", "praujian")
    commit(S, "praujian ulang")
    harap_tolak("B2", f"f pin fitur_inesco {nama} di protokol + praujian ulang", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
                "GERBANG 5 DITOLAK: praujian tidak lulus")
# jalur --bagian fitur
S = klon(SIAP, "b2g")
harap_tolak("B2", "g --bagian fitur saat protokol dikunci", jalan(S, "--bagian", "fitur"), "FITUR DITOLAK: protokol sudah dikunci")
(S / REL_E / "run/fitur_inesco_em1.npz").unlink()
harap_tolak("B2", "g' --bagian fitur saat dikunci dan berkas fitur dihapus", jalan(S, "--bagian", "fitur"), "FITUR DITOLAK: protokol sudah dikunci")
kasus("B2", "g'' tidak ada berkas fitur baru yang dibuat", "tidak ada", {"akhir": "cek berkas"},
      not (S / REL_E / "run/fitur_inesco_em1.npz").exists())
S = klon(DASAR, "b2h")
harap_tolak("B2", "h --bagian fitur (belum dikunci) saat berkas fitur ada", jalan(S, "--bagian", "fitur"), "FITUR DITOLAK: fitur sudah diekstrak")
(S / REL_E / "run/fitur_inesco_em1.npz").unlink()
ubah_byte(S / "backend/data/inesco/manifest.csv", pos=500)
harap_tolak("B2", "h' --bagian fitur (belum dikunci), fitur dihapus, manifest berubah", jalan(S, "--bagian", "fitur"),
            "FITUR DITOLAK: SHA manifest")

# ================= B3: praujian pasca-kunci =================
for nama, sumber in (("praujian_U_v4 (pra-kunci)", "praujian_U_v4"), ("praujian_U_v3 (bukti lama)", "praujian_U_v3")):
    S = klon(SIAP, "b3a_" + sumber)
    pu = json.loads((S / REL_E / "run" / sumber / "praujian_e3d1.json").read_bytes())
    tulis_praujian_palsu(S, pu)
    commit(S, "salin praujian lain ke terkunci")
    harap_tolak("B3", f"a isi {nama} disalin ke praujian_terkunci (ter-commit)", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
                "GERBANG 5 DITOLAK")
S = klon(SIAP, "b3b")
p = S / REL_E / "run/praujian_terkunci/praujian_e3d1.json"
p.write_bytes(p.read_bytes() + b"\n ")
harap_tolak("B3", "b praujian_terkunci berubah setelah commit", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
            "GERBANG 5 DITOLAK: praujian pasca-kunci harus ter-commit")
for nama, mut in (("lulus false", lambda pu: pu.__setitem__("lulus", False)), ("lulus 'true'", lambda pu: pu.__setitem__("lulus", "true")),
                  ("tahap pra_kunci", lambda pu: pu.__setitem__("tahap", "pra_kunci")),
                  ("sha protokol lama", lambda pu: pu.__setitem__("sha256_protokol", sha(DASAR / REL_E / "protokol_e3d1.json")))):
    S = klon(SIAP, "b3c_" + re.sub(r"\W", "_", nama))
    pu = praujian_json(S)
    mut(pu)
    tulis_praujian_palsu(S, pu)
    commit(S, "praujian dimutasi")
    harap_tolak("B3", f"c praujian_terkunci {nama} (ter-commit)", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"), "GERBANG 5 DITOLAK")
S = klon(SIAP, "b3d")
(S / REL_E / "run/praujian_terkunci/praujian_e3d1.json").write_bytes(b"{rusak")
commit(S, "praujian rusak")
harap_tolak("B3", "d praujian_terkunci JSON rusak (ter-commit)", jalan(S, "--bagian", "inferensi", "--konfirmasi-inferensi"),
            "GERBANG 5 DITOLAK: berkas praujian rusak")
kasus("B3", "e bukti v3 di semua sandbox tidak berubah", "SHA sama", {"akhir": "dibandingkan"},
      all(sha_v3(d) == V3_ASLI for d in TMP.iterdir() if (d / REL_E / "run/praujian_U_v3").exists()))


# ================= N2 / N1: uji fungsi (dalam proses) pada salinan SIAP =================
def impor(sb, nama):
    import os
    os.chdir(sb / "backend")
    sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
    spec = importlib.util.spec_from_file_location(nama, sb / REL_E / "e3d1.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def gerbang(m):
    try:
        m.periksa_gerbang_inferensi()
        return {"akhir": "LOLOS"}
    except SystemExit as e:
        return {"akhir": str(e)[:200]}


S = klon(SIAP, "n2a")
m = impor(S, "e3d1_n2a")
kasus("N2", "a kontrol dalam proses: gerbang lolos", "LOLOS", gerbang(m), gerbang(m)["akhir"] == "LOLOS")
asli = copy.deepcopy(m.PROT)
m.PROT["kriteria"]["K_oracle"]["ba_naik_min"] = 0.0
r = gerbang(m)
kasus("N2", "b objek PROT di memori diubah (kriteria) setelah start", "GERBANG 4", r, r["akhir"].startswith("GERBANG 4 DITOLAK: objek protokol"))
m.PROT = asli
m.SKRIP_BYTES = m.SKRIP_BYTES + b"#"
r = gerbang(m)
kasus("N2", "c byte skrip yang berjalan berbeda dari pin", "GERBANG 4", r, r["akhir"].startswith("GERBANG 4 DITOLAK: SHA skrip yang berjalan"))
S = klon(SIAP, "n2d")
m = impor(S, "e3d1_n2d")
p = S / REL_E / "protokol_e3d1.json"
p.write_bytes(p.read_bytes().replace(b"SIMULASI SANDBOX", b"SIMULASI SANDBOX!"))
commit(S, "protokol diganti setelah start (ter-commit)")
r = gerbang(m)
kasus("N2", "d berkas protokol diganti + di-commit SETELAH start (git bersih)", "GERBANG 4", r,
      r["akhir"].startswith("GERBANG 4 DITOLAK: berkas protokol di disk berbeda"))
S = klon(SIAP, "n2e")
m = impor(S, "e3d1_n2e")
ubah_byte(S / REL_E / "e3d1.py")
commit(S, "skrip diganti setelah start (ter-commit)")
r = gerbang(m)
kasus("N2", "e berkas skrip diganti + di-commit SETELAH start (git bersih)", "GERBANG 4", r,
      r["akhir"].startswith("GERBANG 4 DITOLAK: berkas skrip di disk berbeda"))

# N1 + tanpa baca ulang: gerbang lolos, lalu SEMUA berkas input + praujian di disk dihapus; pipeline palsu (bukan model)
S = klon(SIAP, "n1")
m = impor(S, "e3d1_n1")


class Henti(Exception):
    pass


class PipaPalsu:
    def predict_proba(self, Y):
        import numpy as np
        return np.full((len(Y), 7), 1 / 7)


DITERIMA = {}
stub_j = type(sys)("joblib")
stub_j.load = lambda f: DITERIMA.setdefault("model", H(f.getvalue())) and {
    "feature_version": "em-feat-v1", "pipeline": PipaPalsu(), "labels": ["angry", "disgust", "fear", "happy", "neutral", "sad", "surprise"]}
sys.modules["joblib"] = stub_j
asli_gerbang = m.periksa_gerbang_inferensi
BACA = []


def gerbang_lalu_hapus():
    r = asli_gerbang()
    for path in list(m.INPUT.values()) + [m.PRAUJIAN_PASCA / "praujian_e3d1.json", m.PROT_PATH]:
        path.unlink()
    BACA.append("--gerbang selesai--")
    return r


m.periksa_gerbang_inferensi = gerbang_lalu_hapus
m.tulis = lambda *a, **k: (_ for _ in ()).throw(Henti("tulis pertama tercapai"))
_rb, _rt, _open = pathlib.Path.read_bytes, pathlib.Path.read_text, builtins.open
pathlib.Path.read_bytes = lambda self: (BACA.append(str(self)), _rb(self))[1]
pathlib.Path.read_text = lambda self, *a, **k: (BACA.append(str(self)), _rt(self, *a, **k))[1]
try:
    m.bagian_inferensi()
    akhir = "selesai?"
except Henti as e:
    akhir = str(e)
except Exception as e:
    akhir = f"{type(e).__name__}: {e}"[:200]
finally:
    pathlib.Path.read_bytes, pathlib.Path.read_text = _rb, _rt
setelah = BACA[BACA.index("--gerbang selesai--") + 1:] if "--gerbang selesai--" in BACA else ["gerbang tidak selesai"]
data_setelah = [x for x in setelah if str(TMP) in str(Path(x).resolve())]        # berkas sandbox (data/protokol/skrip), bukan metadata paket
kasus("N1", "semua input + praujian + protokol DIHAPUS dari disk tepat setelah gerbang: analisis tetap berjalan sampai tulis "
      "pertama (G_integritas dari objek praujian terverifikasi; tanpa baca ulang); model palsu menerima byte = pin",
      "tulis pertama tercapai", {"akhir": akhir, "baca_data_setelah_gerbang": data_setelah, "baca_lain_setelah_gerbang": setelah},
      akhir == "tulis pertama tercapai" and data_setelah == [] and DITERIMA.get("model") == PIN["model"])
sys.modules.pop("joblib", None)
import os
os.chdir(B)

# ================= ringkasan =================
BUKTI_SESUDAH = bukti_lama()
kasus("REPO", "bukti lama di repo asli (run/ termasuk praujian_U_v3/v2/U, laporan .md, uji lama, 3 input) tidak berubah",
      "SHA sama", {"akhir": f"{len(BUKTI_SESUDAH)} berkas"}, BUKTI_SEBELUM == BUKTI_SESUDAH)
HASIL["bukti_lama_sha"] = BUKTI_SESUDAH
HASIL["v3_sha"] = {k: v for k, v in BUKTI_SESUDAH.items() if "praujian_U_v3" in k}
HASIL["pin"] = {"skrip_terpatok": PIN_SKRIP, **PIN}
HASIL["jumlah"] = len(HASIL["kasus"])
HASIL["benar"] = sum(k["benar"] for k in HASIL["kasus"])
HASIL["semua_benar"] = HASIL["benar"] == HASIL["jumlah"]
HASIL["detik"] = round(time.time() - t0, 1)
HASIL["model_asli_dimuat"] = False
OUT.write_bytes(json.dumps(HASIL, indent=1, ensure_ascii=False).encode("utf-8"))
import os, stat
shutil.rmtree(TMP, onerror=lambda f, x, e: (os.chmod(x, stat.S_IWRITE), f(x)))     # objek git read-only di Windows
print(f"\n{HASIL['benar']}/{HASIL['jumlah']} benar, {HASIL['detik']} dtk -> {OUT.name}")
