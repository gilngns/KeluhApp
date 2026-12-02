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
| Frontend | Next.js 15, React, Tailwind CSS 4 |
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
- TESS
- CREMA-D
- IndoWaveSentiment
- Indonesian Emotional Speech (Actor subset)

Dataset digunakan sesuai ketentuan lisensi masing-masing.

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

Audio tidak ditulis sebagai file sementara ke disk. Data sesi berada di memori server dan dihapus ketika sesi diakhiri atau kedaluwarsa.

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
│   ├── app/
│   ├── components/
│   ├── lib/
│   ├── public/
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

## Keamanan & Batasan

Keluh merupakan aplikasi refleksi diri, bukan alat diagnosis medis atau psikologis.

Hasil analisis suara dan teks merupakan indikator eksperimental yang dapat memiliki kesalahan interpretasi.

Ketika sistem mendeteksi sinyal krisis, penanganan keselamatan diprioritaskan di atas hasil refleksi biasa. Aplikasi menampilkan informasi bantuan Healing119 (119 ekstensi 8) dan menonaktifkan pesan AI personal.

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
