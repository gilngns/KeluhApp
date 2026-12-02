<p align="center">
  <img src="frontend/public/logo-keluh.svg" alt="Logo Keluh App" width="112"/>
</p>

<h1 align="center">Keluh App</h1>

<p align="center"><strong>Cerita aja, Awan dengerin.</strong></p>

<p align="center">Ruang kecil untuk mengeluarkan isi pikiran, memahami perasaan, dan menemukan sudut pandang baru.</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/lisensi-MIT-2b7a80" alt="Lisensi MIT"/></a>
  <a href="https://github.com/gilngns/KeluhApp/actions/workflows/ci.yml"><img src="https://github.com/gilngns/KeluhApp/actions/workflows/ci.yml/badge.svg" alt="CI"/></a>
  <img src="https://img.shields.io/badge/Next.js-15-0f2d5c?logo=nextdotjs" alt="Next.js 15"/>
  <img src="https://img.shields.io/badge/FastAPI-Python-0f2d5c?logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/PWA-siap%20dipasang-72d9cc" alt="PWA"/>
  <img src="https://img.shields.io/badge/AI-lokal%2C%20tanpa%20API%20pihak%20ketiga-2d508e" alt="AI lokal"/>
  <img src="https://img.shields.io/badge/SDG-3%20Good%20Health-4C9F38" alt="SDG 3"/>
</p>

<p align="center">
  <img src="docs/images/keluh-banner.png" alt="Keluh App di tiga layar HP: landing, ruang curhat, dan coba satu kalimat" width="100%"/>
</p>

<p align="center">
  <a href="#tampilan">Tampilan</a> ·
  <a href="#cara-pakai-langkah-demi-langkah">Cara Pakai</a> ·
  <a href="#menjalankan-keluh">Menjalankan</a> ·
  <a href="#keamanan">Keamanan</a> ·
  <a href="#kontributor">Kontributor</a> ·
  <a href="#lisensi">Lisensi</a>
</p>

**Keluh App** adalah aplikasi refleksi diri berbasis suara yang membantu pengguna memahami kondisi emosional melalui cerita yang mereka sampaikan. Dengan menggabungkan analisis karakteristik suara, pemahaman bahasa, dan pendekatan Cognitive Behavioral Therapy (CBT), Keluh menghadirkan pengalaman refleksi yang lebih personal.

Tidak perlu menyusun kata-kata yang sempurna. Tidak perlu berpura-pura baik-baik saja.

**Cukup cerita. Awan mendengarkan.**

<p align="center">
  <strong>Techcomfest 2027</strong><br/>
  Web Application Competition · Sub-theme 3<br/>
  Smart Lifestyle & Digital Wellbeing · SDG 3
</p>

---

## Tentang Keluh

Ada kalanya seseorang hanya membutuhkan ruang untuk bercerita tanpa takut dihakimi.

Namun, bercerita saja terkadang belum cukup. Kita juga perlu memahami apa yang sebenarnya sedang kita rasakan dan bagaimana cara memandang suatu masalah dengan lebih seimbang.

Keluh hadir sebagai teman refleksi digital yang membantu pengguna melalui empat tahapan:

| Tahapan | Pengalaman |
|:---|:---|
| **Cerita** | Sampaikan isi pikiran melalui suara atau tulisan |
| **Dengarkan** | Sistem menganalisis karakteristik suara dan memahami cerita |
| **Pahami** | Temukan pola pikir yang mungkin memengaruhi perasaan |
| **Lepaskan** | Dapatkan perspektif baru dan pesan refleksi yang personal |

Keluh bukan tempat untuk menghakimi, melainkan ruang untuk memahami diri sendiri.

---

## Tampilan

Satu halaman, satu langit: landing bergerak dari pagi ke malam, lalu ruang curhat yang tenang untuk bercerita.

<table>
  <tr>
    <td align="center"><img src="docs/images/hp-hero.png" width="230" alt="Hero landing dengan Awan yang bisa ditarik"/><br/><sub><b>Langit pagi</b><br/>Awan melayang dan bisa ditarik</sub></td>
    <td align="center"><img src="docs/images/hp-coba.png" width="230" alt="Coba satu kalimat di landing"/><br/><sub><b>Coba satu kalimat</b><br/>Awan menebak rasa dan membalas</sub></td>
    <td align="center"><img src="docs/images/hp-napas.png" width="230" alt="Latihan napas bareng Awan"/><br/><sub><b>Ruang napas</b><br/>Latihan 4-4-6 bareng Awan</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/hp-ruang.png" width="230" alt="Ruang curhat siap mendengarkan"/><br/><sub><b>Ruang curhat</b><br/>Ketuk bar suara, lalu bicara</sub></td>
    <td align="center"><img src="docs/images/hp-chat.png" width="230" alt="Percakapan di ruang curhat"/><br/><sub><b>Percakapan</b><br/>Balasan bisa didengarkan</sub></td>
    <td align="center"><img src="docs/images/hp-stat.png" width="230" alt="Statistik mood dan rem belanja"/><br/><sub><b>Statistik mood</b><br/>7 hari terakhir dan rem belanja</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/desktop-landing.png" width="49%" alt="Landing Keluh App di desktop"/>
  <img src="docs/images/desktop-ruang.png" width="49%" alt="Ruang curhat di desktop dengan Dynamic Island statistik mood"/>
</p>

Detail yang membuat Keluh terasa hidup:

- **Transisi awan.** Masuk dan keluar ruang curhat ditutup tepian awan yang membelah, dengan logo yang tersusun dari partikel.
- **Live caption.** Kata-kata muncul di bawah bar suara mengikuti tempo bicaramu, ditranskripsi langsung di perangkat.
- **Dynamic Island (desktop).** Statistik mood dan rem belanja terbuka halus saat kursor diarahkan ke pulau di atas layar.
- **Mode biru tua** untuk malam hari, dan semua animasi tetap ringan karena hanya menggeser transform dan opacity.

---

## Cara Pakai: Langkah demi Langkah

<table>
  <tr>
    <td width="250" align="center"><img src="docs/images/hp-hero.png" width="220" alt="Langkah 1"/></td>
    <td>
      <h3>1 · Buka Keluh App</h3>
      Buka halaman utama. Awan menyapa dari langit pagi. Tarik Awan-nya kalau mau, dia akan memantul pulang.
      Tekan <b>Mulai cerita</b> untuk langsung masuk, atau <b>Coba dulu di sini</b> untuk mencoba tanpa mikrofon.
    </td>
  </tr>
  <tr>
    <td width="250" align="center"><img src="docs/images/hp-coba.png" width="220" alt="Langkah 2"/></td>
    <td>
      <h3>2 · Coba satu kalimat</h3>
      Lengkapi kalimat <i>"Hari ini aku …"</i> atau pilih contoh seperti <i>capek, kerjaan numpuk</i>.
      Awan berganti ekspresi, garis gelombang di belakang ikut berubah warna, lalu Awan membalas.
    </td>
  </tr>
  <tr>
    <td width="250" align="center"><img src="docs/images/hp-napas.png" width="220" alt="Langkah 3"/></td>
    <td>
      <h3>3 · Belum siap cerita? Napas dulu</h3>
      Tekan <b>Mulai napas bareng Awan</b>. Ikuti lingkaran yang mengembang dan mengempis:
      tarik 4 detik, tahan 4 detik, hembuskan 6 detik, tiga putaran.
    </td>
  </tr>
  <tr>
    <td width="250" align="center"><img src="docs/images/hp-ruang.png" width="220" alt="Langkah 4"/></td>
    <td>
      <h3>4 · Masuk ruang curhat dan bicara</h3>
      Awan menutup layar sebentar, lalu ruang curhat terbuka. Ketuk bar suara di tengah dan ceritakan isi pikiranmu
      selama 30–45 detik. Kata-katamu muncul sebagai live caption. Lebih nyaman menulis? Ketik di kolom bawah.
    </td>
  </tr>
  <tr>
    <td width="250" align="center"><img src="docs/images/hp-chat.png" width="220" alt="Langkah 5"/></td>
    <td>
      <h3>5 · Baca atau dengarkan balasannya</h3>
      Ceritamu tersimpan sebagai obrolan. Tekan <b>Dengarkan suara</b> untuk mendengar balasan.
      Riwayat tersusun per tanggal di sidebar: <i>Hari ini, Kemarin, 7 hari terakhir</i>.
    </td>
  </tr>
  <tr>
    <td width="250" align="center"><img src="docs/images/hp-stat.png" width="220" alt="Langkah 6"/></td>
    <td>
      <h3>6 · Lihat statistik mood</h3>
      Buka <b>Pengaturan → Statistik mood &amp; rem belanja</b>. Ketuk bar per hari untuk melihat jam bercerita,
      suasana hati, dan status rem belanja. Di desktop, arahkan kursor ke Dynamic Island di atas layar.
    </td>
  </tr>
  <tr>
    <td width="250" align="center"><img src="frontend/public/icons/icon-192.png" width="96" alt="Ikon Keluh App"/></td>
    <td>
      <h3>7 · Pasang di layar utama (PWA)</h3>
      <b>Android / Chrome:</b> menu ⋮ → <i>Tambahkan ke layar utama</i> → <i>Instal</i>.<br/>
      <b>iPhone / Safari:</b> tombol Bagikan → <i>Tambah ke Layar Utama</i> → <i>Tambah</i>.<br/>
      Keluh terbuka layar penuh, tanpa toko aplikasi.
    </td>
  </tr>
  <tr>
    <td width="250" align="center">🗑️</td>
    <td>
      <h3>8 · Hapus kapan saja</h3>
      Hapus satu obrolan lewat ikon tempat sampah, atau semuanya lewat <b>Hapus semua riwayat</b>.
      Keluh selalu menanyakan <i>"Hapus permanen?"</i> lebih dulu. Riwayat di ruang curhat hanya tersimpan di perangkatmu.
    </td>
  </tr>
</table>

> **Catatan versi ini:** ruang curhat (PWA) menyimpan riwayat di perangkat dan memakai balasan contoh. Analisis suara,
> deteksi distorsi kognitif, dan kartu reframing lengkap berjalan di backend (lihat [Di Balik Layar](#di-balik-layar)).

---

## Pengalaman Pengguna

### 01 — Ruang untuk Bercerita

Antarmuka percakapan dirancang sederhana agar pengguna dapat langsung memulai cerita tanpa proses yang rumit.

- Rekam cerita menggunakan mikrofon.
- Ceritakan pengalaman selama 30–45 detik.
- Gunakan input teks sebagai alternatif.
- Lihat riwayat cerita sebelumnya.
- Mulai percakapan baru kapan saja.

### 02 — Awan Mendengarkan

Di balik pengalaman yang sederhana, Keluh menjalankan dua proses analisis secara paralel.

**Analisis Suara**

Mengidentifikasi karakteristik akustik seperti:
- MFCC dan delta features.
- Pitch dan fundamental frequency.
- Energi suara.
- Spectral characteristics.
- Jitter dan dinamika vokal.

**Analisis Cerita**

Menggunakan speech-to-text dan pemrosesan bahasa untuk memahami isi cerita, termasuk kemungkinan pola distorsi kognitif.

### 03 — Memahami Perasaan

Keluh membantu pengguna mengenali pola pikir yang mungkin kurang membantu melalui pendekatan CBT.

Terdapat 10 kategori distorsi kognitif yang dideteksi:

- All-or-Nothing Thinking
- Overgeneralization
- Mental Filtering
- Disqualifying the Positive
- Jumping to Conclusions
- Catastrophizing
- Emotional Reasoning
- Should Statements
- Labeling
- Personalization

Kalimat yang terdeteksi akan ditandai langsung pada transkrip agar pengguna dapat memahami konteksnya.

### 04 — Perspektif Baru

Setelah proses analisis, Keluh menghadirkan kartu reframing yang membantu pengguna melihat situasi dari sudut pandang berbeda.

Hasilnya mencakup:
- Pikiran yang berhasil diidentifikasi.
- Penjelasan pola berpikir.
- Alternatif pemikiran yang lebih seimbang.
- Saran kecil yang dapat dilakukan.

### 05 — Statistik Mood

Keluh menyediakan ruang untuk melihat kembali perjalanan refleksi melalui tampilan statistik mood.

Pengguna dapat melihat gambaran riwayat refleksi tanpa harus mengingat seluruh cerita yang pernah disampaikan.

### 06 — Stress-Spend Shield

Ketika indikator stres berada pada tingkat tertentu, Keluh menghadirkan pengingat untuk mengambil jeda sebelum melakukan pembelian impulsif.

Fitur ini meliputi:
- Timer jeda 5 atau 10 menit.
- Tiga pertanyaan reflektif sebelum checkout.
- Saran aktivitas untuk membantu menenangkan diri.

Tidak memerlukan koneksi rekening bank ataupun pengumpulan informasi keuangan.

---

## Di Balik Layar

Keluh menggabungkan beberapa teknologi AI yang berjalan pada infrastruktur mandiri.

### Architecture

```mermaid
flowchart TB
    A["User"]
    B["Keluh Web App<br/>Next.js 15"]

    subgraph SERVER["Self-hosted VPS"]
        C["Nginx"]
        D["FastAPI"]

        subgraph PIPELINE["Audio Analysis"]
            E["FFmpeg"]
            F["MFCC + Prosody"]
            G["Emotion Model"]
            H["faster-whisper"]
        end

        I["Cognitive Distortion Detector"]
        J["Ollama · Qwen2.5"]
        K["Session Storage · RAM"]
    end

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    E --> H
    G --> D
    H --> D
    D --> I
    I --> J
    J --> D
    D <--> K
    D --> B
```

### Dua Tahap Analisis

**Tahap 1 — Analyze**

Endpoint `/analyze` menjalankan analisis suara dan transkripsi secara paralel.

Hasil awal langsung dikirim ke frontend sehingga pengguna tidak perlu menunggu seluruh proses AI selesai.

**Tahap 2 — Reframe**

Endpoint `/reframe` menjalankan pemrosesan bahasa menggunakan Qwen2.5 melalui Ollama.

Hasilnya divalidasi menggunakan JSON Schema dan pemeriksaan kutipan terhadap transkrip asli.

Apabila LLM tidak tersedia, sistem menggunakan detektor pola Bahasa Indonesia sebagai alternatif.

---

## Teknologi yang Digunakan

| Komponen | Teknologi |
|:---|:---|
| Frontend | Next.js 15 (static export), React, Tailwind CSS 4 |
| Ruang curhat (PWA) | HTML + JavaScript tanpa framework, Tailwind 4 terkompilasi |
| Speech-to-text di perangkat | transformers.js + Whisper (WebGPU, cadangan wasm) |
| Animasi logo | Canvas 2D (splash), Remotion (video) |
| Backend | Python, FastAPI |
| Audio Processing | FFmpeg, NumPy, SciPy |
| Feature Extraction | MFCC, Prosody, Spectral Analysis |
| Emotion Classification | Random Forest / MLP |
| Speech Recognition | faster-whisper |
| Local LLM | Ollama, Qwen2.5 3B |
| Voice Synthesis | F5-TTS |
| PWA | Web App Manifest, Custom Service Worker |
| Web Server | Nginx |
| Deployment | Linux VPS, systemd, Let's Encrypt |
| Testing | Pytest, TypeScript |

### Dataset

Model analisis suara dikembangkan menggunakan beberapa dataset penelitian:

- RAVDESS
- CREMA-D
- IndoWaveSentiment
- Indonesian Emotional Speech (Actor subset)

Validasi dilakukan per pembicara, termasuk uji lintas bahasa (latih Inggris, uji Indonesia). Dataset digunakan
sesuai ketentuan lisensi masing-masing dan tidak didistribusikan ulang di repo ini (lihat [Atribusi](#atribusi-dataset--model)).

---

## Privasi adalah Prioritas

Cerita yang disampaikan pengguna merupakan informasi personal. Karena itu, Keluh dirancang dengan pendekatan privacy-first.

| Mekanisme | Implementasi |
|:---|:---|
| Audio processing | In-memory FFmpeg pipe |
| Session storage | RAM |
| Session expiration | TTL 30 menit |
| Data deletion | Endpoint DELETE |
| API caching | Cache-Control: no-store |
| Access logging | Dinonaktifkan |
| AI inference | Infrastruktur sendiri |
| Third-party AI API | Tidak digunakan |

Audio diproses di memori lewat pipa ffmpeg; file sementara hanya dipakai sebagai cadangan bila pipa gagal dan langsung dihapus. Data sesi berada di memori server dan dihapus ketika sesi diakhiri atau kedaluwarsa.

Di sisi pengguna, riwayat ruang curhat dan catatan momen hanya tersimpan di `localStorage` perangkat, tidak dikirim ke server, dan bisa dihapus dari Pengaturan.

Frontend menggunakan static export, sementara service worker hanya menyimpan aset aplikasi dan tidak menyimpan hasil analisis maupun request API.

---

## Menjalankan Keluh

### Prasyarat

- Python 3.10+
- Node.js 20+
- FFmpeg
- Ollama

### 1. Clone Repository

```bash
git clone https://github.com/gilngns/KeluhApp.git
cd KeluhApp
```

### 2. Siapkan Local LLM

```bash
ollama pull qwen2.5:3b
```

### 3. Instalasi

**Linux / macOS**

```bash
./dev.sh setup
./dev.sh
```

**Windows PowerShell**

```powershell
.\dev.ps1 setup
.\dev.ps1
```

Script setup akan membuat virtual environment, memasang dependensi, dan memeriksa lingkungan pengembangan.

### 4. Akses Aplikasi

| Layanan | URL |
|:---|:---|
| Keluh App | http://localhost:3000 |
| Tentang & Model Metrics | http://localhost:3000/tentang/ |
| API Documentation | http://localhost:8000/api/docs |

---

## Struktur Project

```text
KeluhApp/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── features.py
│   │   ├── transcribe.py
│   │   ├── scoring.py
│   │   ├── distortions.py
│   │   ├── reframe.py
│   │   ├── safety.py
│   │   └── voice.py
│   │
│   ├── ml/
│   ├── models/
│   ├── scripts/
│   └── tests/
│
├── frontend/
│   ├── app/                 # landing, /pasang, /tentang (Next.js)
│   ├── components/
│   │   └── landing/         # hero langit, coba, cara kerja, napas
│   ├── lib/
│   ├── motion/              # animasi logo (Remotion)
│   ├── public/
│   │   ├── ruang/           # ruang curhat (PWA): app.js, caption, STT Whisper
│   │   ├── maskot/          # 15 ekspresi Awan
│   │   ├── awan/            # tepian awan untuk transisi
│   │   └── awan-transisi.js
│   └── scripts/
│
├── deploy/
│   ├── nginx/
│   ├── systemd/
│   ├── setup_vps.sh
│   └── duckdns.sh
│
├── dev.sh
├── dev.ps1
└── README.md
```

---

## Pengujian & Evaluasi

Keluh tidak hanya mengandalkan hasil model, tetapi juga melakukan pengujian terhadap proses analisisnya.

**Backend**

```bash
cd backend
pytest -q
```

**Frontend**

```bash
cd frontend
npm run typecheck
npm run build
```

**Evaluasi Reframing**

```bash
cd backend

python -m scripts.eval_reframe --show
python -m scripts.eval_reframe --set heldout
python -m scripts.eval_reframe --no-llm
```

Evaluasi model suara menggunakan validasi berdasarkan pembicara untuk mengurangi risiko speaker leakage.

---

## Deployment

Keluh dirancang untuk berjalan pada VPS mandiri.

| Resource | Spesifikasi |
|:---|:---|
| CPU | 2 vCPU |
| RAM | 8 GB |
| Swap | 4 GB |
| Web Server | Nginx |
| Backend | FastAPI |
| AI Runtime | Ollama |

Build frontend:

```bash
cd frontend
npm install
npm run build
```

Deploy ke VPS:

```bash
sudo DOMAIN=your-domain.duckdns.org \
EMAIL=your-email@example.com \
bash deploy/setup_vps.sh
```

Deployment script menangani instalasi Nginx, FFmpeg, Ollama, Python environment, model Whisper, systemd, dan HTTPS.

---

## Atribusi Dataset & Model

Model emosi suara dilatih dari dataset berikut. Sebagian berlisensi non-komersial; Keluh App dibuat untuk kompetisi
dan riset, bukan produk komersial. Dataset tidak didistribusikan ulang di repo ini.

- **RAVDESS**: Livingstone, S. R., & Russo, F. A. (2018). *The Ryerson Audio-Visual Database of Emotional Speech and
  Song (RAVDESS)*. PLoS ONE 13(5): e0196391. https://doi.org/10.1371/journal.pone.0196391.
  Data: https://doi.org/10.5281/zenodo.1188976 (CC BY-NC-SA 4.0).
- **CREMA-D**: Cao, H., Cooper, D. G., Keutmann, M. K., Gur, R. C., Nenkova, A., & Verma, R. (2014).
  *CREMA-D: Crowd-sourced Emotional Multimodal Actors Dataset*. IEEE Transactions on Affective Computing 5(4)
  (Open Database License).
- **IndoWaveSentiment**: Bustamin, A., Rizky, A. M., Warni, E., Areni, I. S., & Indrabayu (2024).
  *IndoWaveSentiment: Indonesian Audio Dataset for Emotion Classification* (Version 1). Mendeley Data.
  https://doi.org/10.17632/j9ytfdzy27.1 (CC BY 4.0). Universitas Hasanuddin. Kelas *disappointed* dipetakan ke *sad*.
- **Indonesian Emotional Speech** (hanya subset *Actor*): Amalia, A., Tanaka, V. A., Lydia, M. S., & Rangkuti, R. P.
  (2026). *Indonesian Emotional Speech from Counseling Sessions, University Students, and Theater Actors*
  (Version 1). Mendeley Data. https://doi.org/10.17632/d65tc8fwcg.1 (CC BY 4.0). Universitas Sumatera Utara.

Model lain: [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT, bobot Whisper dari OpenAI),
[Qwen2.5](https://huggingface.co/Qwen) via [Ollama](https://ollama.com), dan Whisper di perangkat lewat
[transformers.js](https://github.com/huggingface/transformers.js) (Apache-2.0).

Suara "Pesan untukmu":

- **F5-TTS**: Chen, Y., dkk. (2024). *F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching*.
  https://github.com/SWivid/F5-TTS (kode MIT). Bobot Bahasa Indonesia:
  [Eempostor/F5-TTS-INDO-FINETUNE-V2](https://huggingface.co/Eempostor/F5-TTS-INDO-FINETUNE-V2) (**CC BY-NC 4.0**,
  non-komersial). Vocoder [Vocos](https://huggingface.co/charactr/vocos-mel-24khz) (MIT).
- **Rekaman referensi suara** (`tts/suara/`): aktris "f" dari *Indonesian Emotional Speech* (Amalia dkk., 2026,
  CC BY 4.0), dipotong dan dibersihkan dari derau. Detail per file di `tts/suara/SUMBER.md`.

---

## Batasan & Etika

Keluh merupakan aplikasi refleksi diri, bukan alat diagnosis medis atau psikologis.

Hasil analisis suara dan teks merupakan indikator eksperimental yang dapat memiliki kesalahan interpretasi. Dataset emosi
sebagian besar berisi ucapan akting, jadi skor suara dibaca sebagai indikator ketegangan vokal, bukan label klinis.
Detailnya ada di `backend/ml/README.md`.

Ketika sistem mendeteksi sinyal krisis, penanganan keselamatan diprioritaskan di atas hasil refleksi biasa. Aplikasi menampilkan informasi bantuan [Healing119](https://www.healing119.id/) (119 ekstensi 8) dan menonaktifkan pesan AI personal.

---

## Keamanan

Menemukan celah keamanan atau privasi? **Jangan buka Issue publik.** Laporkan lewat tab
**Security → Report a vulnerability** di repo ini. Cakupan, cara melapor, dan waktu tanggapan ada di
[SECURITY.md](SECURITY.md).

---

## Kontributor

<a href="https://github.com/gilngns/KeluhApp/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=gilngns/KeluhApp" alt="Kontributor Keluh App"/>
</a>

| | Kontributor | Peran |
|:---:|:---|:---|
| <img src="https://github.com/gilngns.png" width="56" alt="gilngns"/> | [gilngns](https://github.com/gilngns) | Backend, machine learning, pipeline AI |
| <img src="https://github.com/azbytex.png" width="56" alt="azbytex"/> | [azbytex](https://github.com/azbytex) | Frontend, UI/UX, PWA ruang curhat |

**Mau ikut berkontribusi?**

1. Fork repo ini, lalu buat branch dari `main`: `git checkout -b fitur/nama-fitur`.
2. Satu commit untuk satu perubahan, dengan judul yang jelas dalam Bahasa Indonesia.
3. Pastikan `pytest -q` (backend) serta `npm run typecheck` dan `npm run build` (frontend) lulus.
4. Buka Pull Request ke `main` dan jelaskan apa yang berubah beserta tangkapan layarnya.

Aturan yang dijaga: semua AI tetap lokal, tidak ada log berisi isi curhatan, dan semua teks UI memakai Bahasa Indonesia yang hangat.

---

## Lisensi

Kode Keluh App dirilis dengan [Lisensi MIT](LICENSE). Dataset, bobot model, dan rekaman suara pihak ketiga
mengikuti lisensinya masing-masing (lihat [Atribusi Dataset & Model](#atribusi-dataset--model)); sebagian di antaranya
hanya untuk penggunaan non-komersial.

---

## Project

**Keluh App**  
*Cerita aja, Awan dengerin.*

Dikembangkan untuk:

- Techcomfest 2027
- Web Application Competition
- Smart Lifestyle & Digital Wellbeing
- Sustainable Development Goal 3 — Good Health and Well-being

---

<p align="center">
  <strong>Tidak semua hal harus dipendam sendiri.</strong><br/>
  Cerita aja. Awan dengerin.
</p>
