"""Bandingkan akurasi & kecepatan Whisper (ukuran model x prompt awal) pada satu rekaman.

    cd backend
    python -m scripts.stt_compare rekaman.m4a naskah.txt
    python -m scripts.stt_compare rekaman.m4a naskah.txt --models base small

naskah.txt = kalimat yang BENAR-BENAR diucapkan di rekaman (teks rujukan).
Mencetak WER (word error rate, makin kecil makin baik), kata yang salah, dan waktu transkripsi.
Rekaman dan naskah tidak dikirim ke mana pun; model Whisper diunduh sekali dari Hugging Face.
"""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

from app import audio
from app.config import settings
from app.transcribe import PROMPT_BAKU, PROMPT_GAUL, Transcriber


def words(text: str) -> list[str]:
    return re.sub(r"[^\w\s-]", " ", text.lower()).split()


def align(ref: list[str], hyp: list[str]) -> tuple[int, list[tuple[str, str]]]:
    """Jarak edit tingkat kata + daftar pasangan (rujukan, hasil) yang berbeda."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]))
    diffs, i, j = [], n, m
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            if ref[i - 1] != hyp[j - 1]:
                diffs.append((ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            diffs.append((ref[i - 1], "∅"))
            i -= 1
        else:
            diffs.append(("∅", hyp[j - 1]))
            j -= 1
    return d[n][m], diffs[::-1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("reference")
    ap.add_argument("--models", nargs="+", default=["base", "small"])
    args = ap.parse_args()

    ref = words(Path(args.reference).read_text(encoding="utf-8"))
    y = audio.peak_normalize(audio.trim_silence(audio.decode_file(args.audio)))
    print(f"Audio {audio.duration(y):.1f} dtk, {len(ref)} kata rujukan, {settings.whisper_threads} thread CPU\n")

    for size in args.models:
        object.__setattr__(settings, "whisper_model", size)
        t = Transcriber()
        t.warmup()  # muat model dulu agar waktu di bawah murni waktu transkripsi
        for label, prompt in (("prompt baku", PROMPT_BAKU), ("prompt gaul", PROMPT_GAUL)):
            start = time.perf_counter()
            text = t.transcribe(y, prompt)["text"]
            secs = time.perf_counter() - start
            dist, diffs = align(ref, words(text))
            print(f"== {size:<6} {label:<12} WER {100 * dist / max(1, len(ref)):5.1f}%   {secs:5.1f} dtk")
            print(f"   {text}")
            if diffs:
                print("   salah: " + ", ".join(f"{a}→{b}" for a, b in diffs[:15]))
            print()


if __name__ == "__main__":
    main()
