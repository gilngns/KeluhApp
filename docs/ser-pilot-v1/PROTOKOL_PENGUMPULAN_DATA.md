# Protokol pengumpulan data: pilot SER Indonesia KeluhApp (v1.1, draf)

Status: **draf, belum ada rekaman, belum ada training.** Perlu keputusan tim sebelum dipakai (lihat [LAPORAN_TASK14.md](LAPORAN_TASK14.md) bagian 6).

| Dokumen | Isi |
|---|---|
| [NASKAH_REKAMAN.md](NASKAH_REKAMAN.md), [naskah.csv](naskah.csv) | kalimat, kartu situasi, urutan |
| [PEDOMAN_ANOTASI.md](PEDOMAN_ANOTASI.md) | pelabelan oleh pendengar |
| [FORM_PERSETUJUAN.md](FORM_PERSETUJUAN.md) | informasi dan persetujuan peserta |
| [CHECKLIST_PEREKAMAN.md](CHECKLIST_PEREKAMAN.md) | checklist lapangan dan QC |
| [PROSEDUR_ANOTASI_BUTA.md](PROSEDUR_ANOTASI_BUTA.md), [manifest_rahasia_template.csv](manifest_rahasia_template.csv) | ID acak, paket anotator, adjudikasi |
| [simulasi-internal/PANDUAN_ANDROID.md](simulasi-internal/PANDUAN_ANDROID.md), [simulasi-internal/AUDIT_PENYIMPANAN.md](simulasi-internal/AUDIT_PENYIMPANAN.md) | perekaman Android dan penyimpanan |
| [sessions_template.csv](sessions_template.csv) | template catatan sesi |
| [RENCANA_EVALUASI_SER.md](RENCANA_EVALUASI_SER.md) | rencana eksperimen sesudah data ada |
| [metadata_template.csv](metadata_template.csv), [annotations_template.csv](annotations_template.csv), [participants_template.csv](participants_template.csv) | template kosong |

## 1. Tujuan

Mengumpulkan suara berbahasa Indonesia dari **banyak penutur**, dengan **kalimat yang sama di semua emosi** dan **dua jenis perangkat**, agar penelitian SER berikutnya bisa menguji generalisasi ke penutur dan kalimat baru tanpa kebocoran.

Pilot ini menguji **kelayakan protokol**. Ia **tidak** cukup untuk membuktikan generalisasi atau untuk produksi.

## 2. Partisipan

- **Pilot: minimal 10 penutur** bahasa Indonesia. **Tahap berikutnya: 20–30 penutur**; penutur tambahan menjadi uji baru, bukan diacak ulang ke split lama.
- Usia ≥ 18 tahun, sukarela.
- Usahakan beragam: perimbangan perempuan/laki-laki (mis. 5/5), minimal dua kelompok usia (18–24, 25–34, 35+), beberapa latar logat daerah, dan kebiasaan bicara yang berbeda (cepat/lambat, pelan/lantang).
- Pendidikan seni peran tidak disyaratkan dan tidak dilarang; dicatat bila disebut.
- Pembuat model sebaiknya tidak menjadi peserta. Bila terpaksa, tandai dan jangan taruh di split uji.
- Identitas: **kode acak** (`K` + 4 heksadesimal, mis. `K3fa9`). Nama dan kontak tidak masuk data.

## 2a. Peran

| Peran | Pengisi | Tugas | Tidak boleh |
|---|---|---|---|
| Pengelola data | pemilik proyek (pengguna sendiri); nama: [diisi] | kode anonim, persetujuan, manifest, penyimpanan dan akses, menghubungkan label dengan metadata | menjadi anotator atau adjudikator |
| Fasilitator rekaman | [diisi; usul: pengelola data] | memandu sesi | menilai emosi peserta |
| Peserta simulasi | [Peserta-1] (satu orang) | memberi persetujuan sebelum rekaman, mengikuti instruksi | menjadi anotator |
| Anotator 1 | [Anotator-1] | menilai independen | melihat `emotion_prompt` atau manifest, mengubah audio |
| Anotator 2 | [Anotator-2] | sama | sama |
| Adjudikator | [belum ditentukan] | memutus konflik secara buta | sama |

Pengelola data, satu peserta, dan dua anotator sudah berarti **empat orang**, sedangkan tim berjumlah tiga. Perlu satu orang tambahan (dengan persetujuan), atau simulasi dijalankan dengan satu anotator tanpa menguji kesepakatan dan adjudikasi.

## 3. Jumlah rekaman

Rumus: `penutur × 16 kalimat × 4 emosi × 1 take terpilih × 2 perangkat` + cerita bebas `penutur × 2 × 2 perangkat`.

| Skala | Ucapan unik (skrip) | Berkas skrip (×2 perangkat) | Cerita bebas (ucapan / berkas) | **Total berkas** |
|---|---|---|---|---|
| Per penutur | 64 | 128 | 2 / 4 | 132 |
| **Pilot 10 penutur** | 640 | 1.280 | 20 / 40 | **1.320** |
| 20 penutur | 1.280 | 2.560 | 40 / 80 | 2.640 |
| 30 penutur | 1.920 | 3.840 | 60 / 120 | 3.960 |

- Per penutur per emosi: 16 ucapan. Pilot: 160 ucapan per emosi (diperintahkan; label akhir ditentukan anotator).
- Satu ucapan direkam dua perangkat **bersamaan**; kedua berkas **bukan sampel bebas** dan selalu satu split.
- Pengulangan: 1 take terpilih (maksimal 3 percobaan). Pengulangan sengaja tidak dilakukan agar beban rendah.

### Beban dan waktu (perkiraan, diukur ulang pada percobaan pertama)

| Bagian | Perkiraan |
|---|---|
| Penjelasan, persetujuan, kartu kode hapus | 10 menit |
| Uji mikrofon dan pemanasan | 5 menit |
| 4 blok × 16 kalimat (bicara ±5,8 menit; jeda dan ulang ±20 detik per kalimat) | ±30 menit |
| Cerita bebas (opsional) | 5 menit |
| Jeda antar-blok | 6 menit |
| **Total** | **±55–65 menit**, disarankan **dua sesi ±30–35 menit** |

Waktu koordinator per peserta: persiapan 10 menit, pemotongan dan pengisian metadata 30–45 menit (manual).

### Penyimpanan (WAV 48 kHz 16-bit mono)
±103 MB potongan per penutur (±17,9 menit audio total dari dua perangkat); berkas blok panjang asli diperkirakan 2–3 kali itu, jadi **±2–3 GB untuk 10 penutur**, ±6–9 GB untuk 30. Ruang kosong disk laptop pengembang saat inspeksi sekitar 14 GB: **siapkan penyimpanan eksternal terenkripsi**.

## 4. Kategori emosi

Nama label memakai skema proyek (`ml/eval_ser.py`, skema "empat").

| Label | Nama TASK | Definisi operasional (sebagai instruksi) |
|---|---|---|
| `netral` | Neutral | menyampaikan informasi tanpa sikap emosional yang menonjol |
| `positif` | Positive / Happy | terdengar senang, hangat, atau antusias; boleh kalem |
| `negatif_aktif` | Negative Active / Angry | terdengar kesal, jengkel, atau marah; tegang atau bertenaga, tidak harus keras |
| `negatif_pasif` | Negative Passive / Sad | terdengar sedih, kecewa, atau murung; energi cenderung turun, tidak harus pelan |

Aturan yang berlaku untuk semua dokumen:
1. **Instruksi emosi bukan ground truth.** Disimpan sebagai `emotion_prompt`; label evaluasi berasal dari anotator (`perceived_emotion`).
2. Keras ≠ marah. Pelan ≠ sedih.
3. Tidak meminta emosi negatif yang intens atau mengingat pengalaman pribadi.
4. Peserta boleh berhenti, melewati bagian, atau menghapus take kapan saja.
5. Rekaman ini **akting terarah**, bukan cermin kondisi psikologis peserta. Tidak ada diagnosis atau penilaian psikologis.

## 5. Perangkat dan kondisi rekaman

| Aspek | Ketentuan |
|---|---|
| Perangkat | ponsel (**Android**, keputusan pengguna) **dan** laptop, merekam bersamaan. Apakah simulasi hanya memakai Android masih perlu diputuskan |
| Mikrofon | bawaan perangkat (kondisi nyata); earphone/eksternal boleh bila itu kebiasaan peserta, dicatat |
| Format master | **WAV PCM mono**, 48 kHz (44,1 kHz diterima bila perangkat tidak bisa); 16-bit disarankan, `pcm_s24le` dan `pcm_f32le` diterima dan dicatat; tanpa konversi dari format lossy; master tidak diubah |
| Pemrosesan perekam | matikan peredam bising, kontrol gain otomatis, dan efek suara bila bisa; bila tidak bisa, catat |
| Jarak | ponsel ±20–30 cm, laptop ±40–60 cm; dicatat dalam cm |
| Ruang | ruangan biasa yang cukup tenang (bukan studio); hindari kipas dekat mikrofon, TV, musik; `noise_level` dicatat: tenang / sedang / ramai |
| Level | puncak ucapan normal sekitar −12 sampai −6 dBFS; jangan sampai klip |
| Catatan perangkat | jenis, model (opsional), mikrofon, sistem operasi, nama aplikasi perekam |

**Biaya Rp0:** pakai perangkat yang sudah dimiliki dan aplikasi perekam gratis yang **bisa menyimpan WAV PCM**. Banyak perekam bawaan menyimpan format lossy (mis. m4a/AAC); periksa setiap berkas uji dengan `ffprobe` (sudah terpasang di mesin proyek) sebelum sesi. Protokol ini tidak memasang apa pun; pemilihan aplikasi perekam adalah keputusan tim.

**Kesetaraan dengan aplikasi (penting):** aplikasi merekam lewat browser (`frontend/lib/useRecorder.ts`: mono, `echoCancellation` aktif, peredam bising dan gain otomatis mati) menghasilkan **webm/Opus**, dan `/analyze` menolak suara < 3 detik. Master WAV pilot **tidak sama** dengan jalur itu. Untuk mengukur dampaknya tanpa mengubah produksi: (a) turunan: encode ulang master ke Opus dengan ffmpeg saat evaluasi (turunan mewarisi split asalnya); (b) opsional, butuh keputusan: subset kecil direkam juga lewat browser. Preprocessing produksi tidak diubah.

## 6. Anotasi

Ringkas (lengkap di [PEDOMAN_ANOTASI.md](PEDOMAN_ANOTASI.md)): ≥ 2 anotator independen yang buta terhadap instruksi ([prosedur](PROSEDUR_ANOTASI_BUTA.md)); label kategori + `ambigu` / `tidak_dapat_ditentukan`; confidence 1–3; valence dan arousal 1–5 sebagai anotasi **terpisah** dari label kategori; ketidaksepakatan diputus adjudikator tanpa memaksa.

## 7. Privasi

Ringkas (lengkap di [FORM_PERSETUJUAN.md](FORM_PERSETUJUAN.md)):
- **Suara bukan data anonim.** Suara bisa mengenali orang; kode acak hanya pseudonim.
- Data hanya lokal; tidak diunggah ke layanan publik atau cloud; tidak masuk git.
- Dua izin terpisah: pengumpulan/evaluasi, dan pelatihan model.
- Kartu kode hapus; penghapusan ≤ 7 hari setelah diminta.
- Repo proyek **publik**. Data peserta disimpan **di luar repositori** (bagian 8); aturan `.gitignore` saja tidak cukup karena sejumlah berkas di `backend/data/` terlacak git. Formulir bertanda tangan **tidak** disimpan di repo atau folder data.
- **Tidak ada rekaman sebelum enkripsi dan pembatasan akses diverifikasi.**
- Rekaman suara dapat tergolong data pribadi spesifik (biometrik) menurut UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi. Konsultasikan dengan pembimbing/kampus; dokumen ini bukan nasihat hukum.
- `CLAUDE.md` menyatakan aplikasi tidak menulis audio ke disk. Pengumpulan data ini adalah **kegiatan terpisah** dari aplikasi, dengan persetujuan peserta; pengecualian itu perlu ditulis dan disetujui tim.

## 8. Struktur direktori (rancangan; belum dibuat)

Di **luar repositori**, di dalam volume atau wadah **terenkripsi** (rencana lokasi: drive D:; huruf volume `X:` di bawah hanya contoh):

```
X:\ser_pilot_data\
  raw/<participant_id>/<session_id>/<device>/   berkas blok panjang ASLI (tidak disunting; lihat checklist E)
  processed/<recording_id>.wav                  potongan per ucapan, nama acak
  metadata/                                     RAHASIA: manifest_rahasia.csv, potong.csv, metadata.csv, participants.csv, sessions.csv, splits.json, penghapusan.log
  annotations/                                  lembar yang diserahkan (hanya-baca), labels_final.csv, kalibrasi/
  paket/                                        paket anotator sementara; dihapus sesudah anotasi
  documentation/                                salinan versi protokol, catatan sesi
  derived/                                      turunan yang bisa dibuat ulang; boleh dihapus
```
Formulir persetujuan bertanda tangan dan daftar nama (bila ada) disimpan **terpisah** dari volume audio. Rancangan lama (`backend/data/ser_indonesia_collection/` di dalam repo) tidak dipakai lagi. Data korpus lama tidak dipindah atau dihapus.

### Penamaan
- `participant_id`: `K` + 4 heksadesimal acak
- `recording_id`: `R` + 8 karakter acak; **tidak** memuat peserta, kalimat, emosi, atau urutan
- `utterance_id`: `U` + 8 karakter acak, diisi pengelola data untuk mengaitkan dua perangkat pada satu ucapan
- Cerita bebas: `sentence_id` = `S1` / `S2`, `sentence_group` = `bebas`, `emotion_prompt` = `bebas`

### Skema `metadata.csv` ([template](metadata_template.csv))

| Kolom | Isi |
|---|---|
| `recording_id`, `participant_id`, `sentence_id` | lihat penamaan |
| `emotion_prompt` | `netral` / `positif` / `negatif_aktif` / `negatif_pasif` / `bebas`; sumbernya manifest rahasia, disalin ke metadata **sesudah** label dikunci |
| `perceived_emotion` | label akhir anotator (atau `ambigu`, `tidak_dapat_ditentukan`); kosong sampai anotasi selesai |
| `valence`, `arousal` | rata-rata anotator, 1–5 |
| `device_type` | `hp` / `laptop` |
| `microphone_type` | `bawaan` / `earphone` / `eksternal` |
| `sample_rate`, `channels`, `duration_seconds` | dibaca dari berkas |
| `environment` | jenis ruang singkat (mis. `kamar`, `ruang_kelas`); tanpa alamat |
| `take_number` | take terpilih |
| `consent_status` | `aktif` / `ditarik` |
| `annotation_status` | `belum` / `sebagian` / `konflik` / `selesai` |
| tambahan | `utterance_id`, `session_id`, `sentence_group`, `held_out_sentence`, `block_order`, `device_model` (opsional), `mic_distance_cm`, `noise_level`, `file_format`, `bit_depth`, `file_path` (relatif), `sha256`, `peak_dbfs`, `clipping_pct`, `snr_est_db`, `qc_status` (`lolos`/`ulang`/`tolak`), `qc_reason`, `split_pair` |

| tambahan v1.1 | `raw_file`, `start_s`, `end_s`, `recorder_app`, `os_version`, `processing_off`, `protocol_version` |

Seluruh `metadata.csv` bersifat rahasia (hanya pengelola data). Tidak ada nama, kontak, tanggal lahir, alamat, atau catatan kesehatan di metadata.

## 9. Quality control

Lengkap di [CHECKLIST_PEREKAMAN.md](CHECKLIST_PEREKAMAN.md) bagian D. Berkas asli di `raw/` **tidak pernah dihapus otomatis**; penolakan hanya menandai `qc_status`. Penghapusan hanya karena permintaan peserta atau keputusan tertulis penanggung jawab data.

## 10. Pembagian dataset

Wajib:
1. Berdasarkan `participant_id`. Satu penutur hanya satu peran pada satu waktu; semua rekamannya (kedua perangkat, semua emosi, cerita bebas, turunan) ikut.
2. Uji tidak pernah dipakai untuk melatih, memilih hyperparameter, ambang, atau model.
3. Split **dibuat dan dikunci (disimpan beserta SHA-256) sebelum ada training**.

### Skema pilot: 5 pasangan penutur, train/validation/test bergilir
- Sebelum training, 10 penutur dibagi menjadi 5 pasangan (usahakan tiap pasangan 1 perempuan + 1 laki-laki) dengan acak berseed yang dicatat.
- Lipatan ke-i: **uji** = pasangan i; **validation** = pasangan i+1 (melingkar); **training** = 3 pasangan lainnya.
- Setiap penutur menjadi uji tepat sekali dan validation tepat sekali. Pemilihan hyperparameter hanya dari validation lipatan itu.
- **Kalimat disisihkan** (P04, M04, L04, I04) tidak dipakai di training dan validation; pada uji dilaporkan terpisah: *kalimat dikenal* dan *kalimat baru*.

| Per lipatan | Penutur | Ucapan unik | Berkas (2 perangkat) |
|---|---|---|---|
| Training | 6 | 6 × 12 kalimat × 4 = 288 | 576 |
| Validation | 2 | 2 × 12 × 4 = 96 | 192 |
| Uji | 2 | 2 × 16 × 4 = 128 (96 dikenal + 32 baru) | 256 |

Jumlah sebenarnya setelah QC dan anotasi akan lebih kecil (hanya ucapan berlabel jelas dipakai untuk metrik kategori).

### Keterbatasan 10 penutur
- Uji per lipatan hanya **2 penutur**; hasil tiap lipatan sangat bergantung pada orangnya.
- Gabungan lima lipatan = 10 penutur uji, tetapi lipatan tidak saling bebas.
- Interval kepercayaan (bootstrap per penutur) akan lebar. **Tidak boleh diklaim stabil secara statistik** atau mewakili penutur Indonesia.
- Ketika bertambah ke 20–30 penutur: penutur baru dijadikan **uji segar yang dikunci**, dan penutur pilot menjadi data pengembangan.

## 11. Kriteria kelayakan dataset (dikunci sebelum training)

| Kode | Syarat |
|---|---|
| D1 | ≥ 10 penutur selesai dengan persetujuan aktif (termasuk izin pelatihan untuk yang masuk training) |
| D2 | tiap penutur ≥ 58 dari 64 ucapan skrip lolos QC pada **masing-masing** perangkat |
| D3 | tiap penutur ≥ 13 dari 16 ucapan lolos QC per emosi |
| D4 | dua anotator menyelesaikan 100% item; Krippendorff α nominal (label sebelum ajudikasi, `ambigu` sebagai kategori) ≥ 0,40 |
| D5 | ≥ 65% ucapan skrip punya label akhir yang jelas |
| D6 | tiap kelas yang dipersepsikan ≥ 100 ucapan jelas secara total, dan ≥ 10 di setiap pasangan uji |
| D7 | kesesuaian instruksi–persepsi dilaporkan per kelas; bila < 50% pada suatu kelas, kartu situasi direvisi sebelum merekam penutur baru (data tidak dibuang untuk menaikkan angka) |
| D8 | split terkunci; tidak ada penutur lintas peran; tidak ada berkas duplikat (SHA-256) |

Bila D1–D6 atau D8 tidak terpenuhi: **jangan training**; perbaiki protokol atau kumpulkan tambahan.

## 12. Hubungan dengan rancangan EMSE-1 (`docs/ser-dataset/`)

Rancangan EMSE-1 sudah ada (belum ada rekaman) dan **tidak diubah**. Perbedaan utama:

| Aspek | EMSE-1 | Pilot v1 (dokumen ini) |
|---|---|---|
| Tujuan | evaluasi model produksi | data pengembangan + evaluasi SER |
| Label | 6 + `tidak_jelas` (termasuk cemas, lelah) | 4 + `ambigu` / `tidak_dapat_ditentukan` |
| Audio | browser, webm/Opus (setara aplikasi) | WAV PCM master dari perekam perangkat |
| Anotator | ≥ 3 | ≥ 2 + ajudikator |
| Peserta | 12–24 | 10 pilot, lalu 20–30 |

Keduanya tidak boleh dicampur tanpa pemetaan yang diputuskan lebih dulu. Tim perlu memilih: pilot v1 menggantikan EMSE-1, atau keduanya berjalan terpisah.
