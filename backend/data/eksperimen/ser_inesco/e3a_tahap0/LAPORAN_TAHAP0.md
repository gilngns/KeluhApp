# Laporan E3-A tahap 0 — variasi aktivasi: penutur vs emosi (inferensi saja)

Folder `backend/data/eksperimen/ser_inesco/e3a_tahap0/`. Rancangan: `../AUDIT_E3_NORMALISASI.md` §5e. Aturan tafsir
dikunci di `konfigurasi.json` **sebelum** analisis dijalankan dan tidak diubah sesudahnya. Kode: `kode/tahap0.py`.
Log: `log_run.txt`.

## 0. Ringkasan

| pertanyaan (aturan di `konfigurasi.json`) | hasil | verdict |
|---|---|---|
| H1: apakah pergeseran penutur masalah utama? | fcim dan mbaz bergeser paling jauh (a ✔). Pergeseran itu konsisten di ketiga emosi, korelasi 0,87–0,95 (c ✔). Besarnya di bawah beda antar emosi di blok 4 (b ✘) | **sebagian** |
| H2: apakah GN(4) layak diuji? | Yang dihapus GN(4) per jendela di blok 4 lebih banyak informasi emosi daripada penutur (a ✘). Normalisasi gaya GN(4) mengurangi info penutur dan emosi hampir sama besar, rasio relatif 1,06 dan 1,01, padahal syaratnya ≥ 1,5 (b ✘). Info emosi tetap utuh (c ✔) | **tidak didukung** |

Temuan paling penting: pergeseran fcim **searah dengan arah "angry"** model (cos 0,94 di blok 4), dan pergeseran mbaz
**searah dengan arah "happy"** (cos 0,95). Bagi model, suara fcim "terlihat seperti marah" dan suara mbaz "terlihat
seperti senang". Ini menjelaskan bias yang teramati di E2-A/E2-C (fcim → angry, mbaz → happy). Pergeseran itu juga
konstan di semua emosi, sehingga hanya bisa dikenali dengan **pembanding dari banyak ucapan penutur yang sama**, seperti
yang dilakukan AdaBN. Normalisasi per jendela seperti GroupNorm tidak punya pembanding itu.

## 1. Integritas

| pemeriksaan | hasil |
|---|---|
| training / fine-tuning | **tidak ada**. Hanya forward pass mode eval pada bobot epoch 20 checkpoint E2-C |
| model | 60 model desain B (4 penutur × 5 lipatan × seed 42, 7, 2027) |
| uji reproduksi | probabilitas kalimat_baru penutur test vs `prob_snapshot_e20` E2-C: selisih maksimum **0,0** di 60/60 model (`uji_reproduksi.csv`) |
| determinisme | dijalankan 2×; `ringkasan.json` identik (selain waktu) |
| E2-C | SHA-256 216 berkas `e2c_77505a7fea/` sama sebelum dan sesudah (`provenans.json`: `e2c_utuh` = true) |
| data | `cache_logmel64.npz` (sidik cocok dengan manifest), split E2-C (sidik `7ed66e1ff60adcec`) |
| yang ditulis | hanya folder `e3a_tahap0/` |
| waktu | ± 4 menit per run, CPU 4 thread |

## 2. Cara kerja (singkat)

- **Data per model B(s, g):** hanya lipatan kalimat g dari keempat penutur (± 120 ucapan × 4 = 480). Kalimat-kalimat ini
  tidak pernah dipakai melatih model, dan **kalimatnya sama di semua penutur**, jadi efek penutur tidak tercampur dengan
  isi. Penutur s tidak pernah didengar model; tiga penutur lain didengar saat training, tetapi kalimatnya tetap baru.
- **Aktivasi:** keluaran konvolusi tiap blok **sebelum** BatchNorm, yaitu yang akan dinormalisasi GroupNorm. Statistik
  dihitung per jendela 150 frame (sama dengan `prediksi()`), lalu dirata-rata per ucapan.
- **eta²:** porsi variansi tiap fitur yang dijelaskan penutur, emosi, interaksi, atau sisa (residual).
- **Pergeseran:** jarak rata-rata penutur s dari tiga penutur latih, dalam satuan simpangan baku dalam-sel. Dibandingkan
  dengan beda antar emosi pada penutur latih, dengan skala yang sama.

## 3. Hasil per blok: dari mana variasi aktivasi berasal

![eta2](eta2_per_blok.png)

Rata 60 model, fitur = rata tiap kanal (yang dikoreksi AdaBN dan dibaca kepala model):

| blok | penutur | emosi | interaksi | residual |
|---|---|---|---|---|
| 1 | 0,04 | 0,02 | 0,03 | 0,91 |
| 2 | **0,28** | 0,15 | 0,04 | 0,54 |
| 3 | **0,27** | 0,18 | 0,05 | 0,50 |
| 4 | 0,13 | **0,44** | 0,06 | 0,36 |

- Blok 1 hampir seluruhnya derau per jendela.
- Di blok 2–3, **identitas penutur menjelaskan lebih banyak variasi daripada emosi** (≈ 1,5–1,9×).
- Di blok 4 (terdalam), emosi dominan (0,44), tetapi penutur masih 0,13.
- Konsisten di ketiga seed (selisih antar seed ≤ 0,03; `log_run.txt`).

Per penutur test (blok 4, eta² penutur / emosi): fcim 0,17 / 0,41, mbaz 0,16 / 0,42, fyat 0,11 / 0,47, mdpa 0,10 / 0,48.
Jejak penutur di lapis terdalam lebih tebal ketika fcim atau mbaz ikut dianalisis sebagai penutur baru.

## 4. Hasil per penutur dan per emosi: pergeseran penutur yang tidak terlihat

![pergeseran](pergeseran_vs_emosi.png)

Rata 15 model per penutur (3 seed × 5 lipatan), satuan sd dalam-sel:

| blok | penutur baru | pergeseran (rentang 15 model) | angry | happy | sad | beda antar emosi | konsistensi antar emosi (median) |
|---|---|---|---|---|---|---|---|
| 3 | **fcim** | **1,36** (1,13–1,60) | 0,97 | 1,15 | 2,01 | 1,05 | 0,95 |
| 3 | fyat | 0,59 (0,40–0,75) | 0,50 | 0,58 | 0,81 | 0,98 | 0,77 |
| 3 | **mbaz** | **0,77** (0,68–0,94) | 0,92 | 0,62 | 0,94 | 0,97 | 0,87 |
| 3 | mdpa | 0,75 (0,67–0,85) | 0,71 | 0,85 | 0,83 | 0,89 | 0,83 |
| 4 | **fcim** | **1,34** (1,15–1,50) | 0,61 | 1,26 | **2,15** | 1,81 | 0,93 |
| 4 | fyat | 0,36 (0,23–0,52) | 0,45 | 0,52 | 0,48 | 2,06 | 0,31 |
| 4 | **mbaz** | **0,98** (0,83–1,14) | 1,14 | 0,56 | 1,36 | 1,73 | 0,90 |
| 4 | mdpa | 0,45 (0,34–0,56) | 0,54 | 0,68 | 0,81 | 1,85 | 0,15 |

Kolom angry/happy/sad = pergeseran dihitung hanya dari ucapan emosi itu. Pada fcim, pergeseran **terbesar justru di
ucapan sedih** (2,15 di blok 4): ucapan sedih fcim paling jauh dari ucapan sedih penutur latih. Ini cocok dengan recall
sad fcim yang hanya 0,09–0,10 di E2-C. Pada mbaz, pergeseran terbesar ada di sad dan angry (1,36 dan 1,14), sedangkan
happy paling dekat (0,56), cocok dengan mbaz yang condong menebak happy.

**Ke arah emosi mana pergeseran itu menunjuk?** Cosinus antara vektor pergeseran dan arah tiap emosi (pusat kelas −
pusat keseluruhan, penutur latih):

| blok | penutur baru | angry | happy | sad | bias prediksi yang teramati di E2-A/E2-C |
|---|---|---|---|---|---|
| 3 | fcim | **+0,94** | −0,78 | −0,88 | angry (porsi 0,74) |
| 3 | mbaz | −0,48 | **+0,70** | −0,00 | happy (porsi 0,72) |
| 4 | fcim | **+0,94** | −0,82 | −0,66 | |
| 4 | mbaz | −0,63 | **+0,95** | −0,15 | |
| 4 | fyat | −0,57 | +0,07 | +0,67 | relatif seimbang |
| 4 | mdpa | −0,53 | +0,22 | +0,38 | relatif seimbang |

**Seberapa luar biasa fcim?** Ketika fcim menjadi penutur baru, tiga penutur latih (fyat, mbaz, mdpa) hanya berjarak
0,39–0,55 satu sama lain (blok 2–4), sedangkan fcim bergeser 1,34–1,39. fcim berada **jauh di luar rentang** penutur
yang pernah dilihat model.

## 5. Apa yang terjadi bila aktivasi dinormalisasi gaya GroupNorm (per jendela)

Diukur pada model BN yang sama. Rata kanal dinormalisasi dengan mean/std grup **di dalam jendela itu sendiri**, lalu
eta² dihitung ulang:

| blok | eta² penutur: sebelum → sesudah GN(4) | eta² emosi: sebelum → sesudah GN(4) | rasio relatif (syarat ≥ 1,5) | GN(1)/LN: penutur, emosi |
|---|---|---|---|---|
| 3 | 0,272 → 0,217 (× 0,80) | 0,180 → 0,152 (× 0,84) | **1,06** | × 0,80, × 0,84 |
| 4 | 0,132 → 0,128 (× 0,96) | 0,444 → 0,432 (× 0,97) | **1,01** | × 0,96, × 0,99 |

Statistik grup yang dihapus GN(4) per jendela:

| blok | eta² penutur | eta² emosi |
|---|---|---|
| 3 | 0,36 | 0,22 |
| 4 | **0,18** | **0,31** |

Di blok terdalam, yang dibuang GN lebih banyak membawa informasi emosi daripada penutur.

## 6. Tafsiran dengan bahasa sederhana

1. **Model memang "salah dengar" pada fcim dan mbaz, dan salahnya sistematis.** Ciri suara fcim menggeser aktivasi model
   ke arah yang sama dengan yang biasanya ditimbulkan suara marah, dan mbaz ke arah suara senang. Pergeseran itu hampir
   sama di semua emosi (konsistensi 0,87–0,95). Seakan ada "filter warna" tetap yang dipasang di atas semua ucapan
   mereka. Ini cocok dengan semua temuan sebelumnya: AUC tetap tinggi (urutan benar) tetapi ambang keputusan meleset.
2. **Tetapi pergeseran itu tidak lebih besar daripada beda antar emosi di lapis terdalam.** Model tetap menyimpan banyak
   informasi emosi (eta² 0,44). Pergeseran penutur cukup untuk menggeser keputusan ke satu kelas, tetapi tidak menutupi
   isi emosinya. Karena itu H1 hanya "sebagian": pergeseran penutur adalah penyebab utama **bias dan runtuhnya** prediksi
   fcim/mbaz, bukan bahwa representasinya dikuasai penutur.
3. **Kenapa GroupNorm kemungkinan besar tidak menolong.** GroupNorm hanya melihat satu potongan suara 1,5 detik, lalu
   menyamakan tingkat rata-rata dan sebaran tiap kelompok kanal. Ada dua masalah:
   - "filter" fcim berbentuk **pola antar kanal**, bukan kenaikan rata di satu kelompok, jadi sebagian besar lolos dari
     normalisasi kelompok (penutur hanya turun 4–20%);
   - pola itu **mirip pola emosi** (cos 0,94), jadi dari satu potongan suara saja tidak mungkin dibedakan apakah ini
     "orang yang suaranya memang begitu" atau "orang yang sedang marah".
   Untuk membedakannya perlu **pembanding dari ucapan lain orang yang sama**. Itulah yang dilakukan AdaBN, dan itu pula
   sebabnya AdaBN dari satu ucapan gagal (0,44).
4. GN(4) dan LN memberi hasil yang hampir sama. Memecah normalisasi menjadi 4 kelompok tidak memberi keuntungan tambahan.

## 7. Apakah hasil mendukung GN(4) untuk diuji?

**Tidak, menurut aturan yang dikunci sebelum analisis (H2 "tidak didukung").** Ada satu batasan: yang dianalisis adalah
model yang dilatih dengan BN. Model yang dilatih dengan GN akan menyusun fiturnya secara lain, jadi tahap 0 adalah
petunjuk kuat, bukan bukti. Kalau GN(4) tetap dijalankan, perlakukan sebagai **uji falsifikasi** dengan ekspektasi
rendah: kemungkinan besar sekadar setara snapshot_bn (0,654), yang sudah bisa dicapai tanpa mengganti arsitektur.

## 8. Rekomendasi langkah berikutnya

1. **Tunda training GN(4).** Rancangan E3-A tetap disimpan dan bisa dijalankan kalau ada alasan baru.
2. **Tahap 0b (inferensi saja, tanpa training, ± 10–20 mnt): kurva jumlah ucapan untuk AdaBN** pada checkpoint E2-C.
   Ukur N = 3, 5, 10, 20, 50 ucapan acak, ditambah subset satu emosi saja. Tujuannya mengetahui berapa ucapan minimum
   yang benar-benar dibutuhkan (E2-A: 20 ucapan → 0,744; 1 ucapan → 0,44) dan seberapa parah efek komposisi emosi. Ini
   menjawab langsung apakah "kalibrasi singkat" realistis. Catatan: statistik BN hanya 352 angka, bukan audio, tetapi
   menyimpannya tetap keputusan produk/privasi tersendiri.
3. **Akar masalahnya data: model hanya melihat 3 penutur.** fcim jauh di luar rentang itu (1,34 vs 0,39–0,55). Arah
   training yang lebih menjanjikan daripada GN, untuk dipraregistrasi sebagai E3-B:
   - augmentasi ciri penutur saat training (geser pitch/formant, VTLP, EQ/kanal mono-stereo), agar model melihat lebih
     banyak variasi suara;
   - training dengan lebih banyak penutur. CREMA-D (91 penutur) sudah ada di `backend/data/`, tetapi beda bahasa dan
     butuh rancangan sendiri.
4. Batasan yang tetap berlaku:
   - INESCO hanya 4 aktor, dan emosi terikat isi kalimat (efek "emosi" di sini termasuk efek isi);
   - penutur bercampur dengan kanal mono/stereo;
   - fitur dirata-rata per ucapan, bukan per jendela.

## 9. Berkas

| berkas | isi |
|---|---|
| `konfigurasi.json` | rancangan + aturan tafsir (dikunci sebelum run) |
| `kode/tahap0.py` | skrip analisis (SHA-256 di `provenans.json`) |
| `eta2_per_model.csv`, `eta2_per_blok.csv` | dekomposisi variansi per model / rata per blok |
| `pergeseran_per_model.csv`, `pergeseran_per_penutur.csv`, `pergeseran_per_seed.csv` | pergeseran, beda emosi, konsistensi, arah |
| `uji_reproduksi.csv` | selisih probabilitas vs E2-C per model |
| `ringkasan.json`, `provenans.json`, `log_run.txt` | verdict H1/H2, provenans, output konsol |
| `eta2_per_blok.png`, `pergeseran_vs_emosi.png` | grafik |
