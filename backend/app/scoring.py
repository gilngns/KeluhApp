"""Membandingkan tekanan nada suara vs beban isi kata-kata ("cermin"), menggabungkan keduanya
menjadi Skor Stres Akhir, dan menyusun Stress-Spend Shield (rem jeda belanja impulsif)."""
from __future__ import annotations

# Isi kata jauh lebih berbobot: pada suara Indonesia model emosi hanya sedikit di atas tebakan acak
# (lihat docs/RISET.md). Proposal awal memakai 0,40/0,60.
VOICE_WEIGHT = 0.20
TEXT_WEIGHT = 0.80

SHIELD_PAUSE_MINUTES = {"tinggi": 10, "sedang": 5, "rendah": 0}
SHIELD_QUESTIONS = (
    "Ini kebutuhan, atau cara cepat supaya perasaanku membaik?",
    "Kalau kutunda sampai besok, apakah aku masih mau membelinya?",
    "Uang ini sebenarnya sudah kurencanakan untuk apa?",
)
SHIELD_DEFAULT_ALTERNATIVE = (
    "Sebelum membuka aplikasi belanja, minum segelas air dan jalan kaki sebentar 10 menit. "
    "Kalau keinginannya masih ada setelah itu, catat dulu dan putuskan besok."
)


def final_score(vocal_stress: float, text_negativity: float) -> float:
    return VOICE_WEIGHT * vocal_stress + TEXT_WEIGHT * text_negativity


def spend_shield(final: float, llm_part: dict | None = None) -> dict:
    """Rem jeda belanja. Aktif bila Skor Stres Akhir sedang/tinggi. Tidak meminta data keuangan apa pun."""
    lvl = level(final)
    part = llm_part if isinstance(llm_part, dict) else {}
    trigger = str(part.get("trigger") or "").strip()[:240]
    alternative = str(part.get("alternative") or "").strip()[:300] or SHIELD_DEFAULT_ALTERNATIVE
    return {
        "level": lvl,
        "active": lvl != "rendah",
        "pause_minutes": SHIELD_PAUSE_MINUTES[lvl],
        "trigger": trigger,
        "alternative": alternative,
        "questions": list(SHIELD_QUESTIONS),
    }


def level(score: float) -> str:
    if score >= 67:
        return "tinggi"
    if score >= 40:
        return "sedang"
    return "rendah"


def text_mirror(text_negativity: float, spend: dict | None = None) -> dict:
    """Curhat lewat tulisan: tidak ada suara untuk dibandingkan, skor akhir = beban kata."""
    lvl = level(text_negativity)
    return {
        "vocal": None, "text": round(text_negativity, 1), "gap": None, "kind": "text_only",
        "vocal_level": None, "text_level": lvl,
        "insight": "Kali ini kamu bercerita lewat tulisan, jadi skornya hanya dari isi kata-katamu.",
        "final": round(text_negativity, 1), "final_level": lvl, "weights": {"voice": 0.0, "text": 1.0},
        "shield": spend_shield(text_negativity, spend),
    }


def mirror(vocal_stress: float, text_negativity: float, spend: dict | None = None) -> dict:
    gap = vocal_stress - text_negativity
    final = final_score(vocal_stress, text_negativity)
    if gap >= 20:
        kind = "voice_higher"
        insight = ("Kata-katamu terdengar cukup tenang, tetapi nada suaramu menyimpan ketegangan yang lebih besar. "
                   "Mungkin ada perasaan yang belum sempat kamu ucapkan — tidak apa-apa untuk mengakuinya.")
    elif gap <= -20:
        kind = "words_higher"
        insight = ("Isi ceritamu berat, namun suaramu relatif stabil. Bisa jadi kamu sedang berusaha memproses "
                   "semuanya dengan tenang — atau sudah terbiasa menahan diri. Coba perhatikan mana yang lebih benar.")
    elif vocal_stress >= 60 and text_negativity >= 60:
        kind = "aligned_high"
        insight = ("Suara dan kata-katamu sama-sama menunjukkan tekanan yang tinggi. Hari ini tampaknya berat; "
                   "pelan-pelan saja, satu langkah kecil sudah cukup.")
    elif vocal_stress < 40 and text_negativity < 40:
        kind = "aligned_low"
        insight = "Suara dan kata-katamu sama-sama terdengar cukup tenang. Bagus untuk mengenali apa yang membuatmu stabil hari ini."
    else:
        kind = "aligned"
        insight = "Nada suara dan isi ceritamu cukup selaras — kamu tampaknya cukup jujur pada perasaanmu sendiri."
    return {
        "vocal": round(vocal_stress, 1),
        "text": round(text_negativity, 1),
        "gap": round(gap, 1),
        "kind": kind,
        "vocal_level": level(vocal_stress),
        "text_level": level(text_negativity),
        "insight": insight,
        "final": round(final, 1),
        "final_level": level(final),
        "weights": {"voice": VOICE_WEIGHT, "text": TEXT_WEIGHT},
        "shield": spend_shield(final, spend),
    }
