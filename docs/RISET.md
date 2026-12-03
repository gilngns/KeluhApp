# Ringkasan riset Keluh App

Halaman ini merangkum eksperimen yang sudah dihentikan pada 4 Desember 2026. Artefak lengkapnya (model, probabilitas,
log, laporan audit) masih bisa dilihat di histori git sebelum commit "rapikan repo". Keluh App tidak melatih model lagi:
semua AI memakai model pretrained, kecuali model emosi suara `backend/models/emotion.joblib` yang sudah jadi.

## 1. Pengenalan emosi dari suara (SER)

**Kesimpulan:** model emosi suara dipakai hanya sebagai sinyal pendukung. Bobotnya di Skor Stres Akhir 20%, dan isi kata
80% (`backend/app/scoring.py`).

### Model produksi (`backend/models/emotion.joblib`)

- StandardScaler + MLP, 7 kelas, fitur MFCC + prosodi (`em-feat-v1`), potongan 3 detik.
- Data latih: RAVDESS, CREMA-D, IndoWaveSentiment, aktor Indonesia. 127 penutur, validasi silang per penutur.

| Pengujian | Akurasi | Macro-F1 | Tebakan acak |
|---|---|---|---|
| Validasi silang per penutur (semua data) | 0,433 | 0,421 | 0,143 |
| Lintas bahasa: latih Inggris saja, uji Indonesia | 0,166 | 0,153 | 0,143 |
| Latih gabungan, uji Indonesia (12 penutur) | 0,245 | 0,248 | 0,143 |

Sumber: `backend/models/emotion.metrics.json`.

Artinya, pada suara orang Indonesia model ini hanya sedikit di atas tebakan acak. Karena itu label emosi suara tidak
diperlakukan sebagai kebenaran, dan bobotnya diturunkan dari 40% ke 20%.

### Eksperimen INESCO (Desember 2026)

INESCO berisi 4 penutur, ucapan akting studio, 3 kelas (marah, senang, sedih). Angkanya **bukan** akurasi pengguna nyata.

| Eksperimen | Pertanyaan | Hasil |
|---|---|---|
| E1–E2 | Model log-mel kecil yang dilatih di INESCO, dengan validasi per penutur | Balanced accuracy sekitar 0,65 |
| E3-B A1 | Normalisasi CMVN per pita (60 model, 3 seed) | BA naik ke 0,695, tetapi verdict praregistrasi **gagal** karena sebaran antarmodel di atas ambang |
| E3-C | Dari mana bias per penutur? | Bias mengikuti jalur rekaman dan nada dasar (F0) penutur, bukan emosi |
| E3-D1 | Apakah normalisasi F0 per penutur memperbaiki model produksi? | Verdict **hentikan hipotesis** |

### Pelajaran

- Dataset emosi yang diakting dengan sedikit penutur tidak cukup untuk menilai suara curhat sungguhan.
- Model lebih mudah mengenali *siapa* yang bicara daripada *apa* yang dirasakan.
- Langkah yang masuk akal berikutnya adalah data nyata dengan persetujuan peserta (rencana di
  arsip lokal tim, tidak di repo publik), bukan tuning lebih lanjut pada data akting.

## 2. Suara balasan (TTS)

- Mesin produksi: ElevenLabs (VPS tanpa GPU). F5-TTS lokal dengan bobot Bahasa Indonesia pernah dipakai selama
  pengembangan, lalu dihapus dari repo (butuh GPU); kodenya ada di histori git.
- Lab suara mencoba empat versi untuk empat naskah yang sama:
  - **A**: emosi per kalimat dengan referensi berbeda.
  - **B**: perbaikan kata bocor dan kata ingkar yang hilang.
  - **C**: nada akhir dipaksa turun. Ditolak, karena empatinya hilang.
  - **D**: B ditambah perbaikan tanda baca dan jeda. **Versi ini yang dipakai.**
- Temuan penting: noise gate memotong konsonan lirih (s, h, f) sehingga suara terdengar terbata-bata. Gate tidak dipakai.

## 3. Pengenalan ucapan (STT)

- Produksi: faster-whisper `small` di server (utama); Whisper di perangkat untuk teks langsung dan cadangan.
  Pengukuran yang mendasarinya ada di `docs/TEKNIS.md`.
- Evaluasi STT pada curhat Bahasa Indonesia spontan belum dilakukan, karena butuh rekaman peserta dengan
  persetujuan tertulis.
