# Rencana evaluasi SER sesudah data pilot ada (v1.1, draf)

**Belum dijalankan.** Tidak ada library yang dipasang dan tidak ada model yang diunduh. Dikunci sebagai protokol sebelum training pertama, setelah kriteria kelayakan dataset (D1–D8) terpenuhi.

## 1. Pertanyaan

1. Pada penutur baru, apakah emosi yang dipersepsikan bisa dikenali jauh di atas peluang?
2. Representasi mana yang lebih sesuai: **A** embedding Whisper Base mean+std, atau **B** fitur akustik-prosodi?
3. Apakah hasil bertahan pada **kalimat baru** dan **perangkat lain**?

**Prasyarat data:** label diambil dari lembar anotator yang dikunci, digabung dengan manifest rahasia lewat `recording_id` ([prosedur](PROSEDUR_ANOTASI_BUTA.md)); `emotion_prompt` tidak dipakai sebagai label. Rekaman **simulasi internal tidak boleh** masuk pelatihan, seleksi, atau uji. Item berstatus `konflik` tanpa adjudikator tidak dihitung dalam metrik kategori. Format master boleh `pcm_s16le`/`pcm_s24le`/`pcm_f32le`; semua didekode ke 16 kHz mono oleh pipeline.

## 2. Pendekatan

| | A: Whisper Base | B: prosodi |
|---|---|---|
| Fitur | encoder Base int8, mean+std frame valid lapisan akhir (resep L1, `ml/embed_whisper_ser.py`) | F0 (level, variasi, rentang, kontur: kemiringan, kuantil awal/akhir), energi (level relatif, variasi), laju bicara (suku kata dari teks naskah ÷ durasi bersuara), jeda (jumlah, porsi, panjang), porsi bersuara, jitter/shimmer perkiraan |
| Alat | sudah ada | NumPy/SciPy yang sudah ada (`app/features.py` punya F0 dan MFCC). **openSMILE/eGeMAPS, Praat, dan librosa tidak terpasang**; hanya dipakai bila kelak disetujui |
| Preprocessing | `decode_file` → `trim_silence` → `peak_normalize` → `chunks` (sama dengan pipeline) | decode dan trim yang sama; **energi dihitung sebelum peak normalize** atau relatif per rekaman (**belum diputuskan**; wajib diputuskan sebelum dikunci) |
| Kepala | StandardScaler (fit pada training) + Logistic Regression, bobot kelas seimbang | sama |
| Hyperparameter | C ∈ {1e-5, 3e-5, 1e-4, 3e-4, 1e-3} | C ∈ {1e-3, 1e-2, 1e-1, 1, 10} |

Laju bicara memakai teks naskah yang diketahui; pada cerita bebas butuh transkrip, jadi dilaporkan terpisah.

Normalisasi per penutur (mis. F0 relatif terhadap rata-rata penutur) **tidak** dipakai pada uji, kecuali sebagai varian terpisah yang didefinisikan sebelumnya dengan data pendaftaran netral yang tidak dinilai.

## 3. Pembanding

| Pembanding | Peran |
|---|---|
| Peluang (kelas mayoritas, 0,25) | batas bawah |
| Durasi saja (regresi logistik 1 fitur) | kontrol isyarat tempo |
| 100 fitur lama (`em-feat-v1`) + LR | baseline internal |
| Model C2 yang sudah ada, tanpa training (4 kelas) | rujukan "pindah korpus", deskriptif |
| Model produksi 7 kelas dipetakan ke 4 (angry/fear/disgust → aktif, sad → pasif, surprise dibuang) | rujukan deskriptif |

Kontrol "teks saja" tidak perlu: setiap kalimat muncul di semua emosi, sehingga isi tidak bisa memprediksi instruksi.

## 4. Split dan seleksi

- 5 lipatan pasangan penutur (protokol bagian 10); validation lipatan itu satu-satunya sumber pemilihan C (BA validation, seri → C terkecil).
- Kalimat P04, M04, L04, I04 tidak di training/validation.
- Data latih utama: **hanya pilot** (tanpa korpus lama), agar pertanyaan 1–3 bersih. Varian "pilot + korpus lama" didefinisikan sebagai eksperimen kedua yang terpisah.
- Dua perangkat sama-sama dipakai di training; tambahan: latih hanya laptop → uji ponsel, dan sebaliknya.
- Metrik utama dihitung pada **ucapan** (label akhir `jelas`); kedua perangkat dilaporkan terpisah dan digabung sebagai rata-rata probabilitas per ucapan hanya sebagai tambahan.
- Cerita bebas: hanya uji (ikut penutur uji), deskriptif.
- Protokol, split, hash data, dan kode dikunci sebelum run; satu run konfirmatori.

## 5. Metrik

- Balanced Accuracy, macro-F1, accuracy.
- Precision dan recall tiap kelas; confusion matrix; jumlah sampel dan prediksi per kelas.
- **AUC satu-lawan-sisa per kelas** (pelajaran TASK 13: recall bisa naik hanya karena model lebih sering menjawab satu kelas).
- Per penutur, per perangkat, kalimat dikenal vs baru, per kelompok panjang kalimat.
- Interval kepercayaan 95% bootstrap **per penutur** (1.000 resampel).
- Kalibrasi (ECE) dan kurva cakupan–akurasi; tingkat abstain pada item `ambigu` (deskriptif).
- Valence/arousal: korelasi (CCC) bila model dimensi diuji (opsional).

## 6. Kriteria keberhasilan (usulan; dikunci sebelum training)

Semua pada gabungan lima lipatan, perangkat laptop dan ponsel masing-masing:

| Kode | Syarat "sinyal layak diteruskan" |
|---|---|
| S1 | BA ≥ 0,50 pada kalimat dikenal |
| S2 | BA ≥ 0,45 pada kalimat baru |
| S3 | recall tiap kelas ≥ 0,35 |
| S4 | AUC positif vs sisa ≥ 0,75 dan precision positif ≥ 0,40 |
| S5 | BA > 0,35 pada ≥ 7 dari 10 penutur |
| S6 | BA ponsel tidak lebih dari 0,10 di bawah laptop |

**Perbandingan A vs B:** B dipilih daripada A hanya bila BA lebih tinggi ≥ 0,05 **dan** lebih tinggi pada ≥ 7 dari 10 penutur; sebaliknya sama. Selain itu dinyatakan tidak terbedakan.

Angka ambang adalah **usulan awal** tanpa data pendahulu untuk korpus baru; tim menyetujui atau mengubahnya **sebelum** training, lalu tidak diubah.

Lulus S1–S6 **bukan** tanda siap produksi. Syarat sebelum produksi (di luar pilot): uji segar dengan penutur baru (≥ 20), ucapan spontan, rekaman lewat jalur browser, evaluasi kalibrasi dan abstain, serta tinjauan dampak bila label salah ditampilkan ke pengguna.

## 7. Daya statistik

10 penutur menghasilkan interval lebar. Perbedaan BA di bawah ±0,10 kemungkinan besar tidak bisa dibedakan dari derau antar-penutur. Hasil "tidak lolos" tidak membuktikan pendekatan tidak berguna.
