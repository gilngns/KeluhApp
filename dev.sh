#!/usr/bin/env bash
# Jalankan backend (port 8000) + frontend (port 3000) sekaligus. Ctrl+C menghentikan keduanya.
# Pertama kali:  ./dev.sh setup     Setelah itu:  ./dev.sh     Uji PWA:  ./dev.sh pwa
set -euo pipefail
cd "$(dirname "$0")"

if [ "${1:-}" = "setup" ]; then
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -r backend/requirements-dev.txt
  [ -f backend/.env ] || cp backend/.env.example backend/.env
  (cd frontend && npm install)
  (cd backend && .venv/bin/python -m scripts.doctor) || true
  exit 0
fi

[ -x backend/.venv/bin/uvicorn ] || { echo "Jalankan dulu: ./dev.sh setup"; exit 1; }

trap 'kill 0' EXIT INT TERM
(cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000 --env-file .env --no-access-log) &
if [ "${1:-}" = "pwa" ]; then
  # Uji PWA: service worker hanya aktif di build produksi
  (cd frontend && NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build && \
    ../backend/.venv/bin/python -m http.server 3000 --bind 127.0.0.1 --directory out) &
else
  (cd frontend && npm run dev) &
fi
wait
