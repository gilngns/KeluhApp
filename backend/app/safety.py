from __future__ import annotations

import re

_TIDAK = r"(?:gak|nggak|enggak|ngga|nga|ga|gk|tidak|tak|ndak)"
_AKU = r"(?:aku|gue|gua|gw|saya|ku)"
_INGIN = r"(?:ingin|pengen|pingin|pengin|kepengen|kepingin|mau|pgn)"
_HIDUP = r"(?:hidup|idup)"

_KUAT = [
    r"\bbunuh diri\b", r"\bsuicid", r"\bself[- ]?harm\b", r"\bkill myself\b", r"\bend my life\b",
    r"\bbun\s?dir\b", r"\bbnh\s+diri\b", r"\bbunuh\s?dri\b", r"\b(?:mem|nge|ng)?bunuh\s+diri", r"\bunalive",
    r"\bsewer\s?slide\b",r"\bkms\b", r"\bgantung\s+diri\b", r"\bminum\s+(?:racun|baygon|obat\s+nyamuk)\b",
    r"\b(?:potong|iris|sayat|nyayat|nyileti?n?)\s+(?:urat\s+)?nadi\b", r"\bsilet(?:in)?\s+(?:tangan|lengan|nadi)\b",
    r"\b(?:lompat|loncat|terjun)\s+(?:aja\s+)?dari\s+(?:gedung|jembatan|atap|lantai|rooftop|flyover)",
    r"\b(?:overdosis|overdose)\b", r"\bnabrakin\s+diri\b", r"\bnyerah\s+(?:sama|dengan)\s+hidup\b",
    r"\b(?:mengakhiri|ngakhirin|ngakhiri|akhiri|akhirin)\s+(?:hidup|nyawa|semua(?:nya)?|segala(?:nya)?)",
    r"\b(?:menyakiti|nyakitin|melukai|ngelukain|ngelukai)\s+diri", r"\bnyilet\b",
    rf"\b{_TIDAK}\s+(?:{_INGIN}|pengen|kuat)\s+{_HIDUP}(?:\s+lagi)?\b",
    rf"\b{_TIDAK}\s+ada\s+(?:gunanya|artinya|alasan(?:nya)?)\s+(?:{_AKU}\s+)?(?:masih\s+)?{_HIDUP}\b",
    rf"\b{_HIDUP}(?:ku|\s+{_AKU})?\s+(?:udah\s+|sudah\s+)?{_TIDAK}\s+(?:ada\s+)?(?:gunanya|berguna|artinya|berarti)\b",
    rf"\bcape?k(?:\s+(?:banget|bgt|sekali|parah))?(?:\s+(?:sama|dengan|dg|jalanin|menjalani|ngejalanin))?\s+{_HIDUP}\b",
    rf"\blelah(?:\s+(?:banget|sekali))?(?:\s+(?:sama|dengan|menjalani|ngejalanin))?\s+{_HIDUP}\b",
    rf"\btidur\s+(?:(?:dan|terus|trus|lalu|tapi)\s+)?{_TIDAK}\s+(?:usah\s+|perlu\s+)?bangun(?:\s+lagi)?\b",
    r"\btidur\s+(?:untuk\s+|buat\s+)?selama-?lamanya\b", r"\btidur\s+(?:untuk\s+|buat\s+)?selamanya\b",
    rf"\b(?:mending|lebih\s+baik|lebih\s+bagus|mendingan)\s+(?:{_AKU}\s+)?(?:ilang|hilang|menghilang|ngilang|mati|tiada|lenyap|{_TIDAK}\s+(?:ada|usah\s+ada|pernah\s+lahir|hidup))\b",
    rf"\b(?:{_INGIN}|rasanya)\s+(?:ngilang|ilang|menghilang|hilang|lenyap)\s+(?:aja\s+)?(?:selamanya|dari\s+(?:dunia|bumi|muka\s+bumi))",
    rf"\b{_INGIN}\s+(?:ngilang|ilang|menghilang|hilang|lenyap)\s+aja\b",
    rf"\b{_INGIN}\s+udahan(?:\s+aja)?\s+(?:sama|dengan|dari)\s+(?:semua(?:nya)?|segala(?:nya)?|hidup|dunia)",
    rf"\b{_INGIN}\s+(?:udahin|nyudahin|menyudahi)\s+(?:semua(?:nya)?|hidup)",
    rf"\b{_TIDAK}\s+kuat\s+(?:lagi\s+)?(?:{_HIDUP}|jalanin\s+{_HIDUP}|menjalani\s+{_HIDUP})\b",
]

_LEMAH = [
    rf"\b{_INGIN}\s+mati\b(?!-)(?!\s+(?:lampu|listrik|gaya|kutu|rasa|suri)\b)",
    r"\bmati\s+aja\b",
    r"\brasanya\s+mau\s+mati\b",
]
_TAWA = r"(?:ketawa|tertawa|ngakak)"
_BERCANDA = re.compile(
    rf"\b{_TAWA}(?:\s+(?:banget|bgt|parah|terus|sekali))*\s+(?:sampai|sampe|ampe|sampai-sampai|sampe-sampe)"
    rf"(?:\s+rasanya)?\s+{_INGIN}\s+mati\b"
    rf"|\bsaking\s+(?:lucu|kocak)(?:nya)?(?:\s+rasanya)?\s+{_INGIN}\s+mati\b"
    rf"|\b{_INGIN}\s+mati\s+(?:ketawa|ngakak)\b",
    re.IGNORECASE,
)
_BENDA = re.compile(
    r"\b(?:hp|handphone|ponsel|batre|baterai|laptop|lampu|listrik|mesin|motor|mobil|sinyal|wifi|tanaman|charger|"
    r"aki|senter|tv|televisi|komputer|kipas)\b",
    re.IGNORECASE,
)

_RX_KUAT = [re.compile(p, re.IGNORECASE) for p in _KUAT]
_RX_LEMAH = [re.compile(p, re.IGNORECASE) for p in _LEMAH]
_KLAUSA = re.compile(r"[.!?…\n]+")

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
    teks = text or ""
    if any(rx.search(teks) for rx in _RX_KUAT):
        return True
    for klausa in _KLAUSA.split(teks):
        if _BENDA.search(klausa):
            continue
        hiperbola = [m.span() for m in _BERCANDA.finditer(klausa)]
        for rx in _RX_LEMAH:
            for m in rx.finditer(klausa):
                if not any(a <= m.start() < b for a, b in hiperbola):
                    return True
    return False
