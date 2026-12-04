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
  <img src="https://img.shields.io/badge/Whisper-on--device-412991?logo=openai&logoColor=white" alt="Whisper on-device"/>
  <img src="https://img.shields.io/badge/Ollama-Qwen2.5-0f2d5c?logo=ollama&logoColor=white" alt="Ollama Qwen2.5"/>
  <img src="https://img.shields.io/badge/PWA-Ready-2b7a80?logo=pwa&logoColor=white" alt="PWA Ready"/>
</p>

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

Ceritakan isi pikiranmu 30–45 detik ke Nuvo, lewat suara atau tulisan. Keluh lalu:

- **mendengarkan** ketegangan di nada suaramu dan pola pikir di kata-katamu (pendekatan CBT),
- **memberi sudut pandang baru** dan satu langkah kecil yang bisa dilakukan sekarang,
- **menahan keputusan impulsif** saat stres lewat jeda sebelum belanja dan latihan napas,
- **mengarahkan ke bantuan profesional** (Healing119) saat ada tanda krisis.

Analisis AI berjalan di server sendiri, dan ceritamu bisa dihapus kapan saja. Pesan balasan dibacakan lewat
ElevenLabs: yang dikirim hanya teks balasan itu, termasuk ringkasan singkat ceritamu, bukan rekaman atau transkrip lengkapmu.

<p align="center">
  <img src="docs/images/keluh-carousel.svg" alt="Logo Keluh App berubah jadi carousel tujuh layar HP yang terus berputar" width="100%"/>
</p>

<p align="center">
  <a href="https://github.com/gilngns/KeluhApp/releases/download/media/keluh-carousel.webm"><img src="https://img.shields.io/badge/Video%20transparan-WebM%201080p60-0f2d5c?style=flat-square" alt="Unduh video transparan WebM 1080p60"/></a>
  <a href="https://github.com/gilngns/KeluhApp/releases/download/media/keluh-carousel.mp4"><img src="https://img.shields.io/badge/Video-MP4%201080p60-2b7a80?style=flat-square" alt="Unduh video MP4 1080p60"/></a>
</p>

## Menjalankan

```bash
git clone https://github.com/gilngns/KeluhApp.git && cd KeluhApp
ollama pull qwen2.5:3b
./dev.sh setup && ./dev.sh      # Windows: .\dev.ps1 setup  lalu  .\dev.ps1
```

Buka **http://localhost:3000**. Butuh Python 3.11+, Node.js 20+, FFmpeg, dan Ollama.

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
