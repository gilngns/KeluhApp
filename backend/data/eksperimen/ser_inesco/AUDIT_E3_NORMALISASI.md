# Audit E3 — kelayakan GroupNorm dan LayerNorm untuk SER INESCO (tanpa training)

Dibuat 2 Des 2026, berdasarkan commit `ed719a0`. **Audit statis saja**: tidak ada training, inferensi, unduhan, atau
perubahan kode. Sumber: `backend/notebooks/ser_training_inesco.ipynb` (sel 3, 11, 14, 34, 37, 41, 45), laporan
`e2a_a58f4dcbd1/LAPORAN_E2A.md`, `e2c_77505a7fea/LAPORAN_E2C_FINAL.md`, `e1b_a572ce1adc/ringkasan.json`,
`diag_e1_20261202_002213/ringkasan.json`, dan `e2c_77505a7fea/kelayakan_per_model.csv`.

**Status: rancangan, menunggu persetujuan.** Ambang di §5 adalah usulan dan baru dikunci setelah disetujui, sebelum run.

## 0. Ringkasan

- Model eksperimen `SERKecil` (± 61 rb parameter) punya **4 BatchNorm2d** (16, 32, 64, 64 kanal), satu di tiap blok
  konvolusi. Tidak ada BN lain. **Model produksi tidak terdampak**: `app/emotion.py` memakai bundel `joblib` (MLP sklearn,
  fitur MFCC). CNN ini belum pernah dipakai di aplikasi.
- **GroupNorm dan LayerNorm bisa langsung dipasang** di tempat BN (bentuk tensor, jumlah parameter affine, dan
  inisialisasi sama). Data uji juga mendukung: tiap jendela evaluasi sama panjang dengan potongan training (150 frame).
- Data E2-C memisahkan dua masalah:
  1. **Statistik BN dari EMA yang meleset** di model tanpa adaptasi. Masalah ini sudah bisa ditutup **tanpa** mengganti
     arsitektur, cukup dengan menghitung ulang statistik BN dari data latih (snapshot_bn: TIDAK LAYAK 28 → 13 dari 60).
  2. **Pergeseran penutur pada fcim dan mbaz**: bias sistematis yang tersisa setelah snapshot_bn (fcim 0,49, mbaz 0,59).
     Hanya AdaBN yang menutupnya, dan AdaBN butuh ± 600 ucapan.
- GN/LN pasti menghilangkan masalah (1), karena tidak ada running statistics. Pertanyaan yang benar-benar terbuka adalah
  (2). Di situ ada **bukti peringatan**: E2-A `adabn_ucapan`, yaitu statistik normalisasi dari satu ucapan saja, gagal
  (BA 0,44, 70% prediksi happy). Statistik per ucapan ikut membawa sinyal emosi.
- **Pembanding yang adil adalah snapshot_bn (0,654; TIDAK LAYAK 13/60), bukan snapshot mentah (0,595).** Kalau GN/LN
  hanya menyamai snapshot_bn, penggantian arsitektur tidak memberi apa-apa yang belum bisa dicapai dengan BN.
- **Usulan:** satu eksperimen berpasangan (E3-A) dengan dua lengan baru, **GroupNorm G = 4** dan **LayerNorm =
  GroupNorm(1, C)**, pada split E2-C desain B, seed 42 dulu, dengan inisialisasi, urutan batch, dan augmentasi yang
  identik dengan model BN. Kalau harus memilih satu, **GroupNorm G = 4 diuji lebih dulu** (alasan di §6).

## 1. Arsitektur model saat ini

Definisi `SERKecil` ada di notebook sel 14 (baris 54–68). Dipakai oleh LOSO, E1-A, E1-B, E2-A, dan E2-C.

| tahap | operasi | bentuk keluaran (per jendela) | parameter |
|---|---|---|---|
| input | log-mel 64 bin, CMN per ucapan, z-score per bin dari statistik latih, potongan 150 frame (1,5 dtk) | 1 × 64 × 150 | – |
| blok 1 | Conv2d 1→16, 3×3, pad 1 → **BatchNorm2d(16)** → ReLU → MaxPool 2 | 16 × 32 × 75 | 160 + 32 |
| blok 2 | Conv2d 16→32 → **BatchNorm2d(32)** → ReLU → MaxPool 2 | 32 × 16 × 37 | 4.640 + 64 |
| blok 3 | Conv2d 32→64 → **BatchNorm2d(64)** → ReLU → MaxPool 2 | 64 × 8 × 18 | 18.496 + 128 |
| blok 4 | Conv2d 64→64 → **BatchNorm2d(64)** → ReLU → MaxPool 2 | 64 × 4 × 9 | 36.928 + 128 |
| kepala | rata di frekuensi → [rata, maks] di waktu → Dropout 0,3 → Linear 128→3 | 3 | 387 |

Total 60.963 parameter, dengan 352 di antaranya affine BN (γ, β). Tambahan 352 buffer running mean/var dan 4
`num_batches_tracked`.

**Training** (`latih`, sel 14):
- AdamW, lr 1e-3, weight decay 1e-4 (juga dikenakan ke γ/β BN), batch 32, `shuffle=True`, tanpa `drop_last`;
- satu potongan acak 150 frame per ucapan per epoch, ditambah SpecAugment (≤ 8 bin mel, ≤ 15 frame diisi 0);
- bobot kelas seimbang.

**Evaluasi** (`prediksi`): `model.eval()`, semua jendela 150 frame (langkah 75) dari **satu ucapan** sebagai satu batch,
lalu softmax dirata-rata.

**E2-C desain B** (`model_e2c`, sel 45): tepat 20 epoch, tanpa validasi, tanpa scheduler, 1.438–1.440 file latih
(± 45 langkah per epoch).

## 2. Lokasi dan fungsi BatchNorm

**Konfigurasi.** Bawaan PyTorch: `eps = 1e-5`, `momentum = 0.1`, `affine = True`, `track_running_stats = True`.
Tidak ada yang diubah di notebook.

**Perilaku saat training.**
- Normalisasi per kanal memakai statistik **batch** (32 jendela acak dari campuran 3 penutur latih).
- Running mean/var diperbarui dengan EMA momentum 0,1. Akibatnya statistik yang dipakai saat evaluasi didominasi
  ± 10–20 batch terakhir, yang dihitung saat bobot masih berubah.

**Perilaku saat evaluasi.** Normalisasi memakai running statistics (EMA). Batch jendela satu ucapan tidak memengaruhi
hasil.

**Fungsi lain yang menyentuh BN** (semuanya hanya untuk model BN):

| fungsi | lokasi | yang dilakukan |
|---|---|---|
| `hitung_ulang_bn` | sel 37 | reset buffer, `momentum = None` (rata kumulatif), hanya BN mode train, jendela tanpa augmentasi, batch 64 (`E1B_BATCH_BN`) |
| `rata_bobot` | sel 37 | SWA: buffer BN tidak dirata-rata, harus dihitung ulang |
| `bn_adaptasi` | sel 41 | `hitung_ulang_bn` dari indeks mana pun; dipakai untuk snapshot_bn (data latih) dan AdaBN (audio penutur test) |
| `evaluasi_diagnostik` | sel 34 | memeriksa semua `state_dict` (termasuk buffer) dan RNG tidak berubah; **tidak bergantung pada BN**, aman untuk GN/LN |

**Apa yang diajarkan eksperimen sebelumnya tentang BN:**

| temuan | sumber | arti untuk GN/LN |
|---|---|---|
| Recall dan porsi prediksi melompat antar epoch, sementara AUC stabil ("snapshot tidak stabil", 3/4 lipatan) | E1-A | batas keputusan bergeser; salah satu penyebab yang masuk akal adalah statistik BN EMA |
| SWA + hitung ulang BN gagal; snapshot_bn hanya +0,01 di seed lama, +0,06 di seed baru | E1-B | merata-ratakan bobot tidak menutup masalah |
| snapshot → snapshot_bn: BA 0,595 → 0,654, TIDAK LAYAK 28 → 13/60 | E2-C | separuh model runtuh disebabkan statistik EMA; ini diperbaiki **tanpa** data pengguna |
| Setelah snapshot_bn, fyat 0,738 (sd 0,029) dan mdpa 0,791 (sd 0,032) sudah stabil, tetapi fcim 0,493 (sd 0,078, dominan angry) dan mbaz 0,594 (sd 0,077) tidak | E2-C, `kelayakan_per_model.csv` | yang tersisa adalah **pergeseran penutur sistematis**, bukan derau |
| AdaBN dari ± 600 ucapan: fcim 0,761, mbaz 0,841; dari 20 ucapan: 0,744 rata; dari 1 ucapan: **0,442** | E2-A, E2-C | pergeseran itu ada di statistik aktivasi per kanal; statistik dari **satu** ucapan menghapus sinyal emosi |
| AUC hampir tidak berubah oleh AdaBN (0,926 → 0,933) | E2-A | masalahnya offset/ambang, bukan representasi |

## 3. Kelayakan GroupNorm dan LayerNorm

### 3a. Kelayakan teknis — layak

- `nn.GroupNorm(G, C)` menerima tensor (N, C, H, W) seperti BatchNorm2d. Bisa langsung menggantikan BN di dalam blok,
  dengan affine per kanal (jumlah parameter sama, 352) dan **tanpa buffer**.
- **Inisialisasi identik.** `reset_parameters` BN dan GN sama-sama hanya `ones_`/`zeros_` tanpa RNG (dicek di PyTorch
  terpasang). Dengan seed yang sama, bobot conv/linear awal, urutan DataLoader, potongan acak, mask SpecAugment, dan
  mask dropout akan **identik** dengan model BN. Perbandingannya berpasangan sempurna; satu-satunya beda adalah
  normalisasi.
- **Konsistensi train/eval.** GN/LN menghitung statistik per sampel. Training memakai potongan 150 frame, dan evaluasi
  juga memakai jendela 150 frame, jadi statistik yang dilihat model saat training dan evaluasi sebanding. Tidak ada
  ketergantungan pada ukuran atau komposisi batch.
- Ukuran sampel statistik per grup per jendela cukup besar. Dengan G = 4: blok 1 38.400 nilai, blok 4 2.304 nilai.
  Dengan InstanceNorm di blok 4: hanya 144 nilai per kanal.
- `evaluasi_diagnostik`, `prediksi`, `metrik_lengkap`, `nilai_kelayakan`, `baris_lengan`, split E2-C, dan uji pemakaian
  isi di 13i bisa dipakai ulang apa adanya.

### 3b. Tiga makna "LayerNorm" untuk CNN — hanya satu yang masuk akal di sini

| varian | normalisasi per sampel atas | penilaian |
|---|---|---|
| `GroupNorm(1, C)` ("LN" gaya Wu & He) | seluruh C × F × T, affine per kanal | **dipakai sebagai lengan LN** |
| `nn.LayerNorm([C, F, T])` | sama, tetapi affine per elemen | **tidak layak**: 2 × 153.600 parameter affine di blok 1 saja (± 5× seluruh model), terikat posisi waktu-frekuensi |
| LayerNorm kanal per posisi (gaya ConvNeXt) | hanya C kanal di tiap titik (F, T) | **tidak disarankan dulu**: di blok 1 hanya 16 nilai per statistik, dan menghapus energi per titik waktu-frekuensi |

### 3c. Spektrum pilihan dan risikonya pada arsitektur ini

Kepala model membaca **tingkat rata-rata tiap kanal** (rata frekuensi, lalu rata + maks waktu). Akibatnya, seberapa
halus normalisasi dibagi menentukan apa yang masih bisa dibaca kepala:

| pilihan | yang dihapus per jendela | yang tersisa untuk kepala | kemampuan menutup pergeseran per kanal | risiko menghapus sinyal emosi |
|---|---|---|---|---|
| BN (sekarang) | tidak ada (statistik tetap dari data latih) | semua | tidak ada tanpa adaptasi | rendah |
| **LN = GN(1, C)** | 1 skalar mean/var per lapis | profil relatif antarkanal utuh | rendah: hanya pergeseran yang sama di semua kanal | **rendah** |
| **GN(4, C)** (4/8/16/16 kanal per grup) | mean/var per grup kanal | profil relatif di dalam grup | sedang | sedang |
| InstanceNorm = GN(C, C) | mean/var tiap kanal | hanya bentuk sebaran di dalam kanal; tingkat kanal setelah ReLU nyaris ditentukan γ/β | tinggi (mirip AdaBN per jendela) | **tinggi**, paling dekat dengan `adabn_ucapan` (0,44) |

Catatan input: CMN per ucapan sudah menghapus rata-rata tiap bin mel per ucapan, dan `peak_normalize` sudah
menyamakan level puncak. Sebagian pergeseran kanal/penutur sudah ditangani di input, tetapi fcim dan mbaz tetap
bergeser. Jadi pergeseran yang tersisa ada di **pola aktivasi lapis dalam**, bukan sekadar kemiringan spektrum.

## 4. Analisis dampak potensial

| aspek | GN(4) | LN = GN(1) | dasar |
|---|---|---|---|
| **Ketergantungan statistik batch** | hilang sepenuhnya | hilang sepenuhnya | tidak ada running stats; train = eval |
| **Stabilitas antar epoch/seed** | kemungkinan besar membaik terhadap snapshot (sumber EMA hilang) | sama | E2-C: snapshot_bn sudah memangkas TIDAK LAYAK 28 → 13. GN/LN paling tidak diharapkan setara snapshot_bn, tetapi **tidak dijamin**, karena BN juga memberi regularisasi dan kemudahan optimisasi yang hilang |
| **Stabilitas antar penutur (fcim, mbaz)** | mungkin membaik sebagian | kecil kemungkinannya | pergeseran yang ditutup AdaBN bersifat per kanal dan diestimasi dari ratusan ucapan. Normalisasi per jendela mencampur penutur + emosi + isi. Bukti `adabn_ucapan` (0,44) menunjukkan statistik satu ucapan tidak bisa memisahkan keduanya, walaupun GN dilatih dengan normalisasi itu (bukan dipasang saat test), jadi kegagalannya tidak otomatis terulang |
| **Kebutuhan data pengguna** | **nol**, jalan pada satu ucapan | **nol** | sesuai syarat aplikasi (tanpa riwayat) |
| **Kebutuhan data latih** | sama (1.440 file); bisa butuh epoch lebih banyak | sama | epoch tetap 20 dipilih dari E* model BN (`konfigurasi.json` E2-C), jadi bisa kurang pas untuk GN/LN |
| **Risiko perubahan distribusi fitur** | sedang: tingkat absolut grup kanal per jendela hilang | rendah | lihat §3c; kepala membaca tingkat kanal |
| **AdaBN masih bisa dipakai?** | tidak (tidak ada statistik untuk diadaptasi) | tidak | GN/LN menggantikan, bukan menambah AdaBN |

**Ekspektasi jujur.** Kemungkinan terbesar: GN/LN setara atau sedikit di atas snapshot_bn dalam stabilitas, dan tetap
jauh di bawah AdaBN (0,784) untuk fcim/mbaz. Hasil yang bisa mengubah arah riset: fcim **dan** mbaz naik jelas di atas
snapshot_bn tanpa menurunkan fyat/mdpa.

## 5. Rancangan eksperimen yang direkomendasikan (E3-A)

### 5a. Pertanyaan

Tanpa satu pun ucapan penutur test, apakah mengganti BN dengan GN atau LN (1) mengurangi model TIDAK LAYAK dan
sebaran antar model, dan (2) mengurangi bias pada penutur bergeser (fcim, mbaz), **dibanding BN dengan statistik yang
dihitung ulang (snapshot_bn)**?

### 5b. Lengan

| lengan | normalisasi | statistik | peran |
|---|---|---|---|
| `bn_snapshot` | BN | EMA training | rujukan (= E2-C snapshot_e20) |
| `bn_snapshot_bn` | BN | dihitung ulang dari data latih | **pembanding utama** (tanpa data pengguna) |
| `bn_adabn` | BN | ± 600 ucapan penutur test, tanpa label | batas atas transduktif, bukan pesaing |
| `gn4` | GroupNorm(4, C) di keempat blok | per jendela | **lengan baru 1** |
| `ln` | GroupNorm(1, C) di keempat blok | per jendela | **lengan baru 2** |

InstanceNorm tidak disertakan di tahap pertama karena risikonya paling tinggi (§3c). Bisa ditambahkan nanti sebagai
ablasi kalau GN(4) menjanjikan.

### 5c. Kontrol keadilan

1. **Data dan split.** Split E2-C desain B dibaca apa adanya (bebas penutur + bebas kalimat, sidik isi
   `7ed66e1ff60adcec`), dengan pemeriksaan `cek_sel_e2c` yang sama. Tidak ada kebocoran kalimat, dan hasilnya
   sebanding langsung dengan E2-C.
2. **Semua yang lain identik.** Fitur, cache log-mel, CMN, statistik z-score dari latih, potongan, SpecAugment, AdamW
   (lr, wd), batch 32, dropout, bobot kelas, epoch tetap 20, epoch catat [10, 20], dan seed 42/7/2027.
3. **Berpasangan.** Dengan seed dan sel yang sama, model BN/GN/LN mulai dari bobot conv/linear identik dan melihat
   batch, potongan, dan augmentasi identik. Run wajib **memeriksa** kesamaan bobot awal conv/linear, dan berhenti
   kalau berbeda.
4. **Tidak mengubah kode lama.** `SERKecil` dan `latih` tidak boleh diubah, karena sidik kode `196c3ba888`/`d10343876b`
   diperiksa ulang oleh sel 13d/13f/13h dan akan gagal. Rancangannya:
   - sel baru 13j/13k;
   - kelas baru `SERNorm(norm=...)`;
   - salinan `latih_norm(..., buat_model)`;
   - sidik kode baru dan folder baru `e3a_<sidik>/`.
5. **Uji reproduksi sebelum training baru.** `latih_norm` dengan BN harus menghasilkan probabilitas **identik**
   (≤ 1e-6) dengan `prob_42_B_fcim_g0.npz` dan `prob_42_B_mbaz_g0.npz` E2-C. Kalau berbeda, run berhenti. Setelah itu
   lengan BN **tidak dilatih ulang**; angkanya dibaca dari `e2c_77505a7fea` (hanya dibaca, SHA-256 dicek sebelum dan
   sesudah).
6. **Tanpa seleksi dari test.** Tidak ada validasi, early stopping, scheduler, atau pemilihan G/epoch dari hasil.
   G = 4 dan epoch 20 dikunci sebelum run. Epoch 10 hanya dicatat.
7. **Diagnosis optimisasi (tanpa test).** Kurva train loss per epoch tiap lengan dicatat. Kalau loss GN/LN di epoch 20
   jauh di atas BN, hasilnya dilaporkan sebagai keterbatasan (mungkin kurang latih), **bukan** alasan mengganti epoch
   setelah melihat test.
8. **Evaluasi.** `kalimat_baru` (utama) dan `kalimat_terlihat` (untuk mengecek Δ hafalan tidak naik). Uji pemakaian
   isi dari 13i dipakai ulang. Kontrol durasi saja, teks saja 0,633, dan acak 0,333 dilaporkan berdampingan.
9. **Ruang lingkup.** Hanya desain B (20 model per lengan per seed). Kontrol A/acak tidak diulang.

### 5d. Metrik dan kriteria (usulan; dikunci sebelum run kalau disetujui)

Pembanding: `bn_snapshot_bn` E2-C 3 seed (BA rata 0,654; fcim 0,493, fyat 0,738, mbaz 0,594, mdpa 0,791; TIDAK LAYAK
13/60; sd antar 15 model per penutur maks 0,078). Dinilai per lengan baru, pada `kalimat_baru`, epoch 20, 3 seed:

| kriteria | syarat |
|---|---|
| K1 stabilitas | TIDAK LAYAK ≤ 6/60 (± separuh snapshot_bn) |
| K2 BA rata | ≥ snapshot_bn + 0,03 (≥ 0,684) |
| K3 penutur bergeser | fcim **dan** mbaz masing-masing ≥ snapshot_bn + 0,05 (≥ 0,543 dan ≥ 0,644) |
| K4 tidak merugikan | fyat dan mdpa masing-masing ≥ snapshot_bn − 0,03 |
| K5 sebaran | sd BA antar 15 model per penutur maks < 0,07 |

- **berhasil** = K1–K5.
- **sebagian** = K1 dan K4 lulus tetapi K2/K3 tidak. Artinya lebih stabil tetapi tidak menutup pergeseran penutur,
  dan ini tidak lebih berguna daripada snapshot_bn.
- **gagal** = selain itu.

Dilaporkan tanpa ikut verdict:
- selisih berpasangan per model (60 pasang) terhadap BN snapshot dan snapshot_bn;
- AUC makro, untuk membedakan "ambang" dari "representasi";
- recall dan porsi per kelas;
- Δ hafalan dengan aturan E2-C;
- pemakaian isi;
- kurva train loss.

### 5e. Tahapan dan biaya (perkiraan CPU 4 thread)

1. **Tahap 0 (opsional, tanpa training, ± 10 mnt).** Dari checkpoint E2-C lokal yang sudah ada, ukur seberapa besar
   variasi mean aktivasi per kanal per jendela yang berasal dari **penutur** dibanding dari **emosi** di tiap blok.
   Kalau variasi emosi jauh lebih besar daripada variasi penutur, GN/LN per jendela kemungkinan besar menghapus sinyal
   emosi sebelum bisa menutup pergeseran penutur. Hanya inferensi pada model yang sudah ada, tetapi tetap butuh
   persetujuanmu.
2. **Tahap 1 (seed 42).** Uji reproduksi BN (2 model, ± 4 mnt), lalu 20 model GN(4) dan 20 model LN. Satu model BN
   ± 1,7 mnt; GN bisa sedikit lebih lambat di CPU. Total **± 70–100 mnt**. Berhenti dan laporkan.
3. **Tahap 2 (seed 7, 2027).** Hanya kalau disetujui setelah tahap 1, **± 2,5–3,5 jam**. Verdict K1–K5 baru dinilai
   setelah 3 seed.

Seperti biasa, kamu yang menjalankan Run All. Aku hanya menyiapkan sel, flag, dan pemeriksaan statis.

## 6. Risiko dan potensi kegagalan

1. **Sinyal emosi ikut ternormalisasi** (risiko utama GN). Bukti terdekat: `adabn_ucapan` 0,44. Gejala yang perlu
   dicari: AUC turun, prediksi menumpuk di satu kelas.
2. **Pergeseran penutur tidak tertutup** (risiko utama LN). LN hanya menghapus satu skalar per lapis, sedangkan
   pergeseran fcim/mbaz bersifat per kanal. Gejalanya: fcim tetap dominan angry, mbaz tetap dominan happy.
3. **Optimisasi lebih buruk tanpa BN.** Epoch 20 dikalibrasi untuk BN, dan regularisasi dari derau batch BN hilang.
   Bisa kurang latih atau kelebihan latih. Mitigasi: kurva train loss dilaporkan, epoch tidak diubah setelah melihat test.
4. **Mask SpecAugment (nilai 0) ikut masuk statistik per sampel** saat training, tetapi tidak saat evaluasi. Efeknya
   kecil (≤ 8 dari 64 bin, ≤ 15 dari 150 frame), tetapi ini beda train/eval yang tidak dialami BN EMA.
5. **Derau penilaian.** Sel ± 120 file per model; 60 model per lengan. Selisih < 0,02 antar lengan tidak boleh ditafsirkan.
6. **Banyak perbandingan.** Ada 2 lengan × banyak metrik. Verdict hanya dari K1–K5, yang lain deskriptif.
7. **Validitas eksternal.** Kalaupun berhasil, ini masih INESCO: 4 aktor, ucapan akting, isi terikat emosi (batas atas),
   tanpa Opus atau mikrofon HP, dan bukan model produksi (MLP MFCC). Ke aplikasi butuh evaluasi terpisah
   (`docs/ser-dataset/`) dan persetujuan.
8. **Godaan menyetel G atau epoch setelah melihat hasil.** Dilarang oleh protokol. Varian lain (G lain, InstanceNorm,
   epoch lain) harus menjadi eksperimen baru yang dipraregistrasi.

## 7. Rekomendasi: urutan uji

1. **Jalankan GN(4) dan LN bersama di tahap 1 (seed 42).** Biaya tambahan LN kecil (± 35–50 mnt), dan pasangan ini
   memberi informasi yang tidak bisa didapat dari satu lengan: kalau GN(4) menolong fcim/mbaz tetapi LN tidak, berarti
   pergeseran itu memang per kelompok kanal; kalau keduanya sama, berarti manfaatnya hanya dari hilangnya EMA.
2. **Kalau harus satu dulu: GroupNorm G = 4.**
   - Yang bisa diharapkan dari LN terutama hilangnya masalah EMA, dan itu **sudah** dicapai snapshot_bn tanpa mengganti
     arsitektur. Jadi LN paling mungkin berakhir di verdict "sebagian" yang tidak berguna.
   - Hanya varian yang menormalkan per kelompok kanal yang punya mekanisme untuk menyentuh pergeseran per kanal
     fcim/mbaz, yang merupakan sumber masalah tersisa.
   - G = 4 dipilih sebagai titik tengah yang menjauhi InstanceNorm (yang paling mirip `adabn_ucapan`), sambil tetap
     punya ≥ 4 kanal per grup di blok 1.
3. **Tahap 0 dulu kalau ingin hemat waktu.** ± 10 menit inferensi pada checkpoint yang ada bisa memberi tanda awal
   apakah GN masuk akal, sebelum menghabiskan 1–1,5 jam training.

Tidak ada yang dijalankan atau diubah selain file laporan ini.
