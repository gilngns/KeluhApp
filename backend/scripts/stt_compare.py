"""Bandingkan akurasi & kecepatan Whisper (ukuran model × prompt awal × beam) pada rekaman uji.

    cd backend
    python -m scripts.stt_compare                      # semua pasangan di data/stt/: X.m4a + X.txt
    python -m scripts.stt_compare --models base small --beams 2 5
    python -m scripts.stt_compare --pairs rekaman.m4a naskah.txt

Pasangan = file audio (m4a/wav/webm/mp3/ogg) + file .txt bernama sama berisi kalimat yang BENAR-BENAR
diucapkan. Sertakan minimal satu rekaman netral (tanpa kata stres/belanja) untuk mengecek apakah prompt
kosakata domain membuat Whisper "mendengar" kata yang tidak diucapkan.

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
from app.transcribe import PROMPT_BAKU, PROMPT_DOMAIN, PROMPT_GAUL, Transcriber

PROMPTS = {"baku": PROMPT_BAKU, "gaul": PROMPT_GAUL, "domain": PROMPT_DOMAIN}
AUDIO_EXT = (".m4a", ".wav", ".webm", ".mp3", ".ogg", ".aac")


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


def find_pairs(folder: Path) -> list[tuple[Path, Path]]:
    pairs = []
    for a in sorted(folder.iterdir()):
        if a.suffix.lower() in AUDIO_EXT and a.with_suffix(".txt").exists():
            pairs.append((a, a.with_suffix(".txt")))
    return pairs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", nargs="+", help="audio1 naskah1 [audio2 naskah2 …]")
    ap.add_argument("--dir", default="data/stt", help="folder berisi pasangan X.m4a + X.txt")
    ap.add_argument("--models", nargs="+", default=[settings.whisper_model])
    ap.add_argument("--prompts", nargs="+", default=list(PROMPTS), choices=list(PROMPTS))
    ap.add_argument("--beams", nargs="+", type=int, default=[2, 5])
    args = ap.parse_args()

    if args.pairs:
        if len(args.pairs) % 2:
            ap.error("--pairs harus berpasangan: audio naskah")
        pairs = [(Path(a), Path(t)) for a, t in zip(args.pairs[::2], args.pairs[1::2])]
    else:
        pairs = find_pairs(Path(args.dir))
    if not pairs:
        ap.error(f"Tidak ada pasangan audio + .txt di {args.dir}")

    clips = []
    for a, t in pairs:
        y = audio.peak_normalize(audio.trim_silence(audio.decode_file(a)))
        clips.append((a.name, y, words(t.read_text(encoding="utf-8"))))
        print(f"{a.name}: {audio.duration(y):.1f} dtk, {len(clips[-1][2])} kata rujukan")
    print(f"{settings.whisper_threads} thread CPU\n")

    summary = []
    for size in args.models:
        object.__setattr__(settings, "whisper_model", size)
        tr = Transcriber()
        tr.warmup()  # muat model dulu agar waktu di bawah murni waktu transkripsi
        for pname in args.prompts:
            for beam in args.beams:
                errs = total = 0
                secs = 0.0
                print(f"== {size} | prompt {pname} | beam {beam}")
                for name, y, ref in clips:
                    t0 = time.perf_counter()
                    text = tr.transcribe(y, PROMPTS[pname], beam)["text"]
                    secs += time.perf_counter() - t0
                    dist, diffs = align(ref, words(text))
                    errs, total = errs + dist, total + len(ref)
                    print(f"   {name}: WER {100 * dist / max(1, len(ref)):5.1f}%  | {text}")
                    if diffs:
                        print("      salah: " + ", ".join(f"{a}→{b}" for a, b in diffs[:12]))
                summary.append((size, pname, beam, 100 * errs / max(1, total), secs))
                print()

    print("=" * 60)
    print(f"{'model':<7}{'prompt':<8}{'beam':>5}{'WER rata2':>11}{'waktu total':>13}")
    for size, pname, beam, wer, secs in sorted(summary, key=lambda r: r[3]):
        print(f"{size:<7}{pname:<8}{beam:>5}{wer:>10.1f}%{secs:>12.1f}s")


if __name__ == "__main__":
    main()
