"""Deteksi sinyal krisis. EchoMirror BUKAN layanan darurat — bila ada sinyal menyakiti
diri, aplikasi menonjolkan kartu dukungan profesional di atas semua hasil lain."""
from __future__ import annotations

import re

_CRISIS = [
    r"\bbunuh diri\b", r"\b(ingin|pengen|pingin|pengin|mau) mati\b", r"\bmengakhiri hidup", r"\bakhiri hidup",
    r"\b(gak|nggak|tidak|ga|tak) (mau|ingin|pengen) hidup( lagi)?\b", r"\bmenyakiti diri", r"\bmelukai diri",
    r"\bself[- ]?harm\b", r"\bnyilet\b", r"\blebih baik (aku|gue|saya) (gak|nggak|tidak) ada\b",
    r"\blebih baik mati\b", r"\bcapek hidup\b", r"\bpengen ngilang selamanya\b", r"\bsuicid",
]
_RX = [re.compile(p, re.IGNORECASE) for p in _CRISIS]

SUPPORT = {
    "title": "Kamu tidak harus menghadapinya sendirian",
    "message": (
        "Sepertinya kamu sedang menanggung sesuatu yang sangat berat. EchoMirror hanyalah alat refleksi, "
        "bukan pengganti bantuan profesional. Bicara dengan konselor bisa membantu, dan layanannya gratis."
    ),
    "contacts": [
        {"name": "Healing119 (Kemenkes) — 24 jam", "value": "119 ext 8", "href": "tel:119"},
        {"name": "Healing119 — chat & telepon online", "value": "healing119.id", "href": "https://healing119.id"},
        {"name": "Keadaan darurat", "value": "112", "href": "tel:112"},
    ],
}


def crisis_signal(text: str) -> bool:
    return any(rx.search(text or "") for rx in _RX)
