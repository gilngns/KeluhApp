"""Uji gerbang inferensi E3-D1 TANPA memuat model. Dijalankan dari folder backend.
Penjaga impor: joblib/sklearn/torch -> RuntimeError (bukan SystemExit), jadi jalur yang mencapai model akan terlihat beda.
Bagian A: skrip asli sebagai proses (normal, -O, -OO). Bagian B: setiap syarat gerbang digagalkan satu per satu (syarat lain
disimulasikan terpenuhi) + kasus semua syarat terpenuhi hanya memanggil fungsi GERBANG (bukan bagian_inferensi).
Berkas sementara hanya di scratchpad; repo tidak ditulis."""
import builtins
import json
import runpy
import shutil
import subprocess
import sys
import types
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
B = Path.cwd()
SKRIP = B / "data/eksperimen/ser_inesco/e3d_rencana/e3d1.py"
TMP = Path(sys.argv[1])
TMP.mkdir(exist_ok=True)
PY = sys.executable
PENJAGA = ("import builtins,sys\n_a=builtins.__import__\n"
           "def _g(n,*a,**k):\n    if n.split('.')[0] in ('joblib','sklearn','torch'): raise RuntimeError('MODEL/ML DIIMPOR: '+n)\n    return _a(n,*a,**k)\n"
           "builtins.__import__=_g\n")
hasil = {"A_proses": [], "B_per_syarat": []}

# ---------------- A. skrip asli sebagai proses ----------------
for flag, bagian, ekstra in (("", "inferensi", []), ("", "inferensi", ["--konfirmasi-inferensi"]), ("-O", "inferensi", ["--konfirmasi-inferensi"]),
                             ("-OO", "inferensi", ["--konfirmasi-inferensi"]), ("-O", "praujian", []), ("-O", "fitur", [])):
    kode = PENJAGA + (f"import runpy\nsys.argv=['e3d1.py','--bagian','{bagian}'] + {ekstra!r}\n"
                      "try:\n    runpy.run_path(r'" + str(SKRIP) + "', run_name='__main__')\n"
                      "except SystemExit as e:\n    print('SystemExit:', e)\n"
                      "print('joblib_dimuat=', 'joblib' in sys.modules, 'sklearn_dimuat=', 'sklearn' in sys.modules)\n")
    args = [PY, "-I", "-B"] + ([flag] if flag else []) + ["-c", kode]
    p = subprocess.run(args, capture_output=True, text=True, cwd=B)
    out = (p.stdout + p.stderr).strip().splitlines()
    hasil["A_proses"].append({"perintah": f"python {flag} e3d1.py --bagian {bagian} {' '.join(ekstra)}".replace("  ", " "),
                              "keluaran": out[-2:] if len(out) >= 2 else out})

# ---------------- B. per syarat, di dalam proses (penjaga impor aktif) ----------------
exec(PENJAGA)
sys.argv = ["e3d1.py", "--bagian", "inferensi", "--konfirmasi-inferensi"]
ns = runpy.run_path(str(SKRIP), run_name="e3d1_uji")          # hanya definisi; __main__ tidak dijalankan
G = ns["periksa_gerbang_inferensi"].__globals__                # dict global ASLI yang dipakai fungsi
asli = {k: G[k] for k in ("PROT", "git", "PRAUJIAN_JSON", "FITUR_NPZ", "arg")}
pu_asli = json.loads(asli["PRAUJIAN_JSON"].read_text(encoding="utf-8"))
ok_git = lambda *a: types.SimpleNamespace(returncode=0)
gagal_git = lambda *a: types.SimpleNamespace(returncode=1)
dikunci = dict(asli["PROT"], status="dikunci (SIMULASI UJI; berkas protokol TIDAK diubah)")


def pu_varian(nama, **ubah):
    d = dict(pu_asli)
    for k, v in ubah.items():
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    f = TMP / f"praujian_{nama}.json"
    f.write_text(json.dumps(d), encoding="utf-8")
    return f


fitur_ubah = TMP / "fitur_diubah.npz"
shutil.copyfile(asli["FITUR_NPZ"], fitur_ubah)
with open(fitur_ubah, "ab") as fh:
    fh.write(b"\x00")                                          # 1 byte tambahan -> SHA berbeda
skenario = [
    ("S1 tanpa --konfirmasi-inferensi", dict(arg=types.SimpleNamespace(konfirmasi_inferensi=False, bagian="inferensi")), "GERBANG 1"),
    ("S2 protokol belum dikunci", dict(PROT=asli["PROT"]), "GERBANG 2"),
    ("S3 protokol tidak bersih di git", dict(PROT=dikunci, git=gagal_git), "GERBANG 3"),
    ("S4a berkas praujian tidak ada", dict(PROT=dikunci, git=ok_git, PRAUJIAN_JSON=TMP / "tidak_ada.json"), "GERBANG 4"),
    ("S4b praujian tidak lulus", dict(PROT=dikunci, git=ok_git, PRAUJIAN_JSON=pu_varian("tidak_lulus", lulus=False)), "GERBANG 4"),
    ("S4c SHA protokol berbeda", dict(PROT=dikunci, git=ok_git, PRAUJIAN_JSON=pu_varian("sha_prot", sha256_protokol="0" * 64)), "GERBANG 4"),
    ("S4d SHA skrip berbeda", dict(PROT=dikunci, git=ok_git, PRAUJIAN_JSON=pu_varian("sha_skrip", sha256_skrip="0" * 64)), "GERBANG 4"),
    ("S5a SHA fitur tervalidasi salah", dict(PROT=dikunci, git=ok_git, PRAUJIAN_JSON=pu_varian("sha_fitur", sha256_fitur_npz="f" * 64)), "GERBANG 5"),
    ("S5b berkas fitur diubah 1 byte", dict(PROT=dikunci, git=ok_git, FITUR_NPZ=fitur_ubah), "GERBANG 5"),
    ("S5c berkas fitur tidak ada", dict(PROT=dikunci, git=ok_git, FITUR_NPZ=TMP / "tidak_ada.npz"), "GERBANG 5"),
    ("S5d praujian tanpa SHA fitur", dict(PROT=dikunci, git=ok_git, PRAUJIAN_JSON=pu_varian("tanpa_sha_fitur", sha256_fitur_npz=None)), "GERBANG 5"),
]
for nama, ubah, harap in skenario:
    G.update(asli)
    G.update(ubah)
    for fungsi in ("periksa_gerbang_inferensi", "bagian_inferensi"):   # bagian_inferensi juga: gerbang harus menolak duluan
        try:
            G[fungsi]()
            r = "TIDAK DITOLAK"
        except SystemExit as e:
            r = str(e)
        except RuntimeError as e:
            r = "RUNTIME: " + str(e)
        hasil["B_per_syarat"].append({"skenario": nama, "fungsi": fungsi, "pesan": r[:120], "sesuai_harapan": r.startswith(harap),
                                      "joblib_sklearn_dimuat": any(m in sys.modules for m in ("joblib", "sklearn"))})
# S6: semua syarat terpenuhi (simulasi kunci + git) -> HANYA fungsi gerbang dipanggil, TIDAK bagian_inferensi
G.update(asli)
G.update(dict(PROT=dikunci, git=ok_git))
pu, data = G["periksa_gerbang_inferensi"]()
import hashlib
hasil["S6_semua_syarat_terpenuhi"] = {"gerbang_lolos": True, "sha_byte_dikembalikan": hashlib.sha256(data).hexdigest(),
                                      "sama_dengan_praujian": hashlib.sha256(data).hexdigest() == pu["sha256_fitur_npz"],
                                      "catatan": "bagian_inferensi TIDAK dipanggil; model tidak dimuat"}
G.update(asli)
hasil["akhir"] = {"joblib_di_sys_modules": "joblib" in sys.modules, "sklearn_di_sys_modules": "sklearn" in sys.modules,
                  "semua_B_sesuai": all(x["sesuai_harapan"] for x in hasil["B_per_syarat"])}
(TMP / "hasil_uji_gerbang.json").write_text(json.dumps(hasil, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(hasil, indent=1, ensure_ascii=False))
