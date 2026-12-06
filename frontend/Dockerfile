# Frontend Keluh untuk docker compose: build statis Next.js (out/), disajikan Nginx di port 3000.
# Alamat API di localhost:8000, sama seperti `.\dev.ps1 pwa`.
FROM node:22-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ARG NEXT_PUBLIC_API_BASE=http://localhost:8000
ENV NEXT_PUBLIC_API_BASE=$NEXT_PUBLIC_API_BASE NEXT_TELEMETRY_DISABLED=1
# next/font mengunduh font dari Google saat build dan sesekali gagal sesaat: coba sampai 3 kali
RUN for i in 1 2 3; do npm run build && exit 0; sleep 5; done; exit 1

FROM nginx:1.27-alpine
COPY docker-nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/out /usr/share/nginx/html
EXPOSE 3000
