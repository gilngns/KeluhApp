"""Cek kesiapan lingkungan lokal EchoMirror.

    cd backend
    python -m scripts.doctor          # cek cepat (~2 detik)
    python -m scripts.doctor --full   # + uji Whisper & Ollama sungguhan (bisa 1 menit)

Setiap baris berisi status dan cara memperbaikinya.
"""
from __future__ import annotations

import argparse
import importlib
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # backend/
REPO = ROOT.parent
OK, WARN, FAIL = "[OK]", "[!!]", "[XX]"
problems = {"fail": 0, "warn": 0}


def report(status: str, what: str, fix: str = "") -> None:
    print(f"{status} {what}")
    if fix and status != OK:
        print(f"     -> {fix}")
    if status == FAIL:
        problems["fail"] += 1
    elif status == WARN:
        problems["warn"] += 1


def check_python() -> None:
    v = sys.version_info
    if v >= (3, 10):
        report(OK, f"Python {v.major}.{v.minor}")
    else:
        report(FAIL, f"Python {v.major}.{v.minor}", "Butuh Python 3.10 atau lebih baru")
    if sys.prefix == sys.base_prefix:
        report(WARN, "Tidak sedang di virtualenv", "Aktifkan: source .venv/bin/activate  (Windows: .venv\\Scripts\\activate)")


def check_packages() -> bool:
    ok = True
    for mod, pip_name in [("fastapi", "fastapi"), ("uvicorn", "uvicorn"), ("multipart", "python-multipart"),
                          ("numpy", "numpy"), ("scipy", "scipy"), ("sklearn", "scikit-learn"),
                          ("joblib", "joblib"), ("faster_whisper", "faster-whisper")]:
        try:
            importlib.import_module(mod)
        except Exception:
            report(FAIL, f"Paket {pip_name} belum terpasang", "pip install -r requirements-dev.txt")
            ok = False
    if ok:
        report(OK, "Semua paket Python terpasang")
    return ok


def check_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        report(FAIL, "ffmpeg tidak ditemukan di PATH",
               "Linux: sudo apt install ffmpeg | macOS: brew install ffmpeg | Windows: winget install ffmpeg, lalu buka terminal baru")
        return
    from app import audio

    wav = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=1",
                          "-f", "wav", "pipe:1"], capture_output=True).stdout
    try:
        y = audio.decode_bytes(wav)
        report(OK, f"ffmpeg bisa decode audio ({audio.duration(y):.1f} dtk)")
    except Exception as exc:
        report(FAIL, f"ffmpeg ada tapi decode gagal: {exc}")


def check_emotion_model() -> None:
    from app import features
    from app.config import settings

    p = settings.emotion_model_path
    if not p.exists():
        report(WARN, f"Model emosi belum ada ({p.relative_to(REPO) if p.is_relative_to(REPO) else p})",
               "Aplikasi tetap jalan dengan heuristik. Latih model: lihat backend/ml/README.md")
        return
    import joblib

    b = joblib.load(p)
    if b.get("feature_version") != features.FEATURE_VERSION:
        report(FAIL, "Model emosi dibuat dengan versi fitur lama", "Latih ulang: python -m ml.train_emotion ...")
        return
    m = b.get("metrics", {})
    report(OK, f"Model emosi {b.get('model_name')} | macro-F1 {m.get('macro_f1')} | akurasi {m.get('accuracy')} "
               f"({m.get('n_speakers')} pembicara, CV per pembicara)")


def check_ollama() -> bool:
    from app.config import settings
    from app import llm

    # Cloud aktif: cloud yang menjawab, Ollama cuma cadangan. Jadi Ollama tidak wajib (WARN, bukan FAIL).
    awan = llm.awan_aktif()
    if awan:
        report(OK, f"Model bahasa: cloud (pihak ketiga) {settings.cloud_model} via {settings.cloud_url}",
               "Isi cerita dikirim ke layanan ini — persetujuan & Tentang sudah menyebutnya")
    kurang = WARN if awan else FAIL

    try:
        with urllib.request.urlopen(settings.ollama_url.rstrip("/") + "/api/tags", timeout=3) as r:
            tags = json.loads(r.read().decode())
    except Exception:
        report(kurang, f"Ollama tidak bisa dihubungi di {settings.ollama_url}"
               + (" (cadangan saat cloud gagal)" if awan else ""),
               "Pasang dari ollama.com lalu jalankan aplikasinya (atau: ollama serve)")
        return False
    names = {m.get("name", "") for m in tags.get("models", [])}
    lengkap = True
    for want in dict.fromkeys((settings.ollama_model, settings.chat_model)):
        if want in names or f"{want}:latest" in names:
            report(OK, f"Ollama jalan, model {want} tersedia")
        else:
            report(kurang, f"Ollama jalan, tapi model {want} belum diunduh"
                   + (" (cadangan saat cloud gagal)" if awan else ""), f"ollama pull {want}")
            lengkap = False
    return lengkap


def check_frontend() -> None:
    fe = REPO / "frontend"
    node = shutil.which("node")
    if not node:
        report(FAIL, "Node.js tidak ditemukan", "Pasang Node.js 20 LTS atau lebih baru dari nodejs.org")
        return
    ver = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    major = int(ver.lstrip("v").split(".")[0]) if ver else 0
    report(OK if major >= 20 else WARN, f"Node.js {ver}", "Disarankan Node 20+")
    if not (fe / "node_modules").is_dir():
        report(WARN, "frontend/node_modules belum ada", "cd frontend && npm install")
    else:
        report(OK, "Dependensi frontend terpasang")


def full_tests(ollama_ok: bool) -> None:
    import numpy as np

    from app import reframe
    from app.transcribe import transcriber

    print("\nUji penuh (pertama kali bisa lama karena model diunduh / dimuat)…")
    t = time.perf_counter()
    try:
        transcriber.transcribe(np.zeros(16_000 * 2, dtype=np.float32))
        report(OK, f"Whisper siap ({time.perf_counter() - t:.1f} dtk termasuk memuat model)")
    except Exception as exc:
        report(FAIL, f"Whisper gagal: {exc}", "Butuh internet sekali untuk mengunduh model dari Hugging Face")
    if ollama_ok:
        t = time.perf_counter()
        r = reframe.analyze("Aku selalu gagal kalau presentasi. Pasti dosen mikir aku bodoh.")
        dt = time.perf_counter() - t
        status = OK if r["source"] == "llm" else FAIL
        report(status, f"LLM reframe ({r['source']}): {len(r['findings'])} temuan dalam {dt:.1f} dtk",
               "Cek log uvicorn / naikkan ECHO_OLLAMA_TIMEOUT")
        for f in r["findings"]:
            print(f"     - {f['name']}: “{f['quote']}” -> {f['reframe'][:90]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="uji Whisper & Ollama sungguhan")
    args = ap.parse_args()
    sys.path.insert(0, str(ROOT))

    print("Keluh: cek lingkungan lokal\n")
    check_python()
    pkgs = check_packages()
    check_ffmpeg()
    if pkgs:
        check_emotion_model()
    ollama_ok = check_ollama()
    check_frontend()
    if args.full and pkgs:
        full_tests(ollama_ok)

    print(f"\nSelesai: {problems['fail']} masalah, {problems['warn']} peringatan.")
    if problems["fail"] == 0:
        print("Siap. Jalankan backend & frontend (lihat README, atau ./dev.sh / .\\dev.ps1).")
    sys.exit(1 if problems["fail"] else 0)


if __name__ == "__main__":
    main()
