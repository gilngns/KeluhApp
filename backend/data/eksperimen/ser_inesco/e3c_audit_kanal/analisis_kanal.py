"""E3-C audit diagnostik kanal rekaman vs penutur (READ-ONLY: tanpa training, tanpa cache fitur, tanpa unduhan).

Dari folder backend (venv lab):
    python -I data/eksperimen/ser_inesco/e3c_audit_kanal/analisis_kanal.py ukur      (+/- 10-15 menit, semua 2.398 berkas)
    python -I data/eksperimen/ser_inesco/e3c_audit_kanal/analisis_kanal.py analisis  (detik; membaca hasil 'ukur')

Hanya MEMBACA: WAV INESCO, manifest, prob npz E2-C (tahap 0c) dan A1. Hanya MENULIS tabel hasil analisis ke folder ini.
Pipeline "yang dilihat model" memakai fungsi produksi app.audio (decode_bytes -> voiced_bounds -> peak_normalize), dipakai
apa adanya. Tidak ada model yang dilatih; analisis jarak-ke-pusat-kelas (bagian D) tidak punya parameter yang dioptimasi.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import librosa
import numpy as np
import pandas as pd
import soundfile as sf
from scipy.signal import welch
from scipy.stats import mannwhitneyu, spearmanr

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
sys.path.insert(0, str(BACKEND))
from app import audio as app_audio  # noqa: E402  (dipakai apa adanya)

EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
OUT = EKS / "e3c_audit_kanal"
DATA = BACKEND / "data" / "inesco"
PENUTUR, KELAS = ["fcim", "fyat", "mbaz", "mdpa"], ["angry", "happy", "sad"]
SR16, N_FFT, HOP = 16000, 400, 160
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

manifest = pd.read_csv(DATA / "manifest.csv")
df = manifest[manifest["status"] == "ok"].copy().reset_index(drop=True)
df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
assert len(df) == 2398


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-12))


def frame_rms(x, sr, ms=20):
    f = int(sr * ms / 1000)
    n = len(x) // f
    return np.sqrt(np.mean(x[: n * f].reshape(n, f) ** 2, axis=1) + 1e-20) if n else np.array([np.sqrt(np.mean(x ** 2))])


PITA_NOISE = [(20, 250), (250, 1000), (1000, 4000), (4000, 8000), (8000, 16000), (16000, 22050)]
PITA_SPEECH = [(0, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000)]


def ukur_satu(path: str) -> dict:
    r = {}
    info = sf.info(str(DATA / path))
    x, sr = sf.read(str(DATA / path), dtype="float64", always_2d=True)
    lsb = {"PCM_16": 2 ** 15, "PCM_24": 2 ** 23, "PCM_32": 2 ** 31}.get(info.subtype, np.nan)
    r |= {"sr_berkas": sr, "kanal": x.shape[1], "subtype": info.subtype, "n_sampel": x.shape[0], "durasi_berkas": x.shape[0] / sr}
    L = x[:, 0]
    R = x[:, 1] if x.shape[1] > 1 else None
    mix = x.mean(axis=1)                                        # downmix rata-rata (setara ffmpeg -ac 1 ber-normalisasi)
    r |= {"peak_dbfs": db(np.abs(mix).max()), "rms_dbfs": db(np.sqrt(np.mean(mix ** 2))), "dc_offset": float(mix.mean()),
          "clip_frac": float(np.mean(np.abs(x) >= 1 - 1 / lsb)) if np.isfinite(lsb) else np.nan}
    if R is not None:
        d = np.abs(L - R)
        r |= {"lr_identik_persis": bool(np.array_equal(L, R)), "lr_frac_sampel_beda": float(np.mean(d > 0)),
              "lr_maks_beda_lsb": float(d.max() * lsb), "lr_korelasi": float(np.corrcoef(L, R)[0, 1]),
              "lr_rasio_energi_db": float(10 * np.log10(np.sum(L ** 2) / max(np.sum(R ** 2), 1e-20))),
              "downmix_vs_L_maks_lsb": float(np.abs(mix - L).max() * lsb)}
    # segmen non-ucapan (sebelum/sesudah batas voiced_bounds produksi, dihitung pada sr asli)
    s, e = app_audio.voiced_bounds(mix.astype(np.float32), sr=sr)
    noise = np.concatenate([mix[:s], mix[e:]])
    fr = frame_rms(mix, sr)
    r |= {"noise_floor_p10_dbfs": float(np.percentile(db(fr), 10)), "level_p95_dbfs": float(np.percentile(db(fr), 95)),
          "rentang_dinamis_db": float(np.percentile(db(fr), 95) - np.percentile(db(fr), 10)),
          "non_ucapan_detik": len(noise) / sr}
    if len(noise) >= int(0.05 * sr):
        r["noise_rms_dbfs"] = float(db(np.sqrt(np.mean(noise ** 2))))
        fq, P = welch(noise, fs=sr, nperseg=min(2048, len(noise)))
        tot = P.sum() + 1e-30
        for lo, hi in PITA_NOISE:
            r[f"noise_pita_{lo}_{hi}"] = float(10 * np.log10(P[(fq >= lo) & (fq < hi)].sum() / tot + 1e-12)) if hi <= sr / 2 else np.nan
        k50 = (fq >= 45) & (fq <= 65)
        r["noise_hum_50_60_db"] = float(10 * np.log10(P[k50].max() / np.median(P[(fq > 70) & (fq < 400)]) + 1e-12)) if k50.any() else np.nan
    # ---- jalur yang dilihat model (produksi, 16 kHz) ----
    y = app_audio.decode_bytes((DATA / path).read_bytes())
    s2, e2 = app_audio.voiced_bounds(y)
    yt = y[s2:e2]
    r |= {"pra_norm_peak_dbfs": db(np.abs(yt).max()), "pra_norm_rms_dbfs": db(np.sqrt(np.mean(yt ** 2)))}
    yn = app_audio.peak_normalize(yt)
    r |= {"durasi_proses": len(yn) / SR16, "rms_norm_db": db(np.sqrt(np.mean(yn ** 2))),
          "crest_db": db(np.abs(yn).max()) - db(np.sqrt(np.mean(yn ** 2)))}
    S = np.abs(librosa.stft(yn, n_fft=N_FFT, hop_length=HOP, win_length=N_FFT)) ** 2
    r |= {"centroid_hz": float(np.mean(librosa.feature.spectral_centroid(S=np.sqrt(S), sr=SR16))),
          "bandwidth_hz": float(np.mean(librosa.feature.spectral_bandwidth(S=np.sqrt(S), sr=SR16))),
          "rolloff85_hz": float(np.mean(librosa.feature.spectral_rolloff(S=np.sqrt(S), sr=SR16, roll_percent=0.85))),
          "zcr": float(np.mean(librosa.feature.zero_crossing_rate(yn, frame_length=N_FFT, hop_length=HOP)))}
    fk = np.fft.rfftfreq(N_FFT, 1 / SR16)
    tot = S.sum() + 1e-30
    for lo, hi in PITA_SPEECH:
        r[f"ucapan_pita_{lo}_{hi}"] = float(10 * np.log10(S[(fk >= lo) & (fk < hi)].sum() / tot + 1e-12))
    fr16 = frame_rms(yn, SR16)
    r["porsi_jeda"] = float(np.mean(db(fr16) < db(fr16.max()) - 30))
    f0, v, _ = librosa.pyin(yn, fmin=60, fmax=600, sr=SR16, frame_length=1024, hop_length=HOP)
    f0 = f0[v & np.isfinite(f0)]
    r |= {"f0_median_hz": float(np.median(f0)) if len(f0) else np.nan,
          "f0_iqr_st": float(np.subtract(*np.percentile(12 * np.log2(f0 / 100), [75, 25]))) if len(f0) > 4 else np.nan,
          "porsi_voiced": float(np.mean(v))}
    return r


def bagian_ukur():
    f = OUT / "hasil_per_ucapan.csv"
    assert not f.exists(), f"{f.name} sudah ada: tidak ditimpa"
    rows, t0 = [], time.time()
    for i, r in df.iterrows():
        rows.append({"i": i, "path": r["path"], "penutur": r["penutur"], "gender": r["gender_folder"], "label": r["label"],
                     "kalimat_no": int(r["kalimat_no"]), **ukur_satu(r["path"])})
        if (i + 1) % 200 == 0:
            print(f"  {i + 1}/{len(df)} berkas, {time.time() - t0:.0f} dtk", flush=True)
    pd.DataFrame(rows).to_csv(f, index=False)
    print(f"selesai ukur: {len(rows)} berkas, {time.time() - t0:.0f} dtk")


# ============================================ analisis ============================================
def eta2(v, g):
    v, g = np.asarray(v, float), np.asarray(g)
    ok = np.isfinite(v)
    v, g = v[ok], g[ok]
    m = v.mean()
    sst = ((v - m) ** 2).sum()
    return float(sum(((v[g == k].mean() - m) ** 2) * (g == k).sum() for k in np.unique(g)) / sst) if sst > 0 else np.nan


def eta2_dalam(v, g, blok):
    v = np.asarray(v, float).copy()
    for b in np.unique(blok):
        v[blok == b] -= np.nanmean(v[blok == b])
    return eta2(v, g)


def muat_prediksi():
    """Prediksi per ucapan (kalimat_baru) dari 3 seed: baseline E2-C (tahap 0c) dan A1; snapshot_bn dan EMA."""
    rek = []
    for seed in (42, 7, 2027):
        for p in PENUTUR:
            for g in range(5):
                z = np.load(EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_B_{p}_g{g}.npz")
                for lengan, key in (("e2c_bn", "prob_baru_snapshot_bn"), ("e2c_ema", "prob_snapshot")):
                    for path, y, pr in zip(z["path_baru"], z["y_baru"], z[key]):
                        rek.append({"seed": seed, "lengan": lengan, "path": str(path), "y": int(y), "pred": int(pr.argmax()),
                                    **{f"p_{k}": float(pr[j]) for j, k in enumerate(KELAS)}})
                za = np.load(EKS / "e3b_a1" / "prob" / f"prob_{seed}_B_{p}_g{g}.npz")
                for path, y, pr in zip(za["path_kalimat_baru"], za["y_kalimat_baru"], za["prob_snapshot_bn_kalimat_baru"]):
                    rek.append({"seed": seed, "lengan": "a1_bn", "path": str(path), "y": int(y), "pred": int(pr.argmax()),
                                **{f"p_{k}": float(pr[j]) for j, k in enumerate(KELAS)}})
    return pd.DataFrame(rek)


VOKAL = ["f0_median_hz", "f0_iqr_st", "porsi_voiced", "rms_norm_db", "crest_db", "porsi_jeda", "durasi_proses", "zcr"]
SPEKTRAL = ["centroid_hz", "bandwidth_hz", "rolloff85_hz", "ucapan_pita_0_500", "ucapan_pita_500_1000", "ucapan_pita_1000_2000",
            "ucapan_pita_2000_4000", "ucapan_pita_4000_8000"]
KANAL = ["noise_floor_p10_dbfs", "rentang_dinamis_db", "noise_rms_dbfs", "pra_norm_peak_dbfs", "pra_norm_rms_dbfs", "dc_offset",
         "noise_pita_20_250", "noise_pita_250_1000", "noise_pita_1000_4000", "noise_pita_4000_8000", "noise_pita_8000_16000"]


def pusat_kelas(H, fitur, norm_per_penutur=False):
    """Leave-one-speaker-out: z-score dengan statistik 3 penutur lain (atau per penutur bila norm_per_penutur),
    pusat kelas = rata z per emosi pada 3 penutur lain; ucapan penutur uji -> pusat terdekat (Euclid).
    Tidak ada parameter yang dioptimasi; murni deskriptif."""
    X = H[fitur].to_numpy(float)
    X = np.where(np.isfinite(X), X, np.nanmean(X, axis=0))
    pen, y = H["penutur"].to_numpy(), H["label"].map({k: i for i, k in enumerate(KELAS)}).to_numpy()
    if norm_per_penutur:
        for p in PENUTUR:
            m = pen == p
            X[m] = (X[m] - X[m].mean(0)) / (X[m].std(0) + 1e-9)
    hasil = []
    for s in PENUTUR:
        tr, te = pen != s, pen == s
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
        Z = (X - mu) / sd
        C = np.stack([Z[tr & (y == c)].mean(0) for c in range(3)])
        pred = np.argmin(((Z[te][:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        for c in range(3):
            mk = y[te] == c
            hasil.append({"penutur": s, "label": KELAS[c], **{f"pred_{k}": int((pred[mk] == j).sum()) for j, k in enumerate(KELAS)},
                          "recall": float(np.mean(pred[mk] == c))})
    return pd.DataFrame(hasil)


def bagian_analisis():
    H = pd.read_csv(OUT / "hasil_per_ucapan.csv")
    assert len(H) == 2398
    R = {"sha256_hasil_per_ucapan": sha(OUT / "hasil_per_ucapan.csv"), "sha256_skrip": sha(Path(__file__))}
    pen, lab = H["penutur"].to_numpy(), H["label"].to_numpy()
    blok = (H["penutur"] + "/" + H["label"]).to_numpy()

    # ---- 1. metadata per penutur ----
    meta = H.groupby("penutur").agg(n=("path", "size"), sr=("sr_berkas", lambda s: "/".join(map(str, sorted(s.unique())))),
                                    kanal=("kanal", lambda s: "/".join(map(str, sorted(s.unique())))),
                                    subtype=("subtype", lambda s: "/".join(sorted(s.unique()))),
                                    gender=("gender", "first"), durasi_rata=("durasi_berkas", "mean"),
                                    clip_frac_maks=("clip_frac", "max"), n_berkas_clip=("clip_frac", lambda s: int((s > 0).sum())),
                                    dc_rata=("dc_offset", "mean"), dc_abs_maks=("dc_offset", lambda s: float(s.abs().max())))
    st = H[H.kanal == 2]
    if len(st):
        meta = meta.join(st.groupby("penutur").agg(lr_identik_persis=("lr_identik_persis", "mean"),
                                                   lr_frac_sampel_beda_rata=("lr_frac_sampel_beda", "mean"),
                                                   lr_maks_beda_lsb=("lr_maks_beda_lsb", "max"),
                                                   lr_korelasi_min=("lr_korelasi", "min"),
                                                   lr_rasio_energi_db_rata=("lr_rasio_energi_db", "mean"),
                                                   downmix_vs_L_maks_lsb=("downmix_vs_L_maks_lsb", "max")))
    meta.to_csv(OUT / "t1_metadata_per_penutur.csv")
    # ---- 2. fitur per penutur x emosi + eta^2 ----
    semua = ["peak_dbfs", "rms_dbfs", "pra_norm_peak_dbfs", "pra_norm_rms_dbfs", "noise_floor_p10_dbfs", "noise_rms_dbfs",
             "rentang_dinamis_db", "non_ucapan_detik", "noise_hum_50_60_db", *KANAL[6:], "noise_pita_16000_22050", *VOKAL, *SPEKTRAL]
    semua = list(dict.fromkeys(c for c in semua if c in H))
    tab = H.groupby(["penutur", "label"])[semua].median().round(3)
    tab.to_csv(OUT / "t2_median_per_penutur_emosi.csv")
    et = pd.DataFrame([{"fitur": c, "eta2_penutur": eta2(H[c], pen), "eta2_emosi": eta2(H[c], lab),
                        "eta2_emosi_dalam_penutur": eta2_dalam(H[c], lab, pen),
                        "eta2_penutur_dalam_emosi": eta2_dalam(H[c], pen, lab),
                        "eta2_kanal_stereo_vs_mono": eta2(H[c], H["kanal"].to_numpy()),
                        "eta2_gender": eta2(H[c], H["gender"].to_numpy())} for c in semua]).round(3)
    et.to_csv(OUT / "t3_eta2.csv", index=False)
    # ---- 3. sidik kanal: apakah fcim~mbaz (stereo) dan fyat~mdpa (mono) mengelompok? ----
    sid = []
    for fam, kol in (("noise_non_ucapan", [c for c in KANAL if c.startswith("noise_pita")] + ["noise_rms_dbfs"]),
                     ("level_rekaman", ["noise_floor_p10_dbfs", "rentang_dinamis_db", "pra_norm_rms_dbfs"]),
                     ("vokal", VOKAL), ("spektral_ucapan", SPEKTRAL)):
        X = H[kol].to_numpy(float)
        X = (X - np.nanmean(X, 0)) / (np.nanstd(X, 0) + 1e-9)
        X = np.where(np.isfinite(X), X, 0.0)
        # pusat per penutur dihitung DI DALAM tiap emosi lalu dirata (menghindari beda komposisi label)
        P = {p: np.mean([X[(pen == p) & (lab == k)].mean(0) for k in KELAS], axis=0) for p in PENUTUR}
        d = lambda a, b: float(np.linalg.norm(P[a] - P[b]))
        pas = {"fcim-mbaz (stereo-stereo)": d("fcim", "mbaz"), "fyat-mdpa (mono-mono)": d("fyat", "mdpa"),
               "fcim-fyat (F-F, beda kanal)": d("fcim", "fyat"), "mbaz-mdpa (M-M, beda kanal)": d("mbaz", "mdpa"),
               "fcim-mdpa": d("fcim", "mdpa"), "mbaz-fyat": d("mbaz", "fyat")}
        sid.append({"keluarga": fam, **pas, "rata_sama_kanal": np.mean(list(pas.values())[:2]),
                    "rata_sama_gender": np.mean(list(pas.values())[2:4]), "rata_lain": np.mean(list(pas.values())[4:])})
    SID = pd.DataFrame(sid).round(3)
    SID.to_csv(OUT / "t4_jarak_antar_penutur.csv", index=False)
    # ---- 3b. apakah karakteristik kanal berubah antar emosi di dalam penutur? ----
    kanal_emosi = H.groupby(["penutur", "label"])[["noise_floor_p10_dbfs", "noise_rms_dbfs", "pra_norm_peak_dbfs",
                                                   "pra_norm_rms_dbfs", "noise_pita_4000_8000", "dc_offset"]].median().round(3)
    kanal_emosi.to_csv(OUT / "t5_kanal_per_emosi.csv")
    # ---- 4. kesalahan model ----
    PR = muat_prediksi()
    PR = PR.merge(H[["path", "penutur", "label"]], on="path", how="left", validate="many_to_one")
    assert PR["penutur"].notna().all() and (PR["y"] == PR["label"].map({k: i for i, k in enumerate(KELAS)})).all()
    assert PR.groupby("lengan").size().eq(2398 * 3).all(), "setiap ucapan harus muncul 1x per seed per lengan"
    cm = []
    for lg, g in PR.groupby("lengan"):
        for (p, l), gg in g.groupby(["penutur", "label"]):
            cm.append({"lengan": lg, "penutur": p, "label": l, **{f"pred_{k}": int((gg.pred == j).sum()) for j, k in enumerate(KELAS)},
                       "recall": float(np.mean(gg.pred == KELAS.index(l))), "n": len(gg)})
    CM = pd.DataFrame(cm)
    CM.to_csv(OUT / "t6_confusion_per_penutur.csv", index=False)
    # bias terarah per ucapan: fcim -> angry, mbaz -> happy (rata 3 seed), dibandingkan fitur DI DALAM sel (penutur, label)
    U = PR[PR.lengan.isin(["e2c_bn", "a1_bn"])].groupby(["lengan", "path"]).agg(
        p_angry=("p_angry", "mean"), p_happy=("p_happy", "mean"), salah=("pred", lambda s: 0)).reset_index()
    salah = PR[PR.lengan.isin(["e2c_bn", "a1_bn"])].assign(err=lambda d: (d.pred != d.y).astype(float)).groupby(
        ["lengan", "path"])["err"].mean().reset_index()
    U = U.drop(columns="salah").merge(salah, on=["lengan", "path"]).merge(H, on="path")
    kor = []
    arah = {"fcim": ("p_angry", ["happy", "sad"]), "mbaz": ("p_happy", ["angry", "sad"])}
    for lg in ("e2c_bn", "a1_bn"):
        for p, (pk, labs) in arah.items():
            for l in labs:
                sel = U[(U.lengan == lg) & (U.penutur == p) & (U.label == l)]
                for c in VOKAL + SPEKTRAL + KANAL:
                    v = sel[[c, pk]].dropna()
                    if len(v) < 20 or v[c].nunique() < 3:
                        continue
                    rho, pv = spearmanr(v[c], v[pk])
                    kor.append({"lengan": lg, "penutur": p, "label_benar": l, "prob_bias": pk, "fitur": c,
                                "keluarga": "vokal" if c in VOKAL else "spektral" if c in SPEKTRAL else "kanal",
                                "n": len(v), "spearman_rho": float(rho), "p": float(pv)})
    KOR = pd.DataFrame(kor)
    m = len(KOR)
    KOR["p_bonferroni"] = np.minimum(KOR["p"] * m, 1.0)
    KOR.sort_values("p").to_csv(OUT / "t7_korelasi_fitur_bias_dalam_sel.csv", index=False)
    # ---- 4b. apakah ucapan fcim/mbaz secara akustik dekat dengan kelas bias pada penutur lain? (pusat kelas LOSO) ----
    PK = []
    for fam, kol in (("vokal", VOKAL), ("spektral", SPEKTRAL), ("kanal", KANAL), ("vokal+spektral", VOKAL + SPEKTRAL)):
        for norm in (False, True):
            t = pusat_kelas(H, [c for c in kol if c in H], norm_per_penutur=norm)
            PK.append(t.assign(keluarga=fam, normalisasi_per_penutur=norm))
    PK = pd.concat(PK, ignore_index=True)
    PK.to_csv(OUT / "t8_pusat_kelas_loso.csv", index=False)
    # ---- ringkasan ----
    def porsi_bias(df_, p, kelas_bias):
        g = df_[(df_.penutur == p) & (df_.label != kelas_bias)]
        return float(g[f"pred_{kelas_bias}"].sum() / g[[f"pred_{k}" for k in KELAS]].sum().sum())
    R["porsi_prediksi_bias_pada_label_lain"] = {
        **{f"model:{lg}": {"fcim->angry": porsi_bias(CM[CM.lengan == lg], "fcim", "angry"),
                           "mbaz->happy": porsi_bias(CM[CM.lengan == lg], "mbaz", "happy"),
                           "fyat->angry": porsi_bias(CM[CM.lengan == lg], "fyat", "angry"),
                           "mdpa->happy": porsi_bias(CM[CM.lengan == lg], "mdpa", "happy")} for lg in CM.lengan.unique()},
        **{f"pusat_kelas:{f}:norm={n}": {"fcim->angry": porsi_bias(g, "fcim", "angry"), "mbaz->happy": porsi_bias(g, "mbaz", "happy"),
                                          "fyat->angry": porsi_bias(g, "fyat", "angry"), "mdpa->happy": porsi_bias(g, "mdpa", "happy")}
           for (f, n), g in PK.groupby(["keluarga", "normalisasi_per_penutur"])}}
    R["korelasi_signifikan_bonferroni"] = KOR[KOR.p_bonferroni < 0.05].sort_values("p").head(30).round(4).to_dict(orient="records")
    R["n_uji_korelasi"] = m
    (OUT / "ringkasan_analisis.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print(meta.round(4).to_string())
    print(et.to_string())
    print(SID.to_string())
    print(kanal_emosi.to_string())
    print(json.dumps(R["porsi_prediksi_bias_pada_label_lain"], indent=1, default=float))
    print(KOR.sort_values("p").head(25).round(4).to_string())


if __name__ == "__main__":
    {"ukur": bagian_ukur, "analisis": bagian_analisis}[sys.argv[1]]()
