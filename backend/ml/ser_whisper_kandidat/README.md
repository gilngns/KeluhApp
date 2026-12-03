# Model kandidat SER: Whisper Base + mean/std + Logistic Regression

**Eksperimental. Terpisah dari pipeline produksi** (tidak ada berkas di `app/`, `models/`, frontend, atau TTS yang diubah).

## Batas klaim

Dasarnya hasil TASK 10A-L3 yang hanya membuktikan performa pada **penutur baru yang mengucapkan kalimat yang sama** (IndoWave, satu kalimat menurut transkripsi otomatis, belum diverifikasi pendengaran manusia). Model ini **belum** terbukti mengenali emosi pada percakapan bebas atau pada pengguna Indonesia secara umum. Probabilitasnya belum dikalibrasi.

## Arsitektur

```
audio -> ffmpeg (16 kHz mono) -> [tolak bila hening total] -> trim_silence -> peak_normalize
      -> potongan (<= 6 dtk utuh; selebihnya jendela 3 dtk overlap 50 %, maksimal 6)
      -> Whisper Base encoder (CPU int8) -> frame valid -> mean(512) + std(512) = 1024
      -> StandardScaler + LogisticRegression multinomial -> probabilitas per potongan
      -> rata-rata berbobot energi -> probabilitas 4 kelas per berkas
```

Kelas (urutan tetap): `negatif_aktif`, `negatif_pasif`, `netral`, `positif`.

## Berkas

| Berkas | Isi |
|---|---|
| `konfigurasi_v1.json` | set L3 yang direproduksi (C2 rekomendasi, C1 alternatif), sumber C, penutur |
| `inti.py` | preprocessing, encoder, pooling, agregasi, model linear (tanpa pickle), simpan/muat |
| `latih.py` | training satu model + gerbang reproduksi L3 |
| `prediksi.py` | inferensi berkas audio |
| `evaluasi.py` | reproduksi metrik pada himpunan tertahan + cek jalur WAV |
| `uji_asap.py` | smoke test tanpa training |

Model hasil training disimpan di `data/eksperimen/ser_kandidat_whisper_v1/<sel>/` (`model.npz`, `model.json`, laporan evaluasi). Folder `data/` tidak masuk git.

## Menjalankan (PowerShell, dari folder `backend`)

```powershell
# 0. smoke test (tanpa training, sekitar 1-2 menit)
.venv\Scripts\python.exe -m ml.ser_whisper_kandidat.uji_asap

# 1. periksa data dan kebocoran tanpa training
.venv\Scripts\python.exe -m ml.ser_whisper_kandidat.latih --sel C2 --periksa

# 2. latih model kandidat
.venv\Scripts\python.exe -m ml.ser_whisper_kandidat.latih --sel C2

# 3. uji satu berkas audio
.venv\Scripts\python.exe -m ml.ser_whisper_kandidat.prediksi --model data\eksperimen\ser_kandidat_whisper_v1\C2 "C:\path\ke\audio.wav"

# 4. evaluasi (reproduksi himpunan tertahan; --dari-audio memeriksa jalur WAV)
.venv\Scripts\python.exe -m ml.ser_whisper_kandidat.evaluasi --model data\eksperimen\ser_kandidat_whisper_v1\C2 --dari-audio 20
```

## Syarat

- `.venv` yang sama dengan eksperimen L3 (Python 3.14, scikit-learn 1.9.1, numpy 2.5.5, faster-whisper 1.2.1, ctranslate2 4.9.1) dan `ffmpeg` di PATH.
- Whisper Base sudah ada di cache lokal; tidak pernah mengunduh. Checksum `model.bin` diperiksa saat inferensi.
- Training memerlukan embedding L1 dan folder hasil L3; inferensi hanya memerlukan folder model dan cache Whisper.

## Training (apa yang terjadi)

`latih.py` mereproduksi **satu model protokol L3**, tanpa tuning baru: baris latih, bobot, fungsi `latih`, dan nilai C (dipilih L3 dari val) sama persis. Setelah fit, BA val Inggris dan val IndoWave harus sama persis dengan baris `fit.jsonl` L3; bila tidak, tidak ada model yang disimpan. Baris uji tidak dibaca, dan tidak ada audio yang dibaca.

## Audio

Diterima: format apa pun yang dibaca ffmpeg. Ditolak: berkas tidak ada, kosong, rusak, hening total (puncak < 1e-4), atau < 0,25 detik setelah hening tepi dibuang. **Tidak ada deteksi ucapan:** derau atau musik tetap akan diberi label. Audio panjang hanya dianalisis pada 6 potongan tersebar (sama dengan ekstraksi training). Audio tidak disalin atau disimpan.
