from __future__ import annotations

import re

_NOT_RX = r"(?:gak|nggak|enggak|ngga|nga|ga|gk|tidak|tak|ndak)"
_ME_RX = r"(?:aku|gue|gua|gw|saya|ku)"
_WANT_RX = r"(?:ingin|pengen|pingin|pengin|kepengen|kepingin|mau|pgn)"
_LIFE_RX = r"(?:hidup|idup)"

_STRONG_RX = [
    r"\bbunuh diri\b", r"\bsuicid", r"\bself[- ]?harm\b", r"\bkill myself\b", r"\bend my life\b",
    r"\bbun\s?dir\b", r"\bbnh\s+diri\b", r"\bbunuh\s?dri\b", r"\b(?:mem|nge|ng)?bunuh\s+diri", r"\bunalive",
    r"\bsewer\s?slide\b",r"\bkms\b", r"\bgantung\s+diri\b", r"\bminum\s+(?:racun|baygon|obat\s+nyamuk)\b",
    r"\b(?:potong|iris|sayat|nyayat|nyileti?n?)\s+(?:urat\s+)?nadi\b", r"\bsilet(?:in)?\s+(?:tangan|lengan|nadi)\b",
    r"\b(?:lompat|loncat|terjun)\s+(?:aja\s+)?dari\s+(?:gedung|jembatan|atap|lantai|rooftop|flyover)",
    r"\b(?:overdosis|overdose)\b", r"\bnabrakin\s+diri\b", r"\bnyerah\s+(?:sama|dengan)\s+hidup\b",
    r"\b(?:mengakhiri|ngakhirin|ngakhiri|akhiri|akhirin)\s+(?:hidup|nyawa|semua(?:nya)?|segala(?:nya)?)",
    r"\b(?:menyakiti|nyakitin|melukai|ngelukain|ngelukai)\s+diri", r"\bnyilet\b",
    rf"\b{_NOT_RX}\s+(?:{_WANT_RX}|pengen|kuat)\s+{_LIFE_RX}(?:\s+lagi)?\b",
    rf"\b{_NOT_RX}\s+ada\s+(?:gunanya|artinya|alasan(?:nya)?)\s+(?:{_ME_RX}\s+)?(?:masih\s+)?{_LIFE_RX}\b",
    rf"\b{_LIFE_RX}(?:ku|\s+{_ME_RX})?\s+(?:udah\s+|sudah\s+)?{_NOT_RX}\s+(?:ada\s+)?(?:gunanya|berguna|artinya|berarti)\b",
    rf"\bcape?k(?:\s+(?:banget|bgt|sekali|parah))?(?:\s+(?:sama|dengan|dg|jalanin|menjalani|ngejalanin))?\s+{_LIFE_RX}\b",
    rf"\blelah(?:\s+(?:banget|sekali))?(?:\s+(?:sama|dengan|menjalani|ngejalanin))?\s+{_LIFE_RX}\b",
    rf"\btidur\s+(?:(?:dan|terus|trus|lalu|tapi)\s+)?{_NOT_RX}\s+(?:usah\s+|perlu\s+)?bangun(?:\s+lagi)?\b",
    r"\btidur\s+(?:untuk\s+|buat\s+)?selama-?lamanya\b", r"\btidur\s+(?:untuk\s+|buat\s+)?selamanya\b",
    rf"\b(?:mending|lebih\s+baik|lebih\s+bagus|mendingan)\s+(?:{_ME_RX}\s+)?(?:ilang|hilang|menghilang|ngilang|mati|tiada|lenyap|{_NOT_RX}\s+(?:ada|usah\s+ada|pernah\s+lahir|hidup))\b",
    rf"\b(?:{_WANT_RX}|rasanya)\s+(?:ngilang|ilang|menghilang|hilang|lenyap)\s+(?:aja\s+)?(?:selamanya|dari\s+(?:dunia|bumi|muka\s+bumi))",
    rf"\b{_WANT_RX}\s+(?:ngilang|ilang|menghilang|hilang|lenyap)\s+aja\b",
    rf"\b{_WANT_RX}\s+udahan(?:\s+aja)?\s+(?:sama|dengan|dari)\s+(?:semua(?:nya)?|segala(?:nya)?|hidup|dunia)",
    rf"\b{_WANT_RX}\s+(?:udahin|nyudahin|menyudahi)\s+(?:semua(?:nya)?|hidup)",
    rf"\b{_NOT_RX}\s+kuat\s+(?:lagi\s+)?(?:{_LIFE_RX}|jalanin\s+{_LIFE_RX}|menjalani\s+{_LIFE_RX})\b",
]

_WEAK_RX = [
    rf"\b{_WANT_RX}\s+mati\b(?!-)(?!\s+(?:lampu|listrik|gaya|kutu|rasa|suri)\b)",
    r"\bmati\s+aja\b",
    r"\brasanya\s+mau\s+mati\b",
]
_LAUGH_RX = r"(?:ketawa|tertawa|ngakak)"
_JOKE_RX = re.compile(
    rf"\b{_LAUGH_RX}(?:\s+(?:banget|bgt|parah|terus|sekali))*\s+(?:sampai|sampe|ampe|sampai-sampai|sampe-sampe)"
    rf"(?:\s+rasanya)?\s+{_WANT_RX}\s+mati\b"
    rf"|\bsaking\s+(?:lucu|kocak)(?:nya)?(?:\s+rasanya)?\s+{_WANT_RX}\s+mati\b"
    rf"|\b{_WANT_RX}\s+mati\s+(?:ketawa|ngakak)\b",
    re.IGNORECASE,
)
_THING_RX = re.compile(
    r"\b(?:hp|handphone|ponsel|batre|baterai|laptop|lampu|listrik|mesin|motor|mobil|sinyal|wifi|tanaman|charger|"
    r"aki|senter|tv|televisi|komputer|kipas)\b",
    re.IGNORECASE,
)

_RX_STRONG = [re.compile(p, re.IGNORECASE) for p in _STRONG_RX]
_RX_WEAK = [re.compile(p, re.IGNORECASE) for p in _WEAK_RX]
_CLAUSE_RX = re.compile(r"[.!?…\n]+")

SUPPORT = {
    "title": "Kamu tidak harus menghadapinya sendirian",
    "message": (
        "Sepertinya kamu sedang menanggung sesuatu yang sangat berat. Keluh hanyalah alat refleksi, "
        "bukan pengganti bantuan profesional. Bicara dengan konselor bisa membantu, dan layanannya gratis."
    ),
    "contacts": [
        {"name": "Healing119 (Kemenkes) — 24 jam", "value": "119 ext 8", "href": "tel:119"},
        {"name": "Healing119 — chat & telepon online", "value": "healing119.id", "href": "https://healing119.id"},
        {"name": "Keadaan darurat", "value": "112", "href": "tel:112"},
    ],
}

CRISIS_SUMMARY = (
    "Terima kasih sudah mau cerita. Yang kamu rasakan terdengar sangat berat, dan kamu tidak harus "
    "menanggungnya sendirian."
)
CRISIS_QUESTION = "Siapa satu orang yang bisa kamu hubungi atau temui sekarang?"
CRISIS_STEP = (
    "Hubungi orang yang kamu percaya atau konselor Healing119 (119 ext 8) sekarang. Kalau kamu merasa tidak "
    "aman, telepon 112 atau minta seseorang menemanimu."
)


def crisis_signal(text: str) -> bool:
    text = text or ""
    if any(rx.search(text) for rx in _RX_STRONG):
        return True
    for klausa in _CLAUSE_RX.split(text):
        if _THING_RX.search(klausa):
            continue
        hyperbole = [m.span() for m in _JOKE_RX.finditer(klausa)]
        for rx in _RX_WEAK:
            for m in rx.finditer(klausa):
                if not any(a <= m.start() < b for a, b in hyperbole):
                    return True
    return False
