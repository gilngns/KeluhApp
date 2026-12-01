"""Pengendali ekspresi (eksperimen "E", di atas baseline D) — dijalankan SEBELUM teks dikirim ke F5.

Masalah yang ditangani (ditemukan dari kode, 1 Des 2026):
1. Kesinambungan: jalur produksi (/speak) membacakan SETIAP kalimat sebagai panggilan F5 terpisah (demi cache), jadi
   tiap kalimat mulai dari nol: nada "di-reset" seperti pembaca berita. Di sini kalimat yang masih satu rangkaian
   dan bergaya sama digabung menjadi satu panggilan; batas hanya dipertahankan saat gaya/emosi berubah.
2. Jeda: D memberi jeda tetap per emosi setelah setiap potongan. Di sini jeda mengikuti hubungan antarpotongan:
   lebih panjang saat emosi berganti, lebih pendek saat suara yang sama berlanjut.
3. Seruan datar ("Wah, selamat!"): referensi senang D adalah senang yang kalem. Kalimat bernada senang yang diawali
   seruan memakai referensi "seru" (klip aktris yang memang diawali "Wah", rentang nada 8–10 semiton).
4. Emosi pengguna (app/affect.py) hanya MENGGESER sedikit (tempo −5% saat cemas), tidak memaksa pitch/speed.

F5 tidak punya kendali penekanan kata atau kontur nada; satu-satunya tuas adalah pilihan referensi, tanda baca,
speed, dan pengelompokan. Yang tidak bisa dikendalikan tidak dipura-purakan di sini.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import engine as eng

SERUAN_SENANG = re.compile(r"^(wah|wow|asik|asyik|yeay|yey|hore|horee)\b", re.IGNORECASE)
BATAS_GRUP = 100          # karakter per panggilan F5 (D: 70, atau 110 untuk kalimat pendek)
BATAS_GRUP_SEDIH = 90     # D tidak pernah menggabung kalimat sedih; di sini boleh, sedikit lebih pendek
JEDA_GANTI_EMOSI = 0.15   # tambahan jeda saat gaya berganti (pergantian "nada bicara" butuh napas)
JEDA_LANJUT = -0.05       # suara yang sama berlanjut (batas karena panjang): jeda sedikit lebih singkat
PELAN_CEMAS = 0.95        # pengguna tampak cemas → bicara sedikit lebih pelan (menenangkan)


@dataclass
class Segmen:
    gaya: str             # kunci EMOSI di engine (sedih/netral/hangat/senang/seru)
    teks: str
    pelan: float = 1.0
    jeda: float = 0.0     # detik setelah segmen ini
    tetap: bool = False   # semua kalimatnya kalimat baku → boleh di-cache


def _gaya(emosi: str, teks: str) -> str:
    if emosi == "senang" and SERUAN_SENANG.match(teks.strip()) and "seru" in eng.EMOSI:
        return "seru"
    return emosi if emosi in eng.EMOSI else eng.EMOSI_DEFAULT


def _satu_suara(a: str, b: str) -> bool:
    return eng.EMOSI[a].suara == eng.EMOSI[b].suara


def rencanakan(kalimat: list[dict], afek: dict | None = None) -> list[Segmen]:
    """[{"emosi", "teks", "tetap"?}] → segmen siap dibacakan (urutan sama, teks dibersihkan seperti D)."""
    pecahan: list[tuple[str, str, float, bool]] = []
    for k in kalimat:
        # gaya ditentukan per kalimat ASLI: "Wah, selamat! Akhirnya kamu lulus!" seluruhnya bernada seru
        gaya = _gaya(k["emosi"], k["teks"])
        # parse_naskah tanpa penggabungan = pembersihan teks D (partikel, "…", "~", potong kalimat > 110)
        for p in eng.parse_naskah(f"[{k['emosi']}] {k['teks']}", gabung=False):
            pecahan.append((gaya, p.teks, p.pelan, bool(k.get("tetap"))))

    segmen: list[Segmen] = []
    for gaya, teks, pelan, tetap in pecahan:
        prev = segmen[-1] if segmen else None
        batas = BATAS_GRUP_SEDIH if gaya == "sedih" else BATAS_GRUP
        # gabung: gaya sama (atau netral↔hangat yang satu suara), tempo sama, masih muat.
        # "Wah!" sendirian ikut tergabung ke kalimat berikutnya (F5 tidak bisa membacakan seruan satu kata).
        if (prev and pelan == prev.pelan == 1.0 and len(prev.teks) + len(teks) < batas
                and (prev.gaya == gaya or (_satu_suara(prev.gaya, gaya) and {prev.gaya, gaya} <= {"netral", "hangat"}))):
            prev.teks += " " + teks
            prev.tetap = prev.tetap and tetap
            if gaya == "hangat":
                prev.gaya = "hangat"   # kalimat penutup menentukan tempo kelompoknya (hangat sedikit lebih pelan)
            continue
        segmen.append(Segmen(gaya, teks, pelan, tetap=tetap))

    cemas = bool(afek and afek.get("pasti") and afek.get("label") == "cemas")
    for i, s in enumerate(segmen):
        if cemas and s.gaya in ("netral", "hangat"):
            s.pelan *= PELAN_CEMAS
        if i == len(segmen) - 1:
            s.jeda = 0.0
            continue
        nxt = segmen[i + 1]
        dasar = eng.EMOSI[s.gaya].jeda
        s.jeda = round(dasar + (JEDA_LANJUT if nxt.gaya == s.gaya else JEDA_GANTI_EMOSI), 2)
    return segmen


def naskah(segmen: list[Segmen]) -> str:
    """Untuk log/uji: bentuk naskah bertag."""
    return " ".join(f"[{s.gaya}] {s.teks}" for s in segmen)
