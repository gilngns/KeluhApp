"""E3-C: baca metadata chunk RIFF/BWF semua WAV INESCO yang valid (READ-ONLY, hanya pustaka standar + pandas).

Dari folder backend:  python -I data/eksperimen/ser_inesco/e3c_audit_kanal/metadata_riff.py
Menulis: t0_metadata_riff_per_berkas.csv, t0_metadata_riff_ringkas.csv (folder ini). Tidak mengubah audio.
Tata letak bext (EBU Tech 3285): Description 256, Originator 32, OriginatorReference 32, OriginationDate 10,
OriginationTime 8, TimeReference 8 (uint64), Version 2, ... CodingHistory (sisa).
"""
import struct
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
BACKEND = Path.cwd().resolve()
DATA = BACKEND / "data" / "inesco"
OUT = BACKEND / "data" / "eksperimen" / "ser_inesco" / "e3c_audit_kanal"
for f in ("t0_metadata_riff_per_berkas.csv", "t0_metadata_riff_ringkas.csv"):
    assert not (OUT / f).exists(), f"{f} sudah ada: tidak ditimpa"
m = pd.read_csv(DATA / "manifest.csv")
m = m[m["status"] == "ok"].reset_index(drop=True)
assert len(m) == 2398
teks = lambda b: b.split(b"\x00")[0].decode("latin1", errors="replace").strip()
rows = []
for _, r in m.iterrows():
    b = (DATA / r["path"]).read_bytes()
    i, ch, d = 12, [], {"path": r["path"], "penutur": r["penutur"], "emosi": r["emosi"], "kalimat_no": int(r["kalimat_no"])}
    while i + 8 <= len(b):
        cid = b[i:i + 4].decode("latin1")
        n = struct.unpack("<I", b[i + 4:i + 8])[0]
        isi = b[i + 8:i + 8 + n]
        ch.append(cid)
        if cid == "bext" and len(isi) >= 346:
            d |= {"bext_description": teks(isi[0:256]), "bext_originator": teks(isi[256:288]),
                  "bext_originator_ref": teks(isi[288:320]), "bext_tanggal": teks(isi[320:330]), "bext_jam": teks(isi[330:338]),
                  "bext_time_reference": struct.unpack("<Q", isi[338:346])[0], "bext_coding_history": teks(isi[602:]) if len(isi) > 602 else ""}
        if cid == "fmt ":
            fmt = struct.unpack("<HHIIHH", isi[:16])
            d |= {"fmt_tag": fmt[0], "fmt_kanal": fmt[1], "fmt_sr": fmt[2], "fmt_bit": fmt[5]}
        i += 8 + n + (n % 2)
    d["urutan_chunk"] = "/".join(ch)
    rows.append(d)
M = pd.DataFrame(rows)
M.to_csv(OUT / "t0_metadata_riff_per_berkas.csv", index=False)
M["tanggal_jam"] = M["bext_tanggal"].fillna("") + " " + M["bext_jam"].fillna("")
ring = M.groupby(["penutur", "emosi"]).agg(n=("path", "size"), urutan_chunk=("urutan_chunk", lambda s: " | ".join(sorted(s.unique()))),
                                          originator=("bext_originator", lambda s: " | ".join(sorted(map(str, s.dropna().unique())))),
                                          n_tanggal_unik=("bext_tanggal", "nunique"),
                                          tanggal=("bext_tanggal", lambda s: " | ".join(sorted(map(str, s.dropna().unique()))[:6])),
                                          jam_min=("bext_jam", "min"), jam_maks=("bext_jam", "max"),
                                          description=("bext_description", lambda s: " | ".join(sorted(map(str, s.dropna().unique()))[:3])),
                                          coding_history=("bext_coding_history", lambda s: " | ".join(sorted(map(str, s.dropna().unique()))[:2])))
ring.to_csv(OUT / "t0_metadata_riff_ringkas.csv")
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 70)
print(ring.to_string())
