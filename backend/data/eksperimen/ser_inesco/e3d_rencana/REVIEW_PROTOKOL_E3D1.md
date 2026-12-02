# Review protokol E3-D1 (normalisasi F0 per penutur, inferensi saja)

| | |
|---|---|
| sifat | **READ-ONLY** |
| tidak dilakukan | training, inferensi model, memuat `emotion.joblib`, menjalankan E3-D1, unduhan atau dependensi baru |
| yang dibaca | `app/features.py` (nama dan konstanta fitur), `models/emotion.metrics.json` (metadata), `data/fitur_cache.npz` (data fitur latih, **bukan** model), `f0_produksi_per_ucapan.csv` (audit E3-D) |
| berkas baru | `review_e3d1.py`, `r1`–`r3`, `review_e3d1.json`, `protokol_e3d1.json`, laporan ini |
| perubahan | protokol asli (`AUDIT_E3D_NORMALISASI_F0.md`) dan ambang GO/NO-GO **tidak diubah** |

Angka di §2 bersifat **indikatif**: dihitung dari F0 estimator produksi **per ucapan**, sedangkan E3-D1 menghitung per
potongan 3 detik. Untuk ucapan ≤ 3 detik (median durasi bersuara INESCO 2,5 dtk) keduanya sama.

## Status: **NOT READY**

**Siap**
- Integritas fitur.
- Acuan populasi.
- Evaluasi 3 kelas, setelah tiga koreksi di §4.

**Menahan status READY**
1. **Definisi plasebo** harus diputuskan pemilik proyek (§2). Plasebo "acuan penutur lain" dalam protokol asli tidak
   setara.
2. **Temuan desain mbaz** harus diakui sebelum run (§6.2). Normalisasi ke acuan populasi hanya menggeser mbaz
   **+0,4 semiton**, sehingga syarat K-oracle "porsi mbaz → *happy* turun ≥ 0,05" kemungkinan besar gagal **karena
   desainnya**, bukan karena hipotesis F0 salah untuk fcim.
3. **Skrip E3-D1 belum ditulis**, dan protokol belum dikunci atau di-commit.

## 1. Feature integrity

| pemeriksaan | temuan | status |
|---|---|---|
| indeks 5 fitur F0 | `FEATURE_NAMES` (`em-feat-v1`, 100 fitur): f0_mean 93, f0_std 94, f0_min 95, f0_max 96, f0_range 97, cocok dengan audit E3-D | **benar** |
| fitur yang tidak diubah | voiced_ratio 98 dan f0_jitter 99 (= rata\|ΔF0\|/rata F0) **invarian** terhadap skala F0, jadi tidak diubah; indeks 0–92 tidak disentuh | **benar** |
| 95 fitur lain identik | dijadikan **validasi wajib** per potongan per kondisi (`np.array_equal` terhadap baseline) di `protokol_e3d1.json` | ditambahkan |
| domain transformasi | pergeseran log (semiton) = perkalian di Hz dengan r = 2^(acuan_pop − acuan_penutur), r > 0. Pada kontur bersuara v·r: mean, min, max, range (max − min) dan std semua terskala **tepat** r. Transformasi ini setara menskala seluruh kontur F0 tanpa menyentuh fitur lain | **benar** |
| nilai negatif / NaN / tidak valid | r > 0 sehingga tidak mungkin negatif; potongan tak bersuara (f0 = 0) tetap 0; `extract` sudah `nan_to_num`. Cache latih: 0 NaN/inf | **aman** (dicek lagi saat run) |
| di luar dukungan latih | indikatif `r3`: oracle 0% di luar 60–400 Hz dan 0% di luar rentang latih f0_mean (87,05–391,76 Hz). Pergeseran tanda-terbalik (+6,2 st fcim) mendorong 53% ucapan fcim > 400 Hz, padahal latih tidak pernah > 400 Hz (f0_max latih maks 400,0) | **dilaporkan per kondisi, tidak di-clip** (ditambahkan) |

## 2. Kontrol plasebo

**Masalah:** protokol asli menulis "acuan penutur lain (permutasi tetap)" tanpa menetapkan pemetaannya. Besar
pergeseran aktual (indikatif, `r2`, semiton terhadap acuan populasi 197,4 Hz):

| penutur | acuan (Hz) | **oracle** | permutasi siklik (abjad) | silang gender | tanda terbalik |
|---|---|---|---|---|---|
| fcim | 283,1 | **−6,24** | −4,54 (← fyat) | +0,01 (← mdpa) | +6,24 |
| fyat | 256,6 | **−4,54** | +0,41 (← mbaz) | +0,41 (← mbaz) | +4,54 |
| mbaz | 192,9 | **+0,41** | +0,01 (← mdpa) | −4,54 (← fyat) | −0,41 |
| mdpa | 197,3 | **+0,01** | −6,24 (← fcim) | −6,24 (← fcim) | −0,01 |

Tafsiran:
- **Permutasi siklik** memberi fcim pergeseran yang hampir sama dengan oracle (sesama perempuan). Ini **bukan** plasebo
  untuk fcim; manfaatnya akan bocor ke "plasebo".
- **Silang gender** hampir tidak menggeser perempuan dan sangat menggeser laki-laki. Besarnya **tidak sebanding** per
  penutur.
- **Tanda terbalik** sebanding besarnya, tetapi mendorong perempuan keluar dukungan latih (> 400 Hz). Kerugiannya karena
  data di luar distribusi, bukan karena informasi salah, sehingga K-plasebo menjadi **terlalu mudah** lolos.

**Usulan perbaikan** (perlu persetujuan; ambang K-plasebo tetap "manfaat oracle > 2 × manfaat plasebo"):
- **e1 (plasebo utama):** acuan penutur ditarik **acak dari 127 acuan penutur latih produksi** (`r1_cache_per_penutur.csv`),
  50 undian per penutur, RNG `default_rng([20261205, indeks_penutur, undian])`.
  - Pertanyaan yang diuji: *apakah acuan yang benar lebih baik daripada acuan penutur sembarang?*
  - Pemetaan dan RNG ditetapkan **sekarang**, sebelum evaluasi.
- **e2 (deskriptif, bukan kriteria):** tanda terbalik, dilaporkan beserta porsi di luar dukungan.
- Besar pergeseran aktual (semiton) per penutur per kondisi **wajib dilaporkan** di keluaran.

## 3. Acuan populasi (`data/fitur_cache.npz`)

| pemeriksaan | temuan |
|---|---|
| asal | kunci cache: `--ravdess … --crema … --augment --indowave … --indo-actor … \| fitur em-feat-v1`, sama dengan dataset model produksi (`emotion.metrics.json`); 34.905 baris = `n_rows` metrik |
| augmentasi | 23.270 baris augmentasi **dikeluarkan**; dipakai **11.635** baris non-aug |
| distribusi per penutur | 127 penutur: median 82 baris, min 30, maks 1.855. Korpus: crema 91 penutur / 7.442 baris; ravdess 24 / 1.440; indowave 10 / 300; **indo_actor hanya 2 "penutur" (`indo_actor_f` 598, `indo_actor_m` 1.855)**, yaitu label penutur tingkat gender, bukan individu |
| duplikasi | 7 baris non-aug identik (dari 11.635); tidak berpengaruh pada median |
| F0 = 0 | 1 baris non-aug (dikeluarkan) |
| rumus (dikunci) | **acuan = median_g [ median_baris∈g log₂(f0_mean) ]**, bobot sama per penutur, sehingga indo_actor_m (1.855 baris) tidak mendominasi |
| nilai | log₂ 7,6252 → **197,43 Hz**. Pembanding berbobot per baris: 197,74 Hz (selisih 0,03 st). Hasilnya tidak sensitif terhadap definisi |
| belum dapat dipastikan | cache dibuat 30 Nov dari kode `em-feat-v1` yang sama (kunci cocok), tetapi baris tidak memuat path berkas, jadi tidak bisa dihitung ulang per berkas tanpa ekstraksi ulang |

## 4. Evaluasi tiga kelas

| pemeriksaan | temuan / perbaikan |
|---|---|
| label | label model = `final.classes_` sklearn (urut abjad; `ml/train_emotion.py:338`); label count metrik memuat 7 kelas termasuk angry/happy/sad. **Kolom dipilih menurut nama** dari `bundle["labels"]`, dengan `assert` ketiganya ada |
| subset 3 kelas | p3 = [p_angry, p_happy, p_sad] / jumlah; prediksi = argmax p3. Cara yang **sama** untuk baseline dan semua kondisi. Dinyatakan eksplisit: **evaluasi subset 3 kelas dari model 7 kelas, bukan akurasi model keseluruhan** |
| agregasi ucapan | rata probabilitas potongan dengan bobot energi seperti `emotion.analyze`. Bobot hanya dari RMS potongan, sehingga **identik antar kondisi** |
| **kesalahan 1: klaster bootstrap** | protokol asli "klaster penutur × nomor kalimat". Setiap pasangan itu = **satu ucapan**, jadi efektif bootstrap per ucapan, bukan klaster. **Perbaikan:** klaster **nomor kalimat** (dibaca keempat penutur, terikat satu emosi), distratifikasi per emosi, BA dihitung ulang berpasangan pada klaster yang sama |
| **kesalahan 2: pasangan pada kondisi kalibrasi** | protokol asli mengeluarkan ucapan kalibrasi dari evaluasi tetapi membandingkannya dengan baseline/oracle pada **semua** ucapan. **Perbaikan:** per undian, baseline dan oracle dihitung pada **subset yang sama**; K-realistis = rata manfaat (c) / rata manfaat oracle pada subset itu |
| **kesalahan 3: pemilihan kolom label** | protokol asli tidak menyebut pemetaan nama. **Perbaikan:** pilih menurut nama, larang indeks tetap |
| per penutur | BA per penutur lalu rata 4 penutur (konvensi E2–E3). Dengan 4 penutur, CI tingkat penutur tidak dapat dihitung; per penutur dilaporkan deskriptif |

## 5. Kesalahan yang ditemukan dan perbaikan

| # | kesalahan / celah | perbaikan | perlu persetujuan? |
|---|---|---|---|
| 1 | plasebo tidak didefinisikan; varian yang mungkin tidak sebanding (§2) | e1 acak dari 127 acuan penutur latih + e2 deskriptif | **ya** |
| 2 | bootstrap "penutur × kalimat" = per ucapan | klaster nomor kalimat, stratifikasi emosi | tidak (koreksi metode, ambang tetap) |
| 3 | kalibrasi dibandingkan dengan subset berbeda | baseline/oracle pada subset yang sama per undian | tidak |
| 4 | kolom label bisa dipilih menurut indeks | menurut nama + `assert` | tidak |
| 5 | rumus acuan populasi tidak spesifik (bobot) | median dari median per penutur; nilai dikunci 197,43 Hz | tidak (hasil sama ± 0,03 st) |
| 6 | dukungan latih tidak diperiksa | porsi di luar rentang dilaporkan per kondisi; tanpa clip | tidak |
| 7 | validasi 95 fitur tidak eksplisit | `array_equal` per potongan per kondisi | tidak |

Semua perbaikan tercatat di `protokol_e3d1.json`. Ambang G-integritas, K-oracle, K-plasebo, K-realistis, K-satu-emosi,
dan aturan verdict **tidak diubah**.

## 6. Yang belum dapat dipastikan dan perlu keputusan

### 6.1 Plasebo

Pilih: setujui e1 dan e2 seperti §2, atau usulkan definisi lain. Harus diputuskan **sebelum** run.

### 6.2 Temuan desain mbaz (bukan hasil model)

- Pergeseran oracle ke acuan populasi produksi: fcim −6,2 st, fyat −4,5 st, **mbaz +0,4 st**, mdpa 0,0 st.
- Di E3-C, mbaz "rendah" **relatif terhadap tiga penutur INESCO lain**. Relatif terhadap populasi latih produksi
  (197 Hz), F0 mbaz justru rata-rata.
- Akibatnya E3-D1 hampir tidak mengubah fitur mbaz. Bagian "mbaz → *happy* turun ≥ 0,05" dari **K-oracle kemungkinan
  besar gagal karena desain**.
- Ini konsisten dengan E3-D (`t3b`): bias mbaz lebih terkait **pola** F0 antaremosinya (*angry* hanya +3,9 st di atas
  medianya, tetapi absolut 238 Hz) daripada **level** F0-nya.

Pilihan bagi pemilik proyek. **Aku tidak mengubah apa pun tanpa keputusan:**
- **(A) Tetap seperti protokol** (disarankan demi integritas). Bila K-oracle gagal di mbaz, hipotesis "normalisasi
  level F0 ke populasi" ditolak untuk tujuan menghapus bias mbaz. Itu kesimpulan yang sah dan informatif.
- **(B) Ubah hipotesis atau kriteria** (mis. acuan relatif INESCO atau K-oracle hanya fcim). Ini **perubahan
  hipotesis**: harus dicatat sebagai praregistrasi baru, sebelum run, dengan alasan dari temuan desain ini (bukan dari
  hasil).

### 6.3 Lain-lain yang belum pasti

- F0 per potongan pada saat run bisa sedikit berbeda dari angka indikatif per ucapan di sini.
- Asal per berkas cache tidak bisa diverifikasi tanpa ekstraksi ulang.
- Skrip E3-D1 belum ditulis. Butuh pemeriksaan statis + uji kering pada **fitur saja** (tanpa model) sebelum run.

## 7. Langkah untuk menjadi READY

1. Keputusan §6.1 (plasebo) dan §6.2 (A atau B).
2. Tulis skrip E3-D1 sesuai `protokol_e3d1.json`, lalu jalankan pemeriksaan statis dan uji integritas fitur (tanpa
   memuat model).
3. Kunci `protokol_e3d1.json` (status "dikunci") dan commit **sebelum** inferensi.
4. Persetujuan terpisah untuk menjalankan inferensi.

## 8. Bukti tidak ada berkas lama berubah

- `git status --short` kosong. Semua berkas baru ada di `e3d_rencana/` (di-gitignore).
- `review_e3d1.py` tidak memuat model; skrip menolak menimpa berkas.
- `AUDIT_E3D_NORMALISASI_F0.md` dan keluaran audit E3-D sebelumnya tidak diubah.
