# Audit kesiapan KeluhApp untuk hackathon

Tanggal audit: 3 Desember 2026. Tenggat pengumpulan: 18 Desember 2026, 23.59 WIB. Kode yang diaudit: commit `cef6718` (`main`).

## Ringkasan

**KeluhApp belum siap didemonstrasikan sebagai aplikasi AI.** Semua tombol "Mulai cerita" membuka halaman `/ruang/`, yang membalas dengan empat kalimat siap pakai bergiliran dan tidak memanggil backend. Pipeline asli (analisis suara, transkripsi server, reframe, pesan suara, jeda) ada di kode backend dan komponen React, tetapi tidak bisa dicapai pengguna.

| # | Fitur | Status di alur pengguna | Menghalangi demo | Prioritas |
|---|---|---|---|---|
| 1 | Perekaman dan pengiriman audio | sebagian | ya | P0 |
| 2 | Speech-to-Text | sebagian | tidak, tetapi berisiko | P1 |
| 3 | Ringkasan percakapan | belum selesai | ya, bila ditampilkan di demo | P0 (ikut penyambungan) |
| 4 | Reframe dan pesan untuk pengguna | sebagian | ya | P0 |
| 5 | TTS pembacaan hasil | sebagian | tidak (ada suara browser dan teks) | P1 |
| 6 | Jeda lima menit | belum selesai | ya, bila bagian dari cerita demo | P0 (ikut penyambungan) |
| 7 | Alur utama awal sampai akhir | belum selesai | ya | P0 |
| 8 | Penanganan error dan layanan AI mati | sebagian | tidak | P1 |

## Metode dan batas audit

- Hanya membaca kode, dokumen, dan riwayat git. Aplikasi, tes, model, dan layanan AI **tidak dijalankan** secara lokal. Perilaku saat berjalan, kualitas hasil, dan latensi pada kode sekarang **belum dapat diverifikasi**.
- CI GitHub untuk commit `cef6718` berstatus sukses (job `backend` dan `frontend`; dibaca lewat API publik GitHub). Itu mencakup pytest backend serta typecheck dan build frontend, bukan uji alur di browser. Frontend tidak punya tes.
- Angka dan hasil uji di `CLAUDE.md` berasal dari 30 November sampai 1 Desember, sebelum perubahan tampilan, sehingga tidak dipakai sebagai bukti kondisi sekarang.
- Tidak ada kode, database, API, pipeline SER/TTS, atau dependensi yang diubah.

## Temuan utama: alur pengguna terputus dari pipeline

- Tautan ke `/ruang/index.html`: [layout.tsx](../frontend/app/layout.tsx#L58) (baris 58, 72, 91), [HeroLangit.tsx](../frontend/components/landing/HeroLangit.tsx#L123), [Coba.tsx](../frontend/components/landing/Coba.tsx#L150), [Napas.tsx](../frontend/components/landing/Napas.tsx#L84), [InstallPanel.tsx](../frontend/components/InstallPanel.tsx#L38).
- Balasan di ruang curhat: komentar di [app.js](../frontend/public/ruang/app.js#L28) menyatakan balasan masih siap pakai tanpa AI. `getReply()` memilih satu dari empat kalimat secara bergiliran, dan `send()` menampilkannya sesudah 600 ms.
- Pencarian `fetch`, `XMLHttpRequest`, `WebSocket`, `/api/`, dan `:8000` di skrip ruang curhat tidak menemukan panggilan ke backend (satu-satunya `fetch` ada di service worker untuk cache).
- [page.tsx](../frontend/app/page.tsx) sekarang hanya landing. `Dashboard`, `RecordStage`, dan `ProcessingStage` tidak diimpor di mana pun, sehingga `QuickRead`, `ReframeCard`, `SpendShield`, `VoiceMessage`, dan komponen turunannya ikut tidak terpakai.
- Alur lama (rekam, analisis, reframe, dashboard) dihapus dari `page.tsx` pada commit `9f9faf8` ("Landing: hero langit pagi dan bagian coba"). Versi sebelumnya bisa dibaca dengan `git show 9f9faf8^:frontend/app/page.tsx`.

## Rincian per fitur

### 1. Perekaman dan pengiriman audio curhat

**Status: sebagian.**

- **File dan fungsi:** [stt-local.js](../frontend/public/ruang/stt-local.js) (`start`, `stop`); [RecordStage.tsx](../frontend/components/RecordStage.tsx), `lib/useRecorder.ts`, `lib/api.ts`; [main.py](../backend/app/main.py#L139) (`analyze`); `audio.py` (`decode_bytes`, `voiced_bounds`).
- **Bukti:** ruang curhat merekam lewat `getUserMedia` dan memproses audio di browser; audio tidak dikirim. Perekam yang mengirim ke backend (minimal 5, target 45, maksimal 60 detik) hanya dipakai komponen yang tidak terpasang. Backend membatasi ukuran (413), menolak audio rusak (400) dan suara kurang dari 3 detik (422).
- **Masalah:** analisis ketegangan nada, yang merupakan inti produk, tidak pernah terjadi dari antarmuka. Ruang curhat tidak punya batas durasi rekaman.
- **Menghalangi demo:** ya.

### 2. Speech-to-Text

**Status: sebagian.**

- **File dan fungsi:** [stt-worker.js](../frontend/public/ruang/stt-worker.js#L4), `stt-local.js`, `app.js` (`useLocal = true`); `backend/app/transcribe.py`.
- **Bukti:** ruang curhat selalu memakai Whisper di perangkat: pustaka `@huggingface/transformers@4.3.2` dari CDN jsdelivr dan model `onnx-community/whisper-base`, diunduh saat pertama dipakai. Menyerah sesudah 45 detik. Backend memakai faster-whisper; `.env` lokal memilih `small`.
- **Masalah:** perlu internet pada pemakaian pertama (unduhan puluhan MB). `CLAUDE.md` mencatat `base` salah menangkap kata gaul ("capek" menjadi "cari"). Akurasi kedua jalur belum diukur pada kode sekarang.
- **Menghalangi demo:** tidak, selama perangkat demo sudah pernah mengunduh model. Berisiko di jaringan lokasi lomba.

### 3. Ringkasan percakapan

**Status: belum selesai** (di alur pengguna).

- **File dan fungsi:** `backend/app/reframe.py` (`analyze`, field `summary`); [Dashboard.tsx](../frontend/components/Dashboard.tsx), [QuickRead.tsx](../frontend/components/QuickRead.tsx); `app.js` (riwayat `keluh-sessions` di localStorage).
- **Bukti:** `summary` dihasilkan backend dan hanya ditampilkan komponen yang tidak terpasang. Ruang curhat menyimpan riwayat obrolan, tetapi tidak membuat ringkasan.
- **Masalah:** ringkasan yang ada merangkum satu rekaman, bukan percakapan bolak-balik. Saat Ollama mati, `summary` kosong.
- **Menghalangi demo:** ya bila ringkasan dijanjikan di demo; ikut selesai bila pipeline disambungkan kembali (untuk satu rekaman).

### 4. Reframe dan pesan untuk pengguna

**Status: sebagian.**

- **File dan fungsi:** [main.py](../backend/app/main.py#L184) (`run_reframe`); `reframe.py` (`analyze`), `distortions.py`, `safety.py` (`crisis_signal`), `scoring.py` (`mirror`); `voice.py` (`compose`, `susun`); [ReframeCard.tsx](../frontend/components/ReframeCard.tsx); `app.js` (`getReply`).
- **Bukti:** backend punya validasi keluaran LLM, cadangan detektor pola bila Ollama gagal, dan pemeriksaan krisis. Pengguna menerima kalimat siap pakai yang tidak bergantung pada isi cerita (kecuali kata krisis).
- **Masalah:** tidak ada deteksi distorsi maupun reframe di antarmuka. Deteksi krisis ruang curhat hanya satu pola pendek ([app.js](../frontend/public/ruang/app.js#L35)), jauh lebih sempit daripada `safety.py`; ungkapan yang tidak cocok akan dibalas kalimat umum.
- **Menghalangi demo:** ya.

### 5. TTS pembacaan hasil

**Status: sebagian.**

- **File dan fungsi:** `app.js` (`window.speechSynthesis`); `tts/server.py` (`/speak`, `/speak_ekspresif`), `backend/app/voice.py`; [main.py](../backend/app/main.py#L266) (`get_voice`, `get_voice_audio`); [VoiceMessage.tsx](../frontend/components/VoiceMessage.tsx), `SpeakButton.tsx`.
- **Bukti:** ruang curhat membacakan balasan dengan suara bawaan browser. Layanan F5-TTS dan pemutarnya tidak terjangkau dari antarmuka. `tts/.venv` dan `tts/model` tidak ada; [dev.ps1](../dev.ps1) memakai venv dan model di `backend/data/tts-lab/`, yang ada di mesin ini.
- **Masalah:** F5-TTS bergantung pada mesin ini dan GPU. Catatan lab (1 Desember) menunjukkan jeda beberapa detik hingga belasan detik sesudah reframe. Ketersediaan suara `id-ID` di browser berbeda antar perangkat. Izin peniruan suara aktris belum terverifikasi ([ATRIBUSI.md](ATRIBUSI.md)).
- **Menghalangi demo:** tidak. Teks selalu bisa ditampilkan.

### 6. Jeda lima menit

**Status: belum selesai** (di alur pengguna).

- **File dan fungsi:** [scoring.py](../backend/app/scoring.py#L25) (`spend_shield`); [SpendShield.tsx](../frontend/components/SpendShield.tsx), `Dashboard.tsx`, `lib/moments.ts`; [Napas.tsx](../frontend/components/landing/Napas.tsx).
- **Bukti:** jeda aktif bila skor akhir 40 atau lebih (5 menit; 10 menit mulai 67). Komponennya hanya dipakai `Dashboard`, yang tidak terpasang. Yang bisa dicapai di landing adalah latihan napas 4-4-6 tiga putaran (kurang dari semenit).
- **Masalah:** FAQ landing menjanjikan jeda 5–10 menit. Angka "2x jeda diambil" di ruang curhat adalah nilai bawaan, bukan catatan pengguna.
- **Menghalangi demo:** ya bila jeda belanja bagian dari cerita demo (fitur ini ada di proposal).

### 7. Alur utama dari awal sampai akhir

**Status: belum selesai.**

- **File:** `app/page.tsx`, `public/ruang/*`, `components/Dashboard.tsx`, `backend/app/main.py`.
- **Bukti:** lihat "Temuan utama". Jalur yang bisa dijalani pengguna adalah landing, ruang curhat, transkrip di perangkat, lalu balasan siap pakai.
- **Masalah tambahan:**
  - Klaim publik tidak sesuai perilaku: FAQ menyebut rekaman dikirim ke server Keluh dan dianalisis ([page.tsx](../frontend/app/page.tsx#L11)), footer menyebut "Diproses di server mandiri", [README](../README.md) menyebut analisis nada, pendekatan CBT, dan jeda. Di landing tertulis bahwa balasan asli ada di ruang curhat.
  - Statistik suasana hati di ruang curhat memakai pola contoh (`SAMPLE_PATTERN`, juga untuk hari yang punya sesi nyata). Sebagian layar memberi label "Contoh", tetapi teks "2x jeda diambil · rawan jam 21.00–23.59 WIB" di [index.html](../frontend/public/ruang/index.html#L376) terbaca seperti data pengguna.
  - Riwayat obrolan tersimpan di localStorage. Teks privasi perlu dicocokkan dengan ini.
  - Halaman `/tentang/` menampilkan metrik model yang tidak dipakai oleh alur pengguna sekarang.
- **Menghalangi demo:** ya. Juri yang mengetik dua cerita berbeda akan melihat balasan yang tidak menanggapi isinya, dan repositorinya publik.

### 8. Penanganan error dan layanan AI tidak tersedia

**Status: sebagian.** Perilaku saat layanan benar-benar mati belum diuji.

| Kondisi | Perilaku menurut kode | Catatan |
|---|---|---|
| Ollama mati atau keluaran tidak valid | detektor pola sebagai cadangan; cek krisis tetap jalan | baik; `summary` kosong |
| Model emosi tidak ada | heuristik cadangan (`emotion.py`) | model ikut di repo |
| TTS mati | status `text_only`; pesan tampil sebagai teks (`failed` bila pesan gagal ditulis) | baik |
| Audio rusak, terlalu besar, terlalu pendek | 400, 413, 422 dengan pesan Indonesia | baik |
| Whisper atau model emosi melempar error | tidak ditangkap di `analyze`; menjadi 500 umum | perlu pesan yang jelas |
| Sesi kedaluwarsa (30 menit) atau server restart | alur lama punya percobaan ulang pada 404 | ikut hilang bersama `page.tsx` lama; periksa saat penyambungan |
| Ruang curhat: model STT gagal diunduh atau lewat 45 detik | pesan kegagalan | pengguna masih bisa mengetik |

- **Menghalangi demo:** tidak.

## Prioritas

### P0: menghalangi demonstrasi

| ID | Masalah |
|---|---|
| P0-1 | Alur pengguna tidak tersambung ke pipeline AI. Akibatnya fitur 1, 3, 4, 6, dan 7, serta deteksi krisis server, tidak bisa ditunjukkan. |

### P1: penting, ada jalan memutar

| ID | Masalah | Jalan memutar |
|---|---|---|
| P1-1 | Alur tersambung belum pernah diverifikasi pada kode sekarang | rekaman video cadangan |
| P1-2 | Deteksi krisis ruang curhat sempit (bila halaman itu masih menerima cerita sesudah P0-1) | arahkan semua cerita ke alur server |
| P1-3 | Klaim publik dan statistik contoh tidak sesuai perilaku | sembunyikan statistik; ubah teks |
| P1-4 | STT ruang curhat butuh unduhan pertama dan memakai `base` | unduh lebih dulu di perangkat demo; pakai STT server |
| P1-5 | Error STT atau emosi di server menjadi 500 umum | pastikan layanan sehat sebelum demo (`scripts.doctor`) |
| P1-6 | F5-TTS bergantung pada venv lab dan GPU | tampilkan teks atau suara browser |
| P1-7 | Belum ada hosting dan video. [RENCANA.md](RENCANA.md) menyebut pengumpulan berupa tautan hosting, tautan GitHub, dan video Google Drive; cocokkan dengan panduan resmi lomba. Konfigurasi `deploy/` belum pernah dipakai. | demo lokal bisa berjalan tanpa hosting, tetapi pengumpulan mungkin tidak lengkap |

### P2: boleh ditunda

| ID | Masalah |
|---|---|
| P2-1 | Nama campur: teks bantuan krisis di `safety.py` masih "EchoMirror"; ruang curhat menyebut "SEJIWA", bagian lain "Healing119" (nomornya sama, 119 ext 8) |
| P2-2 | Komponen yang tetap tidak terpakai sesudah penyambungan perlu dirapikan (hapus hanya dengan persetujuan tim) |
| P2-3 | `/tentang/` belum menyebut INESCO dan status izin suara |
| P2-4 | `ScriptProcessorNode` di ruang curhat sudah usang |
| P2-5 | Penyempurnaan model SER, data pilot SER, dan eksperimen AI lain. Tidak ada bukti model membuat alur utama gagal. |

## Lima pekerjaan berikutnya

1. **(P0) Sambungkan kembali alur rekam, analisis, reframe, dashboard, dan jeda ke tombol "Mulai cerita".** Dua pilihan:
   - **Disarankan:** hidupkan alur React lama sebagai rute baru (misalnya `/cerita/`) dari versi sebelum `9f9faf8`, lalu arahkan tombol ke sana. Komponennya masih ada dan ikut diperiksa CI. Konsekuensinya, tampilannya berbeda dari ruang curhat.
   - Alternatif: sambungkan `/ruang/` ke API. Tampilan terbaru dipertahankan, tetapi perekaman audio, kartu reframe, pesan suara, dan jeda harus ditulis ulang di JavaScript biasa.

   Selesai bila satu rekaman nyata menghasilkan transkrip, skor, reframe yang sesuai isi, jeda saat skor 40 atau lebih, penanganan krisis dari server, dan sesi bisa diakhiri.
2. **(P1) Verifikasi di mesin demo.** `.\dev.ps1`, `scripts.doctor --full`, lalu beberapa rekaman Bahasa Indonesia: cerita berat, netral, kata gaul, kalimat krisis buatan, Ollama dimatikan, TTS dimatikan. Catat latensi. Tangani error STT dan emosi bila gagal dengan pesan umum.
3. **(P1) Samakan tampilan dan klaim dengan kenyataan.** Hapus atau tandai jelas statistik contoh, putuskan nasib balasan siap pakai di `/ruang/` (termasuk deteksi krisisnya), lalu periksa FAQ, footer, README, teks privasi, dan `/tentang/`.
4. **(P1) Siapkan pengumpulan:** pastikan syarat resmi, lalu putuskan hosting (server tanpa GPU akan lebih lambat dan kemungkinan tanpa F5-TTS) dan uji dari ponsel lewat HTTPS.
5. **(P1) Rekam video demo** dari alur yang sudah lolos pekerjaan 1–3, sekaligus sebagai cadangan bila layanan bermasalah saat presentasi.

Audit berhenti di sini. Belum ada pekerjaan di atas yang dimulai.
