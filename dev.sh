#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ "${1:-}" = "setup" ]; then
  kurang=""
  command -v python3 >/dev/null || kurang="$kurang Python3.11+"
  command -v node >/dev/null || kurang="$kurang Node.js20+"
  command -v ffmpeg >/dev/null || kurang="$kurang FFmpeg"
  [ -z "$kurang" ] || { echo "Pasang dulu:$kurang"; exit 1; }
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -r backend/requirements-dev.txt
  [ -f backend/.env ] || cp backend/.env.example backend/.env
  (cd frontend && npm install)
  if command -v ollama >/dev/null; then
    ollama pull qwen2.5:3b && ollama pull gemma3:4b
  else
    echo "Ollama belum terpasang (ollama.com). Setelah dipasang: ollama pull qwen2.5:3b && ollama pull gemma3:4b"
  fi
  (cd backend && .venv/bin/python -m scripts.doctor) || true
  exit 0
fi

[ -x backend/.venv/bin/uvicorn ] || { echo "Jalankan dulu: ./dev.sh setup"; exit 1; }

trap 'kill 0' EXIT INT TERM
(cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000 --env-file .env --no-access-log) &
if [ "${1:-}" = "pwa" ]; then
  (cd frontend && NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && \
    ../backend/.venv/bin/python -m http.server 3000 --bind 127.0.0.1 --directory out) &
else
  (cd frontend && npm run dev) &
fi
wait
