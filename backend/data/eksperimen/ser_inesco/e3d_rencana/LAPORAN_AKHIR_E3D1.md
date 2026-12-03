# Laporan akhir E3-D1: normalisasi F0 per penutur saat inferensi (INESCO)

| | |
|---|---|
| verdict resmi | **`hentikan_hipotesis`** (`run/e3d1_verdict.json`) |
| protokol | `protokol_e3d1.json`, dikunci di commit `1236f7a`, SHA-256 `d997e106…cfe28` |
| skrip | `e3d1.py`, SHA-256 `4e1763d4…eb94af` (= `skrip_terpatok`) |
| inferensi | dijalankan di luar sesi asisten pada HEAD `4dd78b5` (`main` = `origin/main`), hasil di-commit di `2b373b7` |
| model | `models/emotion.joblib` (em-feat-v1, StandardScaler + MLP, 7 kelas), **dibekukan**, tidak dilatih ulang |
| data uji | INESCO: 2.398 ucapan, 3.697 potongan 3 detik, 4 penutur (fcim, fyat, mbaz, mdpa), kelas angry/happy/sad |

Semua angka di laporan ini dikutip dari `run/e3d1_verdict.json`, `run/e3d1_hasil_per_kondisi.csv`,
`run/e3d1_confusion_stress.csv`, dan `run/praujian_terkunci/`, dibulatkan ke 4 desimal. Tidak ada inferensi, training,
atau perubahan berkas eksperimen yang dilakukan untuk laporan ini.

## 1. Latar belakang dan hipotesis

Pada eksperimen sebelumnya (E3-C, dirangkum di `AUDIT_E3D_NORMALISASI_F0.md` §3), model SER memperlihatkan **bias arah
per penutur** pada INESCO: fcim cenderung diprediksi *angry*, dan mbaz cenderung *happy*. Audit E3-D menemukan bahwa pada
analisis pusat kelas dengan F0 saja, arah bias itu ikut muncul, dan normalisasi F0 per penutur mengurangi porsi variasi
F0 karena penutur (η² 0,293 → 0,015).

Model produksi memakai 5 fitur F0 dalam Hz (`f0_mean`, `f0_std`, `f0_min`, `f0_max`, `f0_range`; indeks 93–97). Fitur
ini dapat dinormalkan tanpa menyentuh fitur lain dan tanpa melatih ulang model.

**Hipotesis (AUDIT E3-D §6):**
- **H1:** menggeser 5 fitur F0 setiap penutur INESCO ke acuan populasi latih produksi menaikkan BA 3 kelas dan
  mengurangi bias arah (fcim → *angry*, mbaz → *happy*), tanpa merugikan fyat/mdpa.
- **H0:** tidak ada perbaikan yang melebihi plasebo.

Audit yang sama sudah mencatat bukti yang menentang sebelum eksperimen dijalankan: pola emosi per penutur tetap berbeda
setelah normalisasi (*sad* fcim di atas *angry*-nya), dan analisis pusat kelas bukan bukti bahwa model memakai F0.

## 2. Tujuan

Menguji, **hanya lewat inferensi** pada model produksi yang dibekukan, apakah normalisasi F0 per penutur:
1. memberi manfaat bila statistik penutur diketahui sempurna (oracle, batas atas);
2. lebih baik daripada plasebo dan kontrol non-F0;
3. bertahan bila statistik penutur diperkirakan dari sedikit ucapan (kalibrasi realistis);
4. aman bila kalibrasi hanya berisi satu emosi.

Kriteria GO/NO-GO ditetapkan **sebelum** eksperimen (`AUDIT_E3D_NORMALISASI_F0.md` §7) dan disalin tanpa perubahan ke
protokol.

## 3. Metodologi dan kondisi

**Transformasi.** `x' = float32(float64(x) × r)` untuk indeks 93–97, dengan
`r = 2^(acuan_populasi_log2 − acuan_penutur_log2)`. Potongan tak bersuara tetap 0, dan 95 fitur lain identik bit per bit.

- **Acuan populasi:** median antar-penutur dari median log2 `f0_mean` per penutur, dihitung pada data latih produksi
  non-augmentasi. Nilainya **197,43 Hz** (log2 7,625190), dikunci.
- **Acuan penutur (definisi U):** median per ucapan dari median log2 `f0_mean` potongan bersuara, lalu median antar-ucapan,
  sehingga setiap ucapan berbobot sama. Definisi ini direvisi dari P → U **sebelum** inferensi, karena alasan pembobotan
  durasi (`revisi_definisi` di protokol).

**Kondisi** (protokol `kondisi`; total 154 evaluasi):

| kondisi | isi | jumlah |
|---|---|---|
| a_baseline | tanpa perubahan | 1 |
| b_oracle | acuan dari semua ucapan penutur (transduktif, batas atas) | 1 |
| c_kalibrasi_campuran | N = 10 / 20 ucapan acak tanpa memandang label; ucapan kalibrasi dikeluarkan dari evaluasi | 20 + 20 undian |
| d_kalibrasi_satu_emosi | N = 10 ucapan dari satu emosi (angry/happy/sad) | 3 × 20 undian |
| e1_plasebo | acuan ditarik acak dari 127 acuan penutur latih produksi | 50 undian |
| e2_tanda_terbalik | r → 1/r (deskriptif saja, bukan kriteria) | 1 |
| f_kontrol_non_f0 | `centroid_mean`/`centroid_std` (85, 86) dikali r oracle; F0 tidak diubah | 1 |

**Pergeseran oracle per penutur** (`praujian_terkunci`):

| penutur | acuan | pergeseran |
|---|---|---|
| fcim | 282,19 Hz | **−6,18 st** |
| fyat | 255,66 Hz | **−4,47 st** |
| mbaz | 193,32 Hz | +0,36 st |
| mdpa | 197,53 Hz | −0,01 st |

Pada oracle, 15,5% potongan mbaz mendapat `f0_max` > 400 Hz.

**Evaluasi.**
- Probabilitas 7 kelas per potongan dirata per ucapan dengan bobot energi seperti `emotion.analyze`, lalu dibatasi ke
  3 kelas (p_angry, p_happy, p_sad dinormalkan; prediksi = argmax).
- **Metrik utama:** BA 3 kelas per penutur, dirata 4 penutur, berpasangan terhadap baseline pada ucapan yang sama.
- **Ketidakpastian:** bootstrap 1.000× klaster nomor kalimat, distratifikasi per emosi, untuk b/e2/f (CI 95% persentil).
  Untuk c/d/e1 dilaporkan persentil 2,5/97,5 antar-undian.
- **RNG terkunci:** kalibrasi `default_rng([20261204, pi, kode, u])`, plasebo `default_rng([20261205, pi, u])`, bootstrap
  `default_rng(20261206)`.

**Integritas pelaksanaan.**
- Gerbang G0–G8 dan G7/7b lolos, karena keluaran hanya ditulis setelah semuanya lolos.
- SHA protokol, skrip, dan keempat input yang dicatat verdict = pin protokol (diverifikasi ulang untuk laporan ini).
- Lingkungan: Python 3.12.16, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.9.1, joblib 1.6.0. Model
  dilatih dengan scikit-learn 1.9.1.

## 4. Hasil yang diukur

### 4.1 Kondisi tetap (seluruh 2.398 ucapan)

| metrik | a_baseline | b_oracle | e2_tanda_terbalik | f_kontrol_non_f0 |
|---|---|---|---|---|
| **BA rata 4 penutur** | **0,4318** | 0,4283 | 0,4267 | 0,4210 |
| Δ BA terhadap baseline | — | **−0,0035** | −0,0050 | −0,0108 |
| CI 95% Δ (bootstrap klaster kalimat) | — | **[−0,0100; +0,0029]** | [−0,0118; +0,0023] | [−0,0175; −0,0035] |
| BA fcim / fyat / mbaz / mdpa | 0,3425 / 0,5439 / 0,4004 / 0,4402 | 0,3346 / 0,5380 / 0,4004 / 0,4402 | 0,3277 / 0,5402 / 0,3988 / 0,4402 | 0,3122 / 0,5348 / 0,3968 / 0,4402 |
| porsi prediksi *angry* fcim (label lain) | 0,6976 | **0,7415** | 0,6683 | 0,7976 |
| porsi prediksi *happy* mbaz (label lain) | 0,6504 | **0,6478** | 0,6530 | 0,6632 |
| macro-F1 | 0,4207 | 0,4159 | 0,4143 | 0,4115 |
| AUC OvR | 0,6368 | 0,6361 | 0,6313 | 0,6253 |
| recall angry / happy / sad (rata) | 0,5339 / 0,5327 / 0,2286 | 0,5405 / 0,5221 / 0,2224 | 0,5326 / 0,5327 / 0,2148 | 0,5497 / 0,4771 / 0,2362 |

**Confusion fcim** (`e3d1_confusion_stress.csv`), jumlah ucapan berlabel *happy* / *sad* yang diprediksi *angry*:

| | happy → angry | sad → angry |
|---|---|---|
| a_baseline | 158 | 128 |
| b_oracle (F0 diturunkan 6,18 st) | 162 | **142** |
| e2_tanda_terbalik (F0 dinaikkan 6,18 st) | 161 | **113** |

Prediksi mdpa identik di keempat kondisi, dan mbaz hampir identik. Ini konsisten dengan pergeseran oracle yang nyaris
nol untuk kedua penutur itu.

### 4.2 Kondisi berundian (rata antar-undian; persentil 2,5–97,5)

| kondisi | n | Δ BA terhadap baseline subset | rentang undian | Δ BA oracle pada subset yang sama |
|---|---|---|---|---|
| c_kalibrasi_campuran_N10 | 20 | −0,0005 | [−0,0032; +0,0019] | −0,0035 |
| c_kalibrasi_campuran_N20 | 20 | −0,0017 | [−0,0044; +0,0014] | −0,0036 |
| d_kalibrasi_angry_N10 | 20 | +0,0005 | [−0,0015; +0,0027] | −0,0035 |
| d_kalibrasi_happy_N10 | 20 | +0,0001 | [−0,0020; +0,0026] | −0,0034 |
| d_kalibrasi_sad_N10 | 20 | +0,0023 | [+0,0002; +0,0042] | −0,0034 |
| **e1_plasebo_acak** | 50 | **+0,0012** | [−0,0036; +0,0057] | −0,0035 |

Pada e1, 70% undian memberi Δ BA > 0 (minimum −0,0041, maksimum +0,0076).

### 4.3 Skor stress produksi (deskriptif, bukan kriteria)

Rata `stress_from_probs` per label:
- **fyat:** turun pada oracle (angry 46,1 → 43,9; happy 43,4 → 34,9; sad 73,5 → 67,7) dan naik pada e2 (52,1 / 53,0 /
  79,3);
- **fcim:** berubah kecil (≤ 1 poin pada oracle);
- **mbaz / mdpa:** praktis tidak berubah.

## 5. Evaluasi kriteria (angka dari protokol, tidak diubah)

| kriteria | syarat | hasil terukur | status |
|---|---|---|---|
| **G_integritas** | fitur di luar kolom yang diubah identik bit per bit; baseline diprediksi 2× identik | `true` | **LOLOS** |
| **K_oracle** | Δ BA ≥ +0,03 **dan** porsi bias fcim → *angry* dan mbaz → *happy* masing-masing turun ≥ 0,05 **dan** BA fyat/mdpa ≥ baseline − 0,03 | Δ BA **−0,0035** (gagal); fcim *angry* **naik** +0,0439 (gagal); mbaz *happy* turun 0,0026 (gagal); fyat −0,0059 dan mdpa 0,0000 (lolos) | **GAGAL** |
| **K_plasebo** | manfaat oracle > 2 × manfaat e1 **dan** > 2 × manfaat f | −0,0035 > 2 × 0,0012 = 0,0023? **tidak**; −0,0035 > 2 × (−0,0108) = −0,0215? ya | **GAGAL** (karena e1) |
| **K_realistis** | c (N = 10) mempertahankan ≥ 50% manfaat oracle | manfaat oracle pada subset c10 negatif (−0,0035), sehingga tidak ada manfaat yang bisa dipertahankan; c10 = −0,0005 | **GAGAL** |
| **K_satu_emosi** | untuk tiap emosi: BA ≥ baseline − 0,01 **dan** tidak ada recall kelas turun > 0,10 | Δ BA angry +0,0005, happy +0,0001, sad +0,0023; recall turun maksimum 0,0150 / 0,0036 / 0,0089 | **LOLOS** |

**Aturan verdict** (protokol `kriteria.verdict`): `hentikan_hipotesis` bila K_oracle **atau** K_plasebo gagal. Keduanya
gagal, sehingga verdict = **`hentikan_hipotesis`**. Hasil K_realistis dan K_satu_emosi tidak mengubah verdict.

## 6. Interpretasi

Bagian ini adalah penafsiran atas angka §4–§5, bukan pengukuran baru.

1. **Pada batas atas sekalipun, normalisasi F0 tidak menolong.** Oracle memakai statistik penutur yang sempurna, dan
   BA-nya malah turun 0,0035. CI 95% bootstrap [−0,0100; +0,0029] mencakup 0, sedangkan batas atasnya (+0,0029) jauh di
   bawah ambang +0,03. Jadi kegagalan K_oracle bukan sekadar efek titik: manfaat sebesar ambang tidak sesuai dengan data
   pada tingkat ketidakpastian klaster-kalimat ini.
2. **Arah bias fcim tidak bergerak seperti yang dihipotesiskan.** Menurunkan F0 fcim 6,18 st ke arah acuan populasi
   justru **menaikkan** porsi prediksi *angry* (0,6976 → 0,7415; *sad* → *angry* 128 → 142). Menaikkan F0 (e2) malah
   sedikit menurunkannya (0,6683). Artinya, pada model produksi, bias fcim → *angry* kemungkinan besar **tidak**
   ditimbulkan oleh offset F0 penutur yang tinggi. Ini konsisten dengan catatan pra-eksperimen bahwa pola emosi fcim
   berbeda dari penutur lain (AUDIT E3-D §3). e2 bersifat deskriptif, sehingga pengamatan ini bukan uji formal.
3. **Bias mbaz tidak tersentuh.** Pergeseran oracle mbaz hanya +0,36 st, dan porsi *happy* nyaris tetap (−0,0026). Sesuai
   keputusan pemilik (opsi A), ini dicatat sebagai **kegagalan normalisasi tingkat F0** untuk mengatasi bias mbaz, bukan
   alasan mengubah ambang.
4. **Informasi penutur yang benar tidak lebih baik daripada informasi acak.** Plasebo e1 (acuan dari penutur latih acak)
   memberi Δ BA rata +0,0012, lebih tinggi daripada oracle (−0,0035). Dengan demikian, setiap perubahan kecil yang
   terlihat tidak dapat dikaitkan dengan pengetahuan tentang penutur.
5. **Sensitivitas model terhadap offset F0 kecil pada skala BA.** Pergeseran sampai −6,2 st pada 5 fitur F0 mengubah BA
   rata kurang dari 0,01. Sebaliknya, kontrol non-F0 (centroid × r) menurunkan BA 0,0108 dengan CI yang **tidak**
   mencakup 0 [−0,0175; −0,0035]. Ini hanya pengamatan deskriptif tentang kontrol: perubahan fitur centroid berdampak lebih
   besar daripada perubahan F0 sebesar yang sama.
6. **K_satu_emosi lolos karena efeknya kecil, bukan karena normalisasi terbukti aman dan berguna.** Kalibrasi satu emosi
   tidak merusak (Δ BA −0,0005…+0,0023, recall turun ≤ 0,015), karena pergeseran F0 memang hampir tidak memengaruhi
   keputusan model. d_sad_N10 memberi Δ +0,0023 dengan rentang undian yang seluruhnya positif, tetapi angka ini jauh di
   bawah ambang mana pun dan tidak termasuk hipotesis yang diuji. Ia **tidak** boleh ditafsirkan sebagai temuan.

## 7. Alasan verdict `hentikan_hipotesis`

- **K_oracle gagal** pada ketiga syarat manfaatnya: BA turun, bias fcim naik, dan bias mbaz tidak turun berarti.
  AUDIT §7 menyatakan: *"bila oracle pun tidak menolong, normalisasi F0 tidak layak dikejar"*.
- **K_plasebo gagal:** manfaat oracle tidak melampaui dua kali manfaat plasebo e1, yang bahkan sedikit positif.
- Kedua kegagalan masing-masing sudah cukup untuk verdict ini menurut aturan yang ditetapkan sebelum eksperimen. Tidak
  ada ambang, kriteria, atau definisi yang diubah setelah hasil terlihat. Protokol terkunci sebelum inferensi, dan
  satu-satunya revisi metodologis (P → U) terjadi sebelum inferensi tanpa melihat hasil model.

## 8. Keterbatasan

**Keterbatasan bukti eksperimen ini:**
1. **Hanya 4 penutur.** Kriteria memakai estimasi titik rata 4 penutur. CI bootstrap dihitung atas klaster kalimat,
   bukan atas penutur, sehingga ketidakpastian antar-penutur tidak tercermin.
2. **Ujaran akting, isi kalimat terikat emosi, dan penutur ≡ jalur rekaman** (E3-C). Efek penutur dan efek rekaman tidak
   dapat dipisahkan.
3. **Evaluasi subset 3 kelas dari model 7 kelas lintas domain.** Hasilnya bukan akurasi model secara keseluruhan dan
   **bukan akurasi pengguna nyata**. INESCO tidak memiliki kelas netral, jadi acuan "median penutur" selalu tercampur
   emosi.
4. **Kelemahan K_plasebo yang tercatat sebelum eksperimen:** e1 menggeser −6,1 sampai +7,6 st, dan sebagian potongan
   keluar dari dukungan latih. Kekhawatiran awalnya adalah plasebo merugikan sehingga K_plasebo terlalu mudah lolos.
   Kenyataannya e1 sedikit positif, dan K_plasebo gagal.
5. **mbaz di luar rentang latih:** 15,5% potongan f0_max > 400 Hz pada oracle.
6. **Manfaat rata didominasi fcim/fyat.** Hanya dua penutur itu yang mendapat pergeseran berarti, sehingga hasil rata
   pada dasarnya diuji oleh dua penutur perempuan.
7. **Kontrol non-F0 terbatas,** hampir identitas untuk penutur laki-laki (mbaz/mdpa, r ≈ 1).
8. **Estimator F0 produksi** (autokorelasi, batas 400 Hz) meremehkan F0 *angry* bernada tinggi (AUDIT E3-D §1). Normalisasi
   memakai estimator ini apa adanya, sehingga kesimpulan berlaku untuk F0 **sebagaimana diukur produksi**.
9. **Cakupan model:** hanya model fitur produksi em-feat-v1. Tidak ada kesimpulan tentang SERKecil atau model lain.

**Keterbatasan pencatatan:** `run/e3d1_inferensi.log` (keluaran konsol, UTF-16, hanya berisi baris verdict) ter-gitignore
dan **tidak** ikut di-commit `2b373b7`. Waktu eksekusi tidak tercatat. Bukti resmi tetap tiga artefak yang di-commit dan
`praujian_terkunci/`.

## 9. Kesimpulan dan implikasi untuk SER KeluhApp

**Kesimpulan.**
- Pada INESCO, normalisasi F0 per penutur saat inferensi **tidak** memperbaiki model produksi: BA tidak naik, bias arah
  tidak berkurang (fcim memburuk), dan tidak lebih baik daripada plasebo.
- Hipotesis H1 **dihentikan**, sesuai kriteria yang ditetapkan sebelumnya.

**Implikasi** (berdasarkan hasil di atas; bukan rancangan eksperimen baru):
1. **Produksi tidak diubah.** Tidak ada alasan menambahkan normalisasi F0 per penutur atau kalibrasi F0 per sesi ke
   jalur `/analyze`.
2. **Tidak ada rancangan training dengan fitur F0 ternormalisasi.** Verdict `GO_ke_rancangan_training` tidak tercapai.
   `FEATURE_VERSION` dan model produksi tetap.
3. **Bias penutur pada INESCO tetap belum terjelaskan.** E3-D1 hanya menunjukkan bahwa offset F0 tingkat penutur bukan
   penyebab utamanya pada model produksi. Penjelasan lain (gaya ekspresi per penutur, kanal rekaman, fitur spektral
   seperti centroid yang lebih sensitif pada kontrol f) **belum diuji**, dan memerlukan keputusan serta protokol terpisah
   bila ingin dikejar.
4. **Pesan untuk komunikasi produk tetap sama:** skor tekanan vokal adalah estimasi dari model yang dilatih pada ujaran
   akting, dengan akurasi lintas bahasa/penutur yang terbatas, dan harus disajikan sebagai pendamping refleksi, bukan
   diagnosis.

## Lampiran: berkas yang menjadi dasar laporan

- `protokol_e3d1.json` (terkunci): `kondisi`, `evaluasi`, `kriteria`, `acuan_populasi`, `acuan_penutur_inesco`,
  `revisi_definisi`, `keputusan_pemilik`, `rng`, `model`.
- `AUDIT_E3D_NORMALISASI_F0.md`: §1, §3, §6, §7 (latar belakang, hipotesis, kriteria).
- `run/e3d1_verdict.json`, `run/e3d1_hasil_per_kondisi.csv` (154 baris), `run/e3d1_confusion_stress.csv` (48 baris).
- `run/praujian_terkunci/praujian_e3d1.json` (pergeseran oracle, ringkasan fitur) dan
  `praujian_ringkas_per_kondisi.csv` (porsi f0_max > 400 Hz).
- `run/e3d1_inferensi.log` (tidak ter-commit).
