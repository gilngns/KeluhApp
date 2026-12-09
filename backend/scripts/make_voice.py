from __future__ import annotations

import difflib
import json
import re
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps

from app import talk, voice
from app.config import settings
from app.transcribe import transcriber

GOAL = Path(__file__).resolve().parents[2] / "frontend" / "public" / "suara"
CUT = "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.25,areverse"


def ask(text: str) -> bytes:
    req = urllib.request.Request(
        voice.ELEVENLABS_URL.format(voice=settings.elevenlabs_voice_id).replace("pcm_24000", "mp3_44100_64"),
        data=json.dumps({"text": text + " [pause]", "model_id": settings.elevenlabs_model,
                         "voice_settings": {"stability": 0.5}, "language_code": "id"}).encode(),
        headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (URL tetap)
        return r.read()


def read_in(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def trim(path: Path) -> None:
    y = read_in(path)
    part = get_speech_timestamps(y, VadOptions(threshold=0.4, min_silence_duration_ms=250, speech_pad_ms=60))
    if not part:
        return
    ending = part[0]["end"]
    for b in part[1:]:
        if b["start"] - ending > 1.2 * 16_000:
            break
        ending = b["end"]
    limit = ending / 16_000 + 0.3
    if len(y) / 16_000 - limit < 0.2:
        return
    result = path.with_suffix(".trim.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-af",
                    f"atrim=0:{limit:.2f},afade=t=out:st={limit - 0.15:.2f}:d=0.15", "-ac", "1", "-b:a", "64k",
                    str(result)], check=True)
    result.replace(path)


def similar(path: Path, text: str) -> float:
    duplicate = transcriber.transcribe(read_in(path))["text"]
    neat = lambda t: re.sub(r"[^a-z]", "", t.lower())  # noqa: E731
    return difflib.SequenceMatcher(None, neat(text), neat(duplicate)).ratio()


def main() -> None:
    for name, text in talk.all_recordings():
        path = GOAL / f"{name}.mp3"
        if path.exists():
            continue
        result = []
        for attempt in range(2):
            candidate = GOAL / f"{name}.{attempt}.tmp.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "pipe:0", "-af", CUT, "-ac", "1", "-b:a", "64k",
                            str(candidate)], input=ask(text), check=True)
            trim(candidate)
            result.append((similar(candidate, text), candidate))
            if result[-1][0] >= 0.9:
                break
        value, best_pick = max(result)
        best_pick.replace(path)
        for _, leftover in result:
            leftover.unlink(missing_ok=True)
        print(f"{name:14} {value:.2f}{'  CHECK' if value < 0.85 else ''}  {text}", flush=True)


if __name__ == "__main__":
    main()
