"""Pesan untukmu: balasan singkat dari "teman" setelah curhat, dibacakan dengan suara.

Kenapa LLM hanya mengisi DUA kalimat: diuji 1 Des 2026 dengan qwen2.5:3b, pesan 4–5 kalimat yang ditulis bebas
sering ngawur: menyarankan "coba nge-checkout barang itu dulu", ikut membenarkan "dosennya pasti males", atau
"kamu udah putus, itu sudah bagus". Jadi kerangkanya disusun di sini, dan LLM hanya menulis:
  - empati: satu kalimat yang menyebut hal spesifik dari cerita,
  - saran : satu langkah kecil yang bisa dilakukan hari ini.
Sisanya diambil dari bagian yang sudah tervalidasi: sudut pandang lain dari reframe, rem belanja, dan kalimat
pembuka/penutup tetap yang sudah dicoba suaranya. Kedua isian tetap dipagari (belanja, pengulangan pikiran berat,
kata krisis). Bila LLM mati, isian diganti kalimat cadangan, jadi pesan tetap ada.

Layanan suara (ElevenLabs, atau F5-TTS lokal di tts/server.py) membacakan kalimat satu per satu, jadi pesan sudah bisa diputar sebelum
semuanya selesai. Audio hanya ada di RAM sesi dan ikut terhapus saat sesi diakhiri. Bila layanan suara mati, pesan
tampil sebagai teks. Saat ada sinyal krisis, pesan suara tidak dibuat (lihat main._start_voice).
"""
from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
import zlib

from . import distortions as dist
from . import reframe
from .config import settings
from .safety import crisis_signal

log = logging.getLogger("echomirror.voice")

EMOSI = ("sedih", "netral", "hangat", "senang")
JENIS = ("berat", "kabar_baik", "biasa")
MAKS_KARAKTER = 120   # isian LLM (±15 kata); lebih panjang → diganti cadangan
NEGATIF_BERAT = 35    # beban kata ≥ ini, atau ada temuan distorsi → cerita berat (tidak ada suara ceria)

SCHEMA = {
    "type": "object",
    "properties": {
        "jenis": {"type": "string", "enum": list(JENIS)},
        "empati": {"type": "string", "minLength": 8},
        "saran": {"type": "string", "minLength": 8},
    },
    "required": ["jenis", "empati", "saran"],
}

SYSTEM_PROMPT = """Kamu teman perempuan yang tulus dan santai. Temanmu baru saja curhat lewat suara.
Tulis bagian dari balasan pesan suaramu, dalam bahasa lisan sehari-hari ("aku–kamu"), JSON sesuai skema:

- jenis: "berat" (sedih, kecewa, ribut, capek, cemas, marah), "kabar_baik" (berhasil, lega, senang), atau "biasa".
- empati: SATU kalimat pendek (maks 15 kata) yang ikut merasakan hal SPESIFIK dari ceritanya.
  Cerita berat: lembut ("Telat ngumpulin tugas lagi pasti bikin kesel banget"). Kabar baik: ikut senang
  ("Wah, selamat! Akhirnya kamu lulus sidang!").
- saran: SATU langkah kecil (maks 15 kata) yang bisa dilakukan hari ini, dari <langkah_kecil> bila ada.

Aturan:
- JANGAN mengulang atau menyetujui <pikiran_berat>; itu kesimpulan yang terlalu keras.
- Bila <dorongan_belanja> ya, sarannya menunda belanja. JANGAN pernah menyarankan membeli atau checkout.
- Bahasa lisan, bukan tulisan: "pasti capek banget", bukan "aku ikut merasakan perasaan kamu".
- Jangan menebak hal yang tidak diceritakan. Jangan menggurui, jangan mendiagnosis, jangan istilah Inggris.
- Tulis "perasaan kamu", bukan "perasaanmu". Jangan akhiri kalimat dengan "ya" atau "kan"."""

# (curhatan, pikiran berat, langkah kecil, dorongan belanja, jawaban)
FEWSHOT = [
    (
        "Aku telat ngumpulin tugas lagi. Dosennya pasti udah ilfeel sama aku. Aku emang bodoh, nggak bisa ngatur "
        "waktu sama sekali.",
        ["Dosennya pasti udah ilfeel sama aku.", "Aku emang bodoh, nggak bisa ngatur waktu sama sekali."],
        "Kirim pesan singkat ke dosen untuk menjelaskan keterlambatanmu.",
        False,
        {"jenis": "berat", "empati": "Telat ngumpulin tugas lagi pasti bikin kesel banget sama diri sendiri.",
         "saran": "Coba kirim pesan singkat ke dosennya, jelasin dengan jujur."},
    ),
    (
        "Kerjaan numpuk banget, dari pagi nggak berhenti. Capek. Dari tadi buka aplikasi belanja terus, pengen "
        "checkout semua biar seneng.",
        [],
        "Tunda belanja sampai besok dan istirahat sebentar.",
        True,
        {"jenis": "berat", "empati": "Kedengarannya kerjaan lagi numpuk banget, sampai kamu capek.",
         "saran": "Tutup dulu aplikasinya, terus ambil napas pelan-pelan."},
    ),
    (
        "Akhirnya aku lulus sidang tadi siang! Badan capek banget karena seminggu kurang tidur, tapi lega banget.",
        [],
        "Tidur lebih awal malam ini.",
        False,
        {"jenis": "kabar_baik", "empati": "Wah, selamat! Akhirnya kamu lulus sidang!",
         "saran": "Malam ini tidur lebih awal, badan kamu butuh istirahat."},
    ),
]

# Kalimat tetap (sudah dicoba suaranya). Dipilih bergantian berdasarkan isi curhatan agar tidak selalu sama.
PEMBUKA_BERAT = ("Aku ikut sedih dengernya.", "Makasih udah mau cerita.")
PENUTUP = {
    "berat": ("Pelan-pelan aja, aku di sini.", "Kamu nggak sendirian."),
    "kabar_baik": ("Aku ikut seneng dengernya.", "Kamu pantas dapetin itu."),
    "biasa": ("Makasih udah mau cerita.", "Aku di sini kalau kamu mau cerita lagi."),
}
REM_BELANJA = "Keranjangnya bisa nunggu sampai besok kok."
# Mode ekspresif: cerita berat dibedakan lagi berdasarkan perkiraan emosi (app/affect.py), HANYA bila `pasti`.
# Marah tidak ditanggapi dengan suara lirih-sedih (terasa mengasihani), tapi divalidasi dengan tenang.
# Cemas ditanggapi dengan suara hangat yang menenangkan dulu.
BINGKAI_AFEK = {
    "marah": {"pembuka": ("netral", "Wajar kok kalau kamu kesel."), "empati": "netral",
              "penutup": ("hangat", "Tarik napas dulu, aku dengerin kok.")},
    "cemas": {"pembuka": ("hangat", "Tarik napas dulu pelan-pelan."), "empati": "hangat",
              "penutup": ("hangat", "Kamu nggak harus beresin semuanya sekarang.")},
}
CADANGAN = {
    "empati": {
        "berat": "Kedengarannya ini lagi berat banget buat kamu.",
        "kabar_baik": "Wah, ikut seneng dengernya!",
        "biasa": "Kedengarannya hari kamu cukup panjang.",
    },
    "saran": "Coba ambil napas pelan-pelan, terus istirahat sebentar.",
    "saran_belanja": "Tunggu sebentar sebelum belanja, ambil napas dulu.",
}

_BELANJA = re.compile(r"\b(belanja|checkout|check out|keranjang|beli|shopee|tokopedia|lazada|diskon|flash ?sale|"
                      r"paylater|cart)\w*", re.IGNORECASE)


# LLM 3B kadang menilai cerita kabar baik sebagai "biasa" (terukur: "presentasi aku lancar banget!")
_KABAR_BAIK = re.compile(r"\b(lulus|berhasil|lancar|diterima|menang|juara|lega banget|seneng banget|senang banget|"
                         r"akhirnya (aku|gue|saya) (bisa|dapet|dapat|lulus|selesai))\b", re.IGNORECASE)


def ada_dorongan_belanja(transcript: str) -> bool:
    return bool(_BELANJA.search(transcript))


def _user_message(transcript: str, berat: list[str], langkah: str, belanja: bool) -> str:
    # Ringkasan reframe sengaja TIDAK dikirim: isinya sering mengutip pikiran berat ("dosennya pasti males sama
    # kamu") dan LLM lalu menyalinnya.
    pikiran = "\n".join(f"- {q}" for q in berat) or "(tidak ada)"
    return (f"<curhatan>\n{transcript.strip()}\n</curhatan>\n<pikiran_berat>\n{pikiran}\n</pikiran_berat>\n"
            f"<langkah_kecil>{langkah.strip()}</langkah_kecil>\n"
            f"<dorongan_belanja>{'ya' if belanja else 'tidak'}</dorongan_belanja>")


def call_llm(transcript: str, berat: list[str], langkah: str, belanja: bool) -> dict:
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "format": SCHEMA,
        "keep_alive": settings.ollama_keep_alive,
        # num_ctx SAMA dengan panggilan reframe: nilai berbeda membuat Ollama memuat ulang model (beberapa detik)
        "options": {"temperature": 0.2, "seed": 7, "num_predict": 160, "num_ctx": settings.ollama_num_ctx},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            *(m for text, brt, lgk, blj, out in FEWSHOT for m in (
                {"role": "user", "content": _user_message(text, brt, lgk, blj)},
                {"role": "assistant", "content": json.dumps(out, ensure_ascii=False)},
            )),
            {"role": "user", "content": _user_message(transcript, berat, langkah, belanja)},
        ],
    }
    data = reframe._post("/api/chat", payload, settings.ollama_timeout)
    return reframe.parse_json(data.get("message", {}).get("content", ""))


# --------------------------------------------------------------------------------------------- validasi
# Akhiran -mu sering tertelan F5 ("perasaanmu" terdengar "perasaan mau"): "-mu" → " kamu".
# Kata yang memang berakhiran "mu" tidak disentuh.
_BUKAN_MU = ("kamu", "ilmu", "jamu", "tamu", "temu", "semu", "ramu", "jemu", "nemu")
_MU = re.compile(r"\b([A-Za-z]{3,})mu\b")


def _ganti_mu(teks: str) -> str:
    return _MU.sub(lambda m: m.group(0) if m.group(0).lower().endswith(_BUKAN_MU) else f"{m.group(1)} kamu", teks)


def _rapikan(teks: str) -> str:
    teks = re.sub(r"\[[^\]]*\]", " ", str(teks))                 # tag emosi yang ikut tertulis di kalimat
    teks = re.sub(r"[^\w\s.,!?…~'’\"“”()-]", "", teks)            # emoji & simbol aneh (tidak bisa diucapkan)
    teks = re.sub(r"\s+", " ", teks).strip()
    if teks and teks[-1] not in ".!?~…":
        teks += "."
    return _ganti_mu(teks[:1].upper() + teks[1:])


_ORANG_PERTAMA = re.compile(r"\b(aku|gue|gua|gw|saya)\b", re.IGNORECASE)


def ke_kamu(teks: str) -> str:
    """Reframe ditulis dari sisi pengguna ("aku"); teman menyampaikannya dengan "kamu"."""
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
    """Kalimat yang memuat sebagian besar kata dari pikiran berat pengguna = ikut membenarkannya."""
    if _SANGGAH.search(teks):
        return False
    kata = _token(teks)
    return any(len(qt) >= 3 and len(qt & kata) / len(qt) >= 0.5 for qt in map(_token, _tafsiran(berat)))


def _tafsiran(berat: list[str]) -> list[str]:
    """Anak kalimat yang berisi TAFSIRAN, bukan fakta. "Aku telat ngumpulin tugas lagi, dosennya pasti males sama aku"
    → hanya "dosennya pasti males sama aku": empati yang menyebut faktanya ("telat lagi pasti bikin capek") justru
    yang diinginkan. Anak kalimat yang terdeteksi pola distorsi; bila tidak ada, yang terakhir (tafsiran biasanya
    datang setelah kejadian)."""
    hasil = []
    for q in berat:
        klausa = [k.strip() for k in re.split(r"[,.;!?]|\b(?:tapi|terus|soalnya|karena)\b", q) if k and k.strip()]
        kena = [k for k in klausa if dist.detect(k)]
        hasil += kena or klausa[-1:]
    return hasil


def _isian(teks, berat: list[str]) -> str | None:
    """Satu isian LLM yang aman dibacakan, atau None (lalu diganti kalimat cadangan)."""
    if not isinstance(teks, str):
        return None
    teks = _rapikan(teks)
    if not 8 <= len(teks) <= MAKS_KARAKTER or _dorong_belanja(teks) or _mengulang(teks, berat) \
            or crisis_signal(teks):
        return None
    return teks


def _kalimat_pertama(teks: str) -> str:
    m = re.match(r".+?[.!?](?=\s|$)", teks.strip())
    return (m.group(0) if m else teks).strip()


def _sudut_lain(result: dict) -> str | None:
    """Kalimat pertama reframe yang sudah tervalidasi, dari sisi teman ("Tapi telat sekali bukan bukti kamu…")."""
    reframe_text = next((f["reframe"] for f in result.get("findings") or [] if f.get("reframe")), "")
    s = _rapikan(ke_kamu(_kalimat_pertama(reframe_text))) if reframe_text else ""
    if not re.match(r"(tapi|namun|padahal)\b", s, re.IGNORECASE) and s:
        s = "Tapi " + s[0].lower() + s[1:]
    return s if 8 <= len(s) <= 100 else None  # lebih panjang dari ini terdengar seperti ceramah


def _pilih(pilihan: tuple[str, ...], kunci: str) -> str:
    return pilihan[zlib.crc32(kunci.encode()) % len(pilihan)]  # tetap untuk curhatan yang sama (bisa diulang)


def susun(transcript: str, result: dict, llm: dict | None, afek: dict | None = None) -> list[dict]:
    """Kerangka pesan + isian LLM (atau cadangan) -> [{"emosi", "teks"}].
    afek (mode ekspresif saja): perkiraan emosi pengguna; dipakai HANYA bila afek["pasti"]. Tanpa afek = baseline D."""
    afek = afek if afek and afek.get("pasti") else None
    findings = result.get("findings") or []
    berat = list(dict.fromkeys([f["quote"] for f in findings if f.get("quote")]
                               + [h["quote"] for h in dist.detect(transcript)]))
    belanja = ada_dorongan_belanja(transcript)
    llm = llm if isinstance(llm, dict) else {}
    jenis = llm.get("jenis") if llm.get("jenis") in JENIS else "biasa"
    if jenis == "biasa" and (_KABAR_BAIK.search(transcript) or (afek and afek["label"] == "senang")):
        jenis = "kabar_baik"
    if findings or result.get("risk") or float(result.get("text_negativity") or 0) >= NEGATIF_BERAT:
        jenis = "berat"  # ada distorsi/beban kata tinggi: jangan pernah terdengar ceria
    empati = _isian(llm.get("empati"), berat) or CADANGAN["empati"][jenis]
    saran = _isian(llm.get("saran"), berat)
    if belanja and (not saran or not _TAHAN.search(saran)):
        saran = CADANGAN["saran_belanja"]
    saran = saran or CADANGAN["saran"]

    pesan: list[tuple[str, str]] = []
    if jenis == "kabar_baik":
        pesan += [("senang", empati), ("netral", saran), ("hangat", _pilih(PENUTUP["kabar_baik"], transcript))]
    elif jenis == "berat" and afek and afek["label"] in BINGKAI_AFEK and not belanja:
        b = BINGKAI_AFEK[afek["label"]]
        pesan += [b["pembuka"], (b["empati"], empati)]
        if sudut := _sudut_lain(result):
            pesan.append(("netral", sudut))
        pesan += [("netral", saran), b["penutup"]]
    elif jenis == "berat":
        pembuka = "Makasih udah mau cerita." if belanja else _pilih(PEMBUKA_BERAT, transcript)
        pesan += [("netral" if belanja else "sedih", pembuka), ("sedih", empati)]
        if (sudut := _sudut_lain(result)) and not belanja:
            pesan.append(("netral", sudut))
        pesan.append(("netral", saran))
        pesan.append(("hangat", REM_BELANJA if belanja else _pilih(PENUTUP["berat"], transcript)))
    else:
        pesan += [("netral", empati), ("netral", saran), ("hangat", _pilih(PENUTUP["biasa"], transcript))]
    return [{"emosi": e, "teks": t, "tetap": (e, t) in KALIMAT_TETAP} for e, t in pesan]


# Semua kalimat baku yang bisa muncul (dengan emosinya). Disuarakan sekali saat server menyala lalu disimpan di
# memori layanan suara, jadi hanya kalimat yang ditulis dari curhatan yang perlu dibuat saat itu.
KALIMAT_TETAP: frozenset[tuple[str, str]] = frozenset(
    [("sedih", t) for t in PEMBUKA_BERAT] + [("netral", "Makasih udah mau cerita.")]
    + [("sedih", CADANGAN["empati"]["berat"]), ("senang", CADANGAN["empati"]["kabar_baik"]),
       ("netral", CADANGAN["empati"]["biasa"]), ("netral", CADANGAN["saran"]), ("netral", CADANGAN["saran_belanja"])]
    + [("hangat", t) for p in PENUTUP.values() for t in p] + [("hangat", REM_BELANJA)]
    + [b[k] for b in BINGKAI_AFEK.values() for k in ("pembuka", "penutup")]
    + [(b["empati"], CADANGAN["empati"]["berat"]) for b in BINGKAI_AFEK.values()]
)


def compose(transcript: str, result: dict, afek: dict | None = None) -> list[dict] | None:
    """Pesan untukmu dari curhatan + hasil reframe. Bila LLM mati, isiannya kalimat cadangan."""
    if not transcript.strip():
        return None
    findings = result.get("findings") or []
    berat = list(dict.fromkeys([f["quote"] for f in findings if f.get("quote")]
                               + [h["quote"] for h in dist.detect(transcript)]))
    try:
        llm = call_llm(transcript, berat, result.get("small_step") or "", ada_dorongan_belanja(transcript))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError) as exc:
        log.warning("Isian pesan untukmu memakai cadangan (LLM): %s", type(exc).__name__)
        llm = None
    return susun(transcript, result, llm, afek)


def script(kalimat: list[dict]) -> str:
    """[{"emosi","teks"}] -> naskah bertag untuk layanan suara: "[sedih] … [netral] …"."""
    return " ".join(f"[{k['emosi']}] {k['teks']}" for k in kalimat)


def display_text(teks: str) -> str:
    return teks.replace("~", "").strip()


# --------------------------------------------------------------------------------------------- layanan suara
def _tts(path: str, payload: dict | None = None, timeout: float = 5.0) -> bytes:
    req = urllib.request.Request(
        settings.tts_url.rstrip("/") + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL lokal dari config)
        return resp.read()


def _pakai_elevenlabs() -> bool:
    return settings.tts_provider == "elevenlabs"


def tts_local() -> bool:
    """True bila suara dibuat layanan lokal (F5) yang berbagi GPU dengan LLM."""
    return settings.tts_provider == "f5"


def tts_ready() -> bool:
    if settings.tts_provider == "off":
        return False
    if _pakai_elevenlabs():
        return bool(settings.elevenlabs_api_key and settings.elevenlabs_voice_id)
    if not settings.tts_url:
        return False
    try:
        return bool(json.loads(_tts("/health", timeout=2.0)).get("ready"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False


def tts_speak(k: dict) -> bytes:
    """Satu kalimat -> WAV. tetap=True hanya untuk kalimat baku (boleh disimpan di cache layanan suara)."""
    if _pakai_elevenlabs():
        return _elevenlabs(k)
    return _tts("/speak", {"naskah": f"[{k['emosi']}] {k['teks']}", "tetap": bool(k.get("tetap"))},
                timeout=settings.tts_timeout)


def tts_speak_ekspresif(kalimat: list[dict], afek: dict | None) -> bytes:
    """Mode ekspresif: seluruh pesan sekaligus ke pengendali ekspresi (pengelompokan & jeda kontekstual)."""
    if _pakai_elevenlabs():  # pengendali ekspresi hanya ada di layanan lokal: bacakan per kalimat
        return join_wav([_elevenlabs(k) for k in kalimat])
    payload = {"kalimat": [{"emosi": k["emosi"], "teks": k["teks"], "tetap": bool(k.get("tetap"))} for k in kalimat],
               "afek": {"label": afek["label"], "pasti": afek["pasti"]} if afek else None}
    return _tts("/speak_ekspresif", payload, timeout=settings.tts_timeout * max(1, len(kalimat)))


def warm_fixed(wait_seconds: float = 600) -> int:
    """Suarakan semua kalimat baku sekali (dipanggil di latar saat server menyala). Kembalikan jumlahnya."""
    import time

    if not tts_local():  # ElevenLabs: kalimat baku disuarakan saat pertama dipakai lalu disimpan (hemat kredit)
        return 0
    t0 = time.time()
    while not tts_ready():
        if time.time() - t0 > wait_seconds:
            return 0
        time.sleep(3)
    reframe.unload()  # VRAM untuk F5 (lihat main._prepare_voice)
    n = 0
    for emosi, teks in sorted(KALIMAT_TETAP):
        try:
            tts_speak({"emosi": emosi, "teks": teks, "tetap": True})
            n += 1
        except (urllib.error.URLError, TimeoutError, OSError):
            return n
    return n


def join_wav(parts: list[bytes]) -> bytes:
    """Gabungkan WAV PCM sejenis (mono 24 kHz 16-bit dari layanan suara) menjadi satu file."""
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


# --------------------------------------------------------------------------------------------- ElevenLabs
ELEVENLABS_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"
# Tag emosi naskah -> pengaturan suara. stability rendah = lebih ekspresif; speed 0,7–1,2.
GAYA_SUARA = {
    "sedih": {"stability": 0.60, "similarity_boost": 0.75, "style": 0.15, "speed": 0.90},
    "netral": {"stability": 0.50, "similarity_boost": 0.75, "style": 0.10, "speed": 1.00},
    "hangat": {"stability": 0.45, "similarity_boost": 0.75, "style": 0.30, "speed": 0.95},
    "senang": {"stability": 0.35, "similarity_boost": 0.75, "style": 0.45, "speed": 1.05},
}
_cache_tetap: dict[tuple[str, str], bytes] = {}  # hanya kalimat baku, bukan isi curhatan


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
    """Satu kalimat -> WAV mono 24 kHz 16-bit (format sama dengan layanan lokal, jadi join_wav tetap jalan).

    Yang dikirim hanya teks balasan AI, bukan suara atau transkrip pengguna. Teks tidak dicatat di log."""
    kunci = (k["emosi"], k["teks"])
    if k.get("tetap") and kunci in _cache_tetap:
        return _cache_tetap[kunci]
    body = {
        "text": display_text(k["teks"]),
        "model_id": settings.elevenlabs_model,
        "voice_settings": GAYA_SUARA.get(k["emosi"], GAYA_SUARA["netral"]),
    }
    if "flash" in settings.elevenlabs_model or "turbo" in settings.elevenlabs_model:
        body["language_code"] = "id"  # hanya didukung model Flash/Turbo
    req = urllib.request.Request(
        ELEVENLABS_URL.format(voice=settings.elevenlabs_voice_id),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json",
                 "Accept": "audio/pcm"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=min(settings.tts_timeout, 30)) as resp:  # noqa: S310 (URL tetap)
        wav = _pcm_ke_wav(resp.read())
    if k.get("tetap"):
        _cache_tetap[kunci] = wav
    return wav
