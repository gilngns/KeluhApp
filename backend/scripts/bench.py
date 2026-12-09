from __future__ import annotations

import sys
import time

from app import audio, reframe, voice
from app.config import settings
from app.emotion import emotion_model
from app.transcribe import transcriber


def timed(label, fn, *a):
    t = time.perf_counter()
    out = fn(*a)
    print(f"{label:<28} {time.perf_counter() - t:6.2f} dtk")
    return out


def main(path: str) -> None:
    print(f"Whisper={settings.whisper_model}/{settings.whisper_compute_type}/{settings.whisper_threads} thread  "
          f"LLM={settings.ollama_model}  suara={settings.tts_provider}")
    t0 = time.perf_counter()
    y = timed("decode ffmpeg", audio.decode_file, path)
    y = audio.peak_normalize(audio.trim_silence(y))
    print(f"durasi audio                 {audio.duration(y):6.2f} dtk")
    v = timed("model emosi suara", emotion_model.analyze, y)
    print(f"  -> stres {v.stress:.0f}, dominan {v.dominant} ({v.source})")
    stt = timed("whisper", transcriber.transcribe, y)
    print(f"  -> {stt['text'][:120]}…")
    r = timed("ollama reframe", reframe.analyze, stt["text"])
    print(f"  -> sumber {r['source']}, {len(r['findings'])} temuan, negativitas {r['text_negativity']}")
    message = timed("susun pesan untukmu", voice.compose, stt["text"], r) or []
    if message and voice.tts_ready():
        try:
            timed(f"suara ({len(message)} kalimat)", lambda: [voice.tts_speak(k) for k in message])
        except Exception as exc:
            print(f"  -> suara gagal: {type(exc).__name__}")
    else:
        print("suara                        dilewati (ElevenLabs belum diatur atau tidak ada pesan)")
    print(f"{'TOTAL (berurutan)':<28} {time.perf_counter() - t0:6.2f} dtk")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
