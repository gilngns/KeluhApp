"""E3-B tahap 1: uji kelayakan memakai ulang estimator `gabungan_berlapis` (kalibrasi_baru) dari tahap 0c TANPA menyalin.

Fungsi diambil langsung dari e3a_tahap0c/kode/tahap0c.py lewat AST (berkas tidak dijalankan sebagai skrip, tidak diubah),
setelah isi berkas dicocokkan dengan sha256_skrip di e3a_tahap0c/provenans.json (akhir baris dinormalkan ke LF).
Lalu snapshot_bn / adabn_penutur dihitung ulang untuk 3 checkpoint E2-C dan dibandingkan dengan prob tersimpan tahap 0c.
INFERENSI SAJA. Dari folder backend:
    python -I data/eksperimen/ser_inesco/e3b_tahap1/kode/uji_pakai_ulang_bn.py
"""
import ast
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.stdout.reconfigure(encoding="utf-8")
torch.set_num_threads(4)
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
SUMBER = EKS / "e3a_tahap0c" / "kode" / "tahap0c.py"
OUT = EKS / "e3b_tahap1" / "analisis"
OUT.mkdir(parents=True, exist_ok=True)


def muat_fungsi(sumber: Path, nama: list[str], konstanta: list[str]) -> dict:
    """Ambil definisi kelas/fungsi/konstanta bernama dari berkas sumber lewat AST, tanpa menjalankan modulnya."""
    teks = sumber.read_bytes().replace(b"\r\n", b"\n")
    sha = hashlib.sha256(teks).hexdigest()
    prov = json.loads((sumber.parents[1] / "provenans.json").read_text(encoding="utf-8"))
    assert sha == prov["sha256_skrip"], f"tahap0c.py berbeda dari yang dipakai tahap 0c ({sha[:12]})"
    pohon = ast.parse(teks.decode("utf-8"))
    simpul = []
    for n in pohon.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in nama:
            simpul.append(n)
        elif isinstance(n, ast.Assign) and any(isinstance(t, ast.Tuple) and any(
                isinstance(e, ast.Name) and e.id in konstanta for e in t.elts) for t in n.targets):
            simpul.append(n)
    ditemukan = {n.name for n in simpul if hasattr(n, "name")}
    assert ditemukan == set(nama), f"tidak ditemukan: {set(nama) - ditemukan}"
    ruang = {"np": np, "torch": torch, "nn": nn, "F": F, "math": math}
    exec(compile(ast.Module(body=simpul, type_ignores=[]), str(sumber), "exec"), ruang)
    return ruang | {"_sha256": sha}


R = muat_fungsi(SUMBER, ["SERKecil", "jendela", "model_dari", "cek_bobot", "kalibrasi_baru", "siapkan_eval", "prob_eval"],
                ["CROP", "BATCH_BARU"])
print(f"fungsi diambil dari tahap0c.py (sha256 {R['_sha256'][:12]}, cocok dengan provenans); CROP {R['CROP']}, "
      f"batch {R['BATCH_BARU']}")

manifest = pd.read_csv(BACKEND / "data" / "inesco" / "manifest.csv")
df = manifest[manifest["status"] == "ok"].copy().reset_index(drop=True)
z = np.load(EKS / "cache_logmel64.npz", allow_pickle=False)
flat, panjang = z["flat"], z["panjang"]
batas = np.concatenate([[0], np.cumsum(panjang)])
fitur = [flat[:, batas[i]:batas[i + 1]] for i in range(len(panjang))]
ms = pd.read_csv(EKS / "e2c_77505a7fea" / "manifest_split.csv")
LK = ms.set_index("path").loc[df["path"], "lipatan_kalimat"].to_numpy()
PEN = df["penutur"].to_numpy()
POS = {p: i for i, p in enumerate(df["path"])}

hasil = []
for seed, s, g in ((42, "fcim", 0), (7, "mbaz", 2), (2027, "mdpa", 4)):
    t0 = time.time()
    ck = torch.load(EKS / "e2c_77505a7fea" / "model" / f"model_{seed}_B_{s}_g{g}.pt", weights_only=False)
    state = ck["state_dict_per_epoch"][20]
    stat = (ck["stat_mean"].numpy(), ck["stat_std"].numpy())
    simpan = np.load(EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_B_{s}_g{g}.npz")
    i_baru = np.array([POS[p] for p in simpan["path_baru"]])
    i_tr = np.where((PEN != s) & (LK != g))[0]
    i_pen = np.where(PEN == s)[0]
    win = {i: R["jendela"](fitur[i], stat) for i in np.concatenate([i_tr, i_pen])}
    ev = R["siapkan_eval"](i_baru, win)
    for kond, idx in (("snapshot_bn", i_tr), ("adabn_penutur", i_pen)):
        p = R["prob_eval"](R["kalibrasi_baru"](state, idx, win), ev)
        d = float(np.abs(p - simpan[f"prob_baru_{kond}"]).max())
        sama = bool((p.argmax(1) == simpan[f"prob_baru_{kond}"].argmax(1)).all())
        hasil.append({"seed": seed, "model": f"B_{s}_g{g}", "kondisi": kond, "selisih_prob_maks": d,
                      "prediksi_identik": sama, "detik": round(time.time() - t0, 1)})
        print(hasil[-1])
T = pd.DataFrame(hasil)
T.to_csv(OUT / "uji_pakai_ulang_bn.csv", index=False)
lulus = bool((T["selisih_prob_maks"] <= 1e-6).all() and T["prediksi_identik"].all())
(OUT / "uji_pakai_ulang_bn.json").write_text(json.dumps(
    {"sumber": str(SUMBER.relative_to(BACKEND)), "sha256_sumber_lf": R["_sha256"], "ambang": 1e-6, "lulus": lulus,
     "selisih_maks": float(T["selisih_prob_maks"].max()), "n": len(T)}, indent=1), encoding="utf-8")
print("LULUS" if lulus else "GAGAL", "| selisih maks", T["selisih_prob_maks"].max())
