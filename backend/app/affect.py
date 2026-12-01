"""Perkiraan keadaan emosi pengguna: gabungan isi kata + karakteristik suara (+ sinyal LLM bila ada).

Lima kelas: sedih, senang, marah, cemas, netral. Hasilnya PERKIRAAN, bukan fakta: selalu disertai `yakin`
(0–1) dan `pasti=False` bila sinyalnya lemah atau saling bertentangan. Pemakai (penyusun pesan suara) wajib
kembali ke perilaku aman (nada hangat-netral) saat `pasti` False.

Bobot: kata 0,7, suara 0,3. Model suara 7 kelas hanya 24,5% akurat pada ucapan Indonesia (acak 14,3%, lihat
backend/ml/README.md), jadi suara dipakai sebagai PENGUAT, bukan penentu. Contoh: kata netral + suara tegang →
condong cemas/marah, tapi tidak pernah membalik kata "lega banget" menjadi sedih.
"""
from __future__ import annotations

import re

KELAS = ("sedih", "senang", "marah", "cemas", "netral")
BOBOT_KATA, BOBOT_SUARA = 0.7, 0.3
MIN_YAKIN = 0.40      # peluang kelas teratas
MIN_SELISIH = 0.10    # selisih dengan kelas kedua

# 7 kelas model suara → 5 kelas
VOKAL_KE = {"sad": "sedih", "happy": "senang", "surprise": "senang", "angry": "marah", "disgust": "marah",
            "fear": "cemas", "neutral": "netral"}

# Kamus kata (dibuat sebelum melihat data uji). Bobot 1 = penanda kuat, 0,5 = penanda lemah/ambigu.
KAMUS: dict[str, dict[str, float]] = {
    "sedih": {"sedih": 1, "kecewa": 1, "nangis": 1, "menangis": 1, "hancur": 1, "kehilangan": 1, "putus": 0.5,
              "sendirian": 1, "kesepian": 1, "kangen": 0.5, "gagal": 0.5, "nyesel": 0.5, "menyesal": 0.5,
              "patah hati": 1, "hampa": 1, "capek": 0.5, "lelah": 0.5, "nggak berguna": 1, "beban": 0.5,
              "terpuruk": 1, "galau": 1, "down": 0.5, "meninggal": 1, "pergi": 0.3, "duka": 1},
    "senang": {"senang": 1, "seneng": 1, "bahagia": 1, "lega": 1, "lulus": 1, "berhasil": 1, "yeay": 1,
               "asik": 1, "asyik": 1, "mantap": 1, "keren": 0.5, "alhamdulillah": 0.5, "bangga": 1, "diterima": 1,
               "menang": 1, "juara": 1, "seru": 0.5, "enak banget": 0.5, "suka": 0.5, "lucu": 0.5, "gembira": 1,
               "akhirnya": 0.5, "syukur": 0.5, "puas": 1},
    "marah": {"marah": 1, "kesel": 1, "kesal": 1, "sebel": 1, "sebal": 1, "benci": 1, "jengkel": 1, "muak": 1,
              "nyebelin": 1, "menyebalkan": 1, "bete": 0.5, "emosi": 0.5, "ngamuk": 1, "geram": 1, "dongkol": 1,
              "nggak adil": 1, "tidak adil": 1, "seenaknya": 1, "brengsek": 1, "anjir": 0.5, "anjing": 0.5},
    "cemas": {"cemas": 1, "takut": 1, "khawatir": 1, "deg-degan": 1, "degdegan": 1, "panik": 1, "gelisah": 1,
              "overthinking": 1, "kepikiran": 0.5, "nggak tenang": 1, "was-was": 1, "gugup": 1, "stres": 0.5,
              "stress": 0.5, "deadline": 0.5, "gimana kalau": 1, "gimana nanti": 1, "nggak bisa tidur": 1,
              "susah tidur": 1, "insecure": 0.5, "ujian": 0.3, "sidang": 0.3},
}
# "nggak senang" → bukan senang; tanda ingkar membalik kata positif ke sedih, kata negatif dilemahkan
_INGKAR = r"(?:nggak|ngga|gak|ga|enggak|tidak|tak|bukan|kurang|belum)"
_POLA = {k: [(re.compile(rf"(?<![\w-])(?:({_INGKAR})\s+)?{re.escape(w)}(?![\w-])", re.IGNORECASE), b)
             for w, b in kamus.items()] for k, kamus in KAMUS.items()}


def dari_kata(teks: str) -> dict[str, float] | None:
    """Skor kata per kelas (belum dinormalkan). None bila tidak ada penanda sama sekali."""
    skor = dict.fromkeys(KELAS, 0.0)
    for kelas, pola in _POLA.items():
        for rx, bobot in pola:
            for m in rx.finditer(teks or ""):
                if m.group(1):                      # diingkari
                    if kelas == "senang":
                        skor["sedih"] += bobot * 0.5
                    continue
                skor[kelas] += bobot
    if sum(skor.values()) == 0:
        return None
    return skor


def _normal(d: dict[str, float]) -> dict[str, float]:
    s = sum(d.values())
    return {k: v / s for k, v in d.items()} if s > 0 else dict.fromkeys(KELAS, 1 / len(KELAS))


def dari_suara(emotions: dict[str, float] | None) -> dict[str, float] | None:
    if not emotions:
        return None
    out = dict.fromkeys(KELAS, 0.0)
    for lab, p in emotions.items():
        out[VOKAL_KE.get(lab, "netral")] += float(p)
    return _normal(out)


def perkirakan(transkrip: str, vokal: dict | None = None, reframe: dict | None = None) -> dict:
    """→ {"label", "yakin", "pasti", "skor": {kelas: p}, "kata": {...}|None, "suara": {...}|None}"""
    kata_mentah = dari_kata(transkrip)
    kata = _normal({k: v + 0.15 for k, v in kata_mentah.items()}) if kata_mentah else None  # +0,15: penghalus
    suara = dari_suara((vokal or {}).get("emotions"))

    if kata and suara:
        skor = {k: BOBOT_KATA * kata[k] + BOBOT_SUARA * suara[k] for k in KELAS}
    elif kata:
        skor = dict(kata)
    elif suara:
        # tanpa penanda kata, suara saja terlalu lemah: tarik ke netral
        skor = {k: 0.5 * suara[k] + (0.5 if k == "netral" else 0.0) for k in KELAS}
    else:
        skor = {k: 1.0 if k == "netral" else 0.0 for k in KELAS}

    # Sinyal LLM reframe: ada distorsi/beban kata tinggi → cerita berat, "senang" tidak masuk akal sebagai label
    if reframe:
        neg = float(reframe.get("text_negativity") or 0) / 100
        if reframe.get("findings") or neg >= 0.35:
            skor["senang"] *= 0.3
            skor["netral"] *= 0.6
    skor = _normal(skor)

    urut = sorted(skor, key=skor.get, reverse=True)
    yakin = skor[urut[0]]
    # Diuji 1 Des (scripts/affect_eval.py, 120 klip aktor): kamus kata menemukan penanda di 22% klip dan tepat 65%
    # bila menemukannya; model suara hanya 24,5% pada pembicara baru. Jadi "pasti" MENSYARATKAN kata-kata pengguna
    # sendiri mendukung label: suara tidak boleh menjadi satu-satunya alasan nada pesan berubah.
    didukung_kata = bool(kata_mentah) and max(kata_mentah, key=kata_mentah.get) == urut[0]
    pasti = yakin >= MIN_YAKIN and (yakin - skor[urut[1]]) >= MIN_SELISIH and didukung_kata
    return {"label": urut[0], "yakin": round(yakin, 3), "pasti": bool(pasti),
            "skor": {k: round(v, 3) for k, v in skor.items()},
            "kata": {k: round(v, 3) for k, v in kata.items()} if kata else None,
            "suara": {k: round(v, 3) for k, v in suara.items()} if suara else None}
