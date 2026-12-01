"""Validasi integritas INESCO setelah diunduh (scripts/inesco_unduh.py) + manifest berlabel.

    cd backend
    python -m scripts.inesco_validasi

Memeriksa: jumlah file per penutur & emosi, format/sample rate/kanal/bit (header RIFF), durasi, file rusak
(header tidak valid, gagal di-decode oleh FUNGSI DECODE PRODUKSI app.audio.decode_bytes, atau sunyi total),
duplikat (SHA-256 sama), dan pola nomor kalimat. Tidak mengubah file dataset; hanya menulis
data/inesco/manifest.csv dan data/inesco/validasi.json.

Kode emosi dari nama file <penutur>_<e><nomor>.wav: a = anger, h = happiness, s = sadness
(dikonfirmasi dari "Guideline of File Naming INESCO Dataset.pdf").
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import re
import struct
from pathlib import Path

import numpy as np

from app import audio

AKAR = Path("data/inesco")
EMOSI = {"a": "anger", "h": "happiness", "s": "sadness"}
POLA = re.compile(r"^(?P<penutur>[a-z]{4})_(?P<e>[ahs])(?P<no>\d{3})\.wav$")


def header_wav(p: Path) -> dict:
    """Baca chunk 'fmt ' & 'data' dari RIFF tanpa library tambahan."""
    b = p.read_bytes()
    if b[:4] != b"RIFF" or b[8:12] != b"WAVE":
        raise ValueError("bukan RIFF/WAVE")
    i, fmt, data_len = 12, None, None
    while i + 8 <= len(b):
        cid, size = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", b[i + 8:i + 24])
        elif cid == b"data":
            data_len = min(size, len(b) - i - 8)
        i += 8 + size + (size & 1)
    if fmt is None or data_len is None:
        raise ValueError("chunk fmt/data tidak ada")
    kode, ch, sr, byterate, _, bits = fmt
    return {"format": {1: "PCM", 3: "float", 0xFFFE: "extensible"}.get(kode, str(kode)), "sr": sr, "ch": ch,
            "bits": bits, "durasi": data_len / byterate if byterate else 0.0, "_bytes": b}


def main() -> None:
    files = sorted((AKAR / "INESCO Dataset").rglob("*.wav"))
    rows, masalah = [], collections.defaultdict(list)
    for p in files:
        rel = p.relative_to(AKAR).as_posix()
        m = POLA.match(p.name)
        row = {"path": rel, "gender_folder": p.parts[-3], "penutur": p.parent.name,
               "emosi_kode": m["e"] if m else "", "emosi": EMOSI.get(m["e"], "") if m else "",
               "kalimat_no": int(m["no"]) if m else "", "ukuran_byte": p.stat().st_size}
        if not m or m["penutur"] != p.parent.name:
            masalah["nama_tidak_sesuai_pola"].append(rel)
        try:
            h = header_wav(p)
            row["sha256"] = hashlib.sha256(h.pop("_bytes")).hexdigest()
            row.update({k: (round(v, 3) if isinstance(v, float) else v) for k, v in h.items()})
            y = audio.decode_bytes(p.read_bytes())          # jalur decode produksi (ffmpeg → 16 kHz mono)
            s, e = audio.voiced_bounds(y)
            row["durasi_bersuara"] = round((e - s) / 16000, 3)
            row["puncak"] = round(float(np.abs(y).max()) if y.size else 0.0, 4)
            row["clipping_pct"] = round(100 * float(np.mean(np.abs(y) >= 0.999)) if y.size else 0.0, 3)
            row["status"] = "ok"
            if row["puncak"] < 1e-3:
                row["status"] = "sunyi"
                masalah["sunyi"].append(rel)
        except Exception as exc:  # noqa: BLE001 - dicatat, bukan dihentikan
            row["status"] = f"rusak: {type(exc).__name__}: {exc}"[:120]
            masalah["rusak"].append(rel)
        rows.append(row)

    kolom = ["path", "gender_folder", "penutur", "emosi_kode", "emosi", "kalimat_no", "ukuran_byte", "sha256",
             "format", "sr", "ch", "bits", "durasi", "durasi_bersuara", "puncak", "clipping_pct", "status"]
    with (AKAR / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=kolom, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    ok = [r for r in rows if r["status"] == "ok"]
    dup = [h for h, c in collections.Counter(r.get("sha256") for r in rows if r.get("sha256")).items() if c > 1]
    per = collections.Counter((r["penutur"], r["emosi"]) for r in rows)
    rentang = {}
    for e in EMOSI.values():
        nos = sorted({r["kalimat_no"] for r in rows if r["emosi"] == e})
        rentang[e] = [nos[0], nos[-1], len(nos)] if nos else None
    hilang = {}
    for pen in sorted({r["penutur"] for r in rows}):
        punya = {(r["emosi"], r["kalimat_no"]) for r in rows if r["penutur"] == pen}
        semua = {(r["emosi"], r["kalimat_no"]) for r in rows}
        if semua - punya:
            hilang[pen] = sorted(f"{e}{n:03d}" for e, n in semua - punya)
    dur = np.array([r["durasi"] for r in ok])
    vdur = np.array([r["durasi_bersuara"] for r in ok])
    ringkas = {
        "jumlah_wav": len(rows), "ok": len(ok), "masalah": {k: len(v) for k, v in masalah.items()},
        "contoh_masalah": {k: v[:10] for k, v in masalah.items()},
        "duplikat_sha256": len(dup),
        "per_penutur_emosi": {f"{a}/{b}": c for (a, b), c in sorted(per.items())},
        "per_emosi": dict(collections.Counter(r["emosi"] for r in rows)),
        "rentang_nomor_kalimat_per_emosi": rentang, "kalimat_hilang_per_penutur": hilang,
        "format": {str(k): c for k, c in collections.Counter((r.get("format"), r.get("sr"), r.get("ch"), r.get("bits"))
                                                             for r in rows).items()},
        "durasi_dtk": {"total_menit": round(float(dur.sum()) / 60, 1), "min": float(dur.min()), "median": float(np.median(dur)),
                       "maks": float(dur.max())},
        "durasi_bersuara_kurang_3dtk": int((vdur < 3.0).sum()),
        "clipping_lebih_0_1pct": int(sum(r["clipping_pct"] > 0.1 for r in ok)),
    }
    (AKAR / "validasi.json").write_text(json.dumps(ringkas, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(ringkas, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
