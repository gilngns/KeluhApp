"""Membandingkan tekanan nada suara vs beban isi kata-kata ("cermin")."""
from __future__ import annotations


def level(score: float) -> str:
    if score >= 67:
        return "tinggi"
    if score >= 40:
        return "sedang"
    return "rendah"


def mirror(vocal_stress: float, text_negativity: float) -> dict:
    gap = vocal_stress - text_negativity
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
    }
