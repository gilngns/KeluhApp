"""Uji integritas input E3-D1 (W1). TANPA memuat model asli. Dari folder backend repo.
Tingkat 1 (proses, repo asli): -O/-OO/PYTHONOPTIMIZE, gerbang 1-2.
Tingkat 2 (fungsi, repo asli, status+git disimulasikan di memori): setiap syarat GERBANG 6 + JSON rusak + byte terverifikasi.
Tingkat 3 (proses NYATA di sandbox scratchpad: salinan skrip+input, protokol status 'dikunci (SIMULASI)' di repo git
           nyata, praujian dijalankan di sandbox): gerbang 3-6 tanpa mock; jalur lolos memakai STUB joblib/sklearn
           (model asli tidak pernah di-unpickle) dan membuktikan byte yang diterima joblib.load = byte terverifikasi
           walau berkas model di disk diubah SETELAH gerbang.
Semua berkas uji di folder argumen (scratchpad); repo tidak ditulis."""
import builtins
import hashlib
import json
import os
import runpy
import shutil
import subprocess
import sys
import types
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
B = Path.cwd()
REPO = B.parent
E = B / "data/eksperimen/ser_inesco/e3d_rencana"
SK = E / "e3d1.py"
TMP = Path(sys.argv[1])
if TMP.exists():
    shutil.rmtree(TMP)
TMP.mkdir(parents=True)
PY = sys.executable
H = {}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
run_awal = sorted(str(p) for p in (E / "run").rglob("*"))


def proses(args, cwd, env=None):
    p = subprocess.run(args, capture_output=True, text=True, cwd=cwd, env=dict(os.environ, **(env or {})))
    return {"kode": p.returncode, "pesan": ((p.stdout + p.stderr).strip().splitlines() or [""])[-1][:150]}


# ================= Tingkat 1: proses di repo asli (hanya jalur yang ditolak) =================
H["T1_proses_repo"] = {
    "-O inferensi": proses([PY, "-I", "-O", str(SK), "--bagian", "inferensi", "--konfirmasi-inferensi"], B),
    "-OO inferensi": proses([PY, "-I", "-OO", str(SK), "--bagian", "inferensi", "--konfirmasi-inferensi"], B),
    "PYTHONOPTIMIZE=1 inferensi": proses([PY, str(SK), "--bagian", "inferensi", "--konfirmasi-inferensi"], B, {"PYTHONOPTIMIZE": "1"}),
    "PYTHONOPTIMIZE=2 praujian": proses([PY, str(SK), "--bagian", "praujian"], B, {"PYTHONOPTIMIZE": "2"}),
    "-O praujian": proses([PY, "-I", "-O", str(SK), "--bagian", "praujian"], B),
    "normal tanpa flag": proses([PY, "-I", str(SK), "--bagian", "inferensi"], B),
    "normal + flag (protokol repo belum dikunci)": proses([PY, "-I", str(SK), "--bagian", "inferensi", "--konfirmasi-inferensi"], B)}

# ================= Tingkat 2: fungsi (penjaga impor; status+git disimulasikan) =================
asli_imp = builtins.__import__
builtins.__import__ = lambda n, *a, **k: (_ for _ in ()).throw(RuntimeError("ML DIIMPOR: " + n)) \
    if n.split(".")[0] in ("joblib", "sklearn", "torch") else asli_imp(n, *a, **k)
sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
G = runpy.run_path(str(SK), run_name="uji_w1")["periksa_gerbang_inferensi"].__globals__
asli = {k: G[k] for k in ("PROT", "git", "PRAUJIAN_JSON", "INPUT")}
pu = json.loads(asli["PRAUJIAN_JSON"].read_text(encoding="utf-8"))
kunci = dict(asli["PROT"], status="dikunci (SIMULASI)")
okgit = lambda *a: types.SimpleNamespace(returncode=0)


def coba(**ubah):
    G.update(asli)
    G.update(dict(PROT=kunci, git=okgit))
    G.update(ubah)
    try:
        G["periksa_gerbang_inferensi"]()
        r = "LOLOS"
    except SystemExit as e:
        r = str(e)[:110]
    except RuntimeError as e:
        r = "RUNTIME(ML!) " + str(e)
    except Exception as e:
        r = f"{type(e).__name__}: {e}"[:110]
    G.update(asli)
    return r


def berkas(nama, isi):
    f = TMP / nama
    f.write_bytes(isi) if isinstance(isi, bytes) else f.write_text(isi, encoding="utf-8")
    return f


T2 = {"semua_cocok": coba()}
for nama, path in asli["INPUT"].items():
    ubah = berkas(f"{nama}_ubah.bin", path.read_bytes() + b"\x00")
    T2[f"{nama}: berkas diubah 1 byte"] = coba(INPUT=dict(asli["INPUT"], **{nama: ubah}))
    T2[f"{nama}: berkas tidak ada"] = coba(INPUT=dict(asli["INPUT"], **{nama: TMP / "tidak_ada.bin"}))
    for lbl, nilai in (("SHA protokol salah", "0" * 64), ("SHA protokol kosong", ""), ("SHA protokol hilang", None),
                       ("SHA protokol HURUF BESAR", pu["sha256_input"][nama].upper()), ("SHA protokol bukan hex", "z" * 64)):
        t = json.loads(json.dumps(asli["PROT"]["input_terpatok"]))
        if nilai is None:
            t[nama].pop("sha256")
        else:
            t[nama]["sha256"] = nilai
        T2[f"{nama}: {lbl}"] = coba(PROT=dict(kunci, input_terpatok=t))
    d = json.loads(json.dumps(pu))
    d["sha256_input"][nama] = "f" * 64
    T2[f"{nama}: catatan praujian berbeda"] = coba(PRAUJIAN_JSON=berkas(f"pu_{nama}.json", json.dumps(d)))
T2["protokol tanpa input_terpatok"] = coba(PROT={k: v for k, v in kunci.items() if k != "input_terpatok"})
T2["praujian tanpa sha256_input"] = coba(PRAUJIAN_JSON=berkas("pu_tanpa_input.json", json.dumps({k: v for k, v in pu.items() if k != "sha256_input"})))
T2["praujian JSON rusak"] = coba(PRAUJIAN_JSON=berkas("pu_rusak.json", "{ini bukan json"))
T2["praujian JSON bukan objek"] = coba(PRAUJIAN_JSON=berkas("pu_list.json", "[1, 2]"))
T2["praujian bukan UTF-8"] = coba(PRAUJIAN_JSON=berkas("pu_biner.json", b"\xff\xfe\x00\x81"))
H["T2_fungsi"] = T2
# byte terverifikasi = yang dipakai pemuat (manifest, cache) meski disk 'hilang' setelah gerbang
G.update(dict(PROT=kunci, git=okgit))
_, _, di = G["periksa_gerbang_inferensi"]()
G.update(asli)
G["INPUT"] = {k: TMP / "HILANG" for k in asli["INPUT"]}
df_b = G["muat_manifest"](di["manifest"])
pop_b = G["acuan_latih"](di["fitur_cache"])[0]
G.update(asli)
H["T2_byte_terverifikasi"] = {"sha_byte_sama_protokol": {k: hashlib.sha256(v).hexdigest() == asli["PROT"]["input_terpatok"][k]["sha256"] for k, v in di.items()},
                              "manifest_dari_byte_tanpa_disk_sama": bool(df_b.equals(G["muat_manifest"]())),
                              "cache_dari_byte_tanpa_disk_sama": pop_b == G["acuan_latih"]()[0]}
builtins.__import__ = asli_imp
H["T2_ml_diimpor"] = [m for m in ("joblib", "sklearn", "torch") if m in sys.modules]

# ================= Tingkat 3: sandbox proses NYATA + git nyata =================
SB = TMP / "sandbox"
SBB = SB / "backend"
SBE = SBB / "data/eksperimen/ser_inesco/e3d_rencana"
shutil.copytree(B / "app", SBB / "app", ignore=shutil.ignore_patterns("__pycache__"))
for f in ("e3d1.py", "AUDIT_E3D_NORMALISASI_F0.md", "r1_cache_per_penutur.csv", "r2_pergeseran_per_kondisi.csv", "f0_produksi_per_ucapan.csv"):
    (SBE).mkdir(parents=True, exist_ok=True)
    shutil.copy2(E / f, SBE / f)
(SBE / "run").mkdir()
shutil.copy2(E / "run/fitur_inesco_em1.npz", SBE / "run/fitur_inesco_em1.npz")
for rel in ("models/emotion.joblib", "data/inesco/manifest.csv", "data/fitur_cache.npz"):
    (SBB / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(B / rel, SBB / rel)                    # salin BYTE saja (tidak di-unpickle)
prot = json.loads((E / "protokol_e3d1.json").read_text(encoding="utf-8"))
prot["status"] = "dikunci (SIMULASI SANDBOX UJI; protokol repo TIDAK dikunci)"
(SBE / "protokol_e3d1.json").write_text(json.dumps(prot, indent=1, ensure_ascii=False), encoding="utf-8")
GIT = ["git", "-C", str(SB), "-c", "user.name=uji", "-c", "user.email=uji@sandbox.lokal", "-c", "core.autocrlf=false"]
subprocess.run(GIT[:3] + ["init", "-q"], check=True)
subprocess.run(GIT + ["add", "-A"], check=True)
subprocess.run(GIT + ["commit", "-qm", "sandbox"], check=True)
H["T3_praujian_sandbox"] = proses([PY, "-I", "-W", "ignore", str(SBE / "e3d1.py"), "--bagian", "praujian"], SBB)
stub_log = TMP / "stub_log.json"
WRAP = TMP / "wrapper.py"
WRAP.write_text(r'''
import hashlib, json, runpy, sys, types
log, skrip, model = sys.argv[1], sys.argv[2], sys.argv[3]
class Stub(types.ModuleType):
    def load(self, f):
        with open(model, "ab") as h:              # berkas model di disk DIUBAH setelah gerbang lolos
            h.write(b"SETELAH_GERBANG")
        data = f.read() if hasattr(f, "read") else open(f, "rb").read()
        json.dump({"tipe_argumen": type(f).__name__, "sha_byte_diterima": hashlib.sha256(data).hexdigest(),
                   "sha_disk_setelah_diubah": hashlib.sha256(open(model, "rb").read()).hexdigest()}, open(log, "w"))
        raise SystemExit("STUB-LOAD: gerbang lolos; model ASLI tidak di-unpickle")
sys.modules["joblib"] = Stub("joblib")
met = types.ModuleType("sklearn.metrics"); met.f1_score = met.roc_auc_score = None
skl = types.ModuleType("sklearn"); skl.metrics = met
sys.modules["sklearn"], sys.modules["sklearn.metrics"] = skl, met
sys.argv = [skrip, "--bagian", "inferensi", "--konfirmasi-inferensi"]
runpy.run_path(skrip, run_name="__main__")
''', encoding="utf-8")
SBM = SBB / "models/emotion.joblib"


def jalankan_sandbox():
    if stub_log.exists():
        stub_log.unlink()
    r = proses([PY, "-I", "-W", "ignore", str(WRAP), str(stub_log), str(SBE / "e3d1.py"), str(SBM)], SBB)
    r["stub_dipanggil"] = stub_log.exists()
    return r


def ubah_sementara(path, aksi):
    cadangan = path.read_bytes() if path.exists() else None
    aksi(path)
    hasil = jalankan_sandbox()
    if cadangan is not None:
        path.write_bytes(cadangan)
    return hasil


T3 = {}
T3["P1 semua valid (jalur lolos sampai joblib.load stub)"] = jalankan_sandbox()
T3["P1 bukti byte"] = json.loads(stub_log.read_text()) if stub_log.exists() else None
SBM.write_bytes((B / "models/emotion.joblib").read_bytes())          # pulihkan model sandbox
T3["P2 protokol diubah lokal (tidak di-commit)"] = ubah_sementara(SBE / "protokol_e3d1.json", lambda p: p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8"))
T3["P3 praujian JSON rusak"] = ubah_sementara(SBE / "run/praujian_U_v3/praujian_e3d1.json", lambda p: p.write_text("{rusak", encoding="utf-8"))
T3["P4 fitur INESCO diubah 1 byte"] = ubah_sementara(SBE / "run/fitur_inesco_em1.npz", lambda p: p.write_bytes(p.read_bytes() + b"\x00"))
T3["P5 model diubah 1 byte"] = ubah_sementara(SBM, lambda p: p.write_bytes(p.read_bytes() + b"\x00"))
T3["P6 manifest diubah 1 byte"] = ubah_sementara(SBB / "data/inesco/manifest.csv", lambda p: p.write_bytes(p.read_bytes() + b"\n"))
T3["P7 fitur_cache diubah 1 byte"] = ubah_sementara(SBB / "data/fitur_cache.npz", lambda p: p.write_bytes(p.read_bytes() + b"\x00"))
T3["P8 model tidak ada"] = ubah_sementara(SBM, lambda p: p.unlink())
T3["P9 manifest tidak ada"] = ubah_sementara(SBB / "data/inesco/manifest.csv", lambda p: p.unlink())
H["T3_sandbox_proses_nyata"] = T3
H["T3_model_asli_sama_dengan_salinan_sandbox"] = sha(B / "models/emotion.joblib") == sha(SBM)
H["repo_run_tidak_berubah"] = sorted(str(p) for p in (E / "run").rglob("*")) == run_awal
H["repo_model_sha_tetap"] = sha(B / "models/emotion.joblib") == "f5a8c24674ea5ec035603fdb7f752e9fbcf7e72997bf199f817b131ff5f79a60"
(TMP / "hasil_uji_integritas_input.json").write_text(json.dumps(H, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(H, indent=1, ensure_ascii=False))
