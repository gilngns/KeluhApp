# Dataset uji Speech Emotion Recognition (SER) EchoMirror — rancangan Tahap 0

Status: **rancangan, belum ada kode dan belum ada rekaman**. Nama kerja: **EMSE-1** (EchoMirror SER Eval v1).
Dokumen terkait: [`PERSETUJUAN.md`](PERSETUJUAN.md) (formulir peserta), [`skenario.csv`](skenario.csv) (daftar ucapan).

Tujuan: satu set rekaman berlabel yang SAMA untuk membandingkan secara adil
(1) SER yang sekarang (`backend/app/emotion.py`, MLP 7 kelas), (2) SER + fitur prosodi (Tahap 2), dan
(3) model SER alternatif (Tahap 3). Penggunaan bawaan: **evaluasi saja**. Pelatihan hanya memakai rekaman
peserta yang memberi izin pelatihan secara terpisah.

---

## 1. Rancangan dataset

| Aspek | Keputusan |
|---|---|
| Bahasa | Bahasa Indonesia sehari-hari (boleh logat daerah; dicatat) |
| Peserta | Dewasa ≥ 18 tahun, sukarela, dengan persetujuan tertulis (dua izin terpisah, lihat §6.1) |
| Jalur audio | **Sama dengan aplikasi**: `getUserMedia` dengan setelan `useRecorder.ts` (channelCount 1, echoCancellation ON, noiseSuppression OFF, autoGainControl OFF) → `MediaRecorder` Opus (mime & bitrate bawaan browser, tidak diatur) → byte webm asli disimpan → diproses dengan fungsi server yang sama: `audio.decode_bytes` → `voiced_bounds` → `peak_normalize` |
| Perangkat | Tiap peserta: laptop (wajib) + HP lewat browser (subset, bila ada) |
| Label kategori (6 + 1) | `netral`, `senang`, `sedih`, `marah`, `cemas`, `lelah`, dan `tidak_jelas` (untuk menguji abstain) |
| Label dimensi | valensi 1–5 (negatif → positif), arousal 1–5 (lemas/tenang → bersemangat/tegang) |
| Sumber label | (a) target instruksi, (b) penilaian diri peserta, (c) ≥ 3 pendengar independen. Label akhir dari (c), divalidasi dengan (a)/(b) |
| Jenis ucapan | Terarah (set A–F, teks ditentukan, emosi diarahkan lewat kartu situasi) + spontan (set G) + turunan ketahanan (set H, dibuat dari rekaman, tanpa merekam ulang) |

Kenapa "lelah" ditambah: audit menemukan model sekarang tidak punya kelas untuk lelah/ragu, padahal ini
keadaan yang sering muncul saat curhat dan mudah tertukar dengan sedih. Model sekarang akan dinilai jujur
(selalu salah di kelas ini) dan dilaporkan terpisah.

Pemetaan keluaran model sekarang (7 kelas) ke label dataset: neutral→netral, happy & surprise→senang,
sad→sedih, angry & disgust→marah, fear→cemas. Model sekarang tidak bisa menghasilkan `lelah` atau abstain.

## 2. Struktur folder

```
backend/data/ser_eval/                    ← DIABAIKAN GIT (aturan backend/data/*). Tidak pernah di-push.
  raw/<speaker_id>/<session_id>/<item_id>.webm      byte asli dari browser (persis yang diterima /analyze)
  wav/<speaker_id>/<session_id>/<item_id>.wav       16 kHz mono PCM16 dari decode_bytes (bisa dibuat ulang dari raw)
  proc/<speaker_id>/<session_id>/<item_id>.wav      sesudah voiced_bounds + peak_normalize (input SER sesungguhnya)
  metadata/
    speakers.csv          identitas ANONIM + izin + split (tanpa nama, tanpa kontak)
    sessions.csv          perangkat, browser, lingkungan
    items.csv             satu baris per ucapan
    labels_raters.csv     satu baris per (ucapan, pendengar)
    labels_final.csv      label akhir + status kesepakatan
    splits.json           pembagian per pembicara (beku setelah dibuat)
    penghapusan.log       catatan penghapusan (hash kode, tanggal) — tanpa isi
  derived/                fitur, varian derau (set H) — bisa dibuat ulang, boleh dihapus kapan saja
  prediksi/<sistem>.csv   keluaran tiap sistem SER (format §3.4)
  laporan/<tanggal>_<sistem>.json

docs/ser-dataset/                          ← ikut git (hanya dokumen, tanpa data peserta)
  README.md  PERSETUJUAN.md  skenario.csv
```

Tidak ada nama, nomor HP, email, atau wajah di folder mana pun. Formulir persetujuan kertas/PDF yang memuat
tanda tangan disimpan terpisah oleh penanggung jawab data (bukan di laptop pengembang, bukan di repo).

## 3. Format metadata dan label

### 3.1 `speakers.csv`

| Kolom | Isi | Contoh |
|---|---|---|
| `speaker_id` | acak, `S` + 4 heksadesimal, dibuat saat pendaftaran | `S7f3a` |
| `kelompok_usia` | `18-24`, `25-34`, `35+` | `18-24` |
| `jenis_kelamin` | `p`, `l`, `tidak_disebut` (opsional, untuk keseimbangan pitch) | `p` |
| `logat` | opsional, bebas (mis. `jawa`, `sunda`, `betawi`) | `sunda` |
| `izin_evaluasi` | wajib `ya` agar boleh direkam | `ya` |
| `izin_pelatihan` | `ya`/`tidak`, **terpisah**, bawaan `tidak` | `tidak` |
| `tanggal_izin`, `versi_formulir` | | `2026-12-05`, `1.0` |
| `kode_hapus_sha256` | hash SHA-256 kode hapus milik peserta (kodenya sendiri tidak disimpan) | `9b1c…` |
| `split` | `uji` / `dev` / `latih` / `belum` (lihat §7.2) | `uji` |

### 3.2 `sessions.csv`

`session_id, speaker_id, tanggal, perangkat (laptop|hp), os, browser, mime (mis. audio/webm;codecs=opus),
bitrate_kbps_terukur, mikrofon (bawaan|earphone|eksternal), lingkungan (sepi|sedang|ramai), catatan`

### 3.3 `items.csv` (satu baris per ucapan)

| Kolom | Isi |
|---|---|
| `item_id` | `<session_id>_<prompt_id>_t<take>` |
| `session_id`, `speaker_id` | |
| `set` | `A`–`G` (`H` untuk turunan) |
| `prompt_id`, `teks_prompt` | dari `skenario.csv` (kosong untuk G) |
| `emosi_target`, `intensitas_target` | label instruksi; intensitas `rendah/sedang/tinggi` |
| `take`, `jumlah_take` | nomor take terpilih dan berapa kali diulang (maks. 3); hanya take terpilih yang disimpan |
| `file_raw`, `sha256_raw`, `durasi_dtk`, `durasi_bersuara_dtk` | |
| `kondisi` | `asli`, atau untuk H: `snr20`, `snr10`, `pelan_-20db`, `opus_ulang_24k` |
| `asal_item` | untuk H: item asal |
| `transkrip_rujukan` | kata yang BENAR-BENAR diucapkan (dikoreksi manual) → untuk WER STT, terpisah dari SER |
| `self_label`, `self_valensi`, `self_arousal`, `self_yakin(1-3)` | penilaian diri sesudah merekam |
| `qc_clipping_pct`, `qc_snr_db`, `qc_lolos` | hasil pemeriksaan otomatis |

### 3.4 Label pendengar dan label akhir

`labels_raters.csv`: `item_id, rater_id (R01…), label (6 kelas | tidak_jelas), valensi 1–5, arousal 1–5,
yakin 1–3, putar_ulang (jumlah), catatan`

`labels_final.csv`: `item_id, label_final, valensi_final (rata-rata, diskalakan 0–1), arousal_final,
n_setuju, n_rater, status (jelas|ambigu|dibuang), alasan`

`prediksi/<sistem>.csv` (format seragam untuk semua sistem SER):
`item_id, sistem, label_pred (6 kelas | abstain), p_netral, p_senang, p_sedih, p_marah, p_cemas, p_lelah,
valensi_pred, arousal_pred, yakin, latensi_ms, versi`. Kolom yang tidak didukung sistem diisi kosong
(mis. model sekarang: `p_lelah` kosong, valensi/arousal kosong).

## 4. Skenario pengujian

Rincian kalimat di [`skenario.csv`](skenario.csv). Kalimat di set A sengaja **netral secara isi** supaya
emosi hanya bisa ditebak dari suara.

| Set | Skenario | Isi | Direkam laptop | Direkam HP | Turunan (tidak direkam) | Yang diuji |
|---|---|---|---|---|---|---|
| A | Kalimat sama, emosi berbeda | 8 kalimat netral × 6 emosi | 48 | 18 (A01, A04, A06 × 6 emosi) | – | SER murni (kata tidak membantu) |
| B | Kata positif, nada negatif | 5 kalimat ("Aku nggak apa-apa kok") × tulus-senang (kontrol) / sedih / datar-lelah | 15 | 5 (versi sedih) | – | ketidakcocokan kata vs suara |
| C | Antusias vs marah | 4 kalimat seru × antusias / marah, keduanya keras | 8 | – | – | arousal sama, valensi beda |
| D | Cemas vs cepat biasa | 4 kalimat panjang × cemas / buru-buru tapi tenang | 8 | – | – | tempo saja tidak boleh dibaca sebagai cemas |
| E | Sedih vs lelah | 4 kalimat × sedih / lelah | 8 | – | – | dua keadaan arousal rendah |
| F | Ambigu / netral | 8 ucapan pendek datar/setengah hati ("Terserah sih.") | 8 | – | – | **keyakinan harus rendah** → abstain |
| G | Curhat spontan | 2 × 30–60 dtk; peserta memilih 2 dari 4 kartu topik | 2 | – | – | kondisi nyata, label diri + pendengar |
| H | Ketahanan | rekaman laptop A02 & A07 × 6 emosi (12 item) × 4 kondisi: SNR 20 dB, SNR 10 dB, −20 dB, Opus ulang 24 kbps | – | – | 48 | label berubah karena derau/codec/volume |
| | **Jumlah per peserta** | | **97** | **23** | **48** | |

**Tiga angka yang berbeda maknanya** (sebelumnya membingungkan: jumlah kolom tabel lama = 97 + 48 = 145,
karena baris H ikut dijumlah sedangkan rekaman HP tidak tercantum di tabel):

| | Per peserta | Keterangan |
|---|---|---|
| **Rekaman asli** yang benar-benar diucapkan peserta | **120** = 97 laptop + 23 HP | satu take terpilih per ucapan (lihat §5) |
| Item **turunan** set H | 48 | dibuat dengan skrip dari 12 rekaman laptop A02/A07; tidak direkam, tidak menambah waktu sesi |
| **Item evaluasi** total | **168** = 120 + 48 | H hanya dipakai untuk metrik ketahanan, tidak dicampur ke F1/akurasi utama |

`skenario.csv` berisi 99 baris = 95 kalimat (A–F) + 4 kartu topik G (peserta memilih 2), sehingga
95 + 2 = 97 rekaman laptop. Kolom `sumber_H` menandai 12 baris A yang menjadi asal set H.

Item H mewarisi `speaker_id` dan `split` rekaman asalnya, jadi turunan dari pembicara `uji` tidak pernah
masuk bagian `dev`/`latih`.

Durasi audio per peserta (perkiraan dari jumlah kata ÷ ± 2,6 kata/dtk; diukur ulang di pilot):

| | Bicara | Isi file (+ ± 1,5 dtk hening di tepi tiap file) |
|---|---|---|
| A–F laptop (95 ucapan) | ± 3,4 menit | |
| HP (23 ucapan) | ± 0,8 menit | |
| G (2 × ± 45 dtk) | ± 1,5 menit | |
| **Total take terpilih** | **± 5,8 menit** | **± 8,8 menit** |

(Angka "± 11 menit" di versi sebelumnya kurang lebih sama dengan isi file bila SEMUA take ulang ikut
disimpan; versi ini hanya menyimpan take terpilih, lihat §5.)

Catatan teknis: `/analyze` menolak suara < 3 dtk, dan sebagian ucapan A–F lebih pendek. Karena itu rekaman
diproses dengan **fungsi** server yang sama (decode → voiced_bounds → peak_normalize), bukan lewat endpoint
`/analyze`. Model sekarang memotong audio per 3 dtk; ucapan < 3 dtk menjadi satu jendela (perilaku
`features.segments` yang sudah ada), jadi tetap terukur.

## 5. Protokol perekaman

**Sebelum**
1. Peserta membaca [`PERSETUJUAN.md`](PERSETUJUAN.md), menandatangani dua izin terpisah, dan menerima
   **kartu kode hapus** (8 karakter acak). Yang dicatat hanya hash kode tersebut.
2. Penanggung jawab membuat `speaker_id` acak. Nama tidak pernah diketik ke laptop.
3. Cek ruangan: sesi utama di ruangan tenang (lingkungan dicatat). Satu sesi HP boleh di lingkungan biasa.
4. Mikrofon: pakai mikrofon bawaan perangkat yang dipakai sehari-hari (sesuai kondisi aplikasi). Jarak ±30–50 cm
   dari laptop, posisi dicatat.

**Waktu sesi.** Versi sebelumnya menulis ± 45 menit dengan kartu situasi + penilaian diri lengkap di SETIAP
ucapan. Itu tidak realistis: ± 30 dtk per ucapan (baca kartu ± 10 dtk, rekam ± 5 dtk, penilaian diri 4 isian
± 12 dtk, take ulang) × 118 ucapan ≈ 60 menit rekam saja, ditambah penjelasan, izin, istirahat, dan
pindah ke HP ≈ **85 menit**. Protokol di bawah memangkasnya dengan merekam set A per blok emosi:

| Bagian | Cara | Perkiraan |
|---|---|---|
| Penjelasan, izin, kartu kode hapus | | ± 10 menit |
| A laptop (48) | 6 blok emosi; kartu dibaca sekali per blok; per ucapan hanya cek cepat "pas / tidak pas" | ± 11 menit |
| B, C, D, E, F (47) | per ucapan: kartu + penilaian diri lengkap | ± 23 menit |
| G (2) | pilih kartu, cerita 30–60 dtk, penilaian diri | ± 4 menit |
| HP (23) | pindah perangkat ± 3 menit; A per blok, B per ucapan | ± 9–10 menit |
| Istirahat | 2 × 3 menit | ± 6 menit |
| **Total** | | **± 60–75 menit** |

Disarankan dibagi **dua sesi ± 35–40 menit** (boleh hari berbeda; `speaker_id` sama):
- Sesi 1 (laptop): penjelasan & izin, A, B, C.
- Sesi 2: D, E, F, G (laptop), lalu subset HP.

Angka ini perkiraan; waktu nyata diukur di pilot dan protokol disesuaikan sebelum peserta luar direkam.

**Saat merekam**
1. Pemanasan 2 ucapan, tidak disimpan.
2. Urutan **diacak per peserta** dengan seed `speaker_id`: urutan 6 blok emosi set A diacak (Latin square)
   agar kelelahan tidak selalu jatuh di emosi yang sama; kalimat di dalam blok juga diacak; set B–F diacak
   per ucapan.
3. Emosi diarahkan dengan **kartu situasi**, bukan perintah "aktingkan sedih". Contoh sedih: "Bayangkan
   barusan dapat kabar teman dekatmu pindah jauh dan kalian belum sempat pamit." Kartu ada di `skenario.csv`.
4. Maks. 3 take per ucapan. Peserta memilih take yang paling sesuai. **Hanya take terpilih yang disimpan;
   take lain dihapus di akhir sesi** (minimisasi data; versi sebelumnya menyimpan semua take).
5. Penilaian diri (label, valensi 1–5, arousal 1–5, yakin 1–3):
   - set B–G: sesudah setiap ucapan;
   - set A: sekali di akhir tiap blok emosi, ditambah cek cepat "pas / tidak pas" per ucapan. Label set A
     terutama berasal dari pendengar (§6), jadi penilaian diri per ucapan tidak wajib di sini.
6. Istirahat 3 menit di tengah sesi 1 dan di tengah sesi 2. Air minum tersedia.
7. Set G (spontan) di akhir sesi laptop, saat peserta sudah santai. Topik dari kartu ("hari ini",
   "kuliah/kerja", "sesuatu yang bikin senang minggu ini", "hal kecil yang bikin kesel"). **Larang topik
   krisis/trauma.** Bila peserta menunjukkan tanda tertekan berat: hentikan sesi, berikan informasi Healing119
   (119 ext 8), dan rekaman sesi itu dihapus.

**Sesudah**
1. Pemeriksaan otomatis per ucapan: durasi bersuara ≥ 1,0 dtk (set F: ≥ 0,5 dtk, karena ucapannya memang
   pendek), clipping < 0,1% sampel, SNR perkiraan ≥ 15 dB, Whisper mendengar ≥ 80% kata prompt (set A–F).
   Yang gagal ditandai `qc_lolos=tidak` dan boleh direkam ulang.
2. Koreksi `transkrip_rujukan` secara manual (bukan dari Whisper) untuk evaluasi STT.

**Kesetaraan dengan aplikasi** (wajib diperiksa di sesi percobaan)
- `MediaRecorder.mimeType` dan bitrate hasil (ukuran file ÷ durasi) dicatat di `sessions.csv`.
- Satu rekaman uji dikirim juga lewat `/analyze` biasa; hasil SER-nya harus sama dengan hasil memproses
  `raw` dengan fungsi server (selisih skor tekanan < 1).

## 6. Pemberian label dan validasi

### 6.1 Persetujuan (dipisah)
- **Izin evaluasi** (wajib untuk ikut): rekaman dipakai untuk menguji sistem, disimpan lokal, dihapus paling
  lambat **31 Maret 2027** atau saat diminta.
- **Izin pelatihan** (opsional, bawaan TIDAK): rekaman boleh dipakai untuk melatih/menyetel model. Bila
  dicabut, model yang pernah dilatih dengan rekaman itu dilatih ulang tanpanya.
- Tidak ada izin publikasi audio. Audio tidak pernah diunggah, dibagikan, atau di-push.

### 6.2 Pendengar
- ≥ 3 pendengar per ucapan, bukan peserta yang direkam, sebaiknya bukan pembuat model.
- Kalibrasi: 20 ucapan latihan (dari pilot tim) didiskusikan bersama, tidak ikut dihitung.
- Pendengar **buta** terhadap target, set, dan penilaian diri. Urutan diacak per pendengar. Set A memakai teks
  yang sama untuk semua emosi, sehingga isi kata tidak membocorkan label.
- Isian: label (boleh `tidak_jelas`), valensi, arousal, yakin.
- Mendengar dilakukan di laptop lokal penanggung jawab data, bukan lewat layanan daring.

### 6.3 Aturan label akhir
- `jelas`: ≥ 2 dari 3 pendengar memilih label yang sama **dan** label itu sama dengan target atau penilaian diri.
- `ambigu`: pendengar terbelah, atau mayoritas memilih `tidak_jelas`. Item ini **tidak dipakai untuk
  F1/akurasi**, tetapi dipakai untuk mengukur abstain (bersama set F).
- `dibuang`: gagal QC, atau mayoritas pendengar mendengar emosi berbeda dari target **dan** penilaian diri.
- Valensi/arousal akhir = rata-rata pendengar (skala 0–1). Dipakai untuk semua item yang tidak dibuang.

### 6.4 Validasi kualitas label
- Krippendorff α: nominal (kategori), interval (valensi, arousal), dilaporkan per set.
- Kesepakatan pendengar–target dan pendengar–penilaian diri, per set dan per emosi.
- α rendah di suatu set (mis. < 0,4 untuk kategori) dilaporkan sebagai keterbatasan, tidak "diperbaiki"
  dengan membuang data sampai angkanya bagus.

## 7. Jumlah pembicara, pembagian data, dan evaluasi

### 7.1 Kebutuhan jumlah

| Tingkat | Pembicara | Ucapan | Kegunaan | Ketelitian kasar |
|---|---|---|---|---|
| Pilot | 3 (tim) | 360 asli (+ 144 turunan H) | memperbaiki kalimat, kartu, durasi sesi, cek kesetaraan jalur audio | hanya untuk menyetel protokol; **tidak dilaporkan sebagai hasil** |
| Minimum laporan | 12 (± seimbang p/l) | 1.440 asli (+ 576 turunan H) | evaluasi saja | set A laptop: 96 ucapan/kelas → interval 95% recall per kelas ± 10 poin |
| Disarankan | 24 | 2.880 asli (+ 1.152 turunan H) | 12 uji + 12 dev/latih (bila ada izin pelatihan) | ± 7 poin per kelas; cukup untuk kalibrasi terpisah |

"Asli" = 120 rekaman per peserta (97 laptop + 23 HP), lihat §4. Interval di atas adalah perkiraan binomial
kasar dari set A laptop saja (12 × 8 kalimat = 96 per emosi). Rekaman HP dilaporkan terpisah per perangkat.
Karena ucapan dari pembicara yang sama tidak saling bebas, interval sebenarnya lebih lebar; laporan akhir
memakai bootstrap per pembicara.

### 7.2 Pembagian per pembicara (`splits.json`)
- Satu pembicara hanya ada di **satu** bagian; tidak pernah dipecah per ucapan.
- `uji`: tidak pernah dipakai untuk melatih, menyetel ambang, atau memilih model. Dilihat hanya di laporan akhir.
- `dev`: untuk kalibrasi (temperature scaling), ambang abstain, dan memilih model.
- `latih`: hanya pembicara dengan `izin_pelatihan=ya`, untuk Tahap 2–3 bila dibutuhkan.
- Pembagian dibuat sekali dengan seed tetap, seimbang menurut jenis kelamin dan perangkat, lalu **dibekukan**.
  Pembicara baru masuk bagian baru (`uji_2`), bukan mengocok ulang.
- Bila < 24 pembicara: pakai validasi silang per pembicara (leave-one-speaker-out) untuk kalibrasi, dan tetap
  sisihkan ≥ 6 pembicara `uji` yang tidak disentuh.
- Semua peserta adalah pembicara baru (tidak ada di RAVDESS/CREMA-D/IndoWave/aktor Indonesia yang dipakai
  model sekarang), jadi kebocoran seperti di uji sebelumnya tidak terjadi.

### 7.3 Metrik (satu laporan per sistem, format JSON + tabel)

| Metrik | Data | Catatan |
|---|---|---|
| macro-F1, balanced accuracy | item `jelas`, set A–E | per perangkat & per set; 6 kelas; model yang tidak punya `lelah` tetap dinilai |
| Confusion matrix | idem | 6×6 + kolom `abstain` |
| CCC valensi, CCC arousal | semua item tidak dibuang | hanya untuk sistem yang mengeluarkan dimensi |
| ECE (10 bin) + diagram reliabilitas | item `jelas` | butuh kolom `yakin` |
| Kurva coverage–akurasi | item `jelas` | akurasi saat sistem hanya menjawab x% paling yakin |
| Tingkat abstain | set F + item `ambigu` (harus tinggi) vs set A `jelas` (harus rendah) | dua angka dilaporkan berdampingan |
| Recall ketidakcocokan | set B sedih/datar | "kata positif, suara negatif" terdeteksi |
| Tingkat label berubah | set H vs asal | ketahanan derau/codec/volume |
| Latensi & resource | per ucapan & per 45 dtk | ms, RAM puncak, VRAM (target 0) |
| **WER STT (terpisah)** | set A–F (transkrip rujukan), G (setelah ditranskrip manual) | `scripts/stt_compare.py` / `stt_bench.py`; tidak dicampur dengan skor SER |

Semua angka disertai interval kepercayaan 95% (bootstrap per pembicara, 1.000 sampel). Tidak ada angka
yang dilaporkan dari pilot atau dari bagian `dev`.

## 8. Estimasi penyimpanan

Dasar hitungan: 120 rekaman take terpilih, isi file ± 8,8 menit (528 dtk), bicara ± 5,8 menit (§4).
Bitrate Opus bawaan browser belum diukur (aplikasi tidak mengaturnya), jadi dipakai rentang 32–128 kbps
(4–16 KB/dtk); diukur di pilot. PCM16 16 kHz mono = 32 KB/dtk.

| Bagian | Hitungan | Per peserta | 12 peserta | 24 peserta |
|---|---|---|---|---|
| raw webm (Opus) | 528 dtk × 4–16 KB | 2,1–8,4 MB | 25–101 MB | 51–203 MB |
| wav 16 kHz PCM16 | 528 dtk × 32 KB | ± 17 MB | ± 203 MB | ± 406 MB |
| proc wav (tepi hening dipotong) | ± 360 dtk × 32 KB | ± 12 MB | ± 138 MB | ± 276 MB |
| derived: set H | 48 × ± 2,5 dtk × 32 KB | ± 4 MB | ± 46 MB | ± 92 MB |
| derived: fitur, prediksi, laporan, metadata | | < 2 MB | < 20 MB | < 40 MB |
| **Total bila semua disimpan** | | **± 35–43 MB** | **± 0,43–0,51 GB** | **± 0,87–1,0 GB** |
| **Minimum (raw + metadata saja)** | | **± 2–9 MB** | **± 25–105 MB** | **± 50–210 MB** |

Versi sebelumnya (± 70 MB per peserta) terlalu besar karena (1) menghitung semua take ulang (± 11 menit),
(2) menganggap `proc` sepanjang `wav`, dan (3) menaksir set H ± 20 MB padahal 48 potongan pendek ± 4 MB.

`wav`, `proc`, dan `derived` bisa dibuat ulang dari `raw`, jadi cadangan cukup `raw` + `metadata`
(± 210 MB untuk 24 peserta pada bitrate tertinggi). Cadangan disimpan terenkripsi di perangkat penanggung
jawab, bukan layanan cloud.

## 9. Langkah implementasi selanjutnya (butuh persetujuan)

1. **Keputusan privasi**: CLAUDE.md menyatakan "audio tidak ditulis ke disk". Dataset ini butuh pengecualian
   tertulis: hanya alat koleksi terpisah, hanya dengan izin peserta, hanya lokal, tidak pernah di-push.
2. **Alat koleksi** (kode baru, terpisah dari alur utama, tidak mengubah UI yang ada):
   - halaman baru `/koleksi/` yang memakai `useRecorder` apa adanya (setelan rekam identik), hanya aktif bila
     `ECHO_KOLEKSI=1` dan hanya di localhost;
   - endpoint `/api/koleksi/*` yang menyimpan byte webm asli ke `backend/data/ser_eval/raw/` beserta metadata,
     plus formulir penilaian diri;
   - skrip `hapus.py` (hapus semua berkas & baris milik satu peserta berdasarkan kode hapus, catat di
     `penghapusan.log`).
3. **Skrip evaluasi**: `qc.py` (pemeriksaan otomatis), `proses.py` (raw → wav → proc dengan fungsi server),
   `split.py`, `turunan_h.py`, `prediksi_sekarang.py` (SER sekarang → `prediksi/C0.csv`), `evaluasi.py`
   (semua metrik §7.3), `alat_pendengar` (antarmuka label lokal sederhana).
4. **Pilot** dengan 3 anggota tim → perbaiki kalimat, kartu situasi, dan durasi → bekukan `skenario.csv` v1.0.
5. **Rekrut** 12–24 peserta, rekam, beri label, bekukan split.
6. **Tahap 1**: ukur SER sekarang pada `uji` → angka dasar yang jujur, sebelum ada perubahan model.

Yang TIDAK berubah di semua langkah ini: alur `/analyze`, TTS, folder E, database (tidak ada), UI yang sudah ada.
