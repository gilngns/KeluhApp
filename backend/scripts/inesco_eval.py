"""Baseline SER EchoMirror pada INESCO — model sekarang (models/emotion.joblib), TANPA pelatihan ulang.

    cd backend
    python -m scripts.inesco_eval                  # kondisi asli (WAV studio)        → data/inesco/hasil/*_asli.*
    python -m scripts.inesco_eval --kondisi opus   # Opus 32 kbps (meniru browser)  → data/inesco/hasil/*_opus.*
    python -m scripts.inesco_eval --batas 30       # uji asap: 30 file pertama saja → *_asli_batas30.*

Terpisah dari endpoint aplikasi; tidak mengubah model, preprocessing produksi, atau file dataset.

Preprocessing = urutan yang sama dengan POST /analyze (backend/app/main.py):
    audio.decode_bytes (ffmpeg → 16 kHz mono) → audio.voiced_bounds → audio.peak_normalize → emotion_model.analyze
Adaptasi khusus evaluasi (didokumentasikan, produksi tidak diubah):
  1. /analyze MENOLAK suara bersuara < settings.min_seconds (3 dtk). Sebagian besar kalimat INESCO lebih pendek.
     Di sini semua file dinilai, ditandai `ditolak_produksi`, dan subset ≥ 3 dtk dilaporkan TERPISAH.
  2. --kondisi opus: byte WAV dibaca ke memori, dikodekan ke Opus 32 kbps (webm) lewat pipe ffmpeg, lalu di-decode.
     File sumber hanya dibaca, tidak pernah ditulis.

Pemetaan label (eksplisit, 1:1, tidak ada label yang dikarang):
    INESCO anger → "angry",  happiness → "happy",  sadness → "sad"
Model mengeluarkan 7 kelas (neutral, happy, sad, angry, fear, disgust, surprise). Dua cara penilaian:
  A. TERBUKA (perilaku produksi): prediksi = kelas dominan dari 7. Prediksi di luar 3 kelas di atas = salah.
  B. TERTUTUP 3 kelas: argmax hanya di antara p(angry), p(happy), p(sad). Mengukur daya pisah; peluang acak 33,3%.

Interval kepercayaan 95%: bootstrap 1.000×, item diambil ulang DI DALAM tiap penutur (struktur 4 penutur dijaga).
Dengan hanya 4 penutur, interval ini mengukur ketidakpastian sampel item, BUKAN generalisasi ke penutur lain.

Penanganan error: kegagalan per file dicatat sebagai sampel gagal. Error sistemik (ffmpeg/model/manifest tidak
ada) atau > 5% file gagal → berhenti dengan kode keluar 1 dan laporan sebagian, tanpa menyentuh pipeline produksi.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from app import audio
from app.config import settings
from app.emotion import LABELS, emotion_model

AKAR = Path("data/inesco")
PETA = {"anger": "angry", "happiness": "happy", "sadness": "sad"}
KELAS = list(PETA.values())  # urutan baris confusion matrix
BATAS_GAGAL = 0.05
RENTANG_DURASI = [(0, 2), (2, 3), (3, 99)]


def opus_bolak_balik(data: bytes, kbps: int = 32) -> bytes:
    """Byte WAV (di memori) → Opus/webm lewat pipe. Tidak menulis file apa pun."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", "pipe:0", "-ac", "1", "-c:a", "libopus",
                        "-b:a", f"{kbps}k", "-f", "webm", "pipe:1"], input=data, capture_output=True, check=True)
    return r.stdout


def metrik(y_true: list[str], y_pred: list[str], kolom: list[str]) -> dict:
    cm = {t: {p: 0 for p in kolom} for t in KELAS}
    for t, p in zip(y_true, y_pred):
        cm[t][p] += 1
    recall = {t: cm[t][t] / sum(cm[t].values()) for t in KELAS if sum(cm[t].values())}
    f1 = {}
    for k in KELAS:
        tp = cm[k][k]
        fp = sum(cm[t][k] for t in KELAS if t != k)
        fn = sum(cm[k].values()) - tp
        f1[k] = 0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn)
    benar = sum(cm[t][t] for t in KELAS)
    return {"n": len(y_true), "akurasi": benar / max(1, len(y_true)),
            "balanced_accuracy": float(np.mean(list(recall.values()))) if recall else 0.0,
            "macro_f1": float(np.mean([f1[k] for k in recall])) if recall else 0.0,
            "akurasi_per_kelas": recall, "f1_per_kelas": f1, "confusion": cm}


def bootstrap(sub: list[dict], kunci: str, kolom: list[str], n: int = 1000, seed: int = 0) -> dict:
    """CI 95% untuk balanced accuracy & macro-F1; resampling item di dalam tiap penutur."""
    rng = np.random.default_rng(seed)
    per_pen = collections.defaultdict(list)
    for x in sub:
        per_pen[x["penutur"]].append(x)
    ba, f1 = [], []
    for _ in range(n):
        sampel = [g[i] for g in per_pen.values() for i in rng.integers(0, len(g), len(g))]
        m = metrik([x["label"] for x in sampel], [x[kunci] for x in sampel], kolom)
        ba.append(m["balanced_accuracy"])
        f1.append(m["macro_f1"])
    pct = lambda v: [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]  # noqa: E731
    return {"balanced_accuracy": pct(ba), "macro_f1": pct(f1)}


def ringkas(sub: list[dict], ci: bool = True) -> dict:
    if not sub:
        return {"n": 0}
    yt = [x["label"] for x in sub]
    out = {"n": len(sub), "distribusi_kelas": dict(collections.Counter(yt)),
           "terbuka_7_kelas": metrik(yt, [x["pred_terbuka"] for x in sub], LABELS),
           "tertutup_3_kelas": metrik(yt, [x["pred_tertutup"] for x in sub], KELAS)}
    if ci:
        out["terbuka_7_kelas"]["ci95"] = bootstrap(sub, "pred_terbuka", LABELS)
        out["tertutup_3_kelas"]["ci95"] = bootstrap(sub, "pred_tertutup", KELAS)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kondisi", choices=["asli", "opus"], default="asli")
    ap.add_argument("--batas", type=int, default=0, help="hanya N file pertama (uji asap)")
    a = ap.parse_args()

    # pemeriksaan awal: berhenti sebelum memproses apa pun bila prasyarat tidak ada
    if shutil.which("ffmpeg") is None:
        sys.exit("BERHENTI: ffmpeg tidak ditemukan di PATH.")
    if not (AKAR / "manifest.csv").exists():
        sys.exit("BERHENTI: data/inesco/manifest.csv tidak ada. Jalankan dulu: python -m scripts.inesco_validasi")
    if not emotion_model.ready:
        sys.exit("BERHENTI: models/emotion.joblib tidak termuat; baseline butuh model sungguhan, bukan heuristik.")

    manifest = [r for r in csv.DictReader((AKAR / "manifest.csv").open(encoding="utf-8")) if r["status"] == "ok"]
    if a.batas:
        manifest = manifest[: a.batas]
    akhiran = a.kondisi + (f"_batas{a.batas}" if a.batas else "")
    out = AKAR / "hasil"
    out.mkdir(exist_ok=True)

    rows, gagal, t0 = [], [], time.perf_counter()
    for i, r in enumerate(manifest, 1):
        try:
            data = (AKAR / r["path"]).read_bytes()              # hanya dibaca
            if a.kondisi == "opus":
                data = opus_bolak_balik(data)
            y = audio.decode_bytes(data)
            s, e = audio.voiced_bounds(y)
            y = audio.peak_normalize(y[s:e])
            dur = audio.duration(y)
            if dur < 0.3:
                raise ValueError(f"suara terlalu pendek setelah dipotong ({dur:.2f} dtk)")
            t1 = time.perf_counter()
            v = emotion_model.analyze(y)
            ms = (time.perf_counter() - t1) * 1000
        except Exception as exc:  # noqa: BLE001 - dicatat sebagai sampel gagal
            gagal.append({"path": r["path"], "alasan": f"{type(exc).__name__}: {exc}"[:160]})
            continue
        finally:
            if i % 200 == 0:
                print(f"{i}/{len(manifest)} diproses, gagal {len(gagal)}", flush=True)
        p3 = {k: v.emotions.get(k, 0.0) for k in KELAS}
        rows.append({"path": r["path"], "penutur": r["penutur"], "gender": r["gender_folder"],
                     "label": PETA[r["emosi"]], "pred_terbuka": v.dominant, "pred_tertutup": max(p3, key=p3.get),
                     "stress": round(v.stress, 1), "durasi_bersuara": round(dur, 2),
                     "ditolak_produksi": dur < settings.min_seconds, "latensi_ms": round(ms, 1),
                     **{f"p_{k}": round(v.emotions.get(k, 0.0), 4) for k in LABELS}})

    rasio_gagal = len(gagal) / max(1, len(manifest))
    hasil = {
        "dataset": "INESCO v1 (DOI 10.17632/hzrznx3xs5.1, CC BY 4.0)", "kondisi": a.kondisi,
        "model": emotion_model.info().get("model_name"), "model_dilatih": emotion_model.info().get("trained_at"),
        "data_latih_model": "ravdess, crema, indowave, indo_actor (INESCO tidak termasuk → tidak bocor)",
        "pemetaan_label": PETA, "sampel_dicoba": len(manifest), "sampel_valid": len(rows),
        "sampel_gagal": len(gagal), "daftar_gagal": gagal,
    }
    if rasio_gagal > BATAS_GAGAL:
        hasil["status"] = f"DIHENTIKAN: {rasio_gagal:.1%} file gagal (> {BATAS_GAGAL:.0%}). Metrik tidak dihitung."
        (out / f"baseline_{akhiran}.json").write_text(json.dumps(hasil, indent=1, ensure_ascii=False), encoding="utf-8")
        sys.exit(hasil["status"] + f" Lihat {out / f'baseline_{akhiran}.json'}")

    terima = [x for x in rows if not x["ditolak_produksi"]]
    hasil.update({
        "status": "selesai",
        "semua_sampel": ringkas(rows),
        "subset_min_3_dtk": ringkas(terima),
        "n_ditolak_produksi_kurang_3_dtk": len(rows) - len(terima),
        "per_penutur_semua": {p: ringkas([x for x in rows if x["penutur"] == p])
                              for p in sorted({x["penutur"] for x in rows})},
        "per_penutur_min_3_dtk": {p: ringkas([x for x in terima if x["penutur"] == p], ci=False)
                                  for p in sorted({x["penutur"] for x in terima})},
        "per_rentang_durasi": {f"{lo}-{hi}_dtk": ringkas([x for x in rows if lo <= x["durasi_bersuara"] < hi], ci=False)
                               for lo, hi in RENTANG_DURASI},
        "durasi_bersuara_rata_per_kelas": {k: round(float(np.mean([x["durasi_bersuara"] for x in rows
                                                                   if x["label"] == k])), 2) for k in KELAS},
        "stress_per_kelas": {k: {"rata": round(float(np.mean([x["stress"] for x in rows if x["label"] == k])), 1),
                                 "sd": round(float(np.std([x["stress"] for x in rows if x["label"] == k])), 1)}
                             for k in KELAS if any(x["label"] == k for x in rows)},
        "latensi_ms_median": float(np.median([x["latensi_ms"] for x in rows])) if rows else None,
        "waktu_total_dtk": round(time.perf_counter() - t0, 1),
        "cara_membaca": [
            "Terbuka = perilaku produksi (7 kelas). Tertutup = daya pisah 3 kelas; acak 33,3%.",
            "Bandingkan semua_sampel vs subset_min_3_dtk: subset hanya berisi audio yang lolos /analyze, tetapi "
            "komposisinya timpang (sedih paling banyak, marah paling sedikit) karena durasi berbeda per emosi.",
            "Balanced accuracy & macro-F1 tidak terpengaruh ketimpangan jumlah kelas; akurasi biasa terpengaruh.",
            "per_rentang_durasi memperlihatkan apakah hasil berubah karena panjang audio, bukan karena emosi.",
            "Hanya 4 penutur: lihat per_penutur untuk sebaran; CI tidak mewakili generalisasi ke penutur baru.",
        ],
        "keterbatasan": [
            "Hanya 4 penutur (2 perempuan, 2 laki-laki), aktor teater di studio: bukan curhat spontan lewat mikrofon "
            "laptop/HP.",
            "Hanya 3 emosi (tanpa netral, takut, lelah).",
            "Tiap nomor kalimat hanya muncul di satu emosi: isi dan panjang kalimat berbeda per emosi, sehingga durasi "
            "berkorelasi dengan label.",
            "Rekaman fcim & mbaz stereo, fyat & mdpa mono (di-downmix ke mono saat decode).",
            "1 file sumber rusak (mbaz_h138) dan 1 file tidak dirilis (fcim_a332) sudah dikeluarkan di manifest.",
        ],
    })
    (out / f"baseline_{akhiran}.json").write_text(json.dumps(hasil, indent=1, ensure_ascii=False), encoding="utf-8")
    if rows:
        with (out / f"prediksi_{akhiran}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    print(f"\nKondisi {a.kondisi}: valid {len(rows)}, gagal {len(gagal)}, waktu {hasil['waktu_total_dtk']} dtk")
    for nama, blok in (("SEMUA", hasil["semua_sampel"]), ("MIN 3 DTK", hasil["subset_min_3_dtk"])):
        for cara in ("terbuka_7_kelas", "tertutup_3_kelas"):
            m = blok.get(cara)
            if not m:
                continue
            print(f"  {nama:9s} {cara:16s} n={m['n']:4d}  BA {m['balanced_accuracy']:.1%} "
                  f"{m['ci95']['balanced_accuracy']}  macro-F1 {m['macro_f1']:.3f}  per kelas "
                  + ", ".join(f"{k} {v:.0%}" for k, v in m["akurasi_per_kelas"].items()))
    print(f"Hasil lengkap: {out / f'baseline_{akhiran}.json'}")


if __name__ == "__main__":
    main()
