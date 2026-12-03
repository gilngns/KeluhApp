"""Training SATU model kandidat dengan mereproduksi satu model protokol L3 (tanpa tuning ulang).

  python -m ml.ser_whisper_kandidat.latih --sel C2           # rekomendasi
  python -m ml.ser_whisper_kandidat.latih --sel C2 --periksa # pemeriksaan data & kebocoran saja, tanpa training

Gerbang: protokol L3 v2 + artefak terkunci tidak berubah, G3 L3, tidak ada penutur val/uji di latih, dan setelah fit
skor val harus SAMA PERSIS dengan baris fit.jsonl L3 untuk set, lengan, dan C yang sama. Baris uji tidak pernah dibaca.
Tidak ada audio yang dibaca atau disimpan: training memakai embedding L1.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

from ml import kurva_data_indonesia_ser as K  # diimpor pertama: mengunci jumlah thread BLAS seperti run L3

import numpy as np  # noqa: E402

from ml.ser_whisper_kandidat import inti  # noqa: E402

AKAR = Path(__file__).resolve().parents[2]
KONFIG = Path(__file__).with_name("konfigurasi_v1.json")


def wajib(ok: bool, pesan: str) -> None:
    if not ok:
        raise SystemExit(f"DIHENTIKAN: {pesan}")


def siapkan(sel: str):
    cfg = json.loads(KONFIG.read_text(encoding="utf-8"))
    pf = AKAR / cfg["protokol_l3"]
    wajib(inti.sha_berkas(pf) == cfg["sha256_protokol_l3"], "protokol L3 berubah")
    pro = json.loads(pf.read_text(encoding="utf-8"))
    hasil = AKAR / cfg["hasil_l3"]
    lap = json.loads((hasil / "laporan.json").read_text(encoding="utf-8"))
    wajib(lap["sha_protokol"] == cfg["sha256_protokol_l3"] and lap["kriteria"]["keputusan"] == "berhasil",
          "hasil L3 tidak sesuai")
    d = K.periksa(pro, pf.parent)                                   # G1 (kode, artefak, versi) + G3 (kebocoran)
    sid = cfg["pilihan_sel"][sel]["set"]
    s = next(x for x in pro["sets"] if x["id"] == sid)
    wajib(s["sel"] == sel and s["rotasi"] == cfg["rotasi"] and s["k"] == 3, "set tidak sesuai konfigurasi")
    sel_l3 = json.loads((hasil / "seleksi.json").read_text(encoding="utf-8"))
    C = sel_l3["C"][cfg["lengan"]][f"{cfg['rotasi']}|{sel}|3"]["C"]
    tr = d.latih_set(s)
    c = d.c
    spk = set(c.spk[tr].tolist())
    r = cfg["rotasi"]
    for g in ("val_inggris", "uji_inggris", "uji_aktor_f", "uji_aktor_m", "uji_inesco", f"r{r}_indowave_val",
              f"r{r}_indowave_uji"):
        wajib(not spk & set(c.spk[d.unit[g]].tolist()), f"penutur {g} ada di latih")
        wajib(not set(c.fi[tr].tolist()) & set(c.fi[d.unit[g]].tolist()), f"file {g} ada di latih")
    harap = [f"indowave_{x}" for x in cfg["penutur_indowave"]["latih"]]
    iw = sorted(x for x in spk if x.startswith("indowave"))
    wajib(iw == harap, "penutur IndoWave latih tidak sesuai konfigurasi")
    ringkas = {"set": sid, "C": C, "n_unit": int(len(tr)), "n_file": int(len(set(c.fi[tr].tolist()))),
               "unit_per_dataset": dict(Counter(c.ds[tr].tolist())),
               "unit_per_kelas": dict(Counter(c.tgt[tr].tolist())),
               "n_penutur": len(spk), "penutur_indowave": sorted(x for x in spk if x.startswith("indowave"))}
    return cfg, pro, d, s, C, tr, hasil, ringkas


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sel", required=True, choices=["C1", "C2"], help="sel protokol L3 yang direproduksi")
    ap.add_argument("--periksa", action="store_true", help="pemeriksaan saja, tanpa training")
    ap.add_argument("--out", type=Path, help="folder model BARU (default: <folder_model>/<sel>)")
    a = ap.parse_args(argv)
    cfg, pro, d, s, C, tr, hasil, ringkas = siapkan(a.sel)
    print(json.dumps(ringkas, indent=1, ensure_ascii=False))
    out = a.out or AKAR / cfg["folder_model"] / a.sel
    wajib(not out.exists(), f"{out} sudah ada (tidak ditimpa)")
    if a.periksa:
        print("PERIKSA LULUS. Tidak ada training.")
        return 0
    lengan = cfg["lengan"]
    t0 = time.time()
    pipa, info, tr2 = d.fit(s, lengan, C)                            # fungsi latih L3 yang sama
    wajib(np.array_equal(tr, tr2) and info["konvergen"], "fit tidak konvergen atau baris latih berbeda")
    nilai = K.nilai_val(d, pipa, lengan, s)                          # hanya val; baris uji terkunci di Data
    teks = (hasil / "fit.jsonl").read_text(encoding="utf-8")                                    # dibaca saja
    baris_l3 = (json.loads(x) for x in teks.splitlines() if x)
    lama = next(x for x in baris_l3 if (x["set"], x["lengan"], x["C"]) == (s["id"], lengan, K.kunci_c(C)))
    r = str(cfg["rotasi"])
    wajib(abs(nilai["val_en"] - lama["val_en"]) < 1e-9 and abs(nilai["val_iw"][r] - lama["val_iw"][r]) < 1e-9,
          f"skor val tidak mereproduksi L3: {nilai} vs {lama['val_en']}, {lama['val_iw']}")
    model = inti.ModelLinear(pipa.scaler.mean_, pipa.scaler.scale_, pipa.lr.coef_, pipa.lr.intercept_, d.c.kelas)
    va = np.concatenate([d.grup("val_inggris"), d.grup(f"r{r}_indowave_val")])
    F = d.fitur[lengan][va]
    selisih = float(np.abs(model.predict_proba(F) - pipa.lr.predict_proba(pipa.scaler.transform(F))).max())
    wajib(selisih < 1e-5, f"model array berbeda dari sklearn: {selisih}")
    meta = {
        "nama": cfg["nama"], "status": cfg["status"], "dibuat": time.strftime("%F %T"), "sel": a.sel,
        "set_l3": s["id"], "lengan": lengan, "C": C,
        "classifier": "StandardScaler (tanpa bobot) + LogisticRegression multinomial lbfgs, sample_weight eksplisit "
                      "(ml.kurva_data_indonesia_ser.bobot), max_iter 5000",
        "n_iter": info["n_iter"],
        "preprocessing": {"decode": "app.audio.decode_file 16 kHz mono f32 (ffmpeg)",
                          "urutan": "trim_silence(top_db=35) -> peak_normalize(0.95) -> train_emotion.chunks",
                          "potongan": "<= 6 dtk utuh; selebihnya jendela 3 dtk overlap 50 %, maksimal 6"},
        "pooling": "frame valid n_v=min(1500, ceil(F/2)); [mean(512), std ddof=0(512)] float32",
        "agregasi_file": "rata-rata probabilitas potongan berbobot energi rms_mean; relatif < 0,15 -> 0",
        "encoder": inti.sidik_encoder(), "versi": inti.versi(),
        "data_latih": ringkas,
        "sumber_data": "CREMA-D + RAVDESS (split latih TASK 07D, 4 file CREMA-D berlabel konflik dikeluarkan) + "
                       "IndoWaveSentiment penutur 03, 04, 05",
        "split_tertahan": cfg["penutur_indowave"],
        "reproduksi_l3": {"val_en": nilai["val_en"], "val_iw": nilai["val_iw"][r], "sama_dengan_fit_jsonl": True,
                          "selisih_proba_maks_vs_sklearn": selisih},
        "sidik": {"protokol_l3": cfg["sha256_protokol_l3"], "fit_jsonl": inti.sha_berkas(hasil / "fit.jsonl"),
                  **{k.split("/")[-1]: v for k, v in pro["sidik_artefak"].items() if "emb_whisper" in k}},
        "batas_klaim": "hanya diuji pada penutur baru yang mengucapkan kalimat yang sama (IndoWave, satu kalimat "
                       "menurut ASR, belum diverifikasi pendengaran manusia). Bukan model emosi percakapan "
                       "bebas Indonesia.",
    }
    inti.simpan_model(out, model, meta)
    m2, _ = inti.muat_model(out)
    wajib(np.array_equal(m2.predict_proba(F), model.predict_proba(F)), "model yang dimuat ulang berbeda")
    print(f"Model disimpan: {out} ({time.time() - t0:.0f} dtk). Val Inggris {nilai['val_en']:.4f}, "
          f"val IndoWave {nilai['val_iw'][r]:.4f} (sama dengan L3).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
