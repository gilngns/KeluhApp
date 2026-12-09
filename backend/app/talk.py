from __future__ import annotations

import logging
import re

import numpy as np

from . import llm, reframe, voice
from .config import settings
from .safety import crisis_signal
from .transcribe import Transcriber, with_cloud, transcriber

log = logging.getLogger("echomirror.talk")

quick_transcriber = (transcriber if settings.whisper_quick_model == settings.whisper_model and settings.whisper_quick_device == "cpu"
            else with_cloud(Transcriber(settings.whisper_quick_model, settings.whisper_quick_device,
                                         settings.whisper_quick_cpu_model)))

RECORDED = ("sapa", "panggil", "izin")
SILENCE_DRAFT = 0.45
MAX_CHAT_SECONDS = 360

DIRECT: dict[str, tuple[tuple[str, str], ...]] = {
    "sapa": (("hai", "Hai! Aku Nuvo. Mau cerita apa hari ini?"), ("hai-lagi", "Hai! Iya, aku di sini.")),
    "panggil": (("panggil", "Iya, aku di sini. Kenapa?"), ("hai-lagi", "Hai! Iya, aku di sini.")),
    "kabar": (("kabar", "Aku baik, makasih udah nanya. Kamu sendiri gimana?"),),
    "izin": (("boleh", "Oh iya, boleh. Cerita aja, aku dengerin."),),
    "dengar": (("dengerin", "Iya, aku dengerin kok. Lanjut aja."),),
    "siapa": (("siapa", "Aku Nuvo, teman yang siap dengerin cerita kamu."),),
    "makasih": (("makasih", "Sama-sama. Aku senang kamu mau cerita."),),
    "selesai": (("selesai", "Syukurlah. Sebentar ya, aku rangkum ceritamu."),),
}

ACKS = ("Oh, gitu ya.", "Hmm, aku nyimak.", "Oke, aku paham.")
FOLLOWUPS = ("Terus, gimana ceritanya?", "Yang paling berat dari itu apa?", "Waktu itu kamu ngerasa gimana?",
         "Apa yang paling kamu pikirin sekarang?", "Menurut kamu, kenapa itu kena banget?",
         "Masih ada yang mau kamu ceritain?")

_NAME_RX = r"\bn[uo]+[fvpb]+[ou]+\b"
_RULES = (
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
    ("panggil", re.compile(_NAME_RX + r"|\bada orang\b|\b(kamu )?(masih )?(di ?situ|di ?sana) (nggak|gak|ga|kan)\b", re.I), 5),
    ("makasih", re.compile(r"\b(makasih|terima kasih|thank)", re.I), 4),
)
_REFUSE = re.compile(r"\b(nggak|gak|ga|enggak|tidak|jangan|malas|males|belum)\s+(mau|pengen|ingin|bisa|boleh|usah|lega|puas|udahan|stop)\b",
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
{greeting}
Contoh nada (tiru santainya, jangan disalin):
{example}"""
_SLANG = re.compile(r"\b(gue|gua|gw|gwe|lu|lo|elu|elo)\b", re.I)
STYLE = {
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
MAX_HISTORY = 8
MAX_CHARS = 100


def _prompt(utterance: str, history: list[tuple[str, str]]) -> str:
    greeting, example = STYLE[any(_SLANG.search(u) for u in (utterance, *(u for u, _ in history)))]
    return SYSTEM.format(greeting=greeting, example="\n".join(f'Dia: "{u}" -> Kamu: "{a}"' for u, a in example))


def greet_recall(summary: str, when: str) -> str:
    content = " ".join(summary.split()).rstrip(".!?… ")
    if re.match(r"(?i)kamu\b", content):
        content = "kamu" + content[4:]
    else:
        content = "kamu cerita: " + content[:1].lower() + content[1:]
    return f"Hai, ketemu lagi! {when.capitalize()} {content}. Sekarang gimana rasanya?"


def trailing_silence(y: np.ndarray) -> float:
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    part = get_speech_timestamps(y, VadOptions(min_silence_duration_ms=200, speech_pad_ms=60))
    return round((len(y) - part[-1]["end"]) / settings.sample_rate, 2) if part else 0.0


def intent(utterance: str) -> str | None:
    words = len(utterance.split())
    for kind, pattern, cap in _RULES:
        if words <= cap and pattern.search(utterance) and not (kind in ("izin", "selesai") and _REFUSE.search(utterance)):
            return kind
    return None


def _truncate(text: str) -> str:
    result = ""
    for sentence in re.findall(r"[^.!?…]+[.!?…]*", text):
        if result and len(result) + len(sentence) > MAX_CHARS:
            break
        result += sentence
    return result.strip()


def clean(text: str | None) -> str | None:
    if not text:
        return None
    text = re.sub(r"^\W*nuvo\s*:", "", " ".join(str(text).split()), flags=re.I).strip().strip('"“”')
    text = _truncate(text)
    if not any(c.isalpha() for c in text):
        return None
    text = voice._tidy(text)
    if len(text) > MAX_CHARS + 80 or crisis_signal(text) or voice._shopping_urge(text):
        return None
    return text


def reply(utterance: str, history: list[tuple[str, str]]) -> str | None:
    message = [{"role": "system", "content": _prompt(utterance, history)}]
    for u, a in history[-MAX_HISTORY:]:
        message += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    message.append({"role": "user", "content": utterance[:800]})
    try:
        text = llm.chat(message, local_model=settings.chat_model, temperature=0.8, max_tokens=150,
                         local_timeout=settings.reply_timeout, top_p=0.9, repeat_penalty=1.15, num_ctx=2048)
        return clean(text)
    except Exception as exc:  # noqa: BLE001 - pakai kalimat cadangan; isi obrolan tidak dicatat
        log.warning("Jawaban tanpa model obrolan: %s", type(exc).__name__)
        return None


def warmup() -> None:
    if llm.cloud_active():
        return
    try:
        reframe._post("/api/generate", {"model": settings.chat_model, "prompt": "", "keep_alive": settings.ollama_keep_alive,
                                        "options": {"num_ctx": 2048}}, 120)
    except Exception as exc:  # noqa: BLE001
        log.warning("Warmup model obrolan gagal: %s", type(exc).__name__)


_MOOD = (
    ("[softly]", re.compile(r"\b(sedih|nangis|kecewa|nyesek|capek|cape|lelah|kesal|kesel|marah|sebel|takut|cemas|khawatir|"
                            r"bingung|pusing|sendirian|kesepian|gagal|bego|bodoh|payah|dimarah\w*|putus|meninggal|mati|"
                            r"susah|berat|utang|hutang)\w{0,3}\b", re.I)),
    ("[happily]", re.compile(r"\b(senang|seneng|bahagia|lulus|diterima|keterima|menang|juara|berhasil|lancar|selamat ya|asyik|"
                             r"asik|seru)\w{0,3}\b", re.I)),
)


def script(text: str, utterance: str = "") -> str:
    tag = next((t for t, pattern in _MOOD if pattern.search(f"{utterance} {text}")), "[warmly]")
    return f"{tag} {voice.display_text(text)} [pause]"


def _trim_tail(chunks, rate: int = 24_000, leftover: float = 0.35):
    block = rate // 50 * 2
    pending, held = b"", bytearray()
    for d in chunks:
        pending += d
        whole = len(pending) // block * block
        if not whole:
            continue
        y = np.frombuffer(pending[:whole], dtype=np.int16).reshape(-1, block // 2)
        out_bytes = bytearray()
        for i, loud in enumerate((np.abs(y.astype(np.int32)) > 500).any(axis=1)):
            held += pending[i * block:(i + 1) * block]
            if loud:
                out_bytes += held
                held.clear()
        pending = pending[whole:]
        if out_bytes:
            yield bytes(out_bytes)
    tail_len = int(rate * leftover) * 2
    yield bytes(held + pending[: len(pending) // 2 * 2])[:tail_len].ljust(tail_len, b"\0")


def speak(text: str, utterance: str = ""):
    model = settings.reply_tts_model
    if "v3" in model:
        body = {"text": script(text, utterance), "model_id": model, "language_code": "id", "voice_settings": {"stability": 0.5}}
    else:
        body = {"text": voice.display_text(text), "model_id": model, "language_code": "id",
                "voice_settings": {"stability": 0.35, "similarity_boost": 0.75, "style": 0.35, "speed": 1.03}}
    started = False
    try:
        for d in _trim_tail(voice.stream_audio(body, settings.tts_timeout)):
            if not started and not d.strip(b"\0"):
                return
            started = True
            yield d
    except Exception as exc:  # noqa: BLE001
        log.warning("Suara jawaban gagal: %s %s", type(exc).__name__, getattr(exc, "code", ""))


def all_recordings() -> list[tuple[str, str]]:
    result = {name: text for choices in DIRECT.values() for name, text in choices}
    result.update(_numbered("r-biasa", ACKS))
    result.update(_numbered("t-umum", FOLLOWUPS))
    return list(result.items())


def _numbered(prefix: str, sentence: tuple[str, ...]) -> list[tuple[str, str]]:
    return [(f"{prefix}-{i}", t) for i, t in enumerate(sentence, 1)]


def _least_used(choices: list[tuple[str, str]], usage: dict) -> tuple[str, str]:
    return min(choices, key=lambda p: usage.get(p[0], 0))


def canned(kind: str | None, usage: dict) -> tuple[list[str], str]:
    if kind in DIRECT:
        chunks = [_least_used(list(DIRECT[kind]), usage)]
    else:
        chunks = [_least_used(_numbered("r-biasa", ACKS), usage),
                    _least_used(_numbered("t-umum", FOLLOWUPS), usage)]
    for name, _ in chunks:
        usage[name] = usage.get(name, 0) + 1
    return [n for n, _ in chunks], " ".join(t for _, t in chunks)
