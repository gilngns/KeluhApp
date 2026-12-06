#!/usr/bin/env bash
# Pembaruan rutin Keluh App di VPS (dipanggil job "deploy" GitHub Actions; bisa juga dijalankan manual).
# Pemasangan PERTAMA tetap lewat deploy/setup_vps.sh (Ollama, venv, Nginx, HTTPS). Skrip ini hanya:
#   1. menyalin backend baru (tanpa menyentuh .env, .venv, dan model yang di-upload manual),
#   2. memasang ulang dependensi Python HANYA bila requirements.txt berubah,
#   3. mengganti frontend statis (frontend/out, dibangun di GitHub Actions),
#   4. me-restart API lalu menunggu /api/health. Gagal sehat = job merah.
# Jalankan sebagai root dari folder kiriman:  sudo bash deploy/update.sh
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
APP_DIR=/opt/echomirror
WEB_DIR=/var/www/echomirror

log() { printf '\n==> %s\n' "$*"; }

[ "$(id -u)" -eq 0 ] || { echo "Jalankan dengan sudo/root."; exit 1; }
[ -x "$APP_DIR/backend/.venv/bin/python" ] || { echo "Belum dipasang. Jalankan deploy/setup_vps.sh sekali dulu."; exit 1; }
[ -f "$SRC/frontend/out/index.html" ] || { echo "frontend/out tidak ada di kiriman."; exit 1; }
if grep -rq "localhost:8000" "$SRC/frontend/out/_next"; then
  echo "BERHENTI: frontend/out dibangun untuk uji lokal (alamat localhost tertanam)."; exit 1
fi

log "Backend"
lama="$(sha256sum "$APP_DIR/backend/requirements.txt" 2>/dev/null | cut -d' ' -f1 || true)"
rsync -a --delete --exclude '.venv' --exclude 'data' --exclude 'models' --exclude '.env' --exclude '__pycache__' \
  --exclude '.pytest_cache' "$SRC/backend/" "$APP_DIR/backend/"
mkdir -p "$APP_DIR/backend/models"
rsync -a "$SRC/backend/models/" "$APP_DIR/backend/models/"   # tanpa --delete: model yang di-upload manual aman
chown -R echomirror:echomirror "$APP_DIR"
baru="$(sha256sum "$APP_DIR/backend/requirements.txt" | cut -d' ' -f1)"
if [ "$lama" != "$baru" ]; then
  log "requirements.txt berubah: pasang ulang dependensi"
  sudo -u echomirror "$APP_DIR/backend/.venv/bin/pip" install -q -r "$APP_DIR/backend/requirements.txt"
fi

log "Service & Nginx"
if ! cmp -s "$SRC/deploy/systemd/echomirror-api.service" /etc/systemd/system/echomirror-api.service; then
  cp "$SRC/deploy/systemd/echomirror-api.service" /etc/systemd/system/
  systemctl daemon-reload
fi
# Konfigurasi Nginx di server sudah berisi domain + blok SSL dari certbot: TIDAK ditimpa di sini.

log "Frontend"
mkdir -p "$WEB_DIR"
rsync -a --delete "$SRC/frontend/out/" "$WEB_DIR/"

log "Restart API"
systemctl restart echomirror-api
for i in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    echo "API sehat setelah ${i} dtk"
    nginx -t >/dev/null 2>&1 && systemctl reload nginx
    exit 0
  fi
  sleep 1
done
echo "API tidak sehat dalam 60 dtk. Lihat: journalctl -u echomirror-api -n 50"
exit 1
