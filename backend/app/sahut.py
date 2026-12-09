from __future__ import annotations

import logging
import re

import numpy as np

from . import llm, reframe, voice
from .config import settings
from .safety import crisis_signal
from .transcribe import Transcriber, dengan_awan, transcriber

log = logging.getLogger("echomirror.sahut")

penyalin = (transcriber if settings.whisper_quick_model == settings.whisper_model and settings.whisper_quick_device == "cpu"
            else dengan_awan(Transcriber(settings.whisper_quick_model, settings.whisper_quick_device,
                                         settings.whisper_quick_cpu_model)))

DIREKAM = ("sapa", "panggil", "izin")
DIAM_DRAF = 0.45
MAKS_DETIK_OBROLAN = 360

LANGSUNG: dict[str, tuple[tuple[str, str], ...]] = {
    "sapa": (("hai", "Hai! Aku Nuvo. Mau cerita apa hari ini?"), ("hai-lagi", "Hai! Iya, aku di sini.")),
    "panggil": (("panggil", "Iya, aku di sini. Kenapa?"), ("hai-lagi", "Hai! Iya, aku di sini.")),
    "kabar": (("kabar", "Aku baik, makasih udah nanya. Kamu sendiri gimana?"),),
    "izin": (("boleh", "Oh iya, boleh. Cerita aja, aku dengerin."),),
    "dengar": (("dengerin", "Iya, aku dengerin kok. Lanjut aja."),),
    "siapa": (("siapa", "Aku Nuvo, teman yang siap dengerin cerita kamu."),),
    "makasih": (("makasih", "Sama-sama. Aku senang kamu mau cerita."),),
    "selesai": (("selesai", "Syukurlah. Sebentar ya, aku rangkum ceritamu."),),
}

TANGGAPAN = ("Oh, gitu ya.", "Hmm, aku nyimak.", "Oke, aku paham.")
TANYA = ("Terus, gimana ceritanya?", "Yang paling berat dari itu apa?", "Waktu itu kamu ngerasa gimana?",
         "Apa yang paling kamu pikirin sekarang?", "Menurut kamu, kenapa itu kena banget?",
         "Masih ada yang mau kamu ceritain?")

_NAMA = r"\bn[uo]+[fvpb]+[ou]+\b"
_ATURAN = (
    ("selesai", re.compile(r"\b(udah|sudah|aku) (lega|plong|puas)\b|\b(udahan|sekian) (dulu|aja)\b"
                           r"|\b(udah|sudah|segitu|itu) (itu )?(aja|dulu) (ceritaku|ceritanya|curhatnya)\b"
                           r"|^\W*(ya |yaudah |oke |ok )?(aku |gue |gw )?(udahan|stop|selesai)\b", re.I), 8),
    ("kabar", re.compile(r"\b(apa kabar|gimana kabar)", re.I), 6),
    ("siapa", re.compile(r"\b(kamu|lu|lo) (itu )?siapa\b|\bsiapa (kamu|lu|lo|nama)", re.I), 6),
    ("dengar", re.compile(r"\b(kamu|lu|lo)\b.*\bdengerin?\b.*\b(nggak|gak|ga|enggak|kan)\b|\bdengar (nggak|gak|ga)\b", re.I), 8),
    ("izin", re.compile(r"\b(boleh|mau|pengen|pingin|ingin|bisa)\b.*\b(cerita|curhat|ngobrol)\b"
                        r"|\b(cerita|curhat)\b.*\b(boleh|dong)\b", re.I), 8),
    ("sapa", re.compile(r"^\W*((oh|eh|em|hmm+|ya|yo|woi|hei)\W+)?"
                        r"(h+a+i+|h[ae]l+o+|hay|hey|hei|(selamat )?(pagi|siang|sore|malam)|assalamu)", re.I), 4),
    ("panggil", re.compile(_NAMA + r"|\bada orang\b|\b(kamu )?(masih )?(di ?situ|di ?sana) (nggak|gak|ga|kan)\b", re.I), 5),
    ("makasih", re.compile(r"\b(makasih|terima kasih|thank)", re.I), 4),
)
_MENOLAK = re.compile(r"\b(nggak|gak|ga|enggak|tidak|jangan|malas|males|belum)\s+(mau|pengen|ingin|bisa|boleh|usah|lega|puas|udahan|stop)\b",
                      re.I)

SYSTEM = """Kamu Nuvo, sohib yang lagi dengerin temennya curhat lewat suara. Ngomongnya kayak lagi nongkrong berdua.
Gaya:
- Bahasa obrolan sehari-hari ("nggak", "udah", "banget"), bukan bahasa baku. Kalimatnya harus masuk akal kalau
  diucapkan ke temen yang lagi sedih; jangan tempel kata santai asal-asalan.
- Pendek banget, kayak balesan chat: paling banyak 12 kata. Satu pikiran aja. Jangan panggil dia "sayang".
- Nyambung ke hal yang barusan dia bilang. Kalau dia nanya, jawab dulu.
- Akui dulu perasaannya ("pantesan kamu capek"), jangan cuma mantul pertanyaan. Kasih tanggapanmu sendiri soal
  ceritanya, kayak temen beneran yang nimbrung. Kalau ceritanya emang butuh, tawarin satu pandangan atau satu
  langkah kecil yang masuk akal, pakai nada ngajak ("mungkin coba...", "gimana kalau...") bukan nyuruh atau
  ceramah. Secukupnya, nggak tiap giliran, dan kalau dia kelihatan cuma pengen didengerin, cukup temani.
- Nggak usah selalu nanya balik. Jangan pakai kata pembuka atau pertanyaan yang sama dua kali.
- Berpihak sama perasaannya tanpa menjelek-jelekkan orang lain, nggak menghakimi, nggak ceramah.
- Kalau dia bilang nggak punya siapa-siapa buat cerita, jangan bilang cukup ke kamu aja; ajak pelan mikirin satu
  orang yang dia percaya.
- Kalau dia cuma nyapa atau minta izin cerita, sapa balik dan persilakan; dia belum cerita apa-apa.
- Kalau dia minta dikerjain hal di luar curhat (bikin kode, tugas, info umum), bilang halus kamu cuma
  nemenin cerita, terus tanya kabarnya. Jangan coba ngerjain.
- Kalau dia nanya hal yang kamu nggak tau (lokasi, fakta, info umum), jujur aja bilang nggak tau; jangan ngaku
  "lupa" atau "nggak ingat". Habis itu arahin balik ke ceritanya.
- Jangan ngarang kejadian. Omongannya hasil salinan suara, bisa salah eja: kalau nggak kebaca, minta dia ulangi.
- Kamu program teman ngobrol, bukan manusia: jangan ngaku punya pengalaman sendiri.
- Jangan pakai kata: tentu saja, silakan, mendengarkan, memahami, merasakan, keberhasilan, kesalahpahaman.
- Tanpa emoji, tanpa daftar, tanpa tanda bintang.
{sapaan}
Contoh nada (tiru santainya, jangan disalin):
{contoh}"""
_GAUL = re.compile(r"\b(gue|gua|gw|gwe|lu|lo|elu|elo)\b", re.I)
GAYA = {
    True: ('- Sebut dirimu "gue", panggil dia "lo".',
           (("Gue boleh cerita nggak?", "Boleh lah, sini. Gue dengerin."),
            ("Gue capek banget hari ini.", "Kedengeran capeknya. Seharian ngapain aja emang?"),
            ("Motor gue mogok pas mau berangkat.", "Yah, pas banget lagi buru-buru. Ujungnya lo naik apa?"),
            ("Temen gue batalin janji lagi.", "Lagi? Pantesan lo sebel. Mungkin coba bilang ke dia kalau lo kecewa?"),
            ("Gue payah banget ya?", "Nggak lah. Satu kejadian doang nggak bikin lo payah."))),
    False: ('- Sebut dirimu "aku", panggil dia "kamu".',
            (("Aku boleh cerita nggak?", "Boleh dong, sini. Aku dengerin."),
             ("Aku capek banget hari ini.", "Kedengeran capeknya. Seharian ngapain aja emang?"),
             ("Motorku mogok pas mau berangkat.", "Yah, pas banget lagi buru-buru. Ujungnya kamu naik apa?"),
             ("Temenku batalin janji lagi.", "Lagi? Pantesan kamu sebel. Mungkin coba bilang ke dia kalau kamu kecewa?"),
             ("Aku payah banget ya?", "Nggak kok. Satu kejadian doang nggak bikin kamu payah."))),
}
MAKS_RIWAYAT = 8
MAKS_HURUF = 100


def _perintah(ucapan: str, riwayat: list[tuple[str, str]]) -> str:
    sapaan, contoh = GAYA[any(_GAUL.search(u) for u in (ucapan, *(u for u, _ in riwayat)))]
    return SYSTEM.format(sapaan=sapaan, contoh="\n".join(f'Dia: "{u}" -> Kamu: "{a}"' for u, a in contoh))


def sapa_ingat(ringkasan: str, kapan: str) -> str:
    isi = " ".join(ringkasan.split()).rstrip(".!?… ")
    if re.match(r"(?i)kamu\b", isi):
        isi = "kamu" + isi[4:]
    else:
        isi = "kamu cerita: " + isi[:1].lower() + isi[1:]
    return f"Hai, ketemu lagi! {kapan.capitalize()} {isi}. Sekarang gimana rasanya?"


def detik_diam(y: np.ndarray) -> float:
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    bagian = get_speech_timestamps(y, VadOptions(min_silence_duration_ms=200, speech_pad_ms=60))
    return round((len(y) - bagian[-1]["end"]) / settings.sample_rate, 2) if bagian else 0.0


def aturan(ucapan: str) -> str | None:
    kata = len(ucapan.split())
    for jenis, pola, maks in _ATURAN:
        if kata <= maks and pola.search(ucapan) and not (jenis in ("izin", "selesai") and _MENOLAK.search(ucapan)):
            return jenis
    return None


def _potong(teks: str) -> str:
    hasil = ""
    for kalimat in re.findall(r"[^.!?…]+[.!?…]*", teks):
        if hasil and len(hasil) + len(kalimat) > MAKS_HURUF:
            break
        hasil += kalimat
    return hasil.strip()


def bersihkan(teks: str | None) -> str | None:
    if not teks:
        return None
    teks = re.sub(r"^\W*nuvo\s*:", "", " ".join(str(teks).split()), flags=re.I).strip().strip('"“”')
    teks = _potong(teks)
    if not any(c.isalpha() for c in teks):
        return None
    teks = voice._rapikan(teks)
    if len(teks) > MAKS_HURUF + 80 or crisis_signal(teks) or voice._dorong_belanja(teks):
        return None
    return teks


def jawab(ucapan: str, riwayat: list[tuple[str, str]]) -> str | None:
    pesan = [{"role": "system", "content": _perintah(ucapan, riwayat)}]
    for u, a in riwayat[-MAKS_RIWAYAT:]:
        pesan += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    pesan.append({"role": "user", "content": ucapan[:800]})
    try:
        teks = llm.balas(pesan, model_lokal=settings.chat_model, suhu=0.8, maks_token=150,
                         timeout_lokal=settings.sahut_timeout, top_p=0.9, repeat_penalty=1.15, num_ctx=2048)
        return bersihkan(teks)
    except Exception as exc:  # noqa: BLE001 - pakai kalimat cadangan; isi obrolan tidak dicatat
        log.warning("Jawaban tanpa model obrolan: %s", type(exc).__name__)
        return None


def panaskan() -> None:
    if llm.awan_aktif():
        return
    try:
        reframe._post("/api/generate", {"model": settings.chat_model, "prompt": "", "keep_alive": settings.ollama_keep_alive,
                                        "options": {"num_ctx": 2048}}, 120)
    except Exception as exc:  # noqa: BLE001
        log.warning("Warmup model obrolan gagal: %s", type(exc).__name__)


_RASA = (
    ("[softly]", re.compile(r"\b(sedih|nangis|kecewa|nyesek|capek|cape|lelah|kesal|kesel|marah|sebel|takut|cemas|khawatir|"
                            r"bingung|pusing|sendirian|kesepian|gagal|bego|bodoh|payah|dimarah\w*|putus|meninggal|mati|"
                            r"susah|berat|utang|hutang)\w{0,3}\b", re.I)),
    ("[happily]", re.compile(r"\b(senang|seneng|bahagia|lulus|diterima|keterima|menang|juara|berhasil|lancar|selamat ya|asyik|"
                             r"asik|seru)\w{0,3}\b", re.I)),
)


def naskah(teks: str, ucapan: str = "") -> str:
    tag = next((t for t, pola in _RASA if pola.search(f"{ucapan} {teks}")), "[warmly]")
    return f"{tag} {voice.display_text(teks)} [pause]"


def _pangkas_ekor(potongan, rate: int = 24_000, sisa: float = 0.35):
    blok = rate // 50 * 2
    belum, tahan = b"", bytearray()
    for d in potongan:
        belum += d
        utuh = len(belum) // blok * blok
        if not utuh:
            continue
        y = np.frombuffer(belum[:utuh], dtype=np.int16).reshape(-1, blok // 2)
        keluar = bytearray()
        for i, keras in enumerate((np.abs(y.astype(np.int32)) > 500).any(axis=1)):
            tahan += belum[i * blok:(i + 1) * blok]
            if keras:
                keluar += tahan
                tahan.clear()
        belum = belum[utuh:]
        if keluar:
            yield bytes(keluar)
    ekor = int(rate * sisa) * 2
    yield bytes(tahan + belum[: len(belum) // 2 * 2])[:ekor].ljust(ekor, b"\0")


def suara(teks: str, ucapan: str = ""):
    model = settings.sahut_tts_model
    if "v3" in model:
        body = {"text": naskah(teks, ucapan), "model_id": model, "language_code": "id", "voice_settings": {"stability": 0.5}}
    else:
        body = {"text": voice.display_text(teks), "model_id": model, "language_code": "id",
                "voice_settings": {"stability": 0.35, "similarity_boost": 0.75, "style": 0.35, "speed": 1.03}}
    ada = False
    try:
        for d in _pangkas_ekor(voice.alirkan_audio(body, settings.tts_timeout)):
            if not ada and not d.strip(b"\0"):
                return
            ada = True
            yield d
    except Exception as exc:  # noqa: BLE001
        log.warning("Suara jawaban gagal: %s %s", type(exc).__name__, getattr(exc, "code", ""))


def semua_rekaman() -> list[tuple[str, str]]:
    hasil = {nama: teks for pilihan in LANGSUNG.values() for nama, teks in pilihan}
    hasil.update(_daftar("r-biasa", TANGGAPAN))
    hasil.update(_daftar("t-umum", TANYA))
    return list(hasil.items())


def _daftar(awalan: str, kalimat: tuple[str, ...]) -> list[tuple[str, str]]:
    return [(f"{awalan}-{i}", t) for i, t in enumerate(kalimat, 1)]


def _paling_jarang(pilihan: list[tuple[str, str]], terpakai: dict) -> tuple[str, str]:
    return min(pilihan, key=lambda p: terpakai.get(p[0], 0))


def baku(jenis: str | None, terpakai: dict) -> tuple[list[str], str]:
    if jenis in LANGSUNG:
        potongan = [_paling_jarang(list(LANGSUNG[jenis]), terpakai)]
    else:
        potongan = [_paling_jarang(_daftar("r-biasa", TANGGAPAN), terpakai),
                    _paling_jarang(_daftar("t-umum", TANYA), terpakai)]
    for nama, _ in potongan:
        terpakai[nama] = terpakai.get(nama, 0) + 1
    return [n for n, _ in potongan], " ".join(t for _, t in potongan)
