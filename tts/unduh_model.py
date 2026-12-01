"""Unduh semua yang dibutuhkan layanan suara (sekali saja, ±1,9 GB). Setelah ini server.py jalan tanpa internet.

    .venv\\Scripts\\python.exe unduh_model.py

- F5-TTS Indonesia: Eempostor/F5-TTS-INDO-FINETUNE-V2 (CC BY-NC 4.0, non-komersial) -> model/
- Vocoder Vocos: charactr/vocos-mel-24khz (MIT)                                       -> cache Hugging Face
- Whisper small (pemeriksa ucapan): Systran/faster-whisper-small (MIT)                -> cache Hugging Face
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.pop("HF_HUB_OFFLINE", None)
from faster_whisper import download_model  # noqa: E402
from huggingface_hub import hf_hub_download  # noqa: E402

MODEL_DIR = Path(os.environ.get("ECHO_TTS_MODEL_DIR") or Path(__file__).resolve().parent / "model")


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for nama in ("f5_tts_indo_v2.pt", "vocab.txt"):
        if (MODEL_DIR / nama).exists():
            print(f"sudah ada: {MODEL_DIR / nama}")
            continue
        print(f"mengunduh {nama} …")
        hf_hub_download("Eempostor/F5-TTS-INDO-FINETUNE-V2", nama, local_dir=MODEL_DIR)
    for nama in ("config.yaml", "pytorch_model.bin"):
        hf_hub_download("charactr/vocos-mel-24khz", nama)
    download_model("small")
    print("Selesai. Jalankan .\\dev.ps1 dari folder proyek.")


if __name__ == "__main__":
    main()
