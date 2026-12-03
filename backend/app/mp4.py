"""Pindahkan metadata `moov` MP4/M4A ke depan data audio, seluruhnya di RAM.

ffmpeg tidak bisa membaca MP4 yang `moov`-nya di akhir lewat pipa (butuh seek). Daripada menulis rekaman
ke berkas sementara, susunannya dibetulkan di memori (cara yang sama dengan alat `qt-faststart`):
`moov` digeser ke depan `mdat` pertama dan tabel posisi potongan (`stco`/`co64`) disesuaikan.
"""
from __future__ import annotations

import struct

# Jalur kotak dari moov sampai tabel posisi. Hanya jalur ini yang ditelusuri (kedalaman terbatas).
_CHILD = {b"moov": b"trak", b"trak": b"mdia", b"mdia": b"minf", b"minf": b"stbl"}
_TABLES = {b"stco": ">I", b"co64": ">Q"}


class Mp4Error(ValueError):
    pass


def _boxes(buf, start: int, end: int):
    """(jenis, awal, awal_isi, akhir) untuk tiap kotak di buf[start:end]."""
    pos = start
    while end - pos >= 8:
        size, kind = struct.unpack_from(">I4s", buf, pos)
        header = 8
        if size == 1:
            if end - pos < 16:
                raise Mp4Error("kepala kotak terpotong")
            size, header = struct.unpack_from(">Q", buf, pos + 8)[0], 16
        elif size == 0:
            if kind != b"mdat":
                raise Mp4Error("kotak tanpa ukuran")
            size = end - pos
        if size < header or pos + size > end:
            raise Mp4Error("ukuran kotak tidak masuk akal")
        yield kind, pos, pos + header, pos + size
        pos += size


def _shift_offsets(moov: bytearray, kind: bytes, body: int, end: int, lo: int, hi: int, by: int) -> None:
    for child, _, child_body, child_end in _boxes(moov, body, end):
        if child == b"cmov":
            raise Mp4Error("metadata terkompresi tidak didukung")
        if kind == b"stbl" and child in _TABLES:
            fmt = _TABLES[child]
            width = struct.calcsize(fmt)
            if child_end - child_body < 8:
                raise Mp4Error("tabel posisi terpotong")
            count = struct.unpack_from(">I", moov, child_body + 4)[0]
            if 8 + count * width > child_end - child_body:
                raise Mp4Error("tabel posisi terpotong")
            for at in range(child_body + 8, child_body + 8 + count * width, width):
                offset = struct.unpack_from(fmt, moov, at)[0]
                if lo <= offset < hi:  # data yang terdorong mundur karena moov disisipkan di depannya
                    if offset + by >= 1 << (8 * width):
                        raise Mp4Error("posisi potongan melampaui tabel")
                    struct.pack_into(fmt, moov, at, offset + by)
        elif child == _CHILD.get(kind):
            _shift_offsets(moov, child, child_body, child_end, lo, hi, by)


def move_moov_first(data: bytes) -> bytes | None:
    """Bytes baru dengan `moov` di depan; None bila tidak perlu diubah. Mp4Error bila susunannya rusak."""
    top = list(_boxes(data, 0, len(data)))
    moovs = [b for b in top if b[0] == b"moov"]
    mdat = next((b for b in top if b[0] == b"mdat"), None)
    if not moovs or mdat is None or moovs[0][1] < mdat[1]:
        return None
    if len(moovs) != 1:
        raise Mp4Error("lebih dari satu moov")
    _, start, body, end = moovs[0]
    moov = bytearray(data[start:end])
    _shift_offsets(moov, b"moov", body - start, len(moov), mdat[1], start, len(moov))
    return b"".join((data[: mdat[1]], moov, data[mdat[1] : start], data[end:]))
