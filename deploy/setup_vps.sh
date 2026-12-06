#!/usr/bin/env bash
# Setup Keluh App di VPS Ubuntu 24.04 (Hostinger KVM 2: 2 vCPU, RAM 8 GB, tanpa GPU).
# Butuh Python 3.11+ (scikit-learn yang dipakai model emosi); Ubuntu 22.04 masih 3.10.
# Jalankan sebagai root dari folder repo:  sudo DOMAIN=echomirror.duckdns.org EMAIL=kamu@mail.com bash deploy/setup_vps.sh
set -euo pipefail

DOMAIN="${DOMAIN:?Set DOMAIN, contoh: DOMAIN=echomirror.duckdns.org}"
EMAIL="${EMAIL:-}"  # opsional: kosong = pakai akun certbot yang sudah ada di server / tanpa email
LLM_MODEL="${LLM_MODEL:-qwen2.5:3b}"
CHAT_MODEL="${CHAT_MODEL:-gemma3:4b}"
WHISPER_MODEL="${WHISPER_MODEL:-small}"
SWAP_GB="${SWAP_GB:-4}"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
APP_DIR=/opt/echomirror

log() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }

python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || { echo "Butuh Python 3.11 atau lebih baru (pakai Ubuntu 24.04)."; exit 1; }

log "Paket sistem"
apt-get update
apt-get install -y nginx ffmpeg python3-venv python3-pip certbot python3-certbot-nginx curl rsync

log "Swap ${SWAP_GB} GB (pengaman saat Whisper + LLM dimuat bersamaan)"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l "${SWAP_GB}G" /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
sysctl -w vm.swappiness=10
grep -q 'vm.swappiness' /etc/sysctl.conf || echo 'vm.swappiness=10' >> /etc/sysctl.conf

log "Ollama + model ${LLM_MODEL}"
if ! command -v ollama >/dev/null; then
  curl -fsSL https://ollama.com/install.sh | sh
fi
mkdir -p /etc/systemd/system/ollama.service.d
cp "$REPO_DIR/deploy/systemd/ollama-override.conf" /etc/systemd/system/ollama.service.d/override.conf
systemctl daemon-reload
systemctl enable --now ollama
sleep 3
ollama pull "$LLM_MODEL"
ollama pull "$CHAT_MODEL"

log "User & kode aplikasi di ${APP_DIR}"
id echomirror >/dev/null 2>&1 || useradd --system --create-home --home-dir "$APP_DIR" --shell /usr/sbin/nologin echomirror
mkdir -p "$APP_DIR/.cache"
rsync -a --delete --exclude '.venv' --exclude 'data' --exclude 'models' --exclude '.env' --exclude '__pycache__' \
  "$REPO_DIR/backend/" "$APP_DIR/backend/"
# models/ disalin tanpa --delete agar model yang di-upload manual ke server tidak terhapus
mkdir -p "$APP_DIR/backend/models"
rsync -a "$REPO_DIR/backend/models/" "$APP_DIR/backend/models/" 2>/dev/null || true
# .env dibuat SEKALI. Setelah itu tidak pernah ditimpa: API key dan perubahanmu aman saat skrip diulang.
ENV_FILE="$APP_DIR/backend/.env"
if [ ! -f "$ENV_FILE" ]; then
  cp "$APP_DIR/backend/.env.example" "$ENV_FILE"
  sed -i "s|^ECHO_OLLAMA_MODEL=.*|ECHO_OLLAMA_MODEL=${LLM_MODEL}|; s|^ECHO_CHAT_MODEL=.*|ECHO_CHAT_MODEL=${CHAT_MODEL}|; s|^ECHO_WHISPER_MODEL=.*|ECHO_WHISPER_MODEL=${WHISPER_MODEL}|; s|^ECHO_CORS_ORIGINS=.*|ECHO_CORS_ORIGINS=https://${DOMAIN}|" "$ENV_FILE"
fi
chmod 600 "$ENV_FILE"
WHISPER_MODEL="$(sed -n 's/^ECHO_WHISPER_MODEL=//p' "$ENV_FILE" | tr -d '[:space:]')"
WHISPER_MODEL="${WHISPER_MODEL:-small}"
chown -R echomirror:echomirror "$APP_DIR"

log "Python venv + dependensi"
sudo -u echomirror python3 -m venv "$APP_DIR/backend/.venv"
sudo -u echomirror "$APP_DIR/backend/.venv/bin/pip" install --upgrade pip
sudo -u echomirror "$APP_DIR/backend/.venv/bin/pip" install -r "$APP_DIR/backend/requirements.txt"

log "Unduh model Whisper ${WHISPER_MODEL} (sekali saja)"
sudo -u echomirror HF_HOME="$APP_DIR/.cache/huggingface" "$APP_DIR/backend/.venv/bin/python" -c \
  "from faster_whisper import WhisperModel; WhisperModel('${WHISPER_MODEL}', device='cpu', compute_type='int8')"

if [ ! -f "$APP_DIR/backend/models/emotion.joblib" ]; then
  echo "PERINGATAN: backend/models/emotion.joblib belum ada. Latih dulu (lihat backend/ml/README.md)"
  echo "            lalu salin ke $APP_DIR/backend/models/. Sementara itu API memakai heuristik prosodi."
fi

log "Service API"
cp "$REPO_DIR/deploy/systemd/echomirror-api.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now echomirror-api
systemctl restart echomirror-api

log "Frontend statis"
if [ -d "$REPO_DIR/frontend/out" ]; then
  # Build untuk uji lokal (.\dev.ps1 pwa) menanam alamat localhost: jangan sampai ikut terpasang
  if grep -rq "localhost:8000" "$REPO_DIR/frontend/out/_next"; then
    echo "BERHENTI: frontend/out dibuat untuk uji lokal. Hapus NEXT_PUBLIC_API_BASE lalu 'npm run build' lagi."
    exit 1
  fi
  mkdir -p /var/www/echomirror
  rsync -a --delete "$REPO_DIR/frontend/out/" /var/www/echomirror/
else
  echo "PERINGATAN: frontend/out belum ada. Jalankan 'cd frontend && npm ci && npm run build' (di laptop atau VPS), lalu jalankan ulang skrip ini."
fi

log "Nginx + HTTPS (wajib agar browser mengizinkan mikrofon)"
sed "s/echomirror.duckdns.org/${DOMAIN}/g" "$REPO_DIR/deploy/nginx/echomirror.conf" > /etc/nginx/sites-available/keluhapp
# nama "keluhapp": dimuat sesudah situs lain di VPS, jadi tidak mengambil alih situs bawaan (akses lewat IP)
ln -sf /etc/nginx/sites-available/keluhapp /etc/nginx/sites-enabled/keluhapp
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
if [ -n "$EMAIL" ]; then SUREL=(-m "$EMAIL"); else SUREL=(--register-unsafely-without-email); fi
certbot --nginx -d "$DOMAIN" "${SUREL[@]}" --agree-tos --non-interactive --redirect

log "Selesai"
# Hanya memeriksa terisi atau tidak; nilainya tidak ditampilkan
if ! grep -q '^ELEVENLABS_API_KEY=..*' "$ENV_FILE" || ! grep -q '^ELEVENLABS_VOICE_ID=..*' "$ENV_FILE"; then
  echo "SUARA BELUM AKTIF: isi ELEVENLABS_API_KEY dan ELEVENLABS_VOICE_ID di $ENV_FILE,"
  echo "                   lalu: systemctl restart echomirror-api   (sementara itu pesan tampil sebagai teks)"
fi
echo "Buka https://${DOMAIN}  |  cek kesehatan: curl -s https://${DOMAIN}/api/health"
