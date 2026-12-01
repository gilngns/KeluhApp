# EchoMirror

Web app refleksi diri berbasis suara yang menjaga privasi. Pengguna bercerita 30–45 detik, lalu
EchoMirror membandingkan **ketegangan nada suara** dengan **isi kata-kata**, menandai kalimat yang
mengandung **distorsi kognitif** (CBT), dan memberi kartu *reframing* yang bisa dibacakan. Kedua skor
digabung menjadi **Skor Stres Akhir**; bila sedang/tinggi, muncul **Stress-Spend Shield** (rem jeda belanja
impulsif) karena stres sering berujung belanja atau jajan dadakan yang kemudian disesali.
Seluruh AI berjalan di VPS sendiri (tanpa API pihak ketiga). Data hidup hanya di RAM dan dihapus
saat sesi diakhiri.

Techcomfest 2027, Web Application Competition, Sub-tema 3 (Smart Lifestyle & Digital Wellbeing, SDG 3).

## Arsitektur

```
Browser (Next.js statis)                         VPS 8 GB / 2 core
┌───────────────────────────┐   HTTPS   ┌──────────────────────────────────────────────┐
│ MediaRecorder + WebAudio  │──────────▶│ Nginx ── /        → file statis (out/)        │
│ Riak air (level mic)      │           │       └─ /api/    → FastAPI :8000 (1 worker)  │
│ Dashboard cermin          │◀──────────│                                              │
│ SpeechSynthesis (TTS lokal)│          │  /analyze ─┬─ ffmpeg → 16 kHz mono (pipe, RAM) │
│ Ekspor .md / PDF (print)  │           │            ├─ [paralel] MFCC+prosodi → RF/MLP │
└───────────────────────────┘           │            └─ [paralel] faster-whisper int8   │
                                        │  /reframe  ─── Ollama qwen2.5:3b (JSON schema)│
                                        │                + detektor pola (cadangan)     │
                                        │  Sesi: dict di RAM, TTL 30 mnt, DELETE = hapus │
                                        └──────────────────────────────────────────────┘
```

| Komponen | Teknologi | Lokasi |
|---|---|---|
| Frontend | Next.js 15 (static export) + Tailwind CSS 4, UI custom tanpa template | `frontend/` |
| API | FastAPI, satu proses | `backend/app/main.py` |
| Fitur akustik | MFCC, delta, energi, spektral, F0/jitter, ditulis sendiri dengan NumPy/SciPy | `backend/app/features.py` |
| Model emosi suara | Random Forest / MLP, dilatih sendiri dari RAVDESS + CREMA-D + IndoWaveSentiment + aktor Indonesia | `backend/ml/train_emotion.py` |
| Speech-to-text | faster-whisper int8 (`small` di laptop dev; `base` atau `small` di VPS, diputuskan dari `bench.py`) | `backend/app/transcribe.py` |
| Skor Stres Akhir | `0,40 × tekanan suara + 0,60 × beban kata` | `backend/app/scoring.py` |
| Stress-Spend Shield | Aktif bila skor akhir ≥ 40: timer jeda 5/10 menit, 3 pertanyaan sebelum checkout, saran menenangkan diri dari LLM. Tanpa data keuangan | `scoring.py`, `frontend/components/SpendShield.tsx` |
| LLM lokal | Ollama `qwen2.5:3b`, output dikunci JSON Schema | `backend/app/reframe.py` |
| Distorsi kognitif | 10 jenis, katalog + pola Bahasa Indonesia (termasuk bahasa gaul) | `backend/app/distortions.py` |
| Keamanan | Deteksi sinyal krisis → kartu Healing119 (119 ext 8) | `backend/app/safety.py` |
| Pesan untukmu (suara) | LLM menulis 1 kalimat empati + 1 saran (dipagari), sisanya kerangka tetap + reframe tervalidasi. Dibacakan F5-TTS Indonesia lokal dengan emosi suara per kalimat (sedih/netral/hangat/senang), selama disiapkan tampil kerangka (skeleton), lalu teks & suara muncul bersamaan sebagai satu audio. Kalimat baku disuarakan sekali saat server menyala (cache). Model LLM dilepas dari VRAM sebelum F5 jalan (GPU 4 GB tidak muat keduanya). Tanpa layanan suara: tampil sebagai teks. Tidak dibuat saat ada sinyal krisis | `backend/app/voice.py`, `tts/`, `frontend/components/VoiceMessage.tsx` |

### Keputusan desain yang layak diceritakan ke juri

- **Dua tahap respons.** `/analyze` (emosi suara + transkrip) selesai lebih dulu dan dashboard langsung
  tampil; `/reframe` (LLM) menyusul. Pengguna tidak menatap layar loading selama LLM berpikir.
- **LLM tidak dipercaya buta.** Output dipaksa sesuai JSON Schema (constrained decoding Ollama), lalu
  divalidasi lagi: id distorsi harus ada di katalog, kutipan harus benar-benar ada di transkrip
  (dijangkarkan ke offset karakter untuk highlight). Kutipan halusinasi dibuang.
- **Tetap jalan saat LLM mati.** Detektor pola Bahasa Indonesia jadi cadangan otomatis.
- **Train = serve.** Training dan produksi memakai fungsi decode (ffmpeg) dan fitur yang sama persis.
  Versi fitur disimpan di file model; model lama ditolak bila fitur berubah.
- **Evaluasi jujur.** Cross-validation per pembicara (aktor di data uji tidak pernah dilihat saat training).
- **Privasi teknis, bukan sekadar klaim.** Audio di-decode lewat pipe (tidak pernah ditulis ke disk), dibuang
  setelah dianalisis; sesi hanya di RAM dengan TTL; Nginx `access_log off`; uvicorn `--no-access-log`;
  font di-host sendiri oleh `next/font` (browser tidak menghubungi Google); TTS memakai suara lokal browser;
  menutup tab ikut menghapus sesi (`fetch keepalive` saat `pagehide`).
- **Hemat RAM.** Frontend diekspor statis, jadi tidak ada proses Node di VPS. Mikrofon direkam tanpa
  AGC/noise-suppression browser agar dinamika suara asli tidak diratakan.

## Struktur monorepo

```
echomirror/
├── backend/
│   ├── app/            # FastAPI + pipeline AI
│   ├── ml/             # skrip training model emosi + panduan dataset
│   ├── models/         # emotion.joblib (hasil training)
│   ├── scripts/        # doctor.py (cek setup), eval_reframe.py (kualitas LLM), bench.py (latensi)
│   └── tests/          # pytest (unit + alur API)
├── frontend/
│   ├── app/            # layout, halaman, CSS (Tailwind 4 @theme)
│   ├── components/     # Pond (riak), RecordStage, Dashboard, ReframeCard, dll.
│   └── lib/            # api, recorder hook, ekspor, TTS
├── deploy/             # nginx, systemd, setup_vps.sh, duckdns.sh
├── dev.sh / dev.ps1    # jalankan backend + frontend sekaligus (Linux/macOS / Windows)
└── .github/workflows/  # CI: pytest + typecheck + build
```

## Menjalankan di laptop (development)

Prasyarat: Python 3.10+, Node 20+, ffmpeg, [Ollama](https://ollama.com).

**Cara cepat**

```bash
ollama pull qwen2.5:3b
./dev.sh setup      # Windows PowerShell: .\dev.ps1 setup
./dev.sh            # Windows PowerShell: .\dev.ps1
```

`setup` membuat venv, memasang dependensi backend + frontend, lalu menjalankan pengecek lingkungan.
Untuk cek ulang kapan saja (dan uji Whisper + Ollama sungguhan):

```bash
cd backend && python -m scripts.doctor --full
```

Halaman yang tersedia: http://localhost:3000 (aplikasi) dan http://localhost:3000/tentang/
(metrik model untuk juri: akurasi, confusion matrix, pipeline, daftar distorsi).

**Cara manual**

```bash
# 1. LLM lokal
ollama pull qwen2.5:3b

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000       # dokumentasi API: http://localhost:8000/api/docs

# 3. Frontend (terminal lain)
cd frontend
npm install
npm run dev                                     # http://localhost:3000
```

**Suara "Pesan untukmu" (opsional, butuh GPU NVIDIA):** pasang layanan suara sekali sesuai
[`tts/README.md`](tts/README.md); `.\dev.ps1` lalu ikut menyalakannya di port 8100. Tanpa itu, pesan tampil sebagai teks.

Tanpa `backend/models/emotion.joblib`, skor suara memakai heuristik prosodi (UI menandainya).
Untuk melatih model sungguhan, ikuti [`backend/ml/README.md`](backend/ml/README.md).

### PWA (pasang di HP)

Manifest (`frontend/public/manifest.webmanifest`), ikon (`frontend/scripts/make_icons.py`), dan service worker
buatan sendiri (`frontend/public/sw.js`, tanpa library tambahan). SW hanya menyimpan cangkang aplikasi (HTML,
JS/CSS, ikon). **`/api/*`, request non-GET, dan origin lain tidak pernah disentuh**, dan API mengirim
`Cache-Control: no-store`, jadi rekaman, transkrip, dan hasil analisis tidak pernah masuk cache. Halaman
`/pasang/` menangani `beforeinstallprompt` (Chrome/Edge/Android) dan memberi panduan iOS "Tambahkan ke Layar
Utama", dengan tombol "Langsung pakai sekarang" untuk yang tidak mau memasang.

SW sengaja tidak aktif di `next dev`. Untuk mencoba PWA di laptop:

```powershell
.\dev.ps1 pwa      # build statis + sajikan out/ di http://localhost:3000 (Linux/macOS: ./dev.sh pwa)
```

Di HP, mikrofon dan PWA butuh HTTPS, jadi uji di HP setelah deploy ke VPS (Let's Encrypt).

### Mengukur kualitas LLM

```bash
cd backend
python -m scripts.eval_reframe --show        # 26 curhatan uji: recall, akurasi label, temuan palsu/tambahan, latensi
python -m scripts.eval_reframe --set heldout # hanya set tertahan (tidak pernah dipakai menyusun pola)
python -m scripts.eval_reframe --no-llm      # pembanding: detektor kata kunci saja
```

Jalankan setiap kali prompt atau model diganti. Ada dua set: `CASES` (dipakai menyusun pola kata kunci,
jadi skornya terlalu optimis) dan `HELDOUT` (angka yang jujur). Tambahkan curhatan nyata yang sudah
dianonimkan ke `HELDOUT`. LLM memakai `seed` tetap, jadi transkrip yang sama selalu memberi hasil yang sama
dan dua versi prompt bisa dibandingkan langsung.

### Tes

```bash
cd backend && pytest -q          # 41 tes: fitur audio, pitch tracker, decode webm/opus, distorsi, anchor kutipan, sesi, API
cd frontend && npm run typecheck && npm run build
```

## Deploy ke VPS

```bash
# di laptop: build frontend statis
cd frontend && npm install && npm run build      # hasil: frontend/out/

# kirim repo (termasuk frontend/out dan backend/models/emotion.joblib) ke VPS, lalu:
sudo DOMAIN=namakamu.duckdns.org EMAIL=kamu@mail.com bash deploy/setup_vps.sh
```

Skrip ini memasang Nginx, ffmpeg, swap 4 GB, Ollama + model, venv Python, mengunduh Whisper,
service systemd, dan HTTPS Let's Encrypt (wajib: browser hanya mengizinkan mikrofon di HTTPS).
Daftarkan subdomain di duckdns.org, arahkan ke IP VPS, dan pasang `deploy/duckdns.sh` di cron bila IP dinamis.

Cek: `curl https://namakamu.duckdns.org/api/health`

### Anggaran RAM (perkiraan)

| Proses | RAM |
|---|---|
| Ollama + qwen2.5:3b (Q4) | ~2,5–3 GB |
| FastAPI + faster-whisper base int8 + model emosi | ~0,8–1 GB |
| Nginx + sistem | ~0,4 GB |
| **Total** | **~4–4,5 GB dari 8 GB** (+ swap 4 GB sebagai pengaman) |

### Soal latensi: ukur, jangan menebak

Proposal menulis 3–5 detik. Di CPU 2 core itu realistis untuk model emosi (<0,5 dtk) dan cukup dekat
untuk Whisper `base` pada audio 45 detik, tetapi **LLM 3B di 2 core biasanya butuh puluhan detik**
untuk menulis ~300 token. Arsitektur dua tahap di atas menutupi ini dari sisi UX. Jalankan
`python -m scripts.bench rekaman.webm` di VPS dan pakai angka nyatanya di presentasi. Jika terlalu lambat:
`ECHO_OLLAMA_MODEL=qwen2.5:1.5b`, `ECHO_WHISPER_MODEL=tiny`, atau turunkan `ECHO_OLLAMA_NUM_PREDICT`.

## API

| Method | Path | Keterangan |
|---|---|---|
| `POST` | `/api/sessions` | Buat sesi anonim → `{session_id, ttl}` |
| `POST` | `/api/sessions/{id}/analyze` | Form `audio` (webm/ogg/mp4/wav, ≤ 8 MB, ≥ 3 dtk suara) → `{vocal, transcript, crisis}` |
| `POST` | `/api/sessions/{id}/reframe` | LLM → `{reframe, mirror, crisis}`; `mirror` berisi `final` (Skor Stres Akhir) dan `shield` (Stress-Spend Shield) |
| `GET` | `/api/sessions/{id}/voice` | Status "Pesan untukmu": `{status, sentences, ready, total}` |
| `GET` | `/api/sessions/{id}/voice/audio` | Audio WAV pesan utuh (disimpan di RAM sesi saja) |
| `GET` | `/api/sessions/{id}` | Semua hasil sesi |
| `DELETE` | `/api/sessions/{id}` | Akhiri sesi, hapus semua data |
| `GET` | `/api/health` | Status Ollama, model emosi (+ metrik CV), Whisper |
| `GET` | `/api/about` | Data halaman "Tentang model": metrik lengkap, confusion matrix, katalog distorsi |

## Atribusi dataset

Model emosi suara dilatih dari dataset berikut. Sebagian berlisensi non-komersial/khusus; EchoMirror
dibuat untuk kompetisi dan riset, bukan produk komersial. Dataset tidak didistribusikan ulang di repo ini.

- **RAVDESS**: Livingstone, S. R., & Russo, F. A. (2018). *The Ryerson Audio-Visual Database of Emotional
  Speech and Song (RAVDESS)*. PLoS ONE 13(5): e0196391. https://doi.org/10.1371/journal.pone.0196391.
  Data: https://doi.org/10.5281/zenodo.1188976 (CC BY-NC-SA 4.0).
- **TESS**: Dupuis, K., & Pichora-Fuller, M. K. (2010). *Toronto emotional speech set (TESS)*. University of
  Toronto. https://doi.org/10.5683/SP2/E8H2MF (CC BY-NC-ND 4.0).
- **CREMA-D** (opsional): Cao, H., Cooper, D. G., Keutmann, M. K., Gur, R. C., Nenkova, A., & Verma, R. (2014).
  *CREMA-D: Crowd-sourced Emotional Multimodal Actors Dataset*. IEEE Transactions on Affective Computing 5(4)
  (Open Database License).

Dataset Bahasa Indonesia (uji lintas bahasa dan/atau ikut dilatih):

- **IndoWaveSentiment**: Bustamin, A., Rizky, A. M., Warni, E., Areni, I. S., & Indrabayu (2024).
  *IndoWaveSentiment: Indonesian Audio Dataset for Emotion Classification* (Version 1). Mendeley Data.
  https://doi.org/10.17632/j9ytfdzy27.1 (CC BY 4.0). Universitas Hasanuddin. Kelas *disappointed* dipetakan ke *sad*.
- **Indonesian Emotional Speech** (hanya subset *Actor*): Amalia, A., Tanaka, V. A., Lydia, M. S., & Rangkuti, R. P.
  (2026). *Indonesian Emotional Speech from Counseling Sessions, University Students, and Theater Actors*
  (Version 1). Mendeley Data. https://doi.org/10.17632/d65tc8fwcg.1 (CC BY 4.0). Universitas Sumatera Utara.
  Subset konseling dan mahasiswa hanya dirilis sebagai MFCC-13, jadi tidak dipakai.

Model lain: [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT, bobot Whisper dari OpenAI),
[Qwen2.5](https://huggingface.co/Qwen) via [Ollama](https://ollama.com).

Suara "Pesan untukmu":

- **F5-TTS**: Chen, Y., dkk. (2024). *F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching*.
  https://github.com/SWivid/F5-TTS (kode MIT). Bobot Bahasa Indonesia:
  [Eempostor/F5-TTS-INDO-FINETUNE-V2](https://huggingface.co/Eempostor/F5-TTS-INDO-FINETUNE-V2) (**CC BY-NC 4.0**,
  non-komersial). Vocoder [Vocos](https://huggingface.co/charactr/vocos-mel-24khz) (MIT).
- **Rekaman referensi suara** (`tts/suara/`): aktris "f" dari *Indonesian Emotional Speech* (Amalia dkk., 2026,
  CC BY 4.0, lihat di atas), dipotong dan dibersihkan dari derau. Detail per file di `tts/suara/SUMBER.md`.

## Batasan & etika

- EchoMirror alat refleksi diri, **bukan alat diagnosis**. Teks ini tampil di aplikasi.
- Dataset emosi berisi ucapan akting berbahasa Inggris. Skor suara dibaca sebagai indikator ketegangan
  vokal, bukan label klinis. Detail di `backend/ml/README.md`.
- Bila ada sinyal menyakiti diri, aplikasi menampilkan kontak Healing119 (119 ext 8 / healing119.id)
  di atas semua hasil lain.
