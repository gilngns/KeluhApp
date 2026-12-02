# Audit independen E3-D1 (commit `395036f`)

| | |
|---|---|
| sifat | **READ-ONLY** |
| tidak dilakukan | memuat `emotion.joblib`, `predict`/`predict_proba`, training, inferensi, penguncian protokol |
| yang diperiksa | working tree = `395036f` (`git diff` kosong untuk `e3d_rencana/`); kode `e3d1.py` dibaca baris per baris |
| verifikasi independen | skrip terpisah di scratchpad (`audit_e3d1/verifikasi.py`) yang **tidak** memakai fungsi `e3d1.py`. Skrip itu menghitung ulang acuan U, memutar ulang RNG kalibrasi dan e1, menguji identitas fitur, dan menghitung ulang angka di luar rentang |
| uji tambahan | cuplikan Python `-O` tanpa model, untuk menguji perilaku `assert` |
| berkas baru | hanya laporan ini; tidak ada berkas lain yang diubah |

## Kesimpulan

**Belum layak dikunci.** Ada **2 perbaikan wajib** yang kecil dan bersifat implementasi, pada gerbang inferensi, ditambah
**1 perbaikan dokumentasi**.

- Integritas transformasi, definisi U, RNG, dan pemasangan subset **terverifikasi benar secara independen**.
- Setelah perbaikan wajib, praujian harus diulang (SHA skrip berubah), lalu protokol boleh dikunci.
- 20/20 PASS membuktikan **integritas implementasi transformasi**. Itu **tidak** membuktikan validitas statistik desain
  maupun generalisasi; lihat §3 dan §4.

## 1. Pemeriksaan per butir

| # | butir | hasil | temuan |
|---|---|---|---|
| 1 | konsistensi definisi U (protokol ↔ skrip ↔ laporan) | **WARNING** | `acuan_penutur_inesco` dan `revisi_definisi` = U; `e3d1.py:acuan_penutur` = U; AUDIT_PRAINFERENSI §7 = U. Inkonsistensi: lihat butir 2 dan §3 historis |
| 2 | teks `kondisi.b_oracle` = "acuan dari semua potongan penutur" | **WARNING (dokumentasi saja)** | teks warisan definisi P. **Implementasi tidak terdampak**: `rencana_kondisi` (baris 134) memanggil `acuan_penutur` (definisi U) untuk oracle; verifikasi independen memberi acuan oracle **identik** (282,19 / 255,66 / 193,32 / 197,53 Hz) |
| 3a | median log₂ F0 per ucapan dari potongan bersuara | **PASS** | `acuan_penutur` baris 124–126: filter `f0_mean > 0`, `groupby(utt).median()`; dicocokkan implementasi loop independen |
| 3b | median antarucapan berbobot sama | **PASS** | baris 127: `np.median` atas nilai per ucapan. Uji #18 (penggandaan potongan 1–6× tidak mengubah acuan) sah: penggandaan seragam di dalam ucapan tidak mengubah median ucapan, dan berbeda antarucapan sehingga menguji bobot antarucapan |
| 3c | kalibrasi hanya memakai ucapan terpilih | **PASS** | baris 149–151: mask hanya `pilih`. Diputar ulang independen: 20 undian × 5 kondisi × 4 penutur, pergeseran cocok ≤ 10⁻⁹ st; N unik; penutur dan emosi benar |
| 3d | ucapan kalibrasi keluar dari evaluasi | **PASS** | baris 152 (`ev[pilih] = False`), assert praujian baris 266; n_eval = total − N terverifikasi untuk semua undian |
| 4 | RNG dan determinisme | **PASS** | kalibrasi `default_rng([20261204, pi, kode, u])`, e1 `default_rng([20261205, pi, u])` atas acuan latih terurut `sort_index`, bootstrap `default_rng(20261206)` berurutan, semua sesuai protokol. Rencana dibangun 2× identik; e1 diputar ulang independen cocok |
| 5a | transformasi 5 fitur F0 | **PASS** | `terapkan`: float32(float64(x)·r); r > 0; nol tetap nol. Diuji ulang independen: kolom lain identik bit per bit, tanpa negatif/NaN/inf |
| 5b | kontrol centroid (85, 86) | **PASS / WARNING** | implementasi sesuai protokol. Rentang latih centroid non-aug 0–5.020 Hz, sehingga 0% di luar rentang; tetapi praujian **tidak melaporkan** rentang centroid (hanya F0). Untuk laki-laki r ≈ 1, jadi kontrol f hampir identitas pada mbaz/mdpa |
| 5c | pelaporan di luar rentang | **PASS** | oracle (independen): f0_mean di luar 0% semua penutur; f0_max > 400 Hz hanya mbaz 15,45%, cocok dengan laporan |
| 6 | gerbang inferensi | **FAIL** | (a) seluruh gerbang memakai `assert` (baris 353–360). Python `-O` membuang semua `assert` (terbukti: `python -O -c "assert False; print(...)"` mencetak). Dengan `-O`, `bagian_inferensi` langsung `joblib.load` tanpa satu pun syarat. (b) gerbang **tidak** memeriksa `sha256_fitur_npz` dari praujian, sehingga fitur yang dipakai inferensi bisa berbeda dari yang divalidasi |
| 7 | hasil 20/20 vs implementasi aktual | **PASS** | SHA protokol, skrip, dan fitur di `praujian_U/praujian_e3d1.json` = berkas pada commit; nilai oracle, pergeseran kalibrasi, e1, dan angka di luar rentang dihitung ulang independen dan cocok |
| 8a | metrik | **PASS / WARNING** | BA per penutur → rata 4 (sesuai). Porsi bias: fcim → angry pada label ≠ angry, mbaz → happy pada label ≠ happy (sesuai). Agregasi energi = `emotion.analyze` (w/maks, < 0,15 → 0, semua 0 → 1). p3 dipilih menurut nama dan dinormalisasi. Macro-F1 dan AUC dihitung **gabungan semua penutur** (sekunder; protokol tidak merinci) |
| 8b | bootstrap | **PASS** | klaster nomor kalimat, stratifikasi per emosi, bobot berpasangan (baseline dan kondisi dengan `wb` yang sama) untuk b, e2, f, sesuai protokol |
| 8c | K-oracle | **PASS** | sesuai §7: Δ BA ≥ 0,03; porsi bias fcim dan mbaz masing-masing turun ≥ 0,05; fyat/mdpa ≥ (a) − 0,03 |
| 8d | K-plasebo | **PASS (implementasi) / WARNING (statistik)** | literal §7: oracle > 2 × rata manfaat e1 **dan** > 2 × manfaat f. Lihat §3.2 |
| 8e | K-realistis | **PASS** | rasio rata manfaat c10 terhadap rata manfaat oracle pada subset yang sama; oracle ≤ 0 → gagal |
| 8f | K-satu-emosi | **PASS** | per emosi: rata BA undian ≥ rata baseline subset − 0,01; recall tiap kelas (rata 4 penutur, rata undian) turun ≤ 0,10 |
| 8g | aturan verdict | **PASS** | berhenti (G gagal) → hentikan (K-oracle/K-plasebo gagal) → GO (semua lolos) → riset saja; sesuai §7 |
| 9 | kebocoran / pasangan / bug | **PASS / WARNING** | tidak ada kebocoran label; acuan populasi dari data latih; oracle transduktif (didokumentasikan); semua perbandingan berpasangan pada subset yang sama. Bug kecil non-kritis di §2 |

## 2. Temuan per berkas dan fungsi

**`e3d1.py`**
- `bagian_inferensi` (baris 352–363), **wajib diperbaiki**:
  - (1) gerbang memakai `assert` dan bisa dilewati dengan `python -O`. Perbaikan: `if not …: raise SystemExit(…)` untuk keempat syarat, ditambah penolakan eksplisit bila `sys.flags.optimize > 0`.
  - (2) tambahkan syarat `pu["sha256_fitur_npz"] == sha(FITUR_NPZ)`.
- `bagian_praujian`: seluruh pemeriksaan integritas juga `assert`/`bool`. Di bawah `-O`, assert eksklusi kalibrasi (baris 266–268) hilang, walau `cek` yang lain tetap dihitung. **Sebaiknya** tolak `-O` juga.
- `metrik` (baris 342): bila bobot suatu kelas 0 dalam sampel bootstrap, recall menjadi pembagian nol (NaN + peringatan). Praktis tidak terjadi (stratifikasi per emosi, 4 penutur per kalimat), tetapi tidak ada penjaga. **Non-kritis.**
- `bagian_inferensi` (baris 397): untuk baris `a_baseline`, `manfaat_oracle_subset` = 0 karena oracle belum dihitung. Kolom ini tidak dipakai kriteria. **Kosmetik.**
- `tulis` menolak menimpa, tetapi baru di akhir inferensi. Bila keluaran sudah ada, komputasi berjalan dulu lalu gagal. **Kosmetik.**
- `PRAUJIAN_DIR.mkdir` di tingkat modul: setiap bagian membuat folder `run/praujian_U`. **Kosmetik.**

**`protokol_e3d1.json`**
- `kondisi.b_oracle` masih teks definisi P. **Dokumentasi.**

**`AUDIT_PRAINFERENSI_E3D1.md`**
- §3 (definisi P, run 1–2) tetap ada sebagai riwayat tanpa penanda "historis/usang" di judulnya. Pembaca bisa mengira
  angka §3 berlaku. **Dokumentasi.**

## 3. Validitas statistik (terpisah dari integritas implementasi)

1. **Keputusan dari estimasi titik.** K-oracle, K-plasebo, K-realistis, dan K-satu-emosi memakai estimasi titik. CI
   bootstrap hanya dilaporkan, tidak dipakai kriteria. Dengan 4 penutur, Δ +0,03 dapat dipengaruhi satu penutur. Ini
   sesuai praregistrasi; tafsirkan bersama CI.
2. **K-plasebo bisa terlalu mudah.**
   - e1 menggeser −6,1 sampai +7,6 st (rata −0,42, sd 2,78), dan 15–31% potongan menjadi f0_max > 400 Hz (di luar
     latih). Bila plasebo merugikan karena keluar distribusi, manfaat e1 negatif dan "oracle > 2 × e1" terpenuhi
     dengan mudah.
   - Ambang tidak boleh diubah, tetapi hasil e1 sebaiknya dibaca bersama porsi di luar rentangnya.
3. **mbaz:**
   - oracle hanya menggeser +0,36 st, tetapi **15,5%** potongan mbaz menjadi f0_max > 400 (r = 1,021 mendorong nilai yang
     semula di batas 400). Perubahan pada mbaz bisa berasal dari efek di luar distribusi, bukan normalisasi F0;
   - mdpa praktis tidak berubah (−0,01 st);
   - sesuai opsi A, kegagalan bagian mbaz dilaporkan sebagai kegagalan hipotesis. Laporan hasil sebaiknya
     menyertakan porsi di luar rentang ini.
4. **Manfaat rata didominasi perempuan.** Oracle hanya menggeser fcim (−6,18) dan fyat (−4,47). "BA rata ≥ +0,03"
   praktis ditentukan dua penutur perempuan.
5. **Revisi P → U** diputuskan setelah melihat statistik F0 penutur uji, bukan hasil model. Didokumentasikan; bukan
   kebocoran hasil, tetapi termasuk keputusan desain yang dipengaruhi data uji.
6. **Kontrol f** hampir identitas untuk laki-laki (r ≈ 1). Kontrol ini hanya informatif untuk fcim/fyat.

## 4. Keterbatasan dataset (bukan masalah implementasi)

- INESCO: 4 penutur, ucapan akting, 3 kelas tanpa netral.
- Penutur ≡ jalur rekaman (E3-C).
- Isi kalimat terikat emosi.
- Model produksi 7 kelas dievaluasi pada subset 3 kelas, domain silang (INESCO tidak ada di data latihnya).
- Hasil **bukan** akurasi pengguna nyata dan tidak membuktikan mekanisme internal model.

## 5. Daftar tindakan

**Wajib sebelum penguncian:**
1. `bagian_inferensi`: ganti seluruh `assert` gerbang dengan `raise SystemExit` eksplisit dan tolak `sys.flags.optimize > 0`.
2. `bagian_inferensi`: tambahkan syarat SHA fitur (`pu["sha256_fitur_npz"] == sha(FITUR_NPZ)`).
3. Ulangi praujian (SHA skrip berubah), lalu kunci dan commit protokol.

**Dianjurkan** (tidak menyentuh hipotesis atau ambang):
- `bagian_praujian` juga menolak `-O`.
- Laporkan rentang centroid untuk kontrol f.
- Penjaga pembagian nol di `metrik`.
- Laporan hasil memuat porsi di luar rentang per kondisi di samping K-plasebo dan hasil mbaz.

**Dokumentasi saja:**
- `protokol_e3d1.json` `kondisi.b_oracle` → "acuan dari semua ucapan penutur (definisi U)".
- AUDIT_PRAINFERENSI §3 diberi label "historis (definisi P)".

## 6. Bukti read-only

- `git status --short` kosong sebelum audit.
- Satu-satunya berkas baru adalah laporan ini.
- Skrip verifikasi independen berada di scratchpad (di luar repo), tidak mengimpor `joblib`/`sklearn`, dan tidak
  menulis ke repo.
- Uji `-O` memakai cuplikan Python terpisah tanpa model.
- Tidak ada inferensi, training, penguncian, commit, atau push.
