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

1. **`/analyze`** menjalankan analisis suara dan transkripsi secara paralel. Hasil awal langsung dikirim ke
   frontend, jadi pengguna tidak menunggu seluruh proses AI selesai.
2. **`/reframe`** menjalankan Qwen2.5 lewat Ollama. Hasilnya divalidasi dengan JSON Schema dan pemeriksaan kutipan
   terhadap transkrip asli. Bila LLM tidak tersedia, detektor pola Bahasa Indonesia dipakai sebagai cadangan.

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

Muncul bila Skor Stres Akhir (`0,20 × suara + 0,80 × kata`) ≥ 40: jeda 5 atau 10 menit, tiga pertanyaan reflektif
sebelum checkout, dan saran menenangkan diri. Tidak meminta data keuangan apa pun.

### Transkripsi: server utama, browser cadangan

Diputuskan 4 Desember 2026 dari pengukuran di laptop pengembang (CPU, tanpa GPU). Bahan: 4 klip ucapan akting
Bahasa Indonesia, 30 detik, 72 kata (*Indonesian Emotional Speech*, lihat atribusi).

| Mesin | Salah kata (WER) | Waktu untuk 30 detik audio |
|---|---|---|
| faster-whisper `small` int8 di server, 2 thread | 9,7% | 10,3 dtk |
| faster-whisper `base` int8 di server, 2 thread | 30,6% | 3,5 dtk |
| Whisper `base` q8 di browser (WASM, tanpa WebGPU) | 25,0% | ±15 dtk, lebih lama lagi di HP |

- **Utama:** server dengan model `small`. Audio memang harus dikirim ke server untuk model emosi, jadi transkripsi di
  server tidak menambah data yang keluar dari perangkat.
- **Browser:** teks langsung selagi merekam, dan cadangan bila Whisper server gagal.
- **Batas pengukuran ini:** sampelnya kecil, bersih, dan diakting; bukan curhat spontan. VPS 2 vCPU kemungkinan lebih
  lambat daripada laptop. Ulangi `python -m scripts.bench` di VPS; bila terlalu lambat, turunkan ke `base`
  (`ECHO_WHISPER_MODEL=base`) dengan sadar bahwa salah katanya jauh lebih banyak.

## Teknologi

| Komponen | Teknologi |
|:---|:---|
| Frontend | Next.js 15 (static export), React, Tailwind CSS 4 |
| Ruang curhat (PWA) | HTML + JavaScript tanpa framework, Tailwind 4 terkompilasi |
| Teks langsung & cadangan di perangkat | transformers.js + Whisper `base` (WebGPU, cadangan wasm) |
| Animasi logo | Canvas 2D (splash) |
| Backend | Python, FastAPI |
| Audio processing | FFmpeg, NumPy, SciPy |
| Klasifikasi emosi | Random Forest / MLP |
| Transkripsi utama | faster-whisper `small` di server |
| LLM lokal | Ollama, Qwen2.5 3B |
| Suara | ElevenLabs Flash v2.5; `ECHO_TTS_PROVIDER=off` untuk teks saja |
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

Service worker hanya menyimpan cangkang aplikasi, tidak menyimpan hasil analisis maupun request API.

## Struktur project

```text
KeluhApp/
├── backend/
│   ├── app/          # main.py, features.py, transcribe.py, scoring.py, distortions.py, reframe.py, safety.py, voice.py
│   ├── ml/           # training model emosi
│   ├── models/
│   ├── scripts/      # doctor, eval_reframe, bench
│   └── tests/
├── frontend/
│   ├── app/          # landing, /pasang, /tentang (Next.js)
│   ├── components/   # landing/: hero langit, coba, cara kerja, napas
│   └── public/
│       ├── ruang/    # ruang curhat (PWA): app.js, caption, STT Whisper
│       ├── maskot/   # 15 ekspresi Nuvo
│       └── nuvo/     # tepian nuvo untuk transisi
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

## Deployment

Target: VPS 2 vCPU, RAM 8 GB, swap 4 GB.

```bash
sudo DOMAIN=your-domain.duckdns.org EMAIL=your-email@example.com bash deploy/setup_vps.sh
```

Skrip ini memasang Nginx, FFmpeg, Ollama, environment Python, model Whisper, layanan systemd, dan HTTPS.
