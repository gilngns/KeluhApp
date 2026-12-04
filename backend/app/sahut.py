"""Sahutan selagi pengguna merekam: Nuvo membedakan disapa, dipanggil, ditanya, atau sedang dicurhati.

Potongan ucapan sesudah jeda disalin Whisper model kecil di server sendiri. Panggilan yang jelas ("hai", "Nuvo")
dikenali aturan; selebihnya model bahasa lokal HANYA memilih jenis ucapannya. Kalimat balasannya tulisan tangan dengan
rekaman baku di frontend, jadi tidak ada balasan ngawur dan tidak ada panggilan ElevenLabs. Balasan penuh untuk
ceritanya datang sesudah pengguna menekan Selesai.
"""
from __future__ import annotations

import json
import logging
import re

from . import reframe
from .config import settings
from .transcribe import Transcriber, transcriber

log = logging.getLogger("echomirror.sahut")

# Model yang sama di CPU dipakai ulang (hemat RAM); di GPU dimuat terpisah
penyalin = (transcriber if settings.whisper_quick_model == settings.whisper_model and settings.whisper_quick_device == "cpu"
            else Transcriber(settings.whisper_quick_model, settings.whisper_quick_device))

# jenis ucapan -> (nama rekaman di frontend/public/suara, teksnya); bergiliran bila jenisnya berulang
BALASAN: dict[str, tuple[tuple[str, str], ...]] = {
    "sapa": (("hai", "Hai! Aku Nuvo. Mau cerita apa hari ini?"), ("hai-lagi", "Hai! Iya, aku di sini.")),
    "panggil": (("panggil", "Iya, aku di sini. Kenapa?"), ("hai-lagi", "Hai! Iya, aku di sini.")),
    "kabar": (("kabar", "Aku baik, makasih udah nanya. Kamu sendiri gimana?"),),
    "izin": (("boleh", "Oh iya, boleh. Cerita aja, aku dengerin."),),
    "dengar": (("dengerin", "Iya, aku dengerin kok. Lanjut aja."),),
    "siapa": (("siapa", "Aku Nuvo, teman yang siap dengerin cerita kamu."),),
    "makasih": (("makasih", "Sama-sama. Aku senang kamu mau cerita."),),
    "sedih": (("sedih", "Hmm, pasti berat ya. Aku dengerin."),),
    "marah": (("kesal", "Waduh, wajar sih kamu kesal. Terus gimana?"),),
    "cemas": (("cemas", "Aduh, aku ngerti. Cerita pelan-pelan aja."),),
    "capek": (("capek", "Capek banget ya kayaknya. Lanjut, aku dengerin."),),
    "senang": (("senang", "Wah, seru! Terus gimana?"),),
    "cerita": (("terus", "Hmm, terus?"), ("lanjut", "Oh, begitu ya. Terus gimana?")),
}
CURHAT = ("sedih", "marah", "cemas", "capek", "senang", "cerita")
JARAK_CURHAT = 7.0   # detik: selagi bercerita tidak disahut terus-menerus
TUNDA_CURHAT = 1500  # ms diam sebelum sahutan curhat diputar; sapaan diputar seketika

_NAMA = r"\bn[uo]+[fvpb]+[ou]+\b"  # "Nuvo" sering tersalin "Novo", "Nufo", "Nupo"
# (jenis, pola, paling banyak kata): hanya yang jelas; sisanya diserahkan ke model bahasa
_ATURAN = (
    ("kabar", re.compile(r"\b(apa kabar|gimana kabar)", re.I), 6),
    ("siapa", re.compile(r"\b(kamu|lu|lo) (itu )?siapa\b|\bsiapa (kamu|lu|lo|nama)", re.I), 6),
    ("dengar", re.compile(r"\b(kamu|lu|lo)\b.*\bdengerin?\b.*\b(nggak|gak|ga|enggak|kan)\b|\bdengar (nggak|gak|ga)\b", re.I), 8),
    ("izin", re.compile(r"\b(boleh|mau|pengen|pingin|ingin|bisa)\b.*\b(cerita|curhat|ngobrol)\b|\b(cerita|curhat)\b.*\b(boleh|dong)\b", re.I), 8),
    ("sapa", re.compile(r"^\W*(h+a+i+|h[ae]l+o+|hay|hey|hei|(selamat )?(pagi|siang|sore|malam)|assalamu)", re.I), 4),
    ("panggil", re.compile(_NAMA + r"|\bada orang\b|\b(kamu )?(masih )?(di ?situ|di ?sana) (nggak|gak|ga|kan)\b", re.I), 5),
    ("makasih", re.compile(r"\b(makasih|terima kasih|thank)", re.I), 4),
)
_MENOLAK = re.compile(r"\b(nggak|gak|ga|enggak|tidak|jangan|malas|males)\s+(mau|pengen|ingin|bisa|boleh|usah)\b", re.I)

# model bahasa hanya memilih di antara ini; sisanya sudah ditangani aturan
_UNTUK_MODEL = ("panggil", "kabar", "izin", *CURHAT)
SYSTEM = """Tentukan jenis ucapan seseorang kepada Nuvo, teman yang mendengarkan lewat suara. Jawab hanya JSON {"jenis": ...}.
Kalau ia menceritakan kejadian atau perasaannya (walau diawali "halo"), pilih perasaannya: sedih, marah (kesal),
cemas (takut, bingung, kepikiran, soal uang atau tenggat), capek, senang, atau cerita bila perasaannya belum jelas.
Kalau belum bercerita: panggil = memanggil atau mengecek Nuvo. kabar = menanyakan kabar Nuvo.
izin = minta izin atau bilang mau bercerita."""
CONTOH = (
    ("Woi, kamu bisa bantu panggilin dirimu?", "panggil"), ("Gimana nih, kamu sehat?", "kabar"),
    ("Aku punya sesuatu buat diceritain.", "izin"), ("Tadi pagi aku berangkat ke kampus naik motor.", "cerita"),
    ("Dia seenaknya nyalahin aku di depan orang.", "marah"), ("Minggu lalu aku pergi ke pasar sama ibu.", "cerita"),
    ("Halo, tadi laptopku rusak pas lagi dipakai.", "marah"), ("Kucingku mati kemarin.", "sedih"),
    ("Besok sidang dan aku belum siap sama sekali.", "cemas"), ("Duit di dompet tinggal dikit, gimana dong.", "cemas"),
    ("Dari pagi sampai malam kerjaan nggak habis-habis.", "capek"), ("Akhirnya aku keterima magang!", "senang"),
)


def aturan(ucapan: str) -> str | None:
    """Jenis ucapan yang jelas dari kata-katanya, tanpa model bahasa."""
    kata = len(ucapan.split())
    for jenis, pola, maks in _ATURAN:
        if kata <= maks and pola.search(ucapan) and not (jenis == "izin" and _MENOLAK.search(ucapan)):
            return jenis
    return None


def kenali(ucapan: str) -> str | None:
    """Jenis ucapan, atau None bila terlalu pendek untuk ditebak."""
    jenis = aturan(ucapan)
    if jenis or len(ucapan.split()) < 3:
        return jenis
    pesan = [{"role": "system", "content": SYSTEM}]
    for u, j in CONTOH:
        pesan += [{"role": "user", "content": u}, {"role": "assistant", "content": json.dumps({"jenis": j})}]
    pesan.append({"role": "user", "content": ucapan[:600]})
    try:
        data = reframe._post("/api/chat", {
            "model": settings.ollama_model, "stream": False, "keep_alive": settings.ollama_keep_alive,
            "messages": pesan,
            "format": {"type": "object", "properties": {"jenis": {"type": "string", "enum": list(_UNTUK_MODEL)}},
                       "required": ["jenis"]},
            "options": {"temperature": 0, "num_predict": 16, "num_ctx": settings.ollama_num_ctx},
        }, settings.sahut_timeout)
        jenis = json.loads(data["message"]["content"])["jenis"]
        return jenis if jenis in _UNTUK_MODEL else "cerita"
    except Exception as exc:  # noqa: BLE001 - model mati/lambat: anggap sedang bercerita
        log.warning("Jenis ucapan tanpa model bahasa: %s", type(exc).__name__)
        return "cerita"


def pilih(jenis: str, ke: int) -> tuple[str, str]:
    """(nama rekaman, teks); `ke` = sudah berapa kali jenis ini disahut dalam sesi."""
    return BALASAN[jenis][ke % len(BALASAN[jenis])]
