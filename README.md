<p align="center">
  <img src="docs/images/keluh-logo.svg" alt="Logo Keluh App beranimasi" width="200"/>
</p>

<h1 align="center">Keluh App</h1>

<p align="center">
  <strong>Cerita aja, Nuvo dengerin.</strong><br/>
  <sub>Aplikasi refleksi diri berbasis suara. Tanpa akun, tanpa dihakimi.</sub>
</p>

<p align="center">
  <img src="docs/images/keluh-banner.webp" alt="Keluh App di empat layar HP bersama Nuvo" width="100%"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white" alt="Next.js 15"/>
  <img src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white" alt="React 19"/>
  <img src="https://img.shields.io/badge/Tailwind%20CSS-4-38BDF8?logo=tailwindcss&logoColor=white" alt="Tailwind CSS 4"/>
  <img src="https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Ollama-Qwen2.5%20%C2%B7%20Gemma3-0f2d5c?logo=ollama&logoColor=white" alt="Ollama Qwen2.5 dan Gemma3"/>
  <img src="https://img.shields.io/badge/PWA-Ready-2b7a80?logo=pwa&logoColor=white" alt="PWA Ready"/>
  <img src="https://github.com/gilngns/KeluhApp/actions/workflows/ci.yml/badge.svg" alt="Status CI"/>
</p>

## Coba langsung

<table>
  <tr>
    <td width="190" align="center"><img src="docs/images/qr-keluhapp.svg" alt="QR code ke https://keluhapp.my.id" width="170"/></td>
    <td>
      <strong><a href="https://keluhapp.my.id">keluhapp.my.id</a></strong><br/><br/>
      Pindai QR ini dengan kamera HP. Ruang curhat dibuat untuk HP: di laptop, situsnya hanya menampilkan
      halaman depan.<br/><br/>
      Setelah terbuka, Keluh bisa dipasang ke layar utama seperti aplikasi (Chrome: menu <strong>⋮</strong> →
      <em>Tambahkan ke layar utama</em>; Safari: <em>Bagikan</em> → <em>Tambahkan ke Layar Utama</em>).
    </td>
  </tr>
</table>

## Kenapa Keluh?

Banyak orang memendam beban sendirian sampai terlalu berat.

- **9 dari 10** orang dengan depresi di Indonesia belum terjangkau layanan kesehatan. Depresi paling banyak dialami
  anak muda usia 15–24 tahun *(Kemenkes, SKI 2023)*.
- **Hampir 10%** dari 7 juta anak yang diskrining menunjukkan gejala depresi atau kecemasan *(Kemenkes, Cek Kesehatan Gratis 2025–2026)*.
- **1.270** kasus bunuh diri tercatat sepanjang Januari–November 2025, lebih dari 100 setiap bulan *(Pusiknas Polri)*.
- Di dunia, **lebih dari 720.000** orang meninggal karena bunuh diri setiap tahun. Pemicunya beragam: kehilangan, kesepian,
  masalah keuangan, kekerasan, penyakit kronis, dan depresi *(WHO 2025)*.

Keluh hadir di titik paling awal: saat seseorang hanya butuh didengar, sebelum bebannya menumpuk.

## Tentang

Ngobrol dengan Nuvo lewat suara atau tulisan. Keluh lalu:

- **mendengarkan** ketegangan di nada suaramu dan pola pikir di kata-katamu (pendekatan CBT),
- **memberi sudut pandang baru** dan satu langkah kecil yang bisa dilakukan sekarang,
- **mencatat baterai mentalmu** dari cerita seminggu terakhir, langsung di HP-mu,
- **mengarahkan ke bantuan profesional** (Healing119) saat ada tanda krisis.

Analisis AI berjalan di server sendiri, tanpa akun dan tanpa database; ceritamu bisa dihapus kapan saja.
Dua layanan luar dipakai seperlunya: Groq menyalin rekaman suara jadi tulisan, dan ElevenLabs membacakan jawaban
Nuvo di obrolan suara (yang dikirim hanya teks jawaban itu). Rinciannya ada di [docs/TEKNIS.md](docs/TEKNIS.md).

<p align="center">
  <img src="docs/images/keluh-carousel.svg" alt="Logo Keluh App berubah jadi carousel tujuh layar HP yang terus berputar" width="100%"/>
</p>

## Menjalankan di laptop sendiri

### Cara A: Docker (satu perintah, disarankan)

Butuh [Docker Desktop](https://www.docker.com/products/docker-desktop/) dan ruang disk ±10 GB.

```bash
git clone https://github.com/gilngns/KeluhApp.git
cd KeluhApp
docker compose up --build
```

Buka **http://localhost:3000**. Saat dijalankan lokal, ruang curhat bisa dicoba langsung dari laptop.

Pertama kali, Docker mengunduh model AI (±5 GB) di latar belakang. Selama itu aplikasi sudah bisa dibuka, tetapi
Nuvo baru bisa menjawab setelah unduhan selesai. Pantau dengan `docker compose logs -f ollama-pull`.

Docker menjalankan model di CPU, jadi jawaban pertama dan kartu hasil bisa butuh 1–2 menit (selanjutnya ±10 detik).
Kalau Ollama sudah terpasang di laptop dan memakai GPU, arahkan Keluh ke sana agar jauh lebih cepat:

```bash
KELUH_OLLAMA_URL=http://host.docker.internal:11434 docker compose up --build
# Windows PowerShell: $env:KELUH_OLLAMA_URL="http://host.docker.internal:11434"; docker compose up --build
```

Untuk berhenti: `Ctrl+C`, lalu `docker compose down`.

### Cara B: tanpa Docker

Butuh Python 3.11+, Node.js 20+, FFmpeg, dan [Ollama](https://ollama.com).

```bash
git clone https://github.com/gilngns/KeluhApp.git
cd KeluhApp
./dev.sh setup      # Windows PowerShell: .\dev.ps1 setup
./dev.sh            # Windows PowerShell: .\dev.ps1
```

`setup` memasang dependensi, membuat `backend/.env`, mengunduh model Ollama, lalu memeriksa semuanya.
Buka **http://localhost:3000**.

### Kunci API (opsional)

Tanpa kunci apa pun Keluh tetap jalan sepenuhnya di mesinmu. Untuk pengalaman seperti versi online, isi di
`backend/.env` (disalin otomatis dari `backend/.env.example`):

| Variabel | Gunanya | Tanpa kunci |
|---|---|---|
| `GROQ_API_KEY` | menyalin suara jadi tulisan dengan cepat | disalin Whisper di mesinmu (lebih lambat) |
| `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` | suara Nuvo di obrolan suara | jawaban Nuvo tampil sebagai tulisan |

Setelah mengubah `.env`, jalankan ulang (`docker compose up` atau `./dev.sh`).

### Kalau ada kendala

| Gejala | Solusi |
|---|---|
| Nuvo tidak menjawab / kartu hanya berisi pola sederhana | Model Ollama belum siap atau masih dimuat. Docker: tunggu `ollama-pull` selesai, lalu coba sekali lagi. Tanpa Docker: `ollama pull qwen2.5:3b` dan `ollama pull gemma3:4b`. |
| Mikrofon tidak bisa dipakai | Buka lewat `http://localhost:3000` (bukan alamat IP), lalu izinkan mikrofon di browser. |
| Port 3000 atau 8000 sudah dipakai | Hentikan aplikasi lain yang memakai port itu, lalu jalankan ulang. |
| `running scripts is disabled` di PowerShell | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |

## Struktur

```
KeluhApp/
├── backend/            API FastAPI: transkripsi, model emosi suara, analisis CBT, keamanan krisis
│   ├── app/            kode server
│   ├── ml/             cara model emosi dilatih
│   ├── models/         model emosi suara yang sudah dilatih
│   ├── scripts/        cek lingkungan, evaluasi, benchmark
│   └── tests/          pengujian (pytest)
├── frontend/           Next.js: halaman depan, /pasang, /tentang
│   └── public/ruang/   ruang curhat (PWA): obrolan, beranda baterai mental, statistik
├── deploy/             Nginx, systemd, skrip pasang & pembaruan VPS
├── docs/               latar belakang, riset, detail teknis, atribusi
└── docker-compose.yml  menjalankan semuanya dengan satu perintah
```

Pengujian: `cd backend && pytest -q` dan `cd frontend && npm run typecheck && npm run build`. Setiap push ke
`main` diuji otomatis di GitHub Actions, lalu dipasang ke keluhapp.my.id bila lolos.

## Tim

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/tim-gelap.png"/>
    <img src="docs/images/tim-terang.png" width="560" alt="gilngns, AI Engineer · azbytex, Frontend Engineer dan UI/UX Desainer"/>
  </picture>
</p>

---

<p align="center">
  <a href="docs/LATAR-BELAKANG.md"><img src="https://img.shields.io/badge/Latar%20belakang-0b2149?style=flat-square" alt="Latar belakang"/></a>
  <a href="docs/RISET.md"><img src="https://img.shields.io/badge/Riset-1d3d6e?style=flat-square" alt="Ringkasan riset"/></a>
  <a href="docs/TEKNIS.md"><img src="https://img.shields.io/badge/Detail%20teknis-0f2d5c?style=flat-square" alt="Detail teknis"/></a>
  <a href="docs/ATRIBUSI.md"><img src="https://img.shields.io/badge/Atribusi-2d508e?style=flat-square" alt="Atribusi"/></a>
  <a href="SECURITY.md"><img src="https://img.shields.io/badge/Keamanan-2b7a80?style=flat-square" alt="Keamanan"/></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/Berkontribusi-4a5878?style=flat-square" alt="Berkontribusi"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Lisensi%20MIT-72d9cc?style=flat-square" alt="Lisensi MIT"/></a>
</p>

<p align="center">
  <sub>Bukan alat diagnosis. Butuh bantuan sekarang? Healing119, 119 ext 8 (24 jam).</sub><br/>
  <sub>Techcomfest 2027 · SDG 3</sub>
</p>
