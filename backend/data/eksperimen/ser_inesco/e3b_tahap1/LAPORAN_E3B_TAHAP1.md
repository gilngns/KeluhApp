# Laporan E3-B tahap 1: audit desain eksperimen speaker-robust

Audit dan perencanaan saja.

| | |
|---|---|
| training | **tidak ada** |
| kode eksperimen lama | tidak diubah |
| folder lama | tidak disentuh (SHA-256 sama dengan provenans tahap 0c) |
| yang dijalankan | dua skrip baru tanpa training: analisis deskriptif (64 dtk) dan uji pakai-ulang estimator BN (inferensi 3 checkpoint, ± 2,5 mnt) |

Semua angka berasal dari INESCO (4 penutur, ucapan akting, 3 kelas) dan **bukan akurasi pengguna nyata KeluhApp**.

## Ringkasan

1. **Baseline konsisten, tidak ada ketidakcocokan.** Pembanding E3-B pada kalimat baru, 60 model:

   | pembanding | BA | TIDAK LAYAK |
   |---|---|---|
   | snapshot EMA | 0,595 | 28/60 |
   | snapshot_bn `gabungan_berlapis` | 0,649 | 12/60 |
   | AdaBN ± 600 ucapan | 0,781 | – |

   Konvensi rata per model dan konvensi BA gabungan laporan E2-C sama sampai 3 desimal.
2. **`gabungan_berlapis` bisa dipakai ulang tanpa disalin.** Fungsinya diambil lewat AST dari `tahap0c.py`, setelah
   SHA-256 berkas dicocokkan dengan provenans tahap 0c. Uji pada 3 checkpoint × 2 kondisi menghasilkan selisih
   probabilitas **0,0** (6/6 identik).
3. **Temuan audit yang mengubah prioritas:**
   - Penutur tersulit (fcim F, mbaz M) adalah **dua rekaman stereo**; fyat dan mdpa mono.
   - Simpangan per pita setelah CMN (yang akan dihapus CMVN) lebih ditentukan penutur/rekaman (η² 0,23) daripada emosi
     (η² 0,04), dan lebih besar pada dua penutur stereo.
   - Sebaliknya, **F0 lebih membawa emosi daripada penutur**. Rentang F0 antaremosi di dalam penutur 3,7–8,8 semiton.
     Selisih F0 sesama gender hanya 0,07 st (fcim–fyat) dan 1,4 st (mbaz–mdpa).
4. **Rekomendasi:**
   - Eksperimen pertama **A1 = CMVN per pita**: risiko paling rendah, implementasi paling sederhana, dan target masalahnya
     paling cocok dengan data.
   - **B1 = VTLP ringan** (α 0,90–1,10) sebagai kandidat kedua, setelah verdict A1.
   - **Augmentasi pitch tidak direncanakan.** Risiko mengubah label tinggi, dan target masalahnya tidak cocok dengan data.
5. **Dua masalah metodologis yang harus disetujui sebelum training** (§6):
   - Notebook training tidak boleh diubah, jadi E3-B butuh skrip/notebook baru dengan gerbang reproduksi bit-identik
     terhadap checkpoint E2-C.
   - Penutur dan kanal rekaman berimpit (2 stereo, 2 mono), sehingga keberhasilan CMVN tidak bisa diatribusikan ke
     "penutur" saja.

## 1. Kondisi repository saat audit

| hal | kondisi |
|---|---|
| commit | `595b3a7` (main, sama dengan origin), working tree bersih sebelum folder ini dibuat |
| folder eksperimen | `loso_209850ca5e`, `diag_e1_…`, `e1b_a572ce1adc`, `e2a_a58f4dcbd1`, `e2c_77505a7fea`, `e3a_tahap0`, `e3a_tahap0b`, `e3a_tahap0c`, run awal `20261201_204809` |
| integritas | sidik SHA-256 folder e1b, e2a, e2c, e3a_tahap0, e3a_tahap0b **sama** dengan yang dicatat tahap 0c (`provenans.json`) |
| folder eksperimen di git | `backend/data/*` di-gitignore. Folder eksperimen masuk lewat `git add -f` |
| lingkungan lab | kernel `echomirror-lab` (Python 3.12.16, torch 2.11 CPU, librosa 1.0.1, numpy 2.5.5, pandas 3.1.1, sklearn 1.9.1), 4 thread. Sama dengan provenans E2-C |
| venv backend (produksi) | Python 3.14, **tanpa** librosa/torch. Eksperimen SER tidak berjalan di venv produksi |
| `core.autocrlf` | `true`. Salinan hasil clone bisa ber-CRLF, jadi sidik berkas kode harus dinormalkan ke LF (sudah dilakukan di uji pakai-ulang) |

## 2. File dan fungsi yang diperiksa

| berkas | bagian/fungsi | catatan |
|---|---|---|
| `notebooks/ser_training_inesco.ipynb` (49 sel) | sel 3 konfigurasi; sel 11 `muat_audio_dari_byte`, `logmel`, `fitur_semua`; sel 14 `cmn`, `statistik_normalisasi`, `normalisasi`, `potong`, `spec_augment`, `SetUcapan`, `SERKecil`, `prediksi`, `latih`, `metrik`, `kontrol_durasi`, `nilai_kelayakan`; sel 37 `_sidik_kode`, `_jendela_eval`, `rata_bobot`, `hitung_ulang_bn` (`E1B_BATCH_BN = 64`); sel 45 `baca_split_e2c`, `sel_e2c`, `cek_sel_e2c`, `durasi_prob`, `model_e2c`, loop run + pengaman SHA-256 | sumber semua model E2-C |
| `app/audio.py` | `decode_bytes`, `voiced_bounds`, `peak_normalize` | preprocessing produksi yang dipakai notebook. **Tidak diubah** |
| `ml/train_emotion.py` | `_augment` | model **produksi** (MLP MFCC). Augmentasinya hanya noise + gain, tanpa pitch/VTLP. Tidak terkait SERKecil |
| `e3a_tahap0c/kode/tahap0c.py` | `kalibrasi_baru`, `jendela`, `model_dari`, `cek_bobot`, `siapkan_eval`, `prob_eval` | estimator baru |
| `e2c_77505a7fea/` | `konfigurasi.json`, `manifest_split.csv` (sidik isi `7ed66e1ff60adcec`), `hasil.csv`, `model/*.pt`, `LAPORAN_E2C_FINAL.md` | desain B dan pembanding |
| `AUDIT_E3_NORMALISASI.md` §5d | K1–K5 | kriteria dipakai ulang dengan acuan diperbarui |
| `data/inesco/manifest.csv` | gender, sr, kanal, durasi | 2.399 ucapan berstatus ok, ± 600 per penutur, kelas seimbang |

### Rangkuman pipeline E2-C (yang harus dipertahankan pada lengan kontrol)

**Data**
- Ucapan dimuat lewat preprocessing produksi: `decode_bytes` → `voiced_bounds` → `peak_normalize`.
- Fitur: log-mel 64 pita (n_fft 400, hop 160, fmin 50, fmax 8000), disimpan di cache bersidik
  `cache_logmel64.npz` (173 MB).

**Normalisasi**
- `normalisasi(x) = (CMN(x) − μ_latih) / σ_latih`.
- CMN mengurangi rata per pita per ucapan. μ dan σ dihitung per pita dari indeks latih saja.
- CMN **belum pernah diablasi**; catatan sel 10 notebook mengakui CMN "juga membuang sebagian informasi keras suara".

**Training**
- Potongan acak 150 frame per ucapan per epoch. Ucapan pendek diulang (loop), tidak diisi nol.
- SpecAugment: 1 masker frekuensi ≤ 8 pita, 1 masker waktu ≤ 15 frame.
- AdamW lr 1e-3, wd 1e-4, batch 32, bobot kelas, dropout 0,3.
- Tepat **20 epoch**: tanpa validasi, early stopping, atau pemilihan checkpoint. Epoch 10 hanya dicatat.

**Evaluasi**
- Jendela geser 150 frame, langkah 75. Probabilitas per ucapan = rata softmax semua jendela.

**BN**
- E2-C menyimpan BN EMA (snapshot). snapshot_bn dan AdaBN dihitung ulang setelah training. Sejak 0c harus memakai
  `gabungan_berlapis`.

**Pengaman E2-C**
- Konfigurasi dicocokkan dengan `loso_209850ca5e/config.json`.
- Sidik kode fungsi (`E2C_SIDIK_KODE = d10343876b`).
- Split dicek untuk semua model.
- SHA-256 folder rujukan dicek sebelum dan sesudah.

**Biaya**
- 99 ± 5 dtk per model B (training + evaluasi E2-C).

## 3. Baseline yang akan dipakai

Dari checkpoint E2-C yang sudah ada (tidak dilatih ulang) dan file tahap 0c. Kalimat baru, 60 model.

| pembanding | BA rata | fcim | fyat | mbaz | mdpa | macro-F1 | recall A/H/S | TL | sd antar model maks |
|---|---|---|---|---|---|---|---|---|---|
| snapshot EMA | 0,5946 | 0,550 | 0,645 | 0,564 | 0,621 | 0,537 | .687/.545/.552 | 28 | 0,142 |
| **snapshot_bn (`gabungan_berlapis`)** | **0,6493** | 0,491 | 0,733 | 0,578 | 0,794 | 0,620 | .813/.647/.488 | **12** | 0,101 |
| AdaBN ± 480 (batas atas, bukan target) | 0,7822 | 0,764 | 0,729 | 0,837 | 0,799 | 0,776 | .861/.752/.733 | 0 | 0,052 |
| AdaBN ± 600 (batas atas, bukan target) | 0,7812 | 0,761 | 0,727 | 0,837 | 0,799 | 0,775 | .860/.749/.734 | 0 | 0,052 |

snapshot_bn per seed:

| seed | BA | TL |
|---|---|---|
| 42 | 0,629 | 5 |
| 7 | 0,672 | 2 |
| 2027 | 0,647 | 5 |

Kalimat terlihat: snapshot_bn 0,653 (TL 14).

**Cek kesesuaian dengan angka dari pemilik proyek:**
- 0,595, 0,649, dan 0,781 cocok persis.
- Laporan E2-C memakai BA gabungan prediksi 5 lipatan: snapshot 0,595, snapshot_bn lama 0,654. Hasilnya sama dengan rata
  per model sampai 3 desimal. Konvensi utama E3-B adalah rata per model (sama dengan 0b/0c); BA gabungan ikut
  dilaporkan.

**Tolok ukur pembanding untuk ditafsirkan:**
- Teks saja 0,633 lebih tinggi dari audio snapshot 0,595 (E2-C §3). Isi kalimat terikat ke emosi, jadi kenaikan E3-B
  apa pun tetap tidak membuktikan pengenalan emosi lepas dari isi.

## 4. Evaluasi kandidat

Analisis tanpa training, `kode/analisis_deskriptif.py` → `analisis/`. η² = porsi variasi yang dijelaskan satu faktor.
"Emosi dalam penutur" = setelah rata per penutur dihapus.

### 4a. Kandidat A: CMVN per pita

**Apa yang dilakukan.** Selain rata per pita (CMN, sudah ada), simpangan per pita setiap ucapan juga dinormalkan.
Z-score global dari data latih tetap dipasang setelahnya. Nilainya jadi hampir identitas, tetapi alur kode dan sidik
tetap sebanding.

**Apa yang akan dihapus**, dari cache semua 2.399 ucapan:

| besaran | pita | η² penutur | η² emosi | η² emosi dalam penutur |
|---|---|---|---|---|
| rata per pita (dihapus CMN, **sudah ada**) | semua | 0,164 | 0,116 | **0,141** |
| | tinggi (48–63) | **0,300** | 0,108 | 0,149 |
| sd per pita setelah CMN (**akan** dihapus CMVN) | semua | **0,226** | 0,039 | 0,051 |
| | rendah (0–15) | 0,262 | 0,044 | 0,064 |
| | tinggi (48–63) | 0,174 | 0,031 | 0,035 |

sd per pita (rata semua pita) per penutur:

| penutur | angry | happy | sad | kanal |
|---|---|---|---|---|
| fcim (F) | 3,49 | 3,44 | 3,41 | stereo |
| mbaz (M) | 3,58 | 3,52 | 3,37 | stereo |
| fyat (F) | 3,09 | 3,15 | 3,11 | mono |
| mdpa (M) | 3,04 | 3,00 | 3,09 | mono |

Tafsiran:
- **Variasi yang akan dihapus CMVN hampir seluruhnya milik penutur/rekaman**, bukan emosi. Pola sd mengikuti kanal
  (stereo > mono), bukan gender. Dua penutur stereo adalah penutur dengan BA terendah tanpa adaptasi.
- Hasil ini **sesuai** dengan dugaan bahwa sebagian pergeseran adalah perbedaan rantai rekaman.
- Penutur dan kanal berimpit sempurna, jadi INESCO tidak bisa memisahkan keduanya.

Interaksi dengan normalisasi yang ada:
- CMN sudah menghapus rata per pita, yang **juga** memuat emosi (η² emosi dalam penutur 0,141, lebih besar daripada
  yang akan dihapus CMVN).
- CMVN dihitung pada seluruh frame ucapan **sebelum** dipotong atau diulang, sama dengan CMN sekarang. Tidak ada
  kebocoran antar ucapan.
- σ global latih setelah CMVN ≈ 1. Pembagian global tetap aman (ε 1e-5).

Risiko kehilangan prosodi:
- η² emosi dalam penutur untuk sd per pita kecil (0,051), tetapi bukan nol.
- sd per pita juga mencerminkan kontur energi di dalam ucapan. CMVN tidak menghapus bentuk kontur, hanya skalanya per
  pita. Kontras relatif antar frame tetap ada.
- **Tidak diasumsikan lebih baik.** Kemungkinan gagal tetap nyata, misalnya bila pergeseran penutur ada di pola
  spektro-temporal, bukan di skala per pita.

### 4b. Kandidat B: augmentasi penutur

**Pustaka yang tersedia** (venv lab, tanpa unduhan):
- tersedia: librosa 1.0.1 (`effects.pitch_shift` phase vocoder + resample; filterbank mel), torchaudio 2.11, scipy,
  soxr, soundfile;
- tidak tersedia: pyworld, parselmouth, audiomentations, rubberband, sox. Artinya **tidak ada pitch shift yang menjaga
  formant**.
- Produksi (`ml/train_emotion.py`) hanya memakai noise + gain.
- Audio mentah INESCO tersedia lokal (1,4 GB), jadi cache augmentasi bisa dihitung tanpa unduhan.

**F0 per penutur × emosi** (pyin, subset tetap 25 ucapan per sel = 300 ucapan; median Hz):

| penutur | angry | happy | sad | rentang antaremosi |
|---|---|---|---|---|
| fcim (F) | 279 | 239 | 295 | 3,7 st |
| fyat (F) | 343 | 207 | 274 | 8,8 st |
| mbaz (M) | 236 | 177 | 166 | 6,1 st |
| mdpa (M) | 268 | 175 | 187 | 7,4 st |

| ukuran | nilai |
|---|---|
| η² F0 penutur | 0,329 |
| η² F0 emosi | 0,255 |
| η² F0 emosi dalam penutur | 0,380 |
| selisih gender | 5,3 st |
| fcim − fyat | 0,07 st |
| mbaz − mdpa | −1,4 st |

Tafsiran:
- **Augmentasi pitch (B2) tidak menyasar pergeseran yang teramati.** Penutur tersulit tidak berbeda F0 dari pasangan
  sesama gendernya.
- B2 juga **berisiko mengubah label secara akustik**:
  - jarak antaremosi di beberapa penutur hanya 1–4 st (mbaz happy–sad 1,1 st; fcim angry–sad −1,0 st);
  - pola F0 per emosi tidak konsisten antarpenutur (fcim sad tertinggi; penutur lain angry tertinggi);
  - pitch shift librosa ikut menggeser formant dan menambah artefak.
- Kesimpulannya, B2 ditunda.
- **VTLP (B1)** menskala sumbu frekuensi spektrum ±10% (α 0,90–1,10 ≈ ±1,7 st):
  - tujuannya meniru variasi panjang saluran suara;
  - α ini kecil dibanding rentang emosi, dan informasi tidak dihapus, hanya divariasikan;
  - target masalahnya (gender/formant) belum diukur langsung; penutur tersulit satu F satu M.
- Risiko B1 yang lain: konvergensi lebih lambat dengan epoch terkunci 20, dan BN EMA training terpengaruh augmentasi.
  BN EMA tidak dipakai untuk verdict; snapshot_bn dihitung ulang dari data latih α = 1.

### 4c. Matriks perbandingan

Versi lengkap: `matriks_kandidat.csv`.

| Aspek | CMVN per pita (A1) | Augmentasi speaker: VTLP (B1) | Augmentasi speaker: pitch (B2) |
|---|---|---|---|
| Target masalah | dinamika/sebaran per pita antar rekaman (penutur atau kanal) | panjang saluran suara / formant (gender) | tinggi nada antar penutur |
| Bukti dari data | **kuat (deskriptif)**: η² penutur 0,23 vs emosi 0,04; cocok dengan 2 penutur tersulit (stereo) | sedang: pergeseran di blok 2–3 (tahap 0), tetapi penutur tersulit bukan satu gender | **lemah**: F0 lebih membawa emosi; sesama gender hampir sama |
| Risiko | hilang sedikit info dinamika emosi; penutur ≡ kanal (atribusi kabur) | α ekstrem menggeser vokal; konvergensi lebih lambat dengan epoch tetap | label berubah secara akustik; artefak phase vocoder |
| Kompleksitas | rendah (satu fungsi normalisasi) | sedang (cache per α, filterbank tergeser, gerbang cache) | sedang–tinggi (tanpa pustaka yang menjaga formant) |
| Komputasi | ± 1,7 jam per 60 model + ± 20 mnt snapshot_bn | cache ± 10–20 mnt, ± 0,7 GB RAM; training ± 1,7–2 jam | cache ± 30 mnt; training ± 1,7–2 jam |
| Potensi hilang info emosi | rendah–sedang | rendah (α 0,90–1,10) | sedang–tinggi |
| Kebocoran / distribusi kelas | tidak ada / tidak berubah | tidak ada bila α hanya untuk latih / tidak berubah bila α independen label | sama dengan B1 |
| Cara evaluasi | desain B E2-C, 60 model, snapshot_bn vs 0,6493, K1–K5 + P1 | sama, setelah A1 | tidak direncanakan |

## 5. Desain eksperimen yang diusulkan

Rinci dan mesin-terbaca: `konfigurasi_rencana.json`. Status **usulan**; dikunci setelah disetujui dan sebelum model
pertama dilatih.

**Dasar.**
- Desain B E2-C tanpa perubahan: split `7ed66e1ff60adcec`, model M(s, g) pada penutur ≠ s dan kalimat ≠ g.
- Evaluasi `kalimat_baru` (utama) dan `kalimat_terlihat` (Δ hafalan).
- Seed 42, 7, 2027; 60 model per lengan; tepat 20 epoch.
- Hyperparameter identik E2-C. Setiap lengan hanya mengubah **satu** hal.

**Pembanding.** Checkpoint E2-C yang sudah ada, tidak dilatih ulang:
- snapshot EMA;
- snapshot_bn `gabungan_berlapis`;
- AdaBN sebagai batas atas saja.

Setiap model lengan dipasangkan dengan model E2-C yang seed, penutur, dan lipatannya sama, sehingga ada 60 pasangan.

**Estimator BN.** `kalibrasi_baru` diambil lewat AST dari `tahap0c.py` dengan cek SHA-256 (§2 ringkasan). Tidak ada
salinan kedua. snapshot_bn setiap lengan dihitung dari data latih model itu, dengan normalisasi lengan itu, tanpa
augmentasi.

**Gerbang sebelum training lengan:**

| gerbang | isi |
|---|---|
| G1 | skrip/notebook E3-B baru dengan lengan *kontrol* melatih ulang 42/B_fcim_g0 dan 7/B_mbaz_g2. `state_dict` epoch 20 **harus identik** dengan checkpoint E2-C. Gagal = berhenti dan lapor |
| G2 | estimator: **lulus** di tahap ini |
| G3 | (B1) cache α = 1,00 dari pipeline baru = `cache_logmel64.npz` (≤ 1e-4) |
| G4 | `cek_sel_e2c` diulang untuk 60 model |

**Lengan:**
- **A1 `cmvn_pita`**: normalisasi per ucapan (x − μ_pita)/(σ_pita + 1e-5), lalu z-score global latih.
- **B1 `vtlp`** (setelah A1, butuh persetujuan terpisah): α ∈ {0,90; 0,95; 1,00; 1,05; 1,10} seragam per ucapan per
  epoch, hanya untuk indeks latih.
  - Warp piecewise-linear pada STFT sebelum filterbank mel, memakai preprocessing produksi.
  - Jumlah sampel per epoch tetap, dan jumlah (α, kelas) dicatat.
  - Evaluasi, normalisasi global, kontrol durasi, dan snapshot_bn memakai α = 1.

**Metrik** (per model, per penutur, rata):
- BA, macro-F1, recall dan porsi per kelas, AUC makro;
- TIDAK LAYAK (aturan `nilai_kelayakan` tanpa perubahan, kontrol durasi seperti E2-C);
- selisih berpasangan dengan interval bootstrap per klaster seed × penutur;
- Δ hafalan;
- BA gabungan sebagai konvensi pendamping.

### Kriteria keberhasilan dan kegagalan

Diambil dari `AUDIT_E3_NORMALISASI.md` §5d. Strukturnya **tidak diubah**; hanya angka acuan diganti ke snapshot_bn
`gabungan_berlapis` sesuai rekomendasi 0c. Dinilai pada snapshot_bn lengan, kalimat baru, 60 model, setelah 3 seed.

| kriteria | syarat |
|---|---|
| K1 stabilitas | TIDAK LAYAK ≤ 6/60 |
| K2 BA rata | ≥ 0,6793 (+0,03) |
| K3 penutur bergeser | fcim ≥ 0,5411 **dan** mbaz ≥ 0,6284 (+0,05) |
| K4 tidak merugikan | fyat ≥ 0,7035 **dan** mdpa ≥ 0,7644 (−0,03) |
| K5 sebaran | sd BA antar 15 model per penutur maks < 0,07 (pembanding 0,101) |
| P1 pengaman hafalan | Δ hafalan lengan tidak "berarti" menurut aturan E2-C (d ≥ 0,05 dan tanda sama ≥ 10/12) |

Verdict:
- **berhasil** = K1–K5 + P1.
- **sebagian** = K1 dan K4 lulus, tetapi K2 atau K3 tidak.
- **gagal** = selain itu.
- **tidak sah** = P1 gagal.

Lainnya deskriptif.

**Aturan henti** setelah seed 42 (dilaporkan, keputusan di pemilik proyek): A1 seed 42 BA < 0,5988 (pembanding seed
42 − 0,03) **dan** TIDAK LAYAK ≥ 5.

**Tahapan dan biaya** (CPU 4 thread, pemilik proyek menjalankan training sendiri):

| tahap | isi | biaya |
|---|---|---|
| 2a | G1 lalu A1 seed 42, berhenti dan lapor | ± 4 mnt + ± 40 mnt |
| 2b | A1 seed 7 + 2027 → verdict | ± 1,3 jam |
| 3 | B1 (G3 + 3 seed), persetujuan terpisah | ± 2–2,5 jam |

## 6. Risiko metodologis dan masalah yang ditemukan

Dicatat, tidak diperbaiki.

1. **Notebook tidak boleh diubah, padahal semua fungsi training ada di sana.**
   - E3-B butuh skrip atau notebook baru yang membawa ulang `latih`, `SetUcapan`, `normalisasi`, dan lain-lain.
   - Risiko perbedaan halus dijaga oleh G1, yaitu reproduksi bobot bit-identik.
   - Determinisme CPU torch 2.11 di mesin ini terbukti untuk inferensi, tetapi **belum** untuk training ulang. Bila G1
     gagal, perbandingan berpasangan dengan checkpoint E2-C tidak sah. Opsi saat itu: melatih ulang lengan kontrol
     penuh (+ ± 1,7 jam).
2. **Penutur ≡ kanal rekaman** (fcim/mbaz stereo, fyat/mdpa mono). Kenaikan A1 tidak bisa diatribusikan ke "ketahanan
   penutur" saja. Bisa jadi itu ketahanan terhadap rantai rekaman, yang tetap relevan untuk mikrofon HP/laptop
   pengguna.
3. **Isi kalimat terikat emosi** (teks saja 0,633 > audio 0,595). P1 dan uji pemakaian isi hanya pengaman sebagian.
4. **Hanya 4 penutur dan 3 seed.** sd antar model per penutur sampai 0,10, dan K5 (< 0,07) ketat. Kegagalan K5 bisa
   terjadi walau rata naik.
5. **Epoch dikunci 20** (median E* LOSO/E1-B). Adil antar lengan dan tanpa tuning, tetapi bisa merugikan augmentasi
   yang konvergen lebih lambat. Epoch 10 dicatat sebagai deskriptif.
6. **CMN belum pernah diablasi.** CMN sudah membuang informasi yang memuat emosi (η² emosi dalam penutur 0,141). Lengan
   "tanpa CMN" tidak masuk rencana ini; itu pertanyaan terbuka.
7. **Banyak lengan.** Verdict per lengan berdiri sendiri, dan penggabungan A1 + B1 butuh praregistrasi baru. Rentang
   α B1 ditetapkan dari literatur dan analisis F0 **sebelum** melihat hasil, tidak dipilih dari kalimat baru.
8. **Transfer ke produksi tidak otomatis.** SER produksi adalah MLP sklearn pada fitur MFCC (`app/features.py`), bukan
   SERKecil. Adopsi hasil E3-B ke produksi adalah keputusan terpisah dan wajib mengikuti aturan
   `FEATURE_VERSION`/latih ulang.
9. **Reproduksibilitas sidik kode.** `core.autocrlf = true` mengubah byte berkas `.py` saat checkout. Sidik
   dinormalkan ke LF, dan kode E3-B harus melakukan hal yang sama.

## 7. Rekomendasi eksperimen pertama

**A1 `cmvn_pita` pada desain B E2-C**, dengan urutan:
1. Kunci konfigurasi.
2. G1 (± 4 mnt).
3. Seed 42 (20 model), berhenti dan lapor.
4. Seed 7 dan 2027.
5. Verdict K1–K5 + P1.

Alasan berdasarkan bukti:
- Variasi yang dihapus terutama milik penutur/rekaman, dan polanya cocok dengan dua penutur tersulit.
- Perubahannya tunggal dan murah, dengan risiko kehilangan emosi paling rendah.
- Tidak butuh pustaka atau unduhan baru.

B1 (VTLP) menyusul hanya bila disetujui setelah verdict A1. B2 (pitch) ditunda.

## Yang harus disetujui sebelum training

1. Desain, pembanding, kriteria K1–K5 + P1 (angka acuan baru), dan aturan henti di `konfigurasi_rencana.json`. Setelah
   disetujui, statusnya menjadi **dikunci**.
2. Tempat kode training E3-B: skrip atau notebook **baru** (usulan: folder `e3b_…` baru, notebook lama tidak disentuh)
   dan gerbang G1.
3. Lengan pertama: A1 saja, atau langsung A1 + B1.
4. Tahap 2a (G1 + A1 seed 42, ± 45 mnt training). Seperti biasa, pemilik proyek yang menjalankan; aku hanya menyiapkan
   kode dan pemeriksaan statis.

## Berkas

| berkas | isi |
|---|---|
| `LAPORAN_E3B_TAHAP1.md` | laporan ini |
| `konfigurasi_rencana.json` | desain, pembanding, gerbang, lengan, kriteria, tahapan (usulan) |
| `matriks_kandidat.csv` | matriks A1/B1/B2 |
| `provenans.json` | commit, SHA-256 berkas yang diperiksa, sidik folder lama, versi pustaka |
| `kode/analisis_deskriptif.py` → `analisis/eta2_cmn_cmvn.csv`, `sd_pita_per_penutur_emosi.csv`, `f0_subset.csv`, `ringkasan_deskriptif.json` | analisis tanpa training |
| `kode/uji_pakai_ulang_bn.py` → `analisis/uji_pakai_ulang_bn.csv/json` | uji pakai ulang `gabungan_berlapis` (6/6 identik) |
