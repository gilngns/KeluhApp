# Pedoman anotasi: pilot SER Indonesia KeluhApp (v1.1, draf)

Untuk **anotator** (pendengar yang memberi label). Baca seluruhnya sebelum mulai.

## 1. Tugasmu

Dengarkan tiap rekaman, lalu catat **emosi yang kamu dengar dari suara**, bukan yang menurutmu diminta, dan bukan dari isi kalimat. Kalimatnya sengaja netral dan dipakai di semua emosi.

- Kamu **tidak** diberi tahu instruksi emosi, dan sebaiknya tidak mengenal pembicara. Bila mengenali suaranya, catat di `notes` dan tetap jawab dengan jujur.
- Yang kamu terima hanya **paket**: folder `audio/` berisi berkas bernama `recording_id` acak, dan lembar isianmu. Jangan meminta atau membuka folder data, manifest, lembar urutan peserta, atau lembar anotator lain.
- Anotator tidak boleh peserta rekaman, tidak hadir saat perekaman, dan sebaiknya bukan pembuat model. Pengelola data tidak boleh menjadi anotator.
- Jangan membicarakan item dengan anotator lain sebelum kedua lembar diserahkan.
- Jangan mengubah, memotong, atau menyimpan ulang berkas audio.
- Dengarkan di perangkat lokal koordinator dengan earphone. Jangan menyalin, merekam ulang, atau mengunggah audio. Kamu menandatangani kesediaan menjaga kerahasiaan.
- Kerja per sesi ≤ 45 menit, lalu istirahat. Boleh berhenti kapan saja.

## 2. Isian per rekaman ([annotations_template.csv](annotations_template.csv))

| Kolom | Pilihan |
|---|---|
| `recording_id` | sudah terisi; sama dengan nama berkas |
| `label` | `netral`, `positif`, `negatif_aktif`, `negatif_pasif`, `ambigu`, `tidak_dapat_ditentukan` |
| `confidence` | 1 = menebak, 2 = cukup yakin, 3 = sangat yakin |
| `valence` | 1 (sangat negatif) – 3 (tengah) – 5 (sangat positif) |
| `arousal` | 1 (sangat tenang/lemas) – 3 (biasa) – 5 (sangat bertenaga/tegang) |
| `reason_if_unclear` | wajib untuk `ambigu` / `tidak_dapat_ditentukan` |
| `replay_count`, `notes` | |

**Valence dan arousal dinilai terpisah dari label.** Jangan menurunkannya otomatis dari label; contohnya suara `netral` boleh ber-arousal 2 atau 4.

## 3. Definisi label

| Label | Terdengar seperti | Isyarat yang boleh membantu (bukan aturan) | Bukan alasan cukup |
|---|---|---|---|
| `netral` | memberi informasi tanpa sikap emosional menonjol | intonasi wajar, tidak condong senang, kesal, atau murung | suara datar karena logat |
| `positif` | senang, hangat, antusias, ringan | "senyum terdengar", nada naik lembut, tempo ringan | sekadar keras atau cepat |
| `negatif_aktif` | kesal, jengkel, marah | ketegangan suara, tekanan keras pada kata, serangan awal tajam, napas kesal | sekadar keras |
| `negatif_pasif` | sedih, kecewa, murung | energi turun, nada jatuh, suara berat, jeda lesu | sekadar pelan |
| `ambigu` | kamu mendengar dua emosi sama kuat, atau emosinya terlalu samar | | |
| `tidak_dapat_ditentukan` | tidak bisa dinilai: derau, terpotong, klip, bukan ucapan, bicara tumpang tindih | | |

**Jangan memaksakan label.** `ambigu` adalah jawaban yang sah dan berguna.

## 4. Contoh kasus

| Kasus | Saran | Alasan |
|---|---|---|
| Keras, ceria, tempo cepat | `positif`, arousal 4–5 | keras ≠ marah |
| Pelan, tertahan, tiap kata ditekan | `negatif_aktif`, arousal 3–4 | marah bisa pelan |
| Pelan dan lembut, hangat, ada senyum | `positif`, arousal 2 | pelan ≠ sedih |
| Datar dan lambat, tidak jelas sedih atau hanya tenang | `ambigu` (netral/pasif) | jangan menebak |
| Terdengar capek tanpa murung | `netral` atau `ambigu`, arousal 1–2, catat "lelah" | lelah belum menjadi kelas pada pilot |
| Tawa dipaksakan, nada tidak nyaman | `ambigu`, catat | isyarat bertentangan |
| Nada kaget atau bertanya pada kalimat I | nilai sikap emosinya; intonasi tanya saja bukan emosi | |
| Derau keras sampai sebagian kata hilang | `tidak_dapat_ditentukan` | masalah teknis; laporkan untuk QC |
| Pembicara tertawa sebelum bicara | nilai ucapannya; catat tawa | |

## 5. Kalibrasi (sebelum label sungguhan)

1. 24 rekaman latihan dari percobaan tim (bukan peserta pilot, tidak masuk data), seimbang antar-kartu.
2. Tiap anotator melabeli sendiri, lalu didiskusikan bersama: apa yang terdengar, bukan siapa yang benar.
3. Perbaiki pedoman bila ada kebingungan berulang, lalu bekukan versi pedoman.

## 6. Cara kerja label

- Dua anotator melabeli **semua** ucapan unik (skrip dan cerita bebas) secara independen, urutan diacak per anotator.
- Yang dianotasi: satu perangkat per ucapan (rancangan awal: **laptop**; bila hanya Android yang dipakai: ponsel). Rekaman perangkat lain dari ucapan yang sama memakai label itu. Pada pilot dengan dua perangkat, 10% ucapan (acak) juga dianotasi dari perangkat kedua; bila berbeda sering, laporkan.
- Anotator tidak melihat label anotator lain.
- Pembuatan paket dan penggabungan label dilakukan pengelola data menurut [PROSEDUR_ANOTASI_BUTA.md](PROSEDUR_ANOTASI_BUTA.md).

## 7. Penyelesaian perbedaan → `labels_final.csv`

| Hasil dua anotator | Tindakan | Label akhir |
|---|---|---|
| Sama (kategori) | selesai | label itu; status `jelas` |
| Keduanya `ambigu` | selesai | `ambigu` |
| Salah satu `tidak_dapat_ditentukan` | cek QC; bila audio bermasalah → rekam ulang bila mungkin | `tidak_dapat_ditentukan` |
| Berbeda (termasuk kategori vs `ambigu`) | **adjudikator** (orang ketiga, bukan pengelola data), buta terhadap instruksi dan dua label pertama; bila belum ada, status tetap `konflik` | mayoritas 2 dari 3 → `jelas`; tiga berbeda → `ambigu` |

- Diskusi boleh untuk memperbaiki pedoman, **tidak** untuk memaksa satu ucapan sepakat.
- Valence dan arousal akhir = rata-rata semua anotator yang menilai; tidak diselesaikan lewat ajudikasi.
- `emotion_prompt` tidak dipakai menentukan label. Kecocokan prompt dengan label dilaporkan sebagai ukuran kualitas.
- Item `ambigu` tidak masuk metrik kategori utama, tetapi dilaporkan jumlahnya dan dipakai untuk menguji kemampuan abstain.

## 8. Ukuran kesepakatan

Dilaporkan sebelum ajudikasi: persentase sepakat, Krippendorff α nominal (kategori), α interval (valence, arousal), rata-rata confidence, per kelas dan per penutur. α rendah dilaporkan sebagai keterbatasan, tidak "diperbaiki" dengan membuang data.

## 9. Perkiraan beban

660 ucapan unik pilot × ±25 detik ≈ **4,5–5 jam per anotator**, ditambah ajudikasi (bila ±25% berbeda: ±1,2 jam) dan pemeriksaan ponsel (±30 menit).
