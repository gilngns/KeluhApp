# Audit pra-inferensi E3-D1

| | |
|---|---|
| sifat | implementasi + uji pra-inferensi saja |
| tidak dilakukan | memuat `emotion.joblib`, `predict`/`predict_proba`, training, inferensi model |
| yang dijalankan | ekstraksi fitur jalur `/analyze` (fungsi produksi apa adanya) dan uji transformasi pada fitur |
| protokol | `protokol_e3d1.json`, keputusan pemilik 2026-12-03 sudah dimasukkan; **belum dikunci** |

## Status: **NOT READY** — *HISTORIS (definisi P, run 1–2); status terbaru di §7 dan `PERBAIKAN_GERBANG_E3D1.md`*

17 dari 18 pemeriksaan **PASS**. Satu pemeriksaan **FAIL** karena temuan metodologis, bukan bug. Acuan penutur
yang didefinisikan sebagai "median atas **potongan**" condong ke emosi yang ucapannya panjang (§3). Memperbaikinya
berarti **mengubah definisi protokol**, jadi butuh keputusan pemilik proyek. Aku tidak mengubahnya sendiri.

## 1. Pembaruan protokol (`protokol_e3d1.json`)

- `keputusan_pemilik` (tanggal 2026-12-03):
  - **plasebo DISETUJUI**: e1 acak dari 127 acuan latih, 50 undian, `default_rng([20261205, indeks_penutur, undian])`;
    e2 r → 1/r **hanya deskriptif**;
  - **mbaz OPSI A**: kriteria asli dipertahankan, mbaz tidak dikecualikan, acuan populasi tidak diganti; kegagalan
    mbaz dilaporkan sebagai kegagalan hipotesis normalisasi **level** F0.
- Status: "keputusan pemilik proyek diberikan 2026-12-03; **BELUM DIKUNCI** sampai pemeriksaan pra-inferensi selesai dan
  disetujui".
- Ambang §7 AUDIT disalin sebagai angka di `kriteria` **tanpa perubahan**. Skrip mencocokkannya dengan teks AUDIT
  (pemeriksaan `ambang_sama_dengan_AUDIT`: PASS).
- Ditambahkan detail implementasi yang sebelumnya implisit:
  - kode kondisi RNG (c10 = 1, c20 = 2, d_angry = 3, d_happy = 4, d_sad = 5);
  - indeks penutur (fcim 0, fyat 1, mbaz 2, mdpa 3);
  - `segment_seconds` 3,0;
  - jalur `/analyze` (`voiced_bounds` + `peak_normalize`);
  - bootstrap hanya untuk kondisi tetap (b, e2, f); kondisi berundian (c, d, e1) dilaporkan rata dan persentil antar
    undian;
  - gerbang inferensi.

## 2. Skrip `e3d1.py` — *HISTORIS: deskripsi gerbang berbasis `assert` ini sudah diganti (lihat `PERBAIKAN_GERBANG_E3D1.md`)*

| bagian | isi | memuat model? |
|---|---|---|
| `fitur` | `decode_bytes` → `voiced_bounds` → `peak_normalize(y[a:b])` → `features.segments(y, 16000, 3.0)` → `features.extract`; energi potongan = √mean(s²) seperti `emotion.analyze`. Assert: `FEATURE_VERSION` = em-feat-v1, `settings.segment_seconds` = 3,0, indeks 93–99 sesuai `FEATURE_NAMES`. Keluaran `run/fitur_inesco_em1.npz` (3.697 potongan, 2.398 ucapan, 219 dtk) | tidak |
| `praujian` | uji transformasi semua kondisi (§3) dengan **penjaga impor** yang melempar error bila `joblib`, `sklearn`, atau `torch` diimpor | tidak |
| `inferensi` | gerbang: (1) `--konfirmasi-inferensi`, (2) status protokol diawali "dikunci", (3) protokol terlacak git tanpa perubahan lokal, (4) praujian lulus dengan SHA protokol dan skrip yang sama. Baru setelah itu `joblib.load` dan `predict_proba`. Label 3 kelas dipilih **menurut nama** dari `bundle["labels"]`. Agregasi energi seperti `analyze()`. Baseline diprediksi 2× (G-integritas). Bootstrap 1.000× klaster nomor kalimat, stratifikasi emosi. Kriteria dibaca dari protokol. Verdict sesuai §7. Semua keluaran ditulis tanpa menimpa | **ya, hanya di sini; belum pernah dijalankan** |

Implementasi kondisi:
- **a** tanpa perubahan;
- **b** oracle;
- **c** kalibrasi campuran N = 10 dan 20 × 20 undian;
- **d** kalibrasi satu emosi N = 10 × 3 emosi × 20 undian;
- **e1** 50 undian;
- **e2**;
- **f** centroid_mean/std × r oracle.

Total 154 kondisi/undian (pemeriksaan `jumlah_undian_sesuai`: PASS). Pada c dan d, ucapan kalibrasi dikeluarkan dari
evaluasi (`assert`), dan baseline serta oracle dihitung pada subset yang sama.

**Perbaikan yang kulakukan sendiri sebelum uji** (desain tidak berubah):
1. Pemeriksaan struktur AST hanya memindai fungsi tingkat atas, karena fungsi bersarang `p3_dari` ada di dalam
   `bagian_inferensi`.
2. Metrik sekunder yang tertulis di protokol tetapi belum terimplementasi ditambahkan: confusion per penutur dan skor
   `stress_from_probs` (deskriptif).

## 3. Hasil uji pra-inferensi — *HISTORIS (definisi P: median per potongan); diganti definisi U di §7*

Keluaran: `run/praujian_e3d1.json`, `run/praujian_ringkas_per_kondisi.csv`, `run/praujian_pergeseran_per_kondisi.csv`.
Run pertama disimpan sebagai `*_run1.*`.

| # | pemeriksaan | run 1 | run 2 |
|---|---|---|---|
| 1 | `predict`/`predict_proba`/`fit`/`joblib` hanya di `bagian_inferensi` (AST) | PASS | PASS |
| 2 | ambang protokol = teks AUDIT §7 | PASS | PASS |
| 3 | acuan populasi = nilai terkunci | **FAIL** | PASS |
| 4 | rentang latih f0_mean = protokol | PASS | PASS |
| 5 | 127 acuan latih = `r1_cache_per_penutur.csv` | PASS | PASS |
| 6 | semua 2.398 ucapan punya potongan | PASS | PASS |
| 7 | fitur baseline tanpa NaN/inf | PASS | PASS |
| 8 | silang: f0_mean potongan = F0 produksi per ucapan (audit E3-D) pada 1.488 ucapan satu potongan (beda maks 1,5·10⁻⁵ Hz) | PASS | PASS |
| 9 | rencana kondisi deterministik (dibangun 2×, identik) | PASS | PASS |
| 10 | jumlah undian sesuai protokol | PASS | PASS |
| 11 | **fitur di luar kolom terubah identik bit per bit di semua 154 kondisi** (95 fitur untuk kondisi F0; 98 untuk kondisi f) | PASS | PASS |
| 12 | fitur terubah tanpa negatif/NaN/inf | PASS | PASS |
| 13 | skala tepat r per penutur per kolom (rtol 10⁻⁶) di semua kondisi | PASS | PASS |
| 14 | potongan tak bersuara tetap 0 | PASS | PASS |
| 15 | e1: acuan ditarik dari 127 acuan latih | PASS | PASS |
| 16 | e2: r_e2 × r_oracle = 1 (≤ 10⁻¹²) | PASS | PASS |
| 17 | pergeseran oracle ≈ angka indikatif REVIEW (± 0,5 st) | **FAIL** | **FAIL** |
| 18 | `joblib`/`sklearn`/`torch` tidak diimpor selama praujian | PASS | PASS |

**FAIL #3 (run 1): presisi angka.**
- Hitung ulang float64 vs nilai terkunci yang berasal dari float32 berselisih **8,6·10⁻⁷ semiton**.
- Perbaikan implementasi: transformasi memakai **nilai terkunci** protokol, dan hitung ulang hanya diverifikasi dengan
  toleransi 10⁻⁶ log₂.
- Protokol tidak berubah. Run 2: PASS.

**FAIL #17: temuan metodologis, perlu keputusan.** Pergeseran oracle aktual (per potongan, sesuai protokol)
dibandingkan angka indikatif REVIEW (per ucapan):

| penutur | protokol: median atas **potongan** | alternatif: median atas **ucapan** | indikatif REVIEW | selisih potongan − ucapan |
|---|---|---|---|---|
| fcim | 284,8 Hz → **−6,34 st** | 282,2 Hz | −6,24 st | +0,16 st |
| fyat | 241,6 Hz → **−3,50 st** | 255,7 Hz | −4,54 st | **−0,98 st** |
| mbaz | 189,3 Hz → **+0,73 st** | 193,3 Hz | +0,41 st | −0,37 st |
| mdpa | 191,8 Hz → **+0,50 st** | 197,5 Hz | +0,01 st | −0,51 st |

Penyebabnya, ucapan *sad* dan *happy* lebih panjang sehingga menghasilkan lebih banyak potongan 3 dtk. Rata potongan
per ucapan:

| | angry | happy | sad |
|---|---|---|---|
| fyat | 1,27 | 1,82 | 2,42 |
| fcim | 1,19 | 1,41 | 1,80 |

Akibatnya acuan berbobot potongan **condong ke emosi berucapan panjang**. Ini bias komposisi emosi di dalam acuan
itu sendiri. Selain itu, acuan populasi dari `fitur_cache.npz` kira-kira berbobot **per klip** (pada training produksi,
klip ≤ 6 dtk = 1 baris), sehingga satuan acuan penutur dan acuan populasi **tidak setara**.

### Pergeseran aktual per kondisi (ringkas, semiton)

Sumber: `praujian_ringkas_per_kondisi.csv`.

| kondisi | fcim | fyat | mbaz | mdpa |
|---|---|---|---|---|
| b oracle | −6,34 | −3,50 | +0,73 | +0,50 |
| c N = 10 (rata; min…maks) | −6,34 (−8,0…−5,2) | −2,92 (−5,7…−0,5) | +0,52 (−0,8…+2,4) | +0,27 (−2,1…+2,6) |
| d *angry* N = 10 | −6,74 | −5,88 | −3,06 | −6,09 |
| d *happy* N = 10 | −3,94 | −0,28 | +0,95 | +1,74 |
| d *sad* N = 10 | −7,49 | −4,19 | +2,19 | +1,54 |
| e1 plasebo (rata; min…maks) | −0,74 (−5,3…+6,6) | −0,85 (−5,3…+4,7) | −0,32 (−6,1…+7,6) | +0,22 (−5,1…+7,6) |
| e2 tanda terbalik | +6,34 | +3,50 | −0,73 | −0,50 |
| f kontrol (centroid) | −6,34 | −3,50 | +0,73 | +0,50 |

### Nilai di luar rentang latih

Porsi potongan bersuara; tidak di-clip, sesuai protokol.

| kondisi | f0_mean di luar [87,05; 391,76] Hz | f0_max > 400 Hz (latih tidak pernah > 400) |
|---|---|---|
| a, f | 0 | 0 |
| b oracle | 0 | **mbaz 17,3%, mdpa 21,3%** (r > 1 mendorong f0_max yang semula di batas 400 ke atasnya) |
| c N = 10 | ≤ 0,12% | mbaz 14,4%, mdpa 16,3% |
| d *happy* / *sad* | ≤ 0,4% | 18–34% (mbaz, mdpa, fyat-*happy*) |
| e1 | 0,2–1,5% | 15–31% |
| e2 | fcim 62,9%, fyat 6,2% | fcim 99,6%, fyat 76,1% |

Catatan: pada oracle, model akan melihat f0_max > 400 pada sebagian potongan laki-laki. Nilai seperti itu tidak pernah
muncul di data latihnya. Ini bukan pelanggaran protokol (aturannya "dilaporkan, tidak di-clip"), tetapi bisa menjadi
pengganggu pada mbaz/mdpa.

## 4. Keputusan yang diperlukan sebelum READY — *HISTORIS: sudah diputuskan U (2026-12-03), lihat §7*

**Satuan acuan penutur** (pemeriksaan #17):

| opsi | definisi | catatan |
|---|---|---|
| **P** (sekarang) | median atas **potongan** bersuara | condong ke emosi berucapan panjang; tidak setara dengan acuan populasi (per klip) |
| **U** (usulanku) | median atas **ucapan** dari [median log₂ f0_mean potongan bersuara ucapan itu] | 1 ucapan = 1 suara; lebih setara dengan acuan populasi; berlaku juga untuk kalibrasi c/d |

Memilih U adalah **perubahan definisi protokol**, bukan perubahan ambang. Bila disetujui:
- aku ubah `acuan_penutur` dan protokol;
- pemeriksaan #17 diganti menjadi kesetaraan dengan definisi baru;
- praujian diulang.

Bila P dipertahankan, pemeriksaan #17 dicatat sebagai temuan yang diterima.

## 5. File yang dibuat/diubah

Semua di `backend/data/eksperimen/ser_inesco/e3d_rencana/`.

| berkas | status |
|---|---|
| `protokol_e3d1.json` | **diubah** (keputusan pemilik, detail implementasi, kriteria numerik = AUDIT §7) |
| `e3d1.py` | baru |
| `AUDIT_PRAINFERENSI_E3D1.md` | baru (laporan ini) |
| `run/fitur_inesco_em1.npz` | baru (fitur em-feat-v1 INESCO jalur `/analyze`; SHA `b272f8d6…`) |
| `run/praujian_e3d1.json`, `run/praujian_ringkas_per_kondisi.csv`, `run/praujian_pergeseran_per_kondisi.csv` | baru (run 2) |
| `run/*_run1.*` | baru (run 1, disimpan untuk jejak audit) |

Tidak ada berkas lain yang berubah. `git status --short` hanya menunjukkan `protokol_e3d1.json` (M); berkas baru ada di
folder yang di-gitignore.

## 6. Konfirmasi

- **Tidak ada model yang dimuat dan tidak ada inferensi.**
  - Bagian `fitur` dan `praujian` tidak mengimpor `joblib`/`sklearn`/`torch` (penjaga impor aktif; pemeriksaan #18
    PASS).
  - `predict_proba` hanya ada di `bagian_inferensi` (#1 PASS).
  - Bagian `inferensi` dicoba tanpa flag dan **menolak** di baris pertama (`AssertionError: butuh
    --konfirmasi-inferensi`), sebelum impor `joblib`.
- Tidak ada training.
- Model produksi, fitur produksi, `/analyze`, TTS, dan folder E tidak diubah.
- Tidak ada commit atau push. Protokol belum dikunci.

---

## 7. Revisi definisi U (keputusan pemilik proyek 2026-12-03) dan praujian ulang — *HISTORIS: hasil 20/20 di `run/praujian_U/` dan deskripsi gerbang di sini sudah digantikan; status terkini: `PERBAIKAN_GERBANG_E3D1.md` dan `PERBAIKAN_INTEGRITAS_INPUT_E3D1.md` (`run/praujian_U_v3/`)*

**Keputusan:** acuan penutur = **median atas ucapan** dari [median log₂(f0_mean) potongan bersuara ucapan itu]. Setiap
ucapan berbobot sama. Berlaku untuk oracle dan semua kalibrasi c/d.

**Alasan:** definisi P memberi bobot lebih pada ucapan panjang (bias komposisi emosi), dan satuannya tidak setara dengan
acuan populasi yang kurang lebih berbobot per klip (§3).

**Yang tidak berubah:**
- acuan populasi 197,43 Hz;
- kriteria dan ambang GO/NO-GO;
- mbaz opsi A;
- e1 (127 acuan, 50 undian);
- e2 deskriptif;
- kontrol non-F0.

**Perubahan berkas:**
- `protokol_e3d1.json`:
  - `acuan_penutur_inesco` = definisi U;
  - blok baru `revisi_definisi`: tanggal, dari/ke, alasan, ditemukan sebelum inferensi tanpa hasil model, daftar yang
    tidak berubah;
  - status tetap **belum dikunci**.
- `e3d1.py`:
  - `acuan_penutur` mengikuti definisi U (dipakai oleh oracle dan semua c/d);
  - keluaran praujian ditulis ke `run/praujian_U/`. Hasil run 1–2 (definisi P) tetap di `run/` sebagai riwayat;
  - gerbang inferensi membaca `run/praujian_U/praujian_e3d1.json`;
  - tambahan pemeriksaan #18–19 (bobot ucapan sama).

### Hasil praujian run 3 (definisi U): **20/20 PASS**

| # | pemeriksaan | hasil |
|---|---|---|
| 1 | predict/predict_proba/fit/joblib hanya di `bagian_inferensi` (AST) | PASS |
| 2 | ambang protokol = teks AUDIT §7 | PASS |
| 3 | acuan populasi = nilai terkunci (hitung ulang beda 8,6·10⁻⁷ st) | PASS |
| 4 | rentang latih f0_mean = protokol | PASS |
| 5 | 127 acuan latih = `r1` | PASS |
| 6 | semua 2.398 ucapan punya potongan | PASS |
| 7 | fitur baseline tanpa NaN/inf | PASS |
| 8 | silang F0 vs audit E3-D (1.488 ucapan, beda maks 1,5·10⁻⁵ Hz) | PASS |
| 9 | rencana kondisi deterministik | PASS |
| 10 | jumlah undian sesuai (154) | PASS |
| 11 | fitur di luar kolom terubah identik bit per bit di semua kondisi | PASS |
| 12 | fitur terubah tanpa negatif/NaN/inf | PASS |
| 13 | skala tepat r di semua kondisi | PASS |
| 14 | potongan tak bersuara tetap 0 | PASS |
| 15 | e1 dari 127 acuan latih | PASS |
| 16 | e2 = 1/oracle | PASS |
| 17 | pergeseran oracle ≈ indikatif REVIEW (± 0,5 st) | **PASS** (FAIL di definisi P) |
| 18 | **baru:** bobot ucapan sama, invarian penggandaan. Potongan setiap ucapan digandakan acak 1–6×, acuan **tidak berubah** (persis) | PASS |
| 19 | **baru:** bobot ucapan sama, implementasi independen. Loop eksplisit per ucapan memberi acuan **identik** | PASS |
| 20 | joblib/sklearn/torch tidak diimpor | PASS |

### Perubahan acuan dan pergeseran oracle per penutur

| penutur | acuan P (lama) | **acuan U** | U − P | geser oracle P | **geser oracle U** |
|---|---|---|---|---|---|
| fcim | 284,8 Hz | **282,2 Hz** | −0,16 st | −6,34 st | **−6,18 st** |
| fyat | 241,6 Hz | **255,7 Hz** | +0,98 st | −3,50 st | **−4,47 st** |
| mbaz | 189,3 Hz | **193,3 Hz** | +0,37 st | +0,73 st | **+0,36 st** |
| mdpa | 191,8 Hz | **197,5 Hz** | +0,51 st | +0,50 st | **−0,01 st** |

### Pergeseran per kondisi (rata; min…maks; semiton) dan nilai di luar rentang latih

Sumber: `run/praujian_U/praujian_ringkas_per_kondisi.csv`.

| kondisi | fcim | fyat | mbaz | mdpa |
|---|---|---|---|---|
| b oracle | −6,18 | −4,47 | +0,36 | −0,01 |
| c N = 10 | −6,34 (−7,2…−5,2) | −3,69 (−6,0…−0,4) | +0,11 (−2,9…+2,0) | −0,68 (−4,4…+2,5) |
| c N = 20 | −6,10 (−7,0…−4,9) | −4,52 (−5,6…−3,2) | −0,13 (−1,5…+1,4) | +0,00 (−2,6…+2,1) |
| d *angry* | −6,82 | −6,17 | −3,13 | −6,20 |
| d *happy* | −4,18 | −1,02 | +0,95 | +1,71 |
| d *sad* | −7,56 | −4,63 | +2,36 | +1,50 |
| e1 plasebo | −0,74 (−5,3…+6,6) | −0,85 (−5,3…+4,7) | −0,32 (−6,1…+7,6) | +0,22 (−5,1…+7,6) |
| e2 | +6,18 | +4,47 | −0,36 | +0,01 |
| f kontrol | −6,18 | −4,47 | +0,36 | −0,01 |

Nilai di luar rentang latih:
- **Oracle:** f0_mean di luar rentang latih 0% untuk semua penutur. f0_max > 400 Hz hanya pada **mbaz 15,5%** (r = 1,021);
  mdpa kini 0%.
- **e2:** fcim 60% f0_mean di luar rentang dan 99,6% f0_max > 400; fyat 14% / 82%; mdpa 16% f0_max > 400.
- **d *happy* / *sad*** pada mbaz/mdpa: 18–34% f0_max > 400.

Catatan untuk opsi A: dengan definisi U, oracle **hampir tidak menggeser mbaz (+0,36 st) dan mdpa (−0,01 st)**. Temuan
desain di REVIEW §6.2 tetap berlaku. Kegagalan bagian mbaz dari K-oracle akan dilaporkan sebagai kegagalan hipotesis
normalisasi level F0 untuk bias mbaz, sesuai keputusan opsi A.

### Status: **siap dikunci, menunggu persetujuan**

Semua pemeriksaan pra-inferensi PASS. Langkah berikutnya, masing-masing butuh persetujuan terpisah:
1. Kunci protokol (status diawali "dikunci") dan commit.
2. Jalankan ulang praujian (SHA protokol berubah setelah dikunci, sehingga gerbang inferensi membutuhkan praujian
   dengan SHA baru).
3. Jalankan inferensi dengan `--konfirmasi-inferensi`.

**Konfirmasi:**
- Tidak ada model yang dimuat dan tidak ada predict/predict_proba.
- Tidak ada training atau inferensi.
- Bagian inferensi diuji tanpa flag dan menolak di baris pertama.
- Tidak ada commit atau push.
