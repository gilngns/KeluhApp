from __future__ import annotations

import json
import logging
import re
import urllib.request

from . import distortions as dist
from .config import settings
from .safety import crisis_signal

log = logging.getLogger("echomirror.voice")

NEGATIF_BERAT = 35
MAKS_SARAN = 160
MAKS_RINGKASAN = 200
MAKS_SUDUT = 160

CADANGAN = {
    "empati": {
        "berat": "Kedengarannya ini lagi berat banget buat kamu.",
        "kabar_baik": "Wah, ikut seneng dengernya!",
        "biasa": "Kedengarannya hari kamu cukup panjang.",
    },
    "saran": "Coba ambil napas pelan-pelan, terus istirahat sebentar.",
    "saran_belanja": "Tunggu sebentar sebelum belanja, ambil napas dulu.",
}

BUKA = {
    "berat": ("Makasih ya, udah mau cerita ini ke aku.", "Aku dengerin kok, makasih udah mau cerita."),
    "biasa": ("Makasih ya, udah mampir dan cerita.", "Aku dengerin kok, makasih udah cerita."),
}
TUTUP = {
    "berat": ("Nggak harus beres semuanya hari ini. Kalau masih ada yang ganjel, cerita lagi aja, aku dengerin.",
              "Pelan-pelan aja, ya. Kalau masih pengen ngeluarin yang lain, aku di sini buat dengerin."),
    "biasa": ("Kalau ada lagi yang pengen diceritain, aku dengerin.",
              "Kapan pun pengen cerita lagi, aku di sini."),
    "kabar_baik": ("Simpan rasa senangnya, ya. Kapan pun mau cerita lagi, aku dengerin.",),
}
IKUT_SENANG = ("Makasih udah bagi kabar ini ke aku.",
               "Momen kayak gini layak kamu nikmati dulu, nggak usah buru-buru mikirin yang berikutnya.")
PENGANTAR_SARAN = "Kalau kamu mau, ada satu hal kecil yang bisa dicoba."
PERASAAN = (
    (r"kesal|kesel|marah|jengkel|sebel|emosi",
     "Kedengarannya kamu beneran kesal, dan wajar kalau rasa itu masih kebawa sampai sekarang."),
    (r"capek|cape|lelah|ngantuk|begadang|kurang tidur",
     "Kedengarannya badan dan pikiran kamu lagi capek, dan itu bukan hal sepele."),
    (r"cemas|khawatir|takut|deg-?degan|panik|overthinking|kepikiran",
     "Rasa cemas kayak gitu bisa bikin kepala muter terus, jadi wajar kalau susah tenang."),
    (r"sedih|nangis|kecewa|nyesek|sakit hati",
     "Pasti nggak enak banget nyimpen rasa kayak gitu, dan kamu boleh kok ngerasainnya."),
    (r"bingung|pusing|nggak tahu harus|gak tau harus|ga tau harus",
     "Wajar banget kalau jadi bingung, apalagi kalau semuanya terasa datang barengan."),
    (r"sendirian|kesepian",
     "Ngerasa sendirian itu berat, jadi aku senang kamu mau ngeluarin ini."),
)
TOPIK = (
    (r"dosen|nilai|skripsi|tugas|kuliah|ujian|sekolah|guru|sidang",
     "Urusan belajar kayak gini memang gampang nempel di kepala, apalagi kalau kamu peduli sama hasilnya."),
    (r"kerja|kerjaan|kantor|bos|atasan|shift|klien",
     "Urusan kerjaan yang kebawa sampai luar jam kerja itu bisa nguras tenaga banget."),
    (r"orang tua|ortu|mama|papa|ibu|ayah|bapak|keluarga|kakak|adik",
     "Urusan keluarga sering terasa lebih dalam, karena menyangkut orang yang dekat sama kamu."),
    (r"teman|temen|sahabat|pacar|gebetan",
     "Urusan sama orang yang dekat memang gampang bikin kepikiran, karena kamu peduli."),
    (r"uang|duit|bayar|utang|tagihan",
     "Urusan uang memang gampang bikin kepala penuh."),
)
TOPIK_LAIN = "Hal kayak gini wajar kalau butuh waktu buat dicerna."
_SANGKAL = {"nggak", "ngga", "enggak", "gak", "ga", "tidak", "bukan"}

_BELANJA = re.compile(r"\b(belanja|checkout|check out|keranjang|beli|shopee|tokopedia|lazada|diskon|flash ?sale|"
                      r"paylater|cart)\w*", re.IGNORECASE)


_KABAR_BAIK = re.compile(r"\b(lulus|berhasil|lancar|diterima|menang|juara|lega banget|seneng banget|senang banget|"
                         r"akhirnya (aku|gue|saya) (bisa|dapet|dapat|lulus|selesai))\b", re.IGNORECASE)


def ada_dorongan_belanja(transcript: str) -> bool:
    return bool(_BELANJA.search(transcript))


_BUKAN_MU = ("kamu", "ilmu", "jamu", "tamu", "temu", "semu", "ramu", "jemu", "nemu")
_MU = re.compile(r"\b([A-Za-z]{3,})mu\b")


def _ganti_mu(teks: str) -> str:
    return _MU.sub(lambda m: m.group(0) if m.group(0).lower().endswith(_BUKAN_MU) else f"{m.group(1)} kamu", teks)


def _rapikan(teks: str) -> str:
    teks = re.sub(r"\[[^\]]*\]", " ", str(teks))
    teks = re.sub(r"[^\w\s.,!?…~'’\"“”()-]", "", teks)
    teks = re.sub(r"\s+", " ", teks).strip()
    if teks and teks[-1] not in ".!?~…":
        teks += "."
    return _ganti_mu(teks[:1].upper() + teks[1:])


_ORANG_PERTAMA = re.compile(r"\b(aku|gue|gua|gw|saya)\b", re.IGNORECASE)


def ke_kamu(teks: str) -> str:
    return _ORANG_PERTAMA.sub(lambda m: "Kamu" if m.group(0)[0].isupper() else "kamu", teks)


_TAHAN = re.compile(r"\b(jangan|tunda|tunggu|nunggu|nanti|tahan|besok|tutup|(n?g|g)a+k? usah)\b", re.IGNORECASE)
_DORONG_BELANJA = [
    re.compile(r"\b(coba|ayo|yuk|silakan|boleh|langsung|gas|mending)\b[^.!?]{0,30}\b(belanja|beli|(nge-?)?check ?out)",
               re.IGNORECASE),
    re.compile(r"\b(belanja|beli|(nge-?)?check ?out)\w*[^.!?]{0,15}\b(aja|saja|dulu)\b", re.IGNORECASE),
]
_SANGGAH = re.compile(r"\b(bukan berarti|belum tentu|bukan bukti|(tidak|nggak|gak|ga) berarti|bukan karena)\b",
                      re.IGNORECASE)
_UMUM = {"aku", "kamu", "gue", "gua", "di", "itu", "ini", "yang", "sama", "dan", "ke", "ya", "sih", "kok", "aja"}


def _token(teks: str) -> set[str]:
    return {w for w in re.findall(r"\w+", teks.lower()) if w not in _UMUM}


def _dorong_belanja(teks: str) -> bool:
    return not _TAHAN.search(teks) and any(rx.search(teks) for rx in _DORONG_BELANJA)


def _mengulang(teks: str, berat: list[str]) -> bool:
    if _SANGGAH.search(teks):
        return False
    kata = _token(teks)
    return any(len(qt) >= 3 and len(qt & kata) / len(qt) >= 0.5 for qt in map(_token, _tafsiran(berat)))


def _tafsiran(berat: list[str]) -> list[str]:
    hasil = []
    for q in berat:
        klausa = [k.strip() for k in re.split(r"[,.;!?]|\b(?:tapi|terus|soalnya|karena)\b", q) if k and k.strip()]
        kena = [k for k in klausa if dist.detect(k)]
        hasil += kena or klausa[-1:]
    return hasil


def _isian(teks, berat: list[str], maks: int = MAKS_SARAN) -> str | None:
    if not isinstance(teks, str):
        return None
    teks = _rapikan(teks)
    if not 8 <= len(teks) <= maks or _dorong_belanja(teks) or _mengulang(teks, berat) \
            or crisis_signal(teks):
        return None
    return teks


def _kalimat_pertama(teks: str) -> str:
    m = re.match(r".+?[.!?](?=\s|$)", teks.strip())
    return (m.group(0) if m else teks).strip()


def _sudut_lain(result: dict) -> str | None:
    reframe_text = next((f["reframe"] for f in result.get("findings") or [] if f.get("reframe")), "")
    s = _rapikan(ke_kamu(_kalimat_pertama(reframe_text))) if reframe_text else ""
    if not re.match(r"(tapi|namun|padahal)\b", s, re.IGNORECASE) and s:
        s = "Tapi " + s[0].lower() + s[1:]
    if s.lower().count("tapi") > 1:
        return None
    return s if 8 <= len(s) <= MAKS_SUDUT else None


def _inti_ringkasan(result: dict) -> str | None:
    s = ke_kamu(_kalimat_pertama(str(result.get("summary") or "")))
    if not s:
        return None
    s = _rapikan("Yang aku tangkap, " + s[0].lower() + s[1:])
    return s if len(s) <= MAKS_RINGKASAN and not _dorong_belanja(s) and not crisis_signal(s) else None


def _disebut(pola: str, transcript: str) -> bool:
    for m in re.finditer(rf"\b(?:{pola})(?:nya|ku|mu)?\b", transcript, re.IGNORECASE):
        sebelum = re.findall(r"\w+", transcript[:m.start()].lower())[-1:]
        if not sebelum or sebelum[0] not in _SANGKAL:
            return True
    return False


def susun(transcript: str, result: dict) -> list[dict]:
    findings = result.get("findings") or []
    berat = list(dict.fromkeys([f["quote"] for f in findings if f.get("quote")]
                               + [h["quote"] for h in dist.detect(transcript)]))
    belanja = ada_dorongan_belanja(transcript)
    jenis = "kabar_baik" if _KABAR_BAIK.search(transcript) else "biasa"
    if findings or result.get("risk") or float(result.get("text_negativity") or 0) >= NEGATIF_BERAT:
        jenis = "berat"

    ringkasan = _inti_ringkasan(result)
    saran = _isian(_kalimat_pertama(str(result.get("small_step") or "")), berat)
    if belanja and (not saran or not _TAHAN.search(saran)):
        saran = CADANGAN["saran_belanja"]
    saran = saran or CADANGAN["saran"]

    pilih = len(transcript)
    tutup = TUTUP[jenis][pilih % len(TUTUP[jenis])]
    if jenis == "kabar_baik":
        pesan = [("senang", CADANGAN["empati"]["kabar_baik"], True)]
        pesan += [("netral", ringkasan, True)] if ringkasan else []
        pesan += [("netral", t, False) for t in IKUT_SENANG]
    else:
        nada = "sedih" if jenis == "berat" else "netral"
        pesan = [(nada, BUKA[jenis][pilih % len(BUKA[jenis])], False),
                 (nada, ringkasan or CADANGAN["empati"][jenis], True)]
        pesan += [(nada, k, False) for p, k in PERASAAN if _disebut(p, transcript)][:2]
        pesan.append(("netral", next((k for p, k in TOPIK if _disebut(p, transcript)), TOPIK_LAIN), False))
        if jenis == "berat" and not belanja and (sudut := _sudut_lain(result)):
            pesan.append(("netral", sudut, True))
    pesan += [("netral", PENGANTAR_SARAN, False), ("hangat", saran, True), ("hangat", tutup, False)]
    return [{"emosi": e, "teks": t, "tetap": (e, t) in KALIMAT_TETAP, "inti": i} for e, t, i in pesan]


KALIMAT_TETAP: frozenset[tuple[str, str]] = frozenset(
    [("sedih", CADANGAN["empati"]["berat"]), ("senang", CADANGAN["empati"]["kabar_baik"]),
     ("netral", CADANGAN["empati"]["biasa"]), ("hangat", CADANGAN["saran"]), ("hangat", CADANGAN["saran_belanja"]),
     ("netral", PENGANTAR_SARAN), ("netral", TOPIK_LAIN)]
    + [(n, k) for j, n in (("berat", "sedih"), ("biasa", "netral")) for k in BUKA[j]]
    + [(n, k) for n in ("sedih", "netral") for _, k in PERASAAN]
    + [("netral", k) for _, k in TOPIK] + [("netral", k) for k in IKUT_SENANG]
    + [("hangat", k) for v in TUTUP.values() for k in v]
)


def compose(transcript: str, result: dict) -> list[dict] | None:
    return susun(transcript, result) if transcript.strip() else None


def display_text(teks: str) -> str:
    return teks.replace("~", "").strip()


def tts_ready() -> bool:
    return bool(settings.tts_provider == "elevenlabs" and settings.elevenlabs_api_key and settings.elevenlabs_voice_id)


def tts_speak(k: dict) -> bytes:
    return _elevenlabs(k)


def join_wav(parts: list[bytes]) -> bytes:
    import io
    import wave

    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        for i, p in enumerate(parts):
            with wave.open(io.BytesIO(p), "rb") as r:
                if i == 0:
                    w.setparams(r.getparams())
                w.writeframes(r.readframes(r.getnframes()))
    return out.getvalue()


ELEVENLABS_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"
GAYA_SUARA = {
    "sedih": {"stability": 0.60, "similarity_boost": 0.75, "style": 0.15, "speed": 0.90},
    "netral": {"stability": 0.50, "similarity_boost": 0.75, "style": 0.10, "speed": 1.00},
    "hangat": {"stability": 0.45, "similarity_boost": 0.75, "style": 0.30, "speed": 0.95},
    "senang": {"stability": 0.35, "similarity_boost": 0.75, "style": 0.45, "speed": 1.05},
}
_cache_tetap: dict[tuple[str, str], bytes] = {}


def _pcm_ke_wav(pcm: bytes, rate: int = 24_000) -> bytes:
    import io
    import wave

    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return out.getvalue()


def _elevenlabs(k: dict) -> bytes:
    kunci = (k["emosi"], k["teks"])
    if k.get("tetap") and kunci in _cache_tetap:
        return _cache_tetap[kunci]
    body = {
        "text": display_text(k["teks"]),
        "model_id": settings.elevenlabs_model,
        "voice_settings": GAYA_SUARA.get(k["emosi"], GAYA_SUARA["netral"]),
    }
    if "flash" in settings.elevenlabs_model or "turbo" in settings.elevenlabs_model:
        body["language_code"] = "id"
    wav = _minta_audio(body, settings.tts_timeout)
    if k.get("tetap"):
        _cache_tetap[kunci] = wav
    return wav


def _minta_audio(body: dict, timeout: float, ekor: float = 0.0) -> bytes:
    req = urllib.request.Request(
        ELEVENLABS_URL.format(voice=settings.elevenlabs_voice_id),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json",
                 "Accept": "audio/pcm"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL tetap)
        return _pcm_ke_wav(resp.read() + bytes(int(24_000 * ekor) * 2))


def alirkan_audio(body: dict, timeout: float):
    req = urllib.request.Request(
        ELEVENLABS_URL.format(voice=settings.elevenlabs_voice_id).replace("?", "/stream?"),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json",
                 "Accept": "audio/pcm"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL tetap)
        while potongan := resp.read1(16384):
            yield potongan


def satu_panggilan() -> bool:
    return "v3" in settings.elevenlabs_model


def naskah_ekspresif(kalimat: list[dict]) -> str:
    emosi = [k["emosi"] for k in kalimat]
    teks = [display_text(k["teks"]) for k in kalimat]
    akhir = len(teks) - 1
    if "sedih" in emosi:
        tag = {0: "[softly]", **({2: "[sighs]"} if emosi[2:3] == ["sedih"] else {}), akhir: "[warmly]"}
    elif "senang" in emosi:
        tag = {0: "[laughs]", 1: "[happily]", akhir: "[chuckles]"}
    else:
        tag = {0: "[warmly]", akhir: "[chuckles]"}
    naskah = " ".join(f"{tag[i]} {t}" if i in tag else t for i, t in enumerate(teks))
    return naskah + " [pause]"


def tts_pesan(kalimat: list[dict]) -> bytes:
    body = {"text": naskah_ekspresif(kalimat), "model_id": settings.elevenlabs_model,
            "voice_settings": {"stability": 0.5}, "language_code": "id"}
    return _minta_audio(body, settings.tts_timeout * 3, ekor=0.6)
