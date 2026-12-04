# Keluh App: Detail Teknis

Ringkasan ada di [README](../README.md). Halaman ini untuk yang ingin tahu isi mesinnya.

## Arsitektur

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

### Dua tahap analisis

1. **`/analyze`** (suara) menjalankan analisis nada suara dan transkripsi secara paralel. **`/text`** menerima curhat
   lewat tulisan, tanpa analisis suara. Keduanya mewajibkan persetujuan yang dicatat di server.
2. **`/reframe`** menjalankan Qwen2.5 lewat Ollama. Hasilnya divalidasi dengan JSON Schema dan pemeriksaan kutipan
   terhadap transkrip asli. Bila LLM tidak tersedia, detektor pola Bahasa Indonesia dipakai sebagai cadangan.
   Sesudahnya pesan pendek disusun dari hasil itu (tanpa panggilan model kedua): kartu hasil menampilkan ringkasan
   saja, suaranya dari ElevenLabs menyusul. Pesannya sengaja panjang (±40 dtk audio) agar pengguna merasa didengarkan: ringkasan,
   sudut pandang lain, dan langkah dari model, ditambah kalimat tulisan tangan menurut perasaan dan topik.

### Saat ada yang gagal

| Gangguan | Yang dialami pengguna |
|---|---|
| Mikrofon ditolak | Diminta mengetik; kotak tulis langsung aktif |
| Salinan suara salah dengar | Salinannya tampil di obrolan; pengguna bisa bercerita ulang atau mengetik |
| Ollama mati | Pola pikir dibaca dengan pencocokan pola, diberi keterangan |
| ElevenLabs gagal atau kuota habis | Pesan tampil sebagai tulisan |
| Server tidak bisa dihubungi | Penjelasan dan tombol "Coba lagi"; kartu bantuan tetap muncul bila ada kata krisis |

### Analisis suara

Fitur akustik: MFCC dan delta, pitch (F0), energi, karakteristik spektral, jitter dan dinamika vokal.
Validasi dilakukan per pembicara untuk menghindari *speaker leakage*, termasuk uji lintas bahasa
(latih Inggris, uji Indonesia). Detail di `backend/ml/README.md`.

### 10 distorsi kognitif yang dideteksi

All-or-Nothing Thinking · Overgeneralization · Mental Filtering · Disqualifying the Positive ·
Jumping to Conclusions · Catastrophizing · Emotional Reasoning · Should Statements · Labeling · Personalization

Kalimat yang terdeteksi ditandai langsung di transkrip. Kartu reframing berisi pikiran yang ditemukan, penjelasan
polanya, alternatif yang lebih seimbang, dan satu langkah kecil.

### Stress-Spend Shield

Muncul bila Skor Stres Akhir (`0,20 × suara + 0,80 × kata`; curhat tulisan: kata saja) ≥ 40: jeda 5 atau 10 menit, tiga pertanyaan reflektif
sebelum checkout, dan saran menenangkan diri. Tidak meminta data keuangan apa pun.

### Transkripsi: hanya di server

Diputuskan 4 Desember 2026 dari pengukuran di laptop pengembang (CPU, tanpa GPU). Bahan: 4 klip ucapan akting
Bahasa Indonesia, 30 detik, 72 kata (*Indonesian Emotional Speech*, lihat atribusi).

| Mesin | Salah kata (WER) | Waktu untuk 30 detik audio |
|---|---|---|
| faster-whisper `small` int8 di server, 2 thread | 9,7% | 10,3 dtk |
| faster-whisper `base` int8 di server, 2 thread | 30,6% | 3,5 dtk |
| Whisper `base` q8 di browser (WASM, tanpa WebGPU) | 25,0% | ±15 dtk, lebih lama lagi di HP |

- **Diputuskan:** transkripsi hanya di server. Whisper di browser (teks berjalan selagi merekam) dilepas pada
  4 Desember: teksnya tersendat dan sering salah, serta mengharuskan unduhan ±80–100 MB di perangkat pengguna.
- **Sahutan selagi merekam:** browser mendeteksi jeda bicara dari keras-pelannya suara (`ruang/stt-local.js`). Tiap jeda,
  potongan ucapan dikirim ke `/sahut` dan disalin Whisper `small` (di GPU bila bisa: ±0,3 dtk, di CPU ±1,5 dtk).
  Sapaan, panggilan "Nuvo", apa kabar, dan sejenisnya dikenali aturan dan disahut seketika. Selebihnya Qwen lokal hanya
  memilih jenisnya (±0,15 dtk di GPU): perasaan dalam curhat. Balasannya kalimat tulisan tangan dengan rekaman baku
  (`app/sahut.py`), diputar sesudah diam ±1,5 dtk dan paling sering tiap 7 dtk. Balasan bebas buatan Qwen dicoba lalu
  dilepas karena sering janggal. Rekaman penuh baru dikirim saat pengguna menekan Selesai (atau mencapai 60 detik).
  Pengenalan diuji pada 23 contoh kalimat; ambang jeda belum diuji dengan mikrofon asli, dan belum diukur di VPS.
- **Tanpa tombol koreksi:** sesudah merekam, proses langsung jalan sampai hasil. Selagi menunggu diputar sapaan
  pendek, ditambah satu lagi bila balasan belum siap (`frontend/public/suara/`, dibuat sekali; tidak ada panggilan ElevenLabs tambahan per curhat).
- **Model:** `small` bawaan (disarankan di VPS). `large-v3-turbo` sedikit lebih akurat (8,3%; pada audio yang
  sengaja diperburuk 22,2% vs 26,4%) tetapi 2–3 kali lebih lambat dan RAM ±1,9 GB.
- **Batas pengukuran ini:** sampelnya kecil, bersih, dan diakting; bukan curhat spontan. VPS 2 vCPU kemungkinan lebih
  lambat daripada laptop. Ulangi `python -m scripts.bench` di VPS; bila terlalu lambat, turunkan ke `base`
  (`ECHO_WHISPER_MODEL=base`) dengan sadar bahwa salah katanya jauh lebih banyak.

## Teknologi

| Komponen | Teknologi |
|:---|:---|
| Frontend | Next.js 15 (static export), React, Tailwind CSS 4 |
| Ruang curhat (PWA) | HTML + JavaScript tanpa framework, Tailwind 4 terkompilasi |
| Animasi logo | Canvas 2D (splash) |
| Backend | Python, FastAPI |
| Audio processing | FFmpeg, NumPy, SciPy |
| Klasifikasi emosi | Random Forest / MLP |
| Transkripsi utama | faster-whisper `small` di server |
| LLM lokal | Ollama, Qwen2.5 3B |
| Suara | ElevenLabs Eleven v3, suara Jessica; tawa hanya untuk kabar baik atau cerita ringan. `ECHO_TTS_PROVIDER=off` untuk teks saja |
| PWA | Web App Manifest, service worker sendiri |
| Server | Nginx, systemd, Let's Encrypt |
| Pengujian | Pytest, TypeScript |

## Privasi

| Mekanisme | Implementasi |
|:---|:---|
| Pemrosesan audio | Pipa FFmpeg di memori (file sementara hanya cadangan, langsung dihapus) |
| Penyimpanan sesi | RAM, TTL 30 menit |
| Penghapusan data | Endpoint DELETE |
| Cache API | `Cache-Control: no-store` |
| Log akses | Dinonaktifkan |
| Inferensi AI | Analisis di infrastruktur sendiri; hanya teks balasan dikirim ke ElevenLabs untuk dibacakan |
| Riwayat ruang curhat | `localStorage` perangkat, bisa dihapus dari Pengaturan |
| Permintaan ke pihak lain dari browser | Google Fonts (tanpa data cerita) |

Service worker hanya menyimpan cangkang aplikasi, tidak menyimpan hasil analisis maupun request API.

## Struktur project

```text
KeluhApp/
├── backend/
│   ├── app/          # main.py, features.py, transcribe.py, scoring.py, distortions.py, reframe.py, safety.py, voice.py
│   ├── ml/           # training model emosi (sudah selesai; disimpan sebagai bukti)
│   ├── models/
│   ├── scripts/      # doctor, eval_reframe, bench
│   └── tests/
├── frontend/
│   ├── app/          # landing, /pasang, /tentang (Next.js)
│   ├── components/   # landing/: hero langit, coba, cara kerja, napas
│   └── public/
│       ├── ruang/    # ruang curhat: app.js, api.js, hasil.js, perekam
│       ├── maskot/   # ekspresi Nuvo
│       ├── nuvo/     # tepian nuvo untuk transisi
│       └── sw.js     # satu service worker untuk seluruh situs
├── deploy/           # nginx, systemd, setup_vps.sh, duckdns.sh
├── docs/
├── dev.sh
└── dev.ps1
```

## Pengujian

```bash
cd backend && pytest -q                                  # backend
cd frontend && npm run typecheck && npm run build        # frontend
cd backend && python -m scripts.eval_reframe --show      # kualitas reframing (juga: --set heldout, --no-llm)
```

## Latensi (simulasi VPS di laptop)

Diukur 4 Desember 2026 dengan klip 45 detik (sebelum jawaban model dipendekkan dan panggilan kedua dilepas): proses API dibatasi 2 core fisik, Whisper `small` 2 thread, Ollama
`qwen2.5:3b` hanya CPU 2 thread. **Bukan angka VPS**; vCPU VPS kemungkinan lebih lambat.

| Tahap | Waktu |
|---|---|
| Decode ffmpeg | 0,1 dtk |
| Model emosi suara | 0,4–0,5 dtk |
| Whisper `small` | 7–10 dtk |
| Ollama reframe (model sudah dimuat) | 42–52 dtk |
| Suara ElevenLabs | belum diukur |
| Reframe pertama sesudah model dimuat ulang | sampai ±2 menit |

Puncak RAM proses API ±0,8 GB; model Ollama ±2,2 GB.

## Deployment

Target: Hostinger KVM 2 (2 vCPU, RAM 8 GB, tanpa GPU), Ubuntu 24.04, swap 4 GB.

```bash
cd frontend && npm ci && npm run build && cd ..
sudo DOMAIN=domainmu.com EMAIL=emailmu@example.com bash deploy/setup_vps.sh
# sesudahnya isi ELEVENLABS_API_KEY dan ELEVENLABS_VOICE_ID di /opt/echomirror/backend/.env, lalu:
sudo systemctl restart echomirror-api
```

Skrip ini memasang Nginx, FFmpeg, Ollama, environment Python, model Whisper, layanan systemd, dan HTTPS.
