"""E3-C: jarak-ke-pusat-kelas (LOSO) dengan keluarga fitur yang dipisah tegas (READ-ONLY; membaca hasil_per_ucapan.csv).

Dari folder backend:  python -I data/eksperimen/ser_inesco/e3c_audit_kanal/analisis_tambahan.py
Keluarga:
  noise_murni  : hanya segmen NON-ucapan (sebelum/sesudah voiced_bounds) -> sidik kanal/sesi tanpa suara penutur
  f0           : F0 median + IQR (pyin) -> sifat vokal, praktis kebal respons mikrofon
  level        : level sebelum normalisasi puncak + rentang dinamis -> CAMPURAN gain kanal dan usaha vokal
  spektral     : bentuk spektrum ucapan -> campuran vokal (formant/timbre) dan respons kanal
Fungsi pusat_kelas() diambil dari analisis_kanal.py (tidak disalin). Tidak ada parameter yang dioptimasi.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
OUT = BACKEND / "data" / "eksperimen" / "ser_inesco" / "e3c_audit_kanal"
assert not (OUT / "t10_pusat_kelas_keluarga_murni.csv").exists(), "sudah ada: tidak ditimpa"
spec = importlib.util.spec_from_file_location("ak", OUT / "analisis_kanal.py")
ak = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ak)                      # hanya definisi (bagian utama dijaga __main__)
H = pd.read_csv(OUT / "hasil_per_ucapan.csv")
KEL = {"noise_murni": ["noise_rms_dbfs", "noise_floor_p10_dbfs", "noise_hum_50_60_db", "noise_pita_20_250", "noise_pita_250_1000",
                       "noise_pita_1000_4000", "noise_pita_4000_8000", "noise_pita_8000_16000"],
       "f0": ["f0_median_hz", "f0_iqr_st"],
       "level": ["pra_norm_rms_dbfs", "pra_norm_peak_dbfs", "rentang_dinamis_db"],
       "spektral": ak.SPEKTRAL}
rows, ring = [], {}
for fam, kol in KEL.items():
    for norm in (False, True):
        t = ak.pusat_kelas(H, kol, norm_per_penutur=norm).assign(keluarga=fam, normalisasi_per_penutur=norm)
        rows.append(t)
        tot = lambda p, k: float(t[(t.penutur == p) & (t.label != k)][f"pred_{k}"].sum() /
                                 t[(t.penutur == p) & (t.label != k)][["pred_angry", "pred_happy", "pred_sad"]].sum().sum())
        ring[f"{fam}:norm={norm}"] = {"recall_rata": float(t["recall"].mean()), "fcim->angry": tot("fcim", "angry"),
                                     "mbaz->happy": tot("mbaz", "happy"), "fyat->angry": tot("fyat", "angry"),
                                     "mdpa->happy": tot("mdpa", "happy")}
pd.concat(rows, ignore_index=True).to_csv(OUT / "t10_pusat_kelas_keluarga_murni.csv", index=False)
(OUT / "t10_ringkas.json").write_text(json.dumps(ring, indent=1), encoding="utf-8")
print(pd.DataFrame(ring).T.round(3).to_string())
