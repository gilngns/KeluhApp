"""Inferensi kandidat untuk satu atau beberapa berkas audio. Audio tidak disalin atau disimpan.

  python -m ml.ser_whisper_kandidat.prediksi --model data/eksperimen/ser_kandidat_whisper_v1/C2 "C:/rekaman/a.wav"
  ... --json            # keluaran JSON lengkap (termasuk probabilitas per potongan)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ml.ser_whisper_kandidat import inti


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio", nargs="+", type=Path)
    ap.add_argument("--model", type=Path, required=True, help="folder berisi model.npz dan model.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--izinkan-tiruan", action="store_true", dest="tiruan", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    k = inti.Kandidat(a.model, a.tiruan)
    if k.peringatan_versi:
        print(f"PERINGATAN: versi pustaka berbeda dari saat training: {k.peringatan_versi}", file=sys.stderr)
    gagal = 0
    for p in a.audio:
        try:
            h = k.prediksi(p)
        except inti.AudioDitolak as exc:
            gagal += 1
            print(json.dumps({"berkas": str(p), "ditolak": str(exc)}, ensure_ascii=False) if a.json
                  else f"{p}: DITOLAK - {exc}")
            continue
        if a.json:
            print(json.dumps({"berkas": str(p), **h}, ensure_ascii=False))
            continue
        print(f"{p}\n  label    : {h['label']} (keyakinan {h['keyakinan']:.2f}, belum dikalibrasi)")
        print("  peluang  : " + ", ".join(f"{n} {v:.3f}" for n, v in h["probabilitas"].items()))
        i = h["audio"]
        print(f"  audio    : {i['durasi_mentah_dtk']} dtk, dipakai {i['durasi_dipakai_dtk']} dtk, "
              f"{i['n_potongan']} potongan" + (" (dibatasi 6)" if i["terpotong_batas_6"] else ""))
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
