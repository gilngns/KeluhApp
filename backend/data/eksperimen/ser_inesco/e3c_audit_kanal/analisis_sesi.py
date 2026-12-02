"""E3-C: efek SESI (tanggal bext) vs emosi, di dalam penutur (READ-ONLY; membaca hasil analisis_kanal.py dan metadata_riff.py).

Dari folder backend:  python -I data/eksperimen/ser_inesco/e3c_audit_kanal/analisis_sesi.py
Logika: sesi = (penutur, tanggal bext). Kelas happy direkam lintas >= 2 tanggal di setiap penutur, sehingga efek sesi dapat
diuji DENGAN EMOSI TETAP (happy saja). Untuk angry/sad, sesi hampir identik dengan emosi (terkonfounded).
Catatan: tanggal bext dapat berarti waktu ekspor/penyuntingan, bukan waktu rekam; ditafsirkan sebagai 'blok produksi'.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kruskal

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
OUT = BACKEND / "data" / "eksperimen" / "ser_inesco" / "e3c_audit_kanal"
for f in ("t9_sesi_happy.csv", "t9_sesi_ringkas.json"):
    assert not (OUT / f).exists(), f"{f} sudah ada: tidak ditimpa"
H = pd.read_csv(OUT / "hasil_per_ucapan.csv")
M = pd.read_csv(OUT / "t0_metadata_riff_per_berkas.csv")[["path", "bext_tanggal", "bext_originator", "urutan_chunk"]]
H = H.merge(M, on="path", how="left", validate="one_to_one")
assert H["bext_tanggal"].notna().all()
PR = []
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
for seed in (42, 7, 2027):
    for p in ["fcim", "fyat", "mbaz", "mdpa"]:
        for g in range(5):
            z = np.load(EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_B_{p}_g{g}.npz")
            za = np.load(EKS / "e3b_a1" / "prob" / f"prob_{seed}_B_{p}_g{g}.npz")
            PR += [{"path": str(a), "lengan": "e2c_bn", "benar": int(pr.argmax() == y), "p_angry": pr[0], "p_happy": pr[1], "p_sad": pr[2]}
                   for a, y, pr in zip(z["path_baru"], z["y_baru"], z["prob_baru_snapshot_bn"])]
            PR += [{"path": str(a), "lengan": "a1_bn", "benar": int(pr.argmax() == y), "p_angry": pr[0], "p_happy": pr[1], "p_sad": pr[2]}
                   for a, y, pr in zip(za["path_kalimat_baru"], za["y_kalimat_baru"], za["prob_snapshot_bn_kalimat_baru"])]
PR = pd.DataFrame(PR).groupby(["lengan", "path"]).mean().reset_index()
FITUR = ["noise_floor_p10_dbfs", "noise_rms_dbfs", "pra_norm_rms_dbfs", "pra_norm_peak_dbfs", "noise_pita_4000_8000",
         "rentang_dinamis_db", "f0_median_hz", "centroid_hz", "rms_norm_db", "porsi_jeda", "durasi_proses"]
baris = []
for p, g in H[H.label == "happy"].groupby("penutur"):
    sesi = g["bext_tanggal"].value_counts()
    sesi_ok = sesi[sesi >= 10].index.tolist()           # sesi dengan >= 10 ucapan happy
    gg = g[g.bext_tanggal.isin(sesi_ok)]
    for c in FITUR:
        grup = [gg.loc[gg.bext_tanggal == s, c].dropna().to_numpy() for s in sesi_ok]
        ok = len(grup) >= 2 and all(len(x) >= 10 for x in grup)
        baris.append({"penutur": p, "fitur": c, "sesi": " | ".join(f"{s} (n={sesi[s]})" for s in sesi_ok),
                      **{f"median_{s}": float(np.median(x)) for s, x in zip(sesi_ok, grup)},
                      "kruskal_p": float(kruskal(*grup).pvalue) if ok else np.nan})
    for lg in ("e2c_bn", "a1_bn"):
        q = gg.merge(PR[PR.lengan == lg], on="path")
        for c in ("benar", "p_angry", "p_happy", "p_sad"):
            grup = [q.loc[q.bext_tanggal == s, c].to_numpy() for s in sesi_ok]
            ok = len(grup) >= 2 and all(len(x) >= 10 for x in grup)
            baris.append({"penutur": p, "fitur": f"model:{lg}:{c}", "sesi": " | ".join(f"{s} (n={sesi[s]})" for s in sesi_ok),
                          **{f"median_{s}": float(np.mean(x)) for s, x in zip(sesi_ok, grup)},
                          "kruskal_p": float(kruskal(*grup).pvalue) if ok else np.nan})
T = pd.DataFrame(baris)
T["kruskal_p_bonferroni"] = np.minimum(T["kruskal_p"] * T["kruskal_p"].notna().sum(), 1.0)
T.to_csv(OUT / "t9_sesi_happy.csv", index=False)
blok = H.groupby(["penutur", "label"])["bext_tanggal"].agg(lambda s: dict(s.value_counts())).to_dict()
(OUT / "t9_sesi_ringkas.json").write_text(json.dumps({"tanggal_per_penutur_emosi": {f"{k[0]}/{k[1]}": v for k, v in blok.items()},
                                                      "n_uji": int(T["kruskal_p"].notna().sum())}, indent=1, default=int),
                                          encoding="utf-8")
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 20)
print(T.round(4).to_string())
