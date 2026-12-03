"""E3-B tahap 1: analisis deskriptif pendukung audit (TANPA training, tanpa model).

Dari folder backend (python lab):
    python -I data/eksperimen/ser_inesco/e3b_tahap1/kode/analisis_deskriptif.py

A. Dari cache log-mel (semua ucapan): seberapa besar variasi yang dihapus CMN (rata per pita) dan yang AKAN dihapus CMVN
   (simpangan per pita setelah CMN) dijelaskan oleh penutur vs emosi (eta kuadrat).
B. F0 (pyin) pada subset tetap 25 ucapan per penutur x emosi: jarak F0 antarpenutur vs antaremosi (semiton), untuk menilai
   rentang augmentasi pitch yang aman.
Hanya membaca manifest, cache, dan audio INESCO; hanya menulis ke e3b_tahap1/analisis/.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import librosa
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
sys.path.insert(0, str(BACKEND))
from app import audio as app_audio  # noqa: E402  dipakai saja (urutan preprocessing sama dengan notebook sel 11)

EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
OUT = EKS / "e3b_tahap1" / "analisis"
OUT.mkdir(parents=True, exist_ok=True)
N_MELS, N_FFT, HOP, SR = 64, 400, 160, 16000
T0 = time.time()

manifest = pd.read_csv(BACKEND / "data" / "inesco" / "manifest.csv")
df = manifest[manifest["status"] == "ok"].copy().reset_index(drop=True)
df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
z = np.load(EKS / f"cache_logmel{N_MELS}.npz", allow_pickle=False)
assert str(z["sidik"]) == hashlib.sha256(("|".join(df["sha256"]) + f"|{N_MELS}|{N_FFT}|{HOP}|opus=False|").encode()
                                         ).hexdigest()[:16], "cache tidak cocok dengan manifest"
flat, panjang = z["flat"], z["panjang"]
batas = np.concatenate([[0], np.cumsum(panjang)])
fitur = [flat[:, batas[i]:batas[i + 1]] for i in range(len(panjang))]


def eta2(nilai: np.ndarray, grup: np.ndarray) -> float:
    """SS antar grup / SS total (satu faktor)."""
    m = nilai.mean()
    ss_t = ((nilai - m) ** 2).sum()
    ss_b = sum(((nilai[grup == g].mean() - m) ** 2) * (grup == g).sum() for g in np.unique(grup))
    return float(ss_b / ss_t) if ss_t > 0 else float("nan")


def eta2_dalam(nilai: np.ndarray, grup: np.ndarray, blok: np.ndarray) -> float:
    """eta kuadrat faktor `grup` setelah rata per `blok` dihapus (efek emosi di dalam penutur)."""
    r = nilai.copy()
    for b in np.unique(blok):
        r[blok == b] -= r[blok == b].mean()
    return eta2(r, grup)


pen, emo = df["penutur"].to_numpy(), df["label"].to_numpy()
rata_pita = np.stack([f.mean(axis=1) for f in fitur])                                   # yang dihapus CMN
sd_pita = np.stack([(f - f.mean(axis=1, keepdims=True)).std(axis=1) for f in fitur])   # yang akan dihapus CMVN
baris = []
for nama, M in (("rata_per_pita (dihapus CMN, sudah ada)", rata_pita), ("sd_per_pita setelah CMN (akan dihapus CMVN)", sd_pita)):
    e_pen = np.array([eta2(M[:, b], pen) for b in range(N_MELS)])
    e_emo = np.array([eta2(M[:, b], emo) for b in range(N_MELS)])
    e_emo_d = np.array([eta2_dalam(M[:, b], emo, pen) for b in range(N_MELS)])
    for rentang, sl in (("semua pita", slice(0, 64)), ("pita 0-15 (rendah)", slice(0, 16)), ("pita 16-47 (tengah)", slice(16, 48)),
                        ("pita 48-63 (tinggi)", slice(48, 64))):
        baris.append({"besaran": nama, "pita": rentang, "eta2_penutur": e_pen[sl].mean(), "eta2_emosi": e_emo[sl].mean(),
                      "eta2_emosi_dalam_penutur": e_emo_d[sl].mean()})
TA = pd.DataFrame(baris)
TA.to_csv(OUT / "eta2_cmn_cmvn.csv", index=False)

# sd rata (semua pita) per penutur x emosi: gambaran "dinamika" yang akan diratakan CMVN
sd_rata = pd.DataFrame({"penutur": pen, "emosi": emo, "sd": sd_pita.mean(axis=1)})
TS = sd_rata.pivot_table(index="penutur", columns="emosi", values="sd", aggfunc="mean")
TS.to_csv(OUT / "sd_pita_per_penutur_emosi.csv")

# ---- B. F0 pada subset tetap ----
rng = np.random.default_rng(20261205)
pilih = []
for p in sorted(df["penutur"].unique()):
    for e in ("angry", "happy", "sad"):
        pilih += list(np.sort(rng.choice(df.index[(df["penutur"] == p) & (df["label"] == e)].to_numpy(), 25, replace=False)))
sub = df.loc[pilih]
f0 = []
for i, r in sub.iterrows():
    y = app_audio.decode_bytes((BACKEND / "data" / "inesco" / r["path"]).read_bytes())
    s, e = app_audio.voiced_bounds(y)
    y = app_audio.peak_normalize(y[s:e])
    f, v, _ = librosa.pyin(y, fmin=60, fmax=600, sr=SR, frame_length=1024, hop_length=HOP)
    f = f[v & np.isfinite(f)]
    f0.append({"indeks_df": i, "penutur": r["penutur"], "emosi": r["label"], "n_voiced": int(len(f)),
               "f0_median_hz": float(np.median(f)) if len(f) else np.nan,
               "f0_iqr_st": float(np.subtract(*np.percentile(12 * np.log2(f / 100), [75, 25]))) if len(f) > 4 else np.nan})
F0 = pd.DataFrame(f0)
F0["f0_st"] = 12 * np.log2(F0["f0_median_hz"] / 100)          # semiton relatif 100 Hz
F0.to_csv(OUT / "f0_subset.csv", index=False)
TF = F0.pivot_table(index="penutur", columns="emosi", values="f0_st", aggfunc="median")
TF_hz = F0.pivot_table(index="penutur", columns="emosi", values="f0_median_hz", aggfunc="median")
TI = F0.pivot_table(index="penutur", columns="emosi", values="f0_iqr_st", aggfunc="median")
ringkas = {
    "f0_median_st_per_penutur_emosi": TF.round(2).to_dict(),
    "f0_median_hz_per_penutur_emosi": TF_hz.round(1).to_dict(),
    "f0_iqr_st_per_penutur_emosi": TI.round(2).to_dict(),
    "rentang_antaremosi_dalam_penutur_st": (TF.max(axis=1) - TF.min(axis=1)).round(2).to_dict(),
    "jarak_angry_sad_dalam_penutur_st": (TF["angry"] - TF["sad"]).round(2).to_dict(),
    "jarak_happy_sad_dalam_penutur_st": (TF["happy"] - TF["sad"]).round(2).to_dict(),
    "selisih_penutur_sama_gender_st": {"F fcim-fyat": round(float((TF.loc["fcim"] - TF.loc["fyat"]).mean()), 2),
                                       "M mbaz-mdpa": round(float((TF.loc["mbaz"] - TF.loc["mdpa"]).mean()), 2)},
    "selisih_gender_st": round(float(TF.loc[["fcim", "fyat"]].values.mean() - TF.loc[["mbaz", "mdpa"]].values.mean()), 2),
    "eta2_f0_penutur": round(eta2(F0["f0_st"].to_numpy(), F0["penutur"].to_numpy()), 3),
    "eta2_f0_emosi": round(eta2(F0["f0_st"].to_numpy(), F0["emosi"].to_numpy()), 3),
    "eta2_f0_emosi_dalam_penutur": round(eta2_dalam(F0["f0_st"].to_numpy(), F0["emosi"].to_numpy(),
                                                    F0["penutur"].to_numpy()), 3),
    "n_subset": int(len(F0)), "tanpa_voiced": int((F0["n_voiced"] == 0).sum()),
    "eta2_cmn_cmvn": TA.round(3).to_dict(orient="records"),
    "sd_pita_per_penutur_emosi": TS.round(3).to_dict(),
    "detik": round(time.time() - T0, 1),
    "versi": {"librosa": librosa.__version__, "numpy": np.__version__, "pandas": pd.__version__},
}
(OUT / "ringkasan_deskriptif.json").write_text(json.dumps(ringkas, indent=1, ensure_ascii=False), encoding="utf-8")
print(TA.round(3).to_string())
print("\nsd per pita (rata) per penutur x emosi\n", TS.round(3))
print("\nF0 median (semiton re 100 Hz)\n", TF.round(2), "\nHz\n", TF_hz.round(0))
print(json.dumps({k: v for k, v in ringkas.items() if k.startswith(("rentang", "jarak", "selisih", "eta2_f0", "n_", "tanpa", "detik"))},
                 indent=1, ensure_ascii=False))
