"""Evaluasi model kandidat pada himpunan tertahan L3 (rotasi 0). Ini REPRODUKSI, bukan bukti baru.

  python -m ml.ser_whisper_kandidat.evaluasi --model data/eksperimen/ser_kandidat_whisper_v1/C2
  ... --dari-audio 20     # tambahan: 20 file per himpunan diproses ulang dari WAV (jalur inferensi penuh)

Gerbang: probabilitas per file harus sama (selisih <= 1e-5) dengan prediksi L3 yang tersimpan untuk model yang sama.
Uji ini sudah sering dilihat pada eksperimen sebelumnya; angkanya tidak boleh dianggap uji segar.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from ml import kurva_data_indonesia_ser as K  # diimpor pertama: jumlah thread BLAS sama dengan run L3
from ml import eval_ser as E
from ml.ser_whisper_kandidat import inti
from ml.ser_whisper_kandidat.latih import siapkan, wajib

GRUP = ("r0_indowave_uji", "uji_inggris", "uji_aktor_f", "uji_aktor_m", "uji_inesco")


def per_file(model: inti.ModelLinear, d, units: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    c = d.c
    P = model.predict_proba(d.fitur["W_mean_std"][units])
    ids = np.unique(c.fi[units])
    return ids, np.stack([inti.agregasi(P[c.fi[units] == f], c.rms[units][c.fi[units] == f]) for f in ids])


def ringkas(d, ids, P, netral_mati=False) -> dict:
    y = d.y_file(ids)
    if netral_mati:
        P = P.copy()
        P[:, d.c.kelas.index("netral")] = -1.0
    pred = P.argmax(1)
    m = K.metrik_pred(y, pred, d.c.kelas)
    spk = d.spk_file(ids)
    return {"n_file": int(len(ids)), "ba": m["ba"], "macro_f1": m["macro_f1"], "akurasi": m["akurasi"],
            "recall": m["recall"], "confusion": np.asarray(m["confusion"]).tolist(),
            "ba_per_penutur": {s: float(E._ba(y[spk == s], pred[spk == s])) for s in sorted(set(spk.tolist()))}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--dari-audio", type=int, default=0, dest="audio", help="jumlah file per himpunan diuji dari WAV")
    a = ap.parse_args(argv)
    model, meta = inti.muat_model(a.model)
    wajib(not meta.get("tiruan"), "model tiruan tidak dievaluasi")
    cfg, pro, d, s, C, tr, hasil, _ = siapkan(meta["sel"])
    wajib(meta["set_l3"] == s["id"] and meta["C"] == C, "model tidak sesuai konfigurasi")
    out = a.model / f"evaluasi_{time.strftime('%Y%m%d_%H%M%S')}.json"
    d.buka_uji(a.model / "model.json")                              # evaluasi dilakukan setelah model final tersimpan
    acuan = np.load(hasil / "prediksi" / f"{s['id']}__{meta['lengan']}__{K.kunci_c(C)}.npz")
    lap = {"model": meta["nama"], "sel": meta["sel"], "sifat": "reproduksi L3; uji sudah sering dilihat", "hasil": {}}
    rng = np.random.default_rng(0)
    kandidat = inti.Kandidat(a.model) if a.audio else None
    for g in GRUP:
        ids, P = per_file(model, d, d.grup(g))
        wajib(np.array_equal(ids, acuan[g + "__ids"]), f"{g}: daftar file berbeda dari L3")
        selisih = float(np.abs(P - acuan[g + "__P"]).max())
        wajib(selisih <= 1e-5, f"{g}: probabilitas tidak mereproduksi L3 (selisih maks {selisih})")
        r = ringkas(d, ids, P)
        r["selisih_maks_vs_L3"] = selisih
        if g == "uji_inesco":
            r["tanpa_netral_3_kelas"] = ringkas(d, ids, P, netral_mati=True)
        if kandidat is not None:
            pilih = np.sort(rng.choice(len(ids), min(a.audio, len(ids)), replace=False))
            sel_, beda = 0, 0.0
            for j in pilih:
                h = kandidat.prediksi(d.c.aktif[int(ids[j])].path)
                v = np.array([h["probabilitas"][k] for k in inti.KELAS])
                beda = max(beda, float(np.abs(v - P[j]).max()))
                sel_ += int(v.argmax() == P[j].argmax())
            wajib(beda <= 1e-5, f"{g}: jalur dari WAV berbeda dari jalur embedding (selisih {beda})")
            r["dari_audio"] = {"n": int(len(pilih)), "label_sama": sel_, "selisih_maks": beda}
        lap["hasil"][g] = r
        print(f"{g:18} n={r['n_file']:5} BA {r['ba']:.3f} macro-F1 {r['macro_f1']:.3f} akurasi {r['akurasi']:.3f} | "
              f"recall " + ", ".join(f"{k} {v:.2f}" for k, v in r["recall"].items()))
    lap["catatan"] = ["IndoWave: satu kalimat (menurut ASR); klaim hanya penutur baru, kalimat sama.",
                      "INESCO: isi terikat emosi, tanpa netral. Aktor: 2 penutur, naskah kemungkinan sama.",
                      "Probabilitas belum dikalibrasi."]
    with open(out, "x", encoding="utf-8") as fh:
        json.dump(E._js(lap), fh, indent=1, ensure_ascii=False)
    print("Laporan:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
