"""Pembaca .xls (OLE2 + BIFF8) minimal, pustaka standar saja, HANYA membaca. Output: CSV per sheet (baris, kolom, nilai)."""
import csv, struct, sys
from pathlib import Path

def ole_stream(data: bytes, nama: str) -> bytes:
    assert data[:8] == bytes.fromhex("D0CF11E0A1B11AE1"), "bukan OLE2"
    sec = 1 << struct.unpack_from("<H", data, 30)[0]
    msec = 1 << struct.unpack_from("<H", data, 32)[0]
    n_fat, dir_start, _, mini_cut, minifat_start, n_minifat, difat_start, n_difat = struct.unpack_from("<IIIIIIII", data, 44)
    n_fat = struct.unpack_from("<I", data, 44)[0]
    dir_start = struct.unpack_from("<I", data, 48)[0]
    mini_cut = struct.unpack_from("<I", data, 56)[0]
    minifat_start, n_minifat = struct.unpack_from("<II", data, 60)
    difat_start, n_difat = struct.unpack_from("<II", data, 68)
    off = lambda s: 512 + s * sec
    difat = list(struct.unpack_from("<109I", data, 76))
    s = difat_start
    for _ in range(n_difat):
        v = struct.unpack_from(f"<{sec // 4}I", data, off(s)); difat += v[:-1]; s = v[-1]
    fat = []
    for s in difat[:n_fat]:
        fat += struct.unpack_from(f"<{sec // 4}I", data, off(s))
    def chain(s):
        out = []
        while s < 0xFFFFFFFA:
            out.append(s); s = fat[s]
        return out
    rd = lambda s: b"".join(data[off(x):off(x) + sec] for x in chain(s))
    d = rd(dir_start)
    ents = []
    for i in range(len(d) // 128):
        e = d[i * 128:(i + 1) * 128]
        nl = struct.unpack_from("<H", e, 64)[0]
        ents.append((e[:max(0, nl - 2)].decode("utf-16-le"), e[66], struct.unpack_from("<I", e, 116)[0], struct.unpack_from("<I", e, 120)[0]))
    root = ents[0]
    for n, t, st, sz in ents:
        if n == nama:
            if sz >= mini_cut:
                return rd(st)[:sz]
            mini = rd(root[2]); mfat = []
            for x in chain(minifat_start): mfat += struct.unpack_from(f"<{sec // 4}I", data, off(x))
            out, s = b"", st
            while s < 0xFFFFFFFA:
                out += mini[s * msec:(s + 1) * msec]; s = mfat[s]
            return out[:sz]
    raise KeyError(f"stream {nama} tidak ada: {[e[0] for e in ents]}")

def records(wb):
    i = 0
    while i + 4 <= len(wb):
        rid, ln = struct.unpack_from("<HH", wb, i)
        yield i, rid, wb[i + 4:i + 4 + ln]
        i += 4 + ln

def baca_sst(parts):
    """SST BIFF8. String bisa terpotong di batas CONTINUE; tiap lanjutan diawali 1 byte flag (bit0 = UTF-16)."""
    st = {"i": 0, "pos": 8}
    def cur(): return parts[st["i"]]
    def maju_bila_habis():
        if st["pos"] >= len(cur()): st["i"] += 1; st["pos"] = 0
    def ambil(n):
        out = b""
        while n:
            maju_bila_habis(); k = min(n, len(cur()) - st["pos"]); out += cur()[st["pos"]:st["pos"] + k]; st["pos"] += k; n -= k
        return out
    total, uniq = struct.unpack_from("<II", parts[0], 0)
    out = []
    for _ in range(uniq):
        cch = struct.unpack("<H", ambil(2))[0]; fl = ambil(1)[0]
        rt = struct.unpack("<H", ambil(2))[0] if fl & 8 else 0
        ext = struct.unpack("<I", ambil(4))[0] if fl & 4 else 0
        wide, teks, sisa = fl & 1, [], cch
        while sisa:
            if st["pos"] >= len(cur()):
                st["i"] += 1; st["pos"] = 0; wide = cur()[0] & 1; st["pos"] = 1
            lebar = 2 if wide else 1
            n = min(sisa, (len(cur()) - st["pos"]) // lebar)
            raw = cur()[st["pos"]:st["pos"] + n * lebar]; st["pos"] += n * lebar; sisa -= n
            teks.append(raw.decode("utf-16-le" if wide else "latin-1"))
        ambil(rt * 4 + ext)
        out.append("".join(teks))
    return out

def rk(v):
    x = struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0] if not v & 2 else (v >> 2) - ((v >> 31) << 30) if False else None
    if v & 2:
        x = v >> 2
        if x & (1 << 29): x -= 1 << 30
        x = float(x)
    else:
        x = struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
    return x / 100 if v & 1 else x

def main(src, outdir):
    data = Path(src).read_bytes()
    wb = ole_stream(data, "Workbook")
    recs = list(records(wb))
    sheets, sst_parts, k = [], None, 0
    for j, (i, rid, b) in enumerate(recs):
        if rid == 0x0085:
            pos = struct.unpack_from("<I", b, 0)[0]; cch = b[6]; fl = b[7]
            nm = b[8:8 + cch * 2].decode("utf-16-le") if fl & 1 else b[8:8 + cch].decode("latin-1")
            sheets.append((pos, nm))
        if rid == 0x00FC:
            sst_parts = [b]; jj = j + 1
            while recs[jj][1] == 0x003C: sst_parts.append(recs[jj][2]); jj += 1
    sst = baca_sst(sst_parts) if sst_parts else []
    print("sheets:", sheets, "| sst:", len(sst))
    for pos, nm in sheets:
        cells = {}
        for i, rid, b in records(wb[pos:]):
            if rid == 0x000A: break
            if rid == 0x00FD: r, c, _, idx = struct.unpack_from("<HHHI", b); cells[(r, c)] = sst[idx]
            elif rid == 0x0203: r, c, _ = struct.unpack_from("<HHH", b); cells[(r, c)] = struct.unpack_from("<d", b, 6)[0]
            elif rid == 0x027E: r, c, _, v = struct.unpack_from("<HHHI", b); cells[(r, c)] = rk(v)
            elif rid == 0x00BD:
                r, c1 = struct.unpack_from("<HH", b); n = (len(b) - 6) // 6
                for q in range(n): cells[(r, c1 + q)] = rk(struct.unpack_from("<I", b, 4 + q * 6 + 2)[0])
            elif rid == 0x0204:
                r, c, _, cch = struct.unpack_from("<HHHH", b); fl = b[8]
                cells[(r, c)] = b[9:9 + cch * 2].decode("utf-16-le") if fl & 1 else b[9:9 + cch].decode("latin-1")
        p = Path(outdir) / f"sheet_{nm}.csv"
        with p.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); w.writerow(["baris", "kolom", "nilai"])
            for (r, c), v in sorted(cells.items()): w.writerow([r, c, v])
        print(nm, "sel:", len(cells), "->", p.name)

main(sys.argv[1], sys.argv[2])
