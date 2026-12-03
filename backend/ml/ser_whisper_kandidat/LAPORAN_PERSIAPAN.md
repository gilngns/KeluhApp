# TASK 11: laporan persiapan model kandidat

Status: implementasi dan pemeriksaan selesai. **Training model kandidat belum dijalankan** (menunggu persetujuan).

## 1. Berkas yang diperiksa
`app/audio.py`, `app/features.py` (`segments`), `app/config.py`, `ml/train_emotion.py` (`chunks`, `_featurize`), `ml/embed_whisper_ser.py`, `ml/audit_emb_whisper.py` (`hybrid`), `ml/eval_ser.py` (`prob_per_file`), `ml/kurva_data_indonesia_ser.py`, `emb_whisper_base_v1/` (embedding, tabel unit, manifest), `l3_rencana_v1/protokol_l3_v2.json`, `l3_hasil_v2/` (laporan, seleksi, fit, prediksi), versi pustaka `.venv`, cache Whisper Base.

## 2. Temuan inspeksi yang perlu diketahui

1. **Angka L3 yang dikutip benar** (C1, k = 3: mean 0,713; mean+std 0,725, macro-F1 0,708; fitur lama 0,529), **tetapi berasal dari sel yang hipotesisnya gagal (H1: +0,046 < 0,05).** Keputusan "berhasil" datang dari **sel C2** (H2 +0,237, H3 +0,214, H4 -0,010). Di C2, k = 3: mean+std 0,704, mean 0,662, fitur lama 0,473.
2. **Mean+std sebagai representasi utama:** konsisten dengan val di sel C2 (dipilih val di 3 dari 5 rotasi; skor val rata-rata 0,646 vs 0,636). Di C1, val justru sedikit memilih mean (0,665 vs 0,661). Keunggulan mean+std pada angka uji tidak boleh dipakai sebagai alasan pemilihan.
3. **L3 tidak mendefinisikan satu model tunggal:** ia punya model per rotasi dan subset. Kandidat harus memilih satu; pilihan di bawah adalah usulan yang perlu disetujui.
4. **`trim_silence` tidak membuang audio hening total** (seluruhnya dipertahankan). Inferensi menambah penolakan hening.
5. Nilai C terpilih L3 untuk mean+std (0,001) adalah **tepi atas grid** pada 35 dari 35 kombinasi. Nilai lebih besar tidak diuji pada L3 (pada L2, C = 0,01 lebih buruk di val). Tidak diubah.

## 3. Usulan kandidat

| | C2 (rekomendasi) | C1 (alternatif) |
|---|---|---|
| Set L3 | `C2_r0_k3_03-04-05` | `C1_r0_k3_03-04-05_d0` |
| Latih | 4.132 unit: CREMA-D 3.644, RAVDESS 416, IndoWave 72 (penutur 03, 04, 05) | 4.084 unit: IndoWave 24 (8 per penutur) |
| Bobot | kelas seimbang | kelas seimbang + pangsa Indonesia 12% |
| C | 0,001 (dari seleksi L3, val) | 0,001 |
| Alasan | sel yang mendukung keputusan berhasil; memakai semua file ketiga penutur; tanpa pengambilan file acak | BA IndoWave rata-rata L3 sedikit lebih tinggi dan recall negatif_aktif lebih baik, tetapi hipotesisnya gagal dan memilihnya karena itu berarti memilih berdasarkan uji |

- Rotasi 0 dan penutur pool pertama (03, 04, 05) dipilih menurut urutan. **Saya sudah melihat hasil per rotasi:** rotasi 0 berada di atas rata-rata L3 (C2 mean+std: 0,784 vs rata-rata 0,704). Karena itu angka tertahan model kandidat kemungkinan tampak lebih baik daripada perkiraan jujurnya; **rata-rata L3 (0,704) adalah angka yang lebih tepat dikutip.**
- Tertahan untuk kandidat: IndoWave 01, 06, 07, 08. Val: 02, 09. Tidak dipakai: 10. Aktor dan INESCO tidak pernah dilatih.
- Alternatif yang **tidak** saya usulkan: melatih pada 4 penutur pool atau semua penutur IndoWave. Yang pertama konfigurasi yang tidak pernah diuji (k = 4); yang kedua memasukkan penutur uji ke latih.
- Metrik himpunan tertahan untuk dua model ini sengaja tidak saya tampilkan sebelum pilihan sel diambil.

## 4. Konsistensi training dan inferensi (diverifikasi)

| Pemeriksaan | Hasil |
|---|---|
| Embedding dari WAV lewat jalur inferensi vs `emb_whisper_base_v1.npz` | **identik bit**: 45 file, 68 potongan, 5 dataset, termasuk file multi-potongan |
| Energi potongan vs cache fitur | identik |
| Agregasi per file vs `eval_ser.prob_per_file` | selisih 0 |
| Rumus classifier (array) vs StandardScaler + LogisticRegression sklearn | selisih maksimum 1,8e-7 (tanpa fit) |
| Prediksi dari WAV vs dari embedding (jalur `evaluasi --dari-audio`) | 60 file, label sama semua, selisih maksimum 2,3e-7 (classifier tiruan) |
| Urutan kelas | tetap, diperiksa saat membangun, menyimpan, dan memuat model |

## 5. Static check dan smoke test

- Sintaks dan JSON konfigurasi: lulus. Panjang baris <= 120.
- `latih --periksa` untuk C2 dan C1: lulus (hash protokol, artefak, kode L3; gerbang kebocoran L3; tidak ada penutur atau file val/uji di latih).
- `uji_asap` (classifier tiruan, `LogisticRegression.fit` diblokir): 9 kelompok lulus: kesetaraan L1, agregasi, rumus classifier, simpan/muat (termasuk checksum rusak dan model tiruan ditolak), format (stereo; 8, 22,05, 44,1, 48 kHz; PCM16; float32; hening di tepi), durasi (1 dtk, jeda di tengah, 40 dtk), penolakan audio (hening, 0,15 dtk, kosong, acak, terpotong, hanya header, tidak ada), determinisme, CLI.
- Jalur `latih` dan `evaluasi` dilewati penuh dengan classifier tiruan ke folder temp: gerbang reproduksi val menolak tiruan; simpan tidak menimpa; gerbang reproduksi uji menolak tiruan; laporan evaluasi tertulis (gerbang dilewati sengaja untuk uji jalur).
- Kemiripan embedding antar format terhadap berkas asli (deskriptif): cosinus 1,0000, kecuali 8 kHz 0,9988. Hanya satu berkas; bukan ukuran performa.
- Tidak ada angka performa dari smoke test.

**Belum dieksekusi:** fit `LogisticRegression` yang sebenarnya di `latih.py`. Fungsi fit yang dipanggil sama dengan yang sudah menyelesaikan run L3, dan gerbang reproduksi akan menolak bila hasilnya berbeda. Ruff dan pyflakes tidak dijalankan.

## 6. Risiko dan keterbatasan

1. **Klaim sangat sempit** (satu kalimat, penutur akting). Untuk audio pengguna baru dengan kalimat bebas, tidak ada bukti model ini berguna.
2. Petunjuk dari kalimat lain lemah. Rata-rata L3, C2 k = 3, mean+std: aktor f 0,377, aktor m 0,353, INESCO 0,434 (3 kelas: 0,486; peluang 0,333).
3. **Lemah pada negatif_aktif** (kelas yang paling dekat dengan "tegang"): recall IndoWave rata-rata L3 0,35 pada C2 (0,52 pada C1). Pada IndoWave kelas ini hanya "jijik".
4. Latih didominasi CREMA-D (Inggris, 88% unit); data Indonesia hanya 3 penutur, satu kalimat.
5. Probabilitas belum dikalibrasi; "keyakinan" bukan peluang benar. Tidak ada ambang tolak untuk ragu.
6. Tidak ada deteksi ucapan: derau atau musik tetap diberi label.
7. Audio panjang (rekaman 30–45 dtk di aplikasi) hanya dianalisis pada 6 potongan; kondisi ini tidak pernah dievaluasi di L3 (file uji pendek).
8. Rekaman mikrofon ponsel/laptop (webm/opus, ruang bergema) belum diuji.
9. Latensi: encoder Base sekitar 0,5–0,7 dtk per potongan di CPU laptop ini (pengukuran L0/L0b), sehingga sekitar 3–4 dtk untuk 6 potongan, di luar transkripsi. VPS belum diukur.
10. Model terikat pada versi pustaka dan berkas encoder yang dicatat.
11. Integrasi ke aplikasi (skor stres, 7 kelas vs 4 kelas) belum dirancang dan tidak termasuk tugas ini.

## 7. Berkas
Baru (semua di `backend/ml/ser_whisper_kandidat/`): `__init__.py`, `konfigurasi_v1.json`, `inti.py`, `latih.py`, `prediksi.py`, `evaluasi.py`, `uji_asap.py`, `README.md`, `LAPORAN_PERSIAPAN.md`. **Tidak ada berkas lama yang diubah** (diperiksa dengan hash sebelum dan sesudah). Folder model belum dibuat.
