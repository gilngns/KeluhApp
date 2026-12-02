"""E3-D1: normalisasi F0 per penutur saat inferensi pada model produksi yang dibekukan (INESCO). Protokol: protokol_e3d1.json.

Dari folder backend (venv lab):
    python -I data/eksperimen/ser_inesco/e3d_rencana/e3d1.py --bagian fitur      # ekstraksi fitur jalur /analyze (TANPA model)
    python -I data/eksperimen/ser_inesco/e3d_rencana/e3d1.py --bagian praujian   # uji transformasi (TANPA model; joblib/sklearn diblokir)
    python -I data/eksperimen/ser_inesco/e3d_rencana/e3d1.py --bagian inferensi --konfirmasi-inferensi   # HANYA setelah dikunci + disetujui

Seluruh skrip menolak python -O/-OO (termasuk PYTHONOPTIMIZE) sebelum kode lain berjalan.
Bagian 'fitur' dan 'praujian' tidak memuat model, tidak memanggil predict/predict_proba, dan tidak melatih apa pun.
Bagian 'inferensi' memanggil periksa_gerbang_inferensi() sebagai pernyataan pertama; gerbang (raise SystemExit, bukan
assert) menolak kecuali: (1) --konfirmasi-inferensi, (2) protokol berstatus 'dikunci', (3) protokol terlacak git tanpa
perubahan lokal, (4) praujian (run/praujian_U_v3) ada, JSON valid, lulus, SHA protokol dan skrip sama, (5) SHA fitur INESCO
= tervalidasi praujian, (6) SHA model, manifest, dan fitur_cache = protokol input_terpatok (dan = catatan praujian).
Fitur, model, manifest, dan cache untuk inferensi dimuat dari BYTE yang SHA-nya diverifikasi gerbang (tanpa membaca ulang
disk). Semua keluaran di e3d_rencana/run/ (tanpa menimpa).
"""
import argparse
import builtins
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--bagian", required=True, choices=["fitur", "praujian", "inferensi"])
ap.add_argument("--konfirmasi-inferensi", action="store_true")
arg = ap.parse_args()
if sys.flags.optimize:                       # -O/-OO membuang assert -> semua pemeriksaan berbasis assert hilang; tolak SEMUA bagian
    raise SystemExit("DITOLAK: e3d1.py tidak boleh dijalankan dengan python -O/-OO (sys.flags.optimize = "
                     f"{sys.flags.optimize}); jalankan tanpa -O")

BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "features.py").exists(), "jalankan dari folder backend"
sys.path.insert(0, str(BACKEND))
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
OUT = EKS / "e3d_rencana"
RUN = OUT / "run"
RUN.mkdir(exist_ok=True)
PROT_PATH = OUT / "protokol_e3d1.json"
PROT = json.loads(PROT_PATH.read_text(encoding="utf-8"))
FITUR_NPZ = RUN / "fitur_inesco_em1.npz"
PRAUJIAN_DIR = RUN / "praujian_U_v3"       # + input terpatok; praujian_U_v2/, praujian_U/, dan run/ (definisi P) = riwayat
PRAUJIAN_DIR.mkdir(exist_ok=True)
PRAUJIAN_JSON = PRAUJIAN_DIR / "praujian_e3d1.json"
INPUT = {"model": BACKEND / "models" / "emotion.joblib", "manifest": BACKEND / "data" / "inesco" / "manifest.csv",
         "fitur_cache": BACKEND / "data" / "fitur_cache.npz"}            # SHA terpatok di PROT["input_terpatok"]
PENUTUR, KELAS3 = ["fcim", "fyat", "mbaz", "mdpa"], ["angry", "happy", "sad"]
I_F0 = [93, 94, 95, 96, 97]
I_CENT = [85, 86]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=BACKEND.parent, capture_output=True, text=True)


def tulis(path: Path, data) -> None:
    assert not path.exists(), f"{path.name} sudah ada: tidak ditimpa"
    if isinstance(data, pd.DataFrame):
        data.to_csv(path, index=False)
    else:
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


# ------------------------------------------------ data dasar (tanpa model) ------------------------------------------------
def muat_manifest(data: bytes | None = None) -> pd.DataFrame:
    """data = byte manifest yang SHA-nya sudah diverifikasi; None = baca berkas."""
    import io
    m = pd.read_csv(io.BytesIO(data) if data is not None else INPUT["manifest"])
    df = m[m["status"] == "ok"].copy().reset_index(drop=True)
    assert len(df) == 2398
    df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
    df["y3"] = df["label"].map({k: i for i, k in enumerate(KELAS3)}).astype(int)
    df["pi"] = df["penutur"].map({p: i for i, p in enumerate(PENUTUR)}).astype(int)
    return df


def bagian_fitur():
    from app import audio, features
    from app.config import settings
    assert features.FEATURE_VERSION == PROT["model"]["feature_version_wajib"]
    seg_s = PROT["fitur"]["segment_seconds"]
    assert settings.segment_seconds == seg_s, f"segment_seconds {settings.segment_seconds} != protokol {seg_s}"
    for n, i in {**PROT["fitur"]["diubah"], "voiced_ratio": 98, "f0_jitter": 99}.items():
        assert features.FEATURE_NAMES[i] == n, f"indeks {n} tidak cocok"
    assert not FITUR_NPZ.exists(), "fitur sudah diekstrak: tidak ditimpa"
    df = muat_manifest()
    X, utt, rms, t0 = [], [], [], time.time()
    for i, r in df.iterrows():
        y = audio.decode_bytes((BACKEND / "data" / "inesco" / r["path"]).read_bytes())   # jalur /analyze
        a, b = audio.voiced_bounds(y)
        y = audio.peak_normalize(y[a:b])
        for _, s in features.segments(y, features.SR, seg_s):
            X.append(features.extract(s, features.SR))
            utt.append(i)
            rms.append(float(np.sqrt(np.mean(s.astype(np.float64) ** 2))))      # = energy di emotion.analyze
        if (i + 1) % 400 == 0:
            print(f"  {i + 1}/{len(df)} ucapan, {time.time() - t0:.0f} dtk", flush=True)
    np.savez(FITUR_NPZ, X=np.stack(X).astype(np.float32), utt=np.array(utt), rms=np.array(rms), path=df["path"].to_numpy().astype(str),
             feature_version=np.array(features.FEATURE_VERSION), sha256_features_py=np.array(sha(BACKEND / "app" / "features.py")),
             sha256_audio_py=np.array(sha(BACKEND / "app" / "audio.py")))
    print(f"selesai: {len(X)} potongan dari {len(df)} ucapan, {time.time() - t0:.0f} dtk -> {FITUR_NPZ.name}")


def muat_fitur(df, data: bytes | None = None):
    """data = byte berkas fitur yang SHA-nya sudah diverifikasi (inferensi); None = baca berkas (fitur/praujian)."""
    import io
    z = np.load(io.BytesIO(data) if data is not None else FITUR_NPZ, allow_pickle=False)
    if str(z["feature_version"]) != PROT["model"]["feature_version_wajib"]:
        raise SystemExit("DITOLAK: feature_version berkas fitur tidak sesuai protokol")
    if not (z["path"] == df["path"].to_numpy().astype(str)).all():
        raise SystemExit("DITOLAK: urutan ucapan berkas fitur berbeda dari manifest")
    return z["X"], z["utt"], z["rms"]


def acuan_latih(data: bytes | None = None):
    """Acuan populasi + 127 acuan penutur latih dari fitur_cache.npz (data, bukan model). data = byte terverifikasi."""
    import io
    z = np.load(io.BytesIO(data) if data is not None else INPUT["fitur_cache"], allow_pickle=False)
    assert "fitur em-feat-v1" in str(z["kunci"])
    X, g, aug = z["X"], z["g"], z["is_aug"]
    f0 = X[~aug, I_F0[0]].astype(np.float64)
    gg = g[~aug]
    ok = f0 > 0
    per = pd.Series(np.log2(f0[ok])).groupby(gg[ok]).median()
    rng_latih = [float(f0[ok].min()), float(f0[ok].max())]
    return float(per.median()), per.sort_index(), rng_latih


# ------------------------------------------------ kondisi & transformasi (tanpa model) ------------------------------------------------
def acuan_penutur(X, utt, utt_mask):
    """Definisi U (revisi 2026-12-03): (1) per ucapan, median log2(f0_mean) atas potongan BERSUARA ucapan itu;
    (2) acuan = median atas ucapan dari nilai (1). Setiap ucapan berbobot sama, terlepas dari jumlah potongan/durasinya.
    Ucapan tanpa potongan bersuara tidak ikut (tidak ada di INESCO: 0 potongan tak bersuara)."""
    seg = utt_mask[utt] & (X[:, I_F0[0]] > 0)
    assert seg.sum() > 0, "tidak ada potongan bersuara untuk acuan"
    per_ucapan = pd.Series(np.log2(X[seg, I_F0[0]].astype(np.float64))).groupby(utt[seg]).median()
    return float(np.median(per_ucapan.to_numpy()))


def rencana_kondisi(df, X, utt, pop, ref_latih):
    """Daftar kondisi deterministik. Setiap kondisi: r per penutur (dict), kolom diubah, mask evaluasi per ucapan."""
    n = len(df)
    semua = np.ones(n, bool)
    oracle = {p: acuan_penutur(X, utt, (df.penutur == p).to_numpy()) for p in PENUTUR}
    r_or = {p: 2.0 ** (pop - oracle[p]) for p in PENUTUR}
    K = [{"kondisi": "a_baseline", "undian": -1, "r": {p: 1.0 for p in PENUTUR}, "kolom": [], "eval": semua, "kal": {}},
         {"kondisi": "b_oracle", "undian": -1, "r": r_or, "kolom": I_F0, "eval": semua, "kal": {}},
         {"kondisi": "e2_tanda_terbalik", "undian": -1, "r": {p: 1.0 / r_or[p] for p in PENUTUR}, "kolom": I_F0, "eval": semua, "kal": {}},
         {"kondisi": "f_kontrol_non_f0", "undian": -1, "r": r_or, "kolom": I_CENT, "eval": semua, "kal": {}}]
    kode = {"c10": 1, "c20": 2, "d_angry": 3, "d_happy": 4, "d_sad": 5}
    assert PROT["rng"]["kalibrasi"].count("c10 = 1") == 1 and "d_sad = 5" in PROT["rng"]["kalibrasi"]
    for nama, kd in kode.items():
        N = 20 if nama == "c20" else 10
        for u in range(20):
            ev, kal, r = semua.copy(), {}, {}
            for pi, p in enumerate(PENUTUR):
                pool = df.index[(df.penutur == p) & ((df.label == nama[2:]) if nama.startswith("d_") else True)].to_numpy()
                pilih = np.sort(np.random.default_rng([20261204, pi, kd, u]).choice(pool, N, replace=False))
                m = np.zeros(n, bool)
                m[pilih] = True
                r[p] = 2.0 ** (pop - acuan_penutur(X, utt, m))
                ev[pilih] = False
                kal[p] = pilih
            K.append({"kondisi": f"c_kalibrasi_campuran_N{N}" if nama.startswith("c") else f"d_kalibrasi_{nama[2:]}_N10",
                      "undian": u, "r": r, "kolom": I_F0, "eval": ev, "kal": kal})
    refs = ref_latih.to_numpy()
    for u in range(50):
        r, ditarik = {}, {}
        for pi, p in enumerate(PENUTUR):
            ref = float(np.random.default_rng([20261205, pi, u]).choice(refs))
            r[p], ditarik[p] = 2.0 ** (pop - ref), ref
        K.append({"kondisi": "e1_plasebo_acak", "undian": u, "r": r, "kolom": I_F0, "eval": semua, "kal": {}, "ref_ditarik": ditarik})
    return K, oracle, r_or


def terapkan(X, utt, df, k):
    """Matriks fitur kondisi k. Kolom terubah: float32(float64(x) * r_penutur); kolom lain disalin persis."""
    Y = X.copy()
    if k["kolom"]:
        r_seg = df["penutur"].map(k["r"]).to_numpy()[utt]
        Y[:, k["kolom"]] = (X[:, k["kolom"]].astype(np.float64) * r_seg[:, None]).astype(np.float32)
    return Y


# ------------------------------------------------ praujian (tanpa model) ------------------------------------------------
def pasang_penjaga_impor():
    asli = builtins.__import__

    def penjaga(nama, *a, **k):
        if nama.split(".")[0] in ("joblib", "sklearn", "torch"):
            raise RuntimeError(f"praujian dilarang mengimpor '{nama}'")
        return asli(nama, *a, **k)
    builtins.__import__ = penjaga


def bagian_praujian():
    pasang_penjaga_impor()
    hasil, t0 = {"cek": {}}, time.time()
    cek = hasil["cek"]
    # 0. struktur skrip: joblib / predict_proba hanya di fungsi bagian_inferensi dan turunannya
    import ast
    pohon = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    lokasi = []
    for fn in [n for n in pohon.body if isinstance(n, ast.FunctionDef)]:          # fungsi tingkat atas (termasuk isi bersarangnya)
        for n in ast.walk(fn):
            if (isinstance(n, ast.Attribute) and n.attr in ("predict_proba", "predict", "fit", "partial_fit")) or \
               (isinstance(n, ast.Name) and n.id == "joblib") or (isinstance(n, ast.Import) and any(a.name == "joblib" for a in n.names)):
                lokasi.append(fn.name)
    modul_atas = [n for n in pohon.body if not isinstance(n, ast.FunctionDef)]
    di_modul = any((isinstance(n, ast.Attribute) and n.attr in ("predict_proba", "predict", "fit")) or (isinstance(n, ast.Name) and n.id == "joblib")
                   for m in modul_atas for n in ast.walk(m))
    cek["predict_dan_joblib_hanya_di_bagian_inferensi"] = set(lokasi) == {"bagian_inferensi"} and not di_modul
    # 1. ambang konfigurasi = teks AUDIT §7 (tidak diubah)
    audit = (OUT / "AUDIT_E3D_NORMALISASI_F0.md").read_text(encoding="utf-8")
    Kr = PROT["kriteria"]
    fmt = lambda x: f"{x:.2f}".replace(".", ",")
    cek["ambang_sama_dengan_AUDIT"] = all(s in audit for s in [
        f"BA rata ≥ +{fmt(Kr['K_oracle']['ba_naik_min'])}", f"turun ≥ {fmt(Kr['K_oracle']['porsi_bias_turun_min'])}",
        f"(a) − {fmt(Kr['K_oracle']['penutur_lain_turun_maks'])}", f"{int(Kr['K_plasebo']['kelipatan'])} × manfaat plasebo",
        f"≥ {int(Kr['K_realistis']['porsi_manfaat_oracle_min'] * 100)}% manfaat", f"(a) − {fmt(Kr['K_satu_emosi']['ba_turun_maks'])}",
        f"turun > {fmt(Kr['K_satu_emosi']['recall_kelas_turun_maks'])}"])
    # 1b. input terpatok (model / manifest / fitur_cache): SHA berkas = protokol; berkas hilang -> praujian ditolak.
    #     Model HANYA di-hash (byte), tidak dimuat. Manifest & cache dipakai dari byte yang diverifikasi.
    terpatok = PROT.get("input_terpatok", {})
    byte_input, hasil["sha256_input"] = {}, {}
    for nama, path in INPUT.items():
        if not path.is_file():
            raise SystemExit(f"PRAUJIAN DITOLAK: berkas input '{nama}' tidak ada ({path})")
        byte_input[nama] = path.read_bytes()
        hasil["sha256_input"][nama] = hashlib.sha256(byte_input[nama]).hexdigest()
        cek[f"sha_{nama}_sama_protokol"] = hasil["sha256_input"][nama] == (terpatok.get(nama) or {}).get("sha256")
    # 2. acuan populasi & 127 acuan latih
    pop_hitung, ref_latih, rng_latih = acuan_latih(byte_input["fitur_cache"])
    pop = PROT["acuan_populasi"]["nilai_terkunci"]["log2"]          # NILAI TERKUNCI dipakai; hitung ulang hanya verifikasi
    hasil["acuan_populasi_hitung_ulang_beda_st"] = 12 * (pop_hitung - pop)
    cek["acuan_populasi_sama_protokol"] = abs(pop_hitung - pop) < 1e-6        # float64 vs float32 terkunci: ~1e-7
    cek["rentang_latih_sama_protokol"] = np.allclose(rng_latih, PROT["acuan_populasi"]["rentang_latih_f0_mean_hz"], rtol=0, atol=1e-6)
    r1 = pd.read_csv(OUT / "r1_cache_per_penutur.csv").set_index("g")["med_lf0"].sort_index()
    cek["127_acuan_latih_sama_r1"] = len(ref_latih) == 127 and np.allclose(ref_latih.to_numpy(), r1.reindex(ref_latih.index).to_numpy(), atol=1e-6)
    # 3. fitur INESCO
    df = muat_manifest(byte_input["manifest"])
    X, utt, rms = muat_fitur(df)
    hasil["fitur"] = {"potongan": int(len(X)), "ucapan": int(len(np.unique(utt))), "potongan_per_ucapan_maks": int(np.bincount(utt).max()),
                      "potongan_tak_bersuara": int((X[:, I_F0[0]] <= 0).sum()), "nan_inf": int((~np.isfinite(X)).sum())}
    cek["semua_ucapan_punya_potongan"] = hasil["fitur"]["ucapan"] == len(df)
    cek["fitur_baseline_finite"] = hasil["fitur"]["nan_inf"] == 0
    # silang: ucapan 1 potongan -> f0_mean potongan = F0 produksi per ucapan dari audit_f0.py (pitch_track pada sinyal yang sama)
    P = pd.read_csv(OUT / "f0_produksi_per_ucapan.csv").set_index("path")
    satu = np.bincount(utt) == 1
    seg1 = np.flatnonzero(satu[utt])
    a = X[seg1, I_F0[0]].astype(np.float64)
    b = P.loc[df["path"].to_numpy()[utt[seg1]], "f0_mean_prod"].fillna(0).to_numpy()
    cek["silang_f0_mean_vs_audit_f0_ucapan_1_potongan"] = bool(np.allclose(a, b, rtol=1e-5, atol=1e-3))
    hasil["silang"] = {"n_ucapan_1_potongan": int(satu.sum()), "beda_maks_hz": float(np.abs(a - b).max())}
    # 4. kondisi
    K, oracle, r_or = rencana_kondisi(df, X, utt, pop, ref_latih)
    K2, _, _ = rencana_kondisi(df, X, utt, pop, ref_latih)
    cek["rencana_kondisi_deterministik"] = all(k1["r"] == k2["r"] and all(np.array_equal(k1["kal"][p], k2["kal"][p]) for p in k1["kal"])
                                              and np.array_equal(k1["eval"], k2["eval"]) for k1, k2 in zip(K, K2))
    hasil["n_kondisi"] = pd.Series([k["kondisi"] for k in K]).value_counts().to_dict()
    cek["jumlah_undian_sesuai"] = hasil["n_kondisi"] == {"e1_plasebo_acak": 50, "c_kalibrasi_campuran_N10": 20, "c_kalibrasi_campuran_N20": 20,
                                                          "d_kalibrasi_angry_N10": 20, "d_kalibrasi_happy_N10": 20, "d_kalibrasi_sad_N10": 20,
                                                          "a_baseline": 1, "b_oracle": 1, "e2_tanda_terbalik": 1, "f_kontrol_non_f0": 1}
    hasil["oracle"] = {p: {"acuan_hz": 2 ** oracle[p], "r": r_or[p], "geser_st": 12 * np.log2(r_or[p])} for p in PENUTUR}
    rows, ok_semua = [], {"identik": True, "valid": True, "skala": True, "nol_tetap": True}
    voiced = X[:, I_F0[0]] > 0
    for k in K:
        Y = terapkan(X, utt, df, k)
        lain = [j for j in range(X.shape[1]) if j not in k["kolom"]]
        identik = np.array_equal(Y[:, lain], X[:, lain])
        sub = Y[:, k["kolom"]] if k["kolom"] else Y[:, I_F0]
        valid = bool(np.isfinite(sub).all() and (sub >= 0).all())
        skala = nol = True
        for p in PENUTUR:
            m = (df.penutur == p).to_numpy()[utt]
            for j in k["kolom"]:
                pos = m & (X[:, j] > 0)
                skala &= bool(np.allclose(Y[pos, j].astype(np.float64) / X[pos, j].astype(np.float64), k["r"][p], rtol=1e-6))
                nol &= bool((Y[m & (X[:, j] == 0), j] == 0).all())
        ok_semua["identik"] &= identik
        ok_semua["valid"] &= valid
        ok_semua["skala"] &= skala
        ok_semua["nol_tetap"] &= nol
        if k["kondisi"] in ("c_kalibrasi_campuran_N10", "c_kalibrasi_campuran_N20") or k["kondisi"].startswith("d_"):
            for p in PENUTUR:
                assert not k["eval"][k["kal"][p]].any(), "ucapan kalibrasi ikut dievaluasi"
                sisa = k["eval"] & (df.penutur == p).to_numpy()
                assert all((df.loc[sisa, "label"] == c).sum() >= 20 for c in KELAS3), "kelas evaluasi terlalu sedikit"
        f0m, f0x = Y[voiced, I_F0[0]], Y[voiced, I_F0[3]]
        pen_seg = df["penutur"].to_numpy()[utt][voiced]
        for p in PENUTUR:
            mp = pen_seg == p
            rows.append({"kondisi": k["kondisi"], "undian": k["undian"], "penutur": p, "r": k["r"][p],
                         "geser_st": 12 * np.log2(k["r"][p]), "kolom": "F0" if k["kolom"] == I_F0 else ("centroid" if k["kolom"] else "-"),
                         "porsi_f0_mean_di_luar_latih": float(np.mean((f0m[mp] < rng_latih[0]) | (f0m[mp] > rng_latih[1]))),
                         "porsi_f0_max_gt_400": float(np.mean(f0x[mp] > 400.0)),
                         "n_eval_ucapan": int((k["eval"] & (df.penutur == p).to_numpy()).sum()),
                         **({"ref_ditarik_hz": 2 ** k["ref_ditarik"][p]} if "ref_ditarik" in k else {})})
    cek |= {"fitur_di_luar_kolom_terubah_identik_semua_kondisi": ok_semua["identik"], "fitur_terubah_tanpa_negatif_nan_inf": ok_semua["valid"],
            "skala_tepat_r_semua_kondisi": ok_semua["skala"], "potongan_tak_bersuara_tetap_nol": ok_semua["nol_tetap"]}
    G = pd.DataFrame(rows)
    # e1: acuan ditarik dari 127 acuan latih; e2 = 1/oracle
    e1 = G[G.kondisi == "e1_plasebo_acak"]
    cek["e1_acuan_dari_127_latih"] = bool(np.isin(np.round(np.log2(e1["ref_ditarik_hz"]), 9), np.round(ref_latih.to_numpy(), 9)).all())
    e2 = G[G.kondisi == "e2_tanda_terbalik"].set_index("penutur")["r"]
    cek["e2_tepat_kebalikan_oracle"] = all(abs(e2[p] * r_or[p] - 1) < 1e-12 for p in PENUTUR)
    bor = G[G.kondisi == "b_oracle"].set_index("penutur")
    cek["geser_oracle_sama_review_r2_dalam_0_5_st"] = bool(np.allclose(
        bor.loc[PENUTUR, "geser_st"].to_numpy(),
        pd.read_csv(OUT / "r2_pergeseran_per_kondisi.csv").set_index("penutur").loc[PENUTUR, "oracle_st"].to_numpy(), atol=0.5))
    # 19. bobot ucapan sama: (i) potongan setiap ucapan digandakan 1-6x secara acak -> acuan TIDAK berubah (tepat);
    #     (ii) implementasi independen (loop eksplisit per ucapan) memberi nilai identik; (iii) dicatat beda terhadap definisi P lama
    rng19 = np.random.default_rng(19)
    ulang = rng19.integers(1, 7, size=len(df))
    idx_dup = np.concatenate([np.repeat(np.flatnonzero(utt == u), ulang[u]) for u in range(len(df))])
    bobot = {}
    for p in PENUTUR:
        m = (df.penutur == p).to_numpy()
        a_u = acuan_penutur(X, utt, m)
        a_dup = acuan_penutur(X[idx_dup], utt[idx_dup], m)
        per = [np.median(np.log2(X[(utt == u) & (X[:, I_F0[0]] > 0), I_F0[0]].astype(np.float64))) for u in np.flatnonzero(m)]
        a_loop = float(np.median(per))
        seg = m[utt] & (X[:, I_F0[0]] > 0)
        a_p = float(np.median(np.log2(X[seg, I_F0[0]].astype(np.float64))))
        bobot[p] = {"acuan_U_hz": 2 ** a_u, "acuan_P_lama_hz": 2 ** a_p, "beda_U_minus_P_st": 12 * (a_u - a_p),
                    "invarian_penggandaan": a_u == a_dup, "sama_implementasi_loop": a_u == a_loop}
    hasil["bobot_ucapan"] = bobot
    cek["bobot_ucapan_sama_invarian_penggandaan_potongan"] = all(v["invarian_penggandaan"] for v in bobot.values())
    cek["bobot_ucapan_sama_implementasi_independen"] = all(v["sama_implementasi_loop"] for v in bobot.values())
    # 21. struktur gerbang (AST): pernyataan pertama bagian_inferensi = panggilan gerbang; tanpa assert; gerbang memeriksa -O dan
    #     SHA fitur; penolakan -O di tingkat modul; gerbang tidak mengimpor joblib/sklearn
    fns = {n.name: n for n in pohon.body if isinstance(n, ast.FunctionDef)}
    g_fn, i_fn = fns.get("periksa_gerbang_inferensi"), fns.get("bagian_inferensi")
    pertama = i_fn.body[0] if i_fn else None
    src_g = ast.get_source_segment(Path(__file__).read_text(encoding="utf-8"), g_fn) if g_fn else ""
    src_i = ast.get_source_segment(Path(__file__).read_text(encoding="utf-8"), i_fn) if i_fn else ""
    panggil_i = [ast.unparse(n) for n in ast.walk(i_fn) if isinstance(n, ast.Call)] if i_fn else []
    struktur = {
        "gerbang_cek_input_terpatok": "input_terpatok" in src_g and "GERBANG 6" in src_g,
        "gerbang_tangani_json_rusak": "JSONDecodeError" in src_g,
        "model_dimuat_dari_byte_terverifikasi": "joblib.load(io.BytesIO(data_input['model']))" in panggil_i
        and sum(c.startswith("joblib.load(") for c in panggil_i) == 1,
        "manifest_dan_cache_dari_byte_terverifikasi": "muat_manifest(data_input['manifest'])" in panggil_i
        and "acuan_latih(data_input['fitur_cache'])" in panggil_i and "muat_manifest()" not in panggil_i and "acuan_latih()" not in panggil_i,
        "pertama_panggil_gerbang": isinstance(pertama, ast.Assign) and isinstance(pertama.value, ast.Call)
        and getattr(pertama.value.func, "id", None) == "periksa_gerbang_inferensi",
        "tanpa_assert_di_gerbang_dan_inferensi": g_fn is not None and not any(isinstance(n, ast.Assert) for f in (g_fn, i_fn) for n in ast.walk(f)),
        "gerbang_cek_optimize_dan_sha_fitur": "sys.flags.optimize" in src_g and "sha256_fitur_npz" in src_g,
        "gerbang_tanpa_impor_model": not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(g_fn)) if g_fn else False,
        "tolak_optimize_tingkat_modul": any(isinstance(n, ast.If) and "sys.flags.optimize" in ast.unparse(n.test) for n in pohon.body)}
    hasil["struktur_gerbang"] = struktur
    cek["gerbang_inferensi_eksplisit_sebelum_model"] = all(struktur.values())
    cek["joblib_sklearn_torch_tidak_diimpor"] = not any(m.split(".")[0] in ("joblib", "sklearn", "torch") for m in sys.modules)
    ring = G.groupby(["kondisi", "penutur"]).agg(undian=("undian", "nunique"), geser_st_rata=("geser_st", "mean"),
                                                 geser_st_min=("geser_st", "min"), geser_st_maks=("geser_st", "max"),
                                                 luar_latih_rata=("porsi_f0_mean_di_luar_latih", "mean"),
                                                 f0max_gt400_rata=("porsi_f0_max_gt_400", "mean"), n_eval_rata=("n_eval_ucapan", "mean")).reset_index()
    hasil["lulus"] = bool(all(cek.values()))
    hasil |= {"sha256_protokol": sha(PROT_PATH), "sha256_skrip": sha(Path(__file__)), "sha256_fitur_npz": sha(FITUR_NPZ),
              "detik": round(time.time() - t0, 1), "model_dimuat": False, "inferensi": False}
    tulis(PRAUJIAN_DIR / "praujian_pergeseran_per_kondisi.csv", G)
    tulis(PRAUJIAN_DIR / "praujian_ringkas_per_kondisi.csv", ring)
    tulis(PRAUJIAN_JSON, hasil)
    pd.set_option("display.width", 230)
    print(json.dumps({k: v for k, v in hasil.items() if k != "oracle"}, indent=1, default=float))
    print(json.dumps(hasil["oracle"], indent=1, default=float))
    print(ring.round(4).to_string())
    print("PRAUJIAN", "LULUS" if hasil["lulus"] else "GAGAL: " + str([k for k, v in cek.items() if not v]))


# ------------------------------------------------ inferensi (HANYA setelah dikunci + disetujui) ------------------------------------------------
def ba_berbobot(y, yhat, w):
    rec = [np.sum(w * ((y == c) & (yhat == c))) / np.sum(w * (y == c)) for c in range(3) if np.sum(w * (y == c)) > 0]
    return float(np.mean(rec))


def metrik(df, p3, mask, w=None):
    """Per penutur: BA, recall per kelas, porsi bias; rata 4 penutur. w = bobot ucapan (bootstrap); default 1."""
    w = np.ones(len(df)) if w is None else w
    yhat, y = p3.argmax(1), df["y3"].to_numpy()
    out = {}
    for p in PENUTUR:
        m = mask & (df.penutur == p).to_numpy() & (w > 0)
        out[p] = {"ba": ba_berbobot(y[m], yhat[m], w[m]),
                  **{f"recall_{c}": float(np.sum(w[m] * ((y[m] == i) & (yhat[m] == i))) / np.sum(w[m] * (y[m] == i))) for i, c in enumerate(KELAS3)}}
        bias = {"fcim": 0, "mbaz": 1}.get(p)
        if bias is not None:
            lain = m & (y != bias)
            out[p]["porsi_bias"] = float(np.sum(w[lain] * (yhat[lain] == bias)) / np.sum(w[lain]))
    out["rata"] = {"ba": float(np.mean([out[p]["ba"] for p in PENUTUR])),
                   **{f"recall_{c}": float(np.mean([out[p][f"recall_{c}"] for p in PENUTUR])) for c in KELAS3}}
    return out


def periksa_gerbang_inferensi():
    """Seluruh syarat inferensi sebagai pemeriksaan EKSPLISIT (raise SystemExit, bukan assert), dijalankan SEBELUM impor
    joblib/sklearn, sebelum fitur dimuat, dan sebelum model dimuat. Mengembalikan (hasil praujian, byte fitur terverifikasi)."""
    if sys.flags.optimize:
        raise SystemExit("GERBANG 0 DITOLAK: python -O/-OO terdeteksi (sys.flags.optimize > 0)")
    if not arg.konfirmasi_inferensi:
        raise SystemExit("GERBANG 1 DITOLAK: butuh --konfirmasi-inferensi (persetujuan terpisah pemilik proyek)")
    if not str(PROT.get("status", "")).startswith("dikunci"):
        raise SystemExit("GERBANG 2 DITOLAK: protokol belum berstatus 'dikunci'")
    rel = PROT_PATH.relative_to(BACKEND.parent).as_posix()
    if git("ls-files", "--error-unmatch", rel).returncode != 0 or git("diff", "--quiet", "HEAD", "--", rel).returncode != 0:
        raise SystemExit("GERBANG 3 DITOLAK: protokol harus terlacak git dan tanpa perubahan lokal terhadap HEAD")
    if not PRAUJIAN_JSON.exists():
        raise SystemExit(f"GERBANG 4 DITOLAK: hasil praujian tidak ada ({PRAUJIAN_JSON})")
    try:
        pu = json.loads(PRAUJIAN_JSON.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise SystemExit(f"GERBANG 4 DITOLAK: berkas praujian rusak / bukan JSON valid ({type(e).__name__})")
    if not isinstance(pu, dict):
        raise SystemExit("GERBANG 4 DITOLAK: isi praujian bukan objek JSON")
    if pu.get("lulus") is not True:
        raise SystemExit("GERBANG 4 DITOLAK: praujian tidak lulus")
    if pu.get("sha256_protokol") != sha(PROT_PATH):
        raise SystemExit("GERBANG 4 DITOLAK: SHA protokol berbeda dari yang divalidasi praujian")
    if pu.get("sha256_skrip") != sha(Path(__file__)):
        raise SystemExit("GERBANG 4 DITOLAK: SHA skrip berbeda dari yang divalidasi praujian")
    if not FITUR_NPZ.exists():
        raise SystemExit(f"GERBANG 5 DITOLAK: berkas fitur tidak ada ({FITUR_NPZ})")
    data = FITUR_NPZ.read_bytes()                       # byte INI yang diverifikasi DAN dipakai (tanpa celah cek-lalu-pakai)
    sha_aktual = hashlib.sha256(data).hexdigest()
    if not pu.get("sha256_fitur_npz") or pu["sha256_fitur_npz"] != sha_aktual:
        raise SystemExit(f"GERBANG 5 DITOLAK: SHA fitur aktual {sha_aktual[:16]}... != tervalidasi praujian "
                         f"{str(pu.get('sha256_fitur_npz'))[:16]}...")
    # GERBANG 6: input penentu hasil terpatok (model, manifest/label, fitur_cache/acuan e1)
    terpatok = PROT.get("input_terpatok")
    if not isinstance(terpatok, dict):
        raise SystemExit("GERBANG 6 DITOLAK: protokol tidak memuat input_terpatok")
    catatan_pu = pu.get("sha256_input")
    if not isinstance(catatan_pu, dict):
        raise SystemExit("GERBANG 6 DITOLAK: praujian tidak mencatat sha256_input")
    data_input = {}
    for nama, path in INPUT.items():
        harap = terpatok.get(nama, {}).get("sha256") if isinstance(terpatok.get(nama), dict) else None
        if not isinstance(harap, str) or len(harap) != 64 or any(c not in "0123456789abcdef" for c in harap):
            raise SystemExit(f"GERBANG 6 DITOLAK: SHA {nama} di protokol tidak ada / bukan hex-64 huruf kecil")
        if catatan_pu.get(nama) != harap:
            raise SystemExit(f"GERBANG 6 DITOLAK: SHA {nama} yang dicatat praujian berbeda dari protokol")
        if not path.is_file():
            raise SystemExit(f"GERBANG 6 DITOLAK: berkas {nama} tidak ada ({path})")
        b = path.read_bytes()                            # byte INI yang diverifikasi DAN dipakai
        aktual = hashlib.sha256(b).hexdigest()
        if aktual != harap:
            raise SystemExit(f"GERBANG 6 DITOLAK: SHA {nama} aktual {aktual[:16]}... != terpatok {harap[:16]}...")
        data_input[nama] = b
    return pu, data, data_input


def bagian_inferensi():
    pu, data_fitur, data_input = periksa_gerbang_inferensi()     # HARUS pernyataan pertama (dicek AST di praujian)
    import io
    import joblib
    from sklearn.metrics import f1_score, roc_auc_score
    bundle = joblib.load(io.BytesIO(data_input["model"]))         # model = byte yang SHA-nya diverifikasi gerbang
    if bundle.get("feature_version") != PROT["model"]["feature_version_wajib"]:
        raise SystemExit("DITOLAK: feature_version model tidak sesuai protokol")
    pipe, labels = bundle["pipeline"], [str(x) for x in bundle["labels"]]
    if not set(KELAS3) <= set(labels):
        raise SystemExit(f"DITOLAK: label model tidak memuat {KELAS3}")
    i3 = [labels.index(c) for c in KELAS3]                                   # MENURUT NAMA
    df = muat_manifest(data_input["manifest"])                               # label = byte terverifikasi
    X, utt, rms = muat_fitur(df, data_fitur)                                 # byte yang SHA-nya sudah diverifikasi
    pop_hitung, ref_latih, rng_latih = acuan_latih(data_input["fitur_cache"])  # acuan e1 = byte terverifikasi
    pop = PROT["acuan_populasi"]["nilai_terkunci"]["log2"]
    if abs(pop_hitung - pop) >= 1e-6:
        raise SystemExit("DITOLAK: acuan populasi hitung ulang berbeda dari nilai terkunci")
    K, oracle, r_or = rencana_kondisi(df, X, utt, pop, ref_latih)
    # bobot energi per potongan seperti emotion.analyze: w = rms / maks per ucapan; < 0,15 -> 0; semua 0 -> 1
    w = np.zeros(len(rms))
    for u in range(len(df)):
        m = utt == u
        e = rms[m] / (rms[m].max() + 1e-9)
        e = np.where(e < 0.15, 0.0, e)
        w[m] = e if e.sum() > 0 else 1.0

    def p3_dari(Y):
        P = pipe.predict_proba(Y)
        P7 = np.zeros((len(df), P.shape[1]))
        np.add.at(P7, utt, P * w[:, None])
        P7 /= np.bincount(utt, weights=w)[:, None]
        p = P7[:, i3]
        return p / p.sum(1, keepdims=True), P7

    base, base7 = p3_dari(terapkan(X, utt, df, K[0]))
    base_ulang, _ = p3_dari(terapkan(X, utt, df, K[0]))
    G_integritas = bool(np.array_equal(base, base_ulang)) and json.loads(PRAUJIAN_JSON.read_text(encoding="utf-8"))["lulus"]
    hasil_k, prob_k = [], {}
    for k in K:
        p3, _ = (base, None) if k["kondisi"] == "a_baseline" else p3_dari(terapkan(X, utt, df, k))
        prob_k[(k["kondisi"], k["undian"])] = p3
        mk, ma = metrik(df, p3, k["eval"]), metrik(df, base, k["eval"])
        mo = metrik(df, prob_k[("b_oracle", -1)] if ("b_oracle", -1) in prob_k else p3, k["eval"])
        y = df["y3"].to_numpy()
        hasil_k.append({"kondisi": k["kondisi"], "undian": k["undian"], "ba": mk["rata"]["ba"], "ba_baseline_subset": ma["rata"]["ba"],
                        "ba_oracle_subset": mo["rata"]["ba"], "manfaat": mk["rata"]["ba"] - ma["rata"]["ba"],
                        "manfaat_oracle_subset": mo["rata"]["ba"] - ma["rata"]["ba"],
                        **{f"{p}_ba": mk[p]["ba"] for p in PENUTUR}, **{f"{p}_ba_baseline": ma[p]["ba"] for p in PENUTUR},
                        "fcim_porsi_angry": mk["fcim"]["porsi_bias"], "mbaz_porsi_happy": mk["mbaz"]["porsi_bias"],
                        "fcim_porsi_angry_baseline": ma["fcim"]["porsi_bias"], "mbaz_porsi_happy_baseline": ma["mbaz"]["porsi_bias"],
                        **{f"recall_{c}": mk["rata"][f"recall_{c}"] for c in KELAS3}, **{f"recall_{c}_baseline": ma["rata"][f"recall_{c}"] for c in KELAS3},
                        "macro_f1": float(f1_score(y[k["eval"]], p3[k["eval"]].argmax(1), average="macro")),
                        "auc_ovr": float(roc_auc_score(y[k["eval"]], p3[k["eval"]], multi_class="ovr"))})
    H = pd.DataFrame(hasil_k)
    # sekunder deskriptif untuk kondisi tetap: confusion per penutur + skor stress produksi (7 kelas)
    from app.emotion import stress_from_probs
    sek = []
    for n in ("a_baseline", "b_oracle", "e2_tanda_terbalik", "f_kontrol_non_f0"):
        kk = next(k for k in K if k["kondisi"] == n)
        _, P7 = p3_dari(terapkan(X, utt, df, kk))
        stress = np.array([stress_from_probs(dict(zip(labels, row))) for row in P7])
        yhat = prob_k[(n, -1)].argmax(1)
        for p in PENUTUR:
            m = (df.penutur == p).to_numpy()
            for i, c in enumerate(KELAS3):
                mm = m & (df["y3"].to_numpy() == i)
                sek.append({"kondisi": n, "penutur": p, "label": c, **{f"pred_{c2}": int((yhat[mm] == j).sum()) for j, c2 in enumerate(KELAS3)},
                            "stress_rata": float(stress[mm].mean())})
    tulis(RUN / "e3d1_confusion_stress.csv", pd.DataFrame(sek))
    # bootstrap klaster nomor kalimat, stratifikasi emosi, untuk kondisi tetap b, e2, f
    rngb = np.random.default_rng(20261206)
    kal = df["kalimat_no"].to_numpy()
    per_emosi = {c: np.unique(kal[df.label == c]) for c in KELAS3}
    boot = {n: [] for n in ("b_oracle", "e2_tanda_terbalik", "f_kontrol_non_f0")}
    for _ in range(1000):
        cnt = pd.Series(np.concatenate([rngb.choice(v, len(v), replace=True) for v in per_emosi.values()])).value_counts()
        wb = pd.Series(kal).map(cnt).fillna(0).to_numpy()
        ba_a = metrik(df, base, np.ones(len(df), bool), wb)["rata"]["ba"]
        for n in boot:
            boot[n].append(metrik(df, prob_k[(n, -1)], np.ones(len(df), bool), wb)["rata"]["ba"] - ba_a)
    ci = {n: np.percentile(v, [2.5, 97.5]).tolist() for n, v in boot.items()}
    # kriteria (angka dari protokol)
    Kr = PROT["kriteria"]
    b = H[H.kondisi == "b_oracle"].iloc[0]
    K_oracle = {"ba": b["manfaat"] >= Kr["K_oracle"]["ba_naik_min"],
                "fcim_bias": b["fcim_porsi_angry_baseline"] - b["fcim_porsi_angry"] >= Kr["K_oracle"]["porsi_bias_turun_min"],
                "mbaz_bias": b["mbaz_porsi_happy_baseline"] - b["mbaz_porsi_happy"] >= Kr["K_oracle"]["porsi_bias_turun_min"],
                **{f"{p}_tidak_turun": b[f"{p}_ba"] >= b[f"{p}_ba_baseline"] - Kr["K_oracle"]["penutur_lain_turun_maks"] for p in Kr["K_oracle"]["penutur_lain"]}}
    m_e1 = H[H.kondisi == "e1_plasebo_acak"]["manfaat"].mean()
    m_f = H[H.kondisi == "f_kontrol_non_f0"]["manfaat"].iloc[0]
    K_plasebo = {"vs_e1": b["manfaat"] > Kr["K_plasebo"]["kelipatan"] * m_e1, "vs_f": b["manfaat"] > Kr["K_plasebo"]["kelipatan"] * m_f}
    c10 = H[H.kondisi == "c_kalibrasi_campuran_N10"]
    K_realistis = {"porsi_manfaat": bool(c10["manfaat_oracle_subset"].mean() > 0 and
                                         c10["manfaat"].mean() / c10["manfaat_oracle_subset"].mean() >= Kr["K_realistis"]["porsi_manfaat_oracle_min"])}
    K_satu = {}
    for c in KELAS3:
        d = H[H.kondisi == f"d_kalibrasi_{c}_N10"]
        K_satu[f"{c}_ba"] = d["ba"].mean() >= d["ba_baseline_subset"].mean() - Kr["K_satu_emosi"]["ba_turun_maks"]
        K_satu[f"{c}_recall"] = all(d[f"recall_{k}_baseline"].mean() - d[f"recall_{k}"].mean() <= Kr["K_satu_emosi"]["recall_kelas_turun_maks"] for k in KELAS3)
    lol = {"G_integritas": G_integritas, "K_oracle": all(K_oracle.values()), "K_plasebo": all(K_plasebo.values()),
           "K_realistis": all(K_realistis.values()), "K_satu_emosi": all(K_satu.values())}
    if not lol["G_integritas"]:
        verdict = "berhenti"
    elif not (lol["K_oracle"] and lol["K_plasebo"]):
        verdict = "hentikan_hipotesis"
    elif lol["K_realistis"] and lol["K_satu_emosi"]:
        verdict = "GO_ke_rancangan_training"
    else:
        verdict = "riset_saja"
    tulis(RUN / "e3d1_hasil_per_kondisi.csv", H)
    tulis(RUN / "e3d1_verdict.json", {"verdict": verdict, "lolos": lol, "K_oracle": K_oracle, "K_plasebo": K_plasebo,
                                      "manfaat_e1_rata": m_e1, "manfaat_f": m_f, "K_realistis": K_realistis, "K_satu_emosi": K_satu,
                                      "ci95_bootstrap_klaster_kalimat": ci, "catatan": "evaluasi subset 3 kelas dari model 7 kelas; INESCO; bukan akurasi pengguna nyata",
                                      "sha256_protokol": sha(PROT_PATH), "sha256_skrip": sha(Path(__file__))})
    print(verdict, json.dumps(lol))


if __name__ == "__main__":
    {"fitur": bagian_fitur, "praujian": bagian_praujian, "inferensi": bagian_inferensi}[arg.bagian]()
