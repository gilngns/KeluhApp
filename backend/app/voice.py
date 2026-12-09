from __future__ import annotations

import json
import logging
import re
import urllib.request

from . import distortions as dist
from .config import settings
from .safety import crisis_signal

log = logging.getLogger("echomirror.voice")

HEAVY_NEGATIVE = 35
MAX_SUGGESTIONS = 160
MAX_SUMMARY = 200
MAX_VIEWS = 160

FALLBACK = {
    "empati": {
        "berat": "Kedengarannya ini lagi berat banget buat kamu.",
        "kabar_baik": "Wah, ikut seneng dengernya!",
        "biasa": "Kedengarannya hari kamu cukup panjang.",
    },
    "suggestion": "Coba ambil napas pelan-pelan, terus istirahat sebentar.",
    "saran_belanja": "Tunggu sebentar sebelum belanja, ambil napas dulu.",
}

OPEN = {
    "berat": ("Makasih ya, udah mau cerita ini ke aku.", "Aku dengerin kok, makasih udah mau cerita."),
    "biasa": ("Makasih ya, udah mampir dan cerita.", "Aku dengerin kok, makasih udah cerita."),
}
CLOSE = {
    "berat": ("Nggak harus beres semuanya hari ini. Kalau masih ada yang ganjel, cerita lagi aja, aku dengerin.",
              "Pelan-pelan aja, ya. Kalau masih pengen ngeluarin yang lain, aku di sini buat dengerin."),
    "biasa": ("Kalau ada lagi yang pengen diceritain, aku dengerin.",
              "Kapan pun pengen cerita lagi, aku di sini."),
    "kabar_baik": ("Simpan rasa senangnya, ya. Kapan pun mau cerita lagi, aku dengerin.",),
}
SHARE_JOY = ("Makasih udah bagi kabar ini ke aku.",
               "Momen kayak gini layak kamu nikmati dulu, nggak usah buru-buru mikirin yang berikutnya.")
SUGGESTION_INTRO = "Kalau kamu mau, ada satu hal kecil yang bisa dicoba."
FEELINGS = (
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
TOPIC_WORDS = (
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
OTHER_TOPIC = "Hal kayak gini wajar kalau butuh waktu buat dicerna."
_DENY_RX = {"nggak", "ngga", "enggak", "gak", "ga", "tidak", "bukan"}

_SHOP_RX = re.compile(r"\b(belanja|checkout|check out|keranjang|beli|shopee|tokopedia|lazada|diskon|flash ?sale|"
                      r"paylater|cart)\w*", re.IGNORECASE)


_GOOD_NEWS_RX = re.compile(r"\b(lulus|berhasil|lancar|diterima|menang|juara|lega banget|seneng banget|senang banget|"
                         r"akhirnya (aku|gue|saya) (bisa|dapet|dapat|lulus|selesai))\b", re.IGNORECASE)


def has_shopping_urge(transcript: str) -> bool:
    return bool(_SHOP_RX.search(transcript))


_NOT_YOU_RX = ("kamu", "ilmu", "jamu", "tamu", "temu", "semu", "ramu", "jemu", "nemu")
_YOU_RX = re.compile(r"\b([A-Za-z]{3,})mu\b")


def _swap_you(text: str) -> str:
    return _YOU_RX.sub(lambda m: m.group(0) if m.group(0).lower().endswith(_NOT_YOU_RX) else f"{m.group(1)} kamu", text)


def _tidy(text: str) -> str:
    text = re.sub(r"\[[^\]]*\]", " ", str(text))
    text = re.sub(r"[^\w\s.,!?…~'’\"“”()-]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if text and text[-1] not in ".!?~…":
        text += "."
    return _swap_you(text[:1].upper() + text[1:])


_FIRST_PERSON_RX = re.compile(r"\b(aku|gue|gua|gw|saya)\b", re.IGNORECASE)


def to_you(text: str) -> str:
    return _FIRST_PERSON_RX.sub(lambda m: "Kamu" if m.group(0)[0].isupper() else "kamu", text)


_HOLD_RX = re.compile(r"\b(jangan|tunda|tunggu|nunggu|nanti|tahan|besok|tutup|(n?g|g)a+k? usah)\b", re.IGNORECASE)
_SHOP_URGE_RX = [
    re.compile(r"\b(coba|ayo|yuk|silakan|boleh|langsung|gas|mending)\b[^.!?]{0,30}\b(belanja|beli|(nge-?)?check ?out)",
               re.IGNORECASE),
    re.compile(r"\b(belanja|beli|(nge-?)?check ?out)\w*[^.!?]{0,15}\b(aja|saja|dulu)\b", re.IGNORECASE),
]
_REBUT_RX = re.compile(r"\b(bukan berarti|belum tentu|bukan bukti|(tidak|nggak|gak|ga) berarti|bukan karena)\b",
                      re.IGNORECASE)
_GENERIC_RX = {"aku", "kamu", "gue", "gua", "di", "itu", "ini", "yang", "sama", "dan", "ke", "ya", "sih", "kok", "aja"}


def _token(text: str) -> set[str]:
    return {w for w in re.findall(r"\w+", text.lower()) if w not in _GENERIC_RX}


def _shopping_urge(text: str) -> bool:
    return not _HOLD_RX.search(text) and any(rx.search(text) for rx in _SHOP_URGE_RX)


def _repeats(text: str, heavy: list[str]) -> bool:
    if _REBUT_RX.search(text):
        return False
    words = _token(text)
    return any(len(qt) >= 3 and len(qt & words) / len(qt) >= 0.5 for qt in map(_token, _interpretation(heavy)))


def _interpretation(heavy: list[str]) -> list[str]:
    result = []
    for q in heavy:
        klausa = [k.strip() for k in re.split(r"[,.;!?]|\b(?:tapi|terus|soalnya|karena)\b", q) if k and k.strip()]
        hits = [k for k in klausa if dist.detect(k)]
        result += hits or klausa[-1:]
    return result


def _fields(text, heavy: list[str], cap: int = MAX_SUGGESTIONS) -> str | None:
    if not isinstance(text, str):
        return None
    text = _tidy(text)
    if not 8 <= len(text) <= cap or _shopping_urge(text) or _repeats(text, heavy) \
            or crisis_signal(text):
        return None
    return text


def _first_sentence(text: str) -> str:
    m = re.match(r".+?[.!?](?=\s|$)", text.strip())
    return (m.group(0) if m else text).strip()


def _other_view(result: dict) -> str | None:
    reframe_text = next((f["reframe"] for f in result.get("findings") or [] if f.get("reframe")), "")
    s = _tidy(to_you(_first_sentence(reframe_text))) if reframe_text else ""
    if not re.match(r"(tapi|namun|padahal)\b", s, re.IGNORECASE) and s:
        s = "Tapi " + s[0].lower() + s[1:]
    if s.lower().count("tapi") > 1:
        return None
    return s if 8 <= len(s) <= MAX_VIEWS else None


def _summary_core(result: dict) -> str | None:
    s = to_you(_first_sentence(str(result.get("summary") or "")))
    if not s:
        return None
    s = _tidy("Yang aku tangkap, " + s[0].lower() + s[1:])
    return s if len(s) <= MAX_SUMMARY and not _shopping_urge(s) and not crisis_signal(s) else None


def _mentioned(pattern: str, transcript: str) -> bool:
    for m in re.finditer(rf"\b(?:{pattern})(?:nya|ku|mu)?\b", transcript, re.IGNORECASE):
        before = re.findall(r"\w+", transcript[:m.start()].lower())[-1:]
        if not before or before[0] not in _DENY_RX:
            return True
    return False


def assemble(transcript: str, result: dict) -> list[dict]:
    findings = result.get("findings") or []
    heavy = list(dict.fromkeys([f["quote"] for f in findings if f.get("quote")]
                               + [h["quote"] for h in dist.detect(transcript)]))
    shopping = has_shopping_urge(transcript)
    kind = "kabar_baik" if _GOOD_NEWS_RX.search(transcript) else "biasa"
    if findings or result.get("risk") or float(result.get("text_negativity") or 0) >= HEAVY_NEGATIVE:
        kind = "berat"

    summary = _summary_core(result)
    saran = _fields(_first_sentence(str(result.get("small_step") or "")), heavy)
    if shopping and (not saran or not _HOLD_RX.search(saran)):
        saran = FALLBACK["saran_belanja"]
    saran = saran or FALLBACK["suggestion"]

    pick = len(transcript)
    close_chat = CLOSE[kind][pick % len(CLOSE[kind])]
    if kind == "kabar_baik":
        message = [("senang", FALLBACK["empati"]["kabar_baik"], True)]
        message += [("netral", summary, True)] if summary else []
        message += [("netral", t, False) for t in SHARE_JOY]
    else:
        tone = "sedih" if kind == "berat" else "netral"
        message = [(tone, OPEN[kind][pick % len(OPEN[kind])], False),
                 (tone, summary or FALLBACK["empati"][kind], True)]
        message += [(tone, k, False) for p, k in FEELINGS if _mentioned(p, transcript)][:2]
        message.append(("netral", next((k for p, k in TOPIC_WORDS if _mentioned(p, transcript)), OTHER_TOPIC), False))
        if kind == "berat" and not shopping and (view := _other_view(result)):
            message.append(("netral", view, True))
    message += [("netral", SUGGESTION_INTRO, False), ("hangat", saran, True), ("hangat", close_chat, False)]
    return [{"emotion": e, "text": t, "fixed": (e, t) in FIXED_SENTENCES, "gist": i} for e, t, i in message]


FIXED_SENTENCES: frozenset[tuple[str, str]] = frozenset(
    [("sedih", FALLBACK["empati"]["berat"]), ("senang", FALLBACK["empati"]["kabar_baik"]),
     ("netral", FALLBACK["empati"]["biasa"]), ("hangat", FALLBACK["suggestion"]), ("hangat", FALLBACK["saran_belanja"]),
     ("netral", SUGGESTION_INTRO), ("netral", OTHER_TOPIC)]
    + [(n, k) for j, n in (("berat", "sedih"), ("biasa", "netral")) for k in OPEN[j]]
    + [(n, k) for n in ("sedih", "netral") for _, k in FEELINGS]
    + [("netral", k) for _, k in TOPIC_WORDS] + [("netral", k) for k in SHARE_JOY]
    + [("hangat", k) for v in CLOSE.values() for k in v]
)


def compose(transcript: str, result: dict) -> list[dict] | None:
    return assemble(transcript, result) if transcript.strip() else None


def display_text(text: str) -> str:
    return text.replace("~", "").strip()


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
VOICE_STYLE = {
    "sedih": {"stability": 0.60, "similarity_boost": 0.75, "style": 0.15, "speed": 0.90},
    "netral": {"stability": 0.50, "similarity_boost": 0.75, "style": 0.10, "speed": 1.00},
    "hangat": {"stability": 0.45, "similarity_boost": 0.75, "style": 0.30, "speed": 0.95},
    "senang": {"stability": 0.35, "similarity_boost": 0.75, "style": 0.45, "speed": 1.05},
}
_fixed_cache: dict[tuple[str, str], bytes] = {}


def _pcm_to_wav(pcm: bytes, rate: int = 24_000) -> bytes:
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
    key = (k["emotion"], k["text"])
    if k.get("fixed") and key in _fixed_cache:
        return _fixed_cache[key]
    body = {
        "text": display_text(k["text"]),
        "model_id": settings.elevenlabs_model,
        "voice_settings": VOICE_STYLE.get(k["emotion"], VOICE_STYLE["netral"]),
    }
    if "flash" in settings.elevenlabs_model or "turbo" in settings.elevenlabs_model:
        body["language_code"] = "id"
    wav = _need_audio(body, settings.tts_timeout)
    if k.get("fixed"):
        _fixed_cache[key] = wav
    return wav


def _need_audio(body: dict, timeout: float, tail_len: float = 0.0) -> bytes:
    req = urllib.request.Request(
        ELEVENLABS_URL.format(voice=settings.elevenlabs_voice_id),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json",
                 "Accept": "audio/pcm"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL tetap)
        return _pcm_to_wav(resp.read() + bytes(int(24_000 * tail_len) * 2))


def stream_audio(body: dict, timeout: float):
    req = urllib.request.Request(
        ELEVENLABS_URL.format(voice=settings.elevenlabs_voice_id).replace("?", "/stream?"),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json",
                 "Accept": "audio/pcm"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL tetap)
        while chunks := resp.read1(16384):
            yield chunks


def one_call() -> bool:
    return "v3" in settings.elevenlabs_model


def expressive_script(sentence: list[dict]) -> str:
    emotion = [k["emotion"] for k in sentence]
    text = [display_text(k["text"]) for k in sentence]
    ending = len(text) - 1
    if "sedih" in emotion:
        tag = {0: "[softly]", **({2: "[sighs]"} if emotion[2:3] == ["sedih"] else {}), ending: "[warmly]"}
    elif "senang" in emotion:
        tag = {0: "[laughs]", 1: "[happily]", ending: "[chuckles]"}
    else:
        tag = {0: "[warmly]", ending: "[chuckles]"}
    script = " ".join(f"{tag[i]} {t}" if i in tag else t for i, t in enumerate(text))
    return script + " [pause]"


def tts_message(sentence: list[dict]) -> bytes:
    body = {"text": expressive_script(sentence), "model_id": settings.elevenlabs_model,
            "voice_settings": {"stability": 0.5}, "language_code": "id"}
    return _need_audio(body, settings.tts_timeout * 3, tail_len=0.6)
