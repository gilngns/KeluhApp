# Laporan E2-C final (seed 42, 7, 2027) — kebocoran isi kalimat pada SER INESCO

Folder `backend/data/eksperimen/ser_inesco/e2c_77505a7fea/` · sidik kode run `d10343876b` (sama di ketiga seed) ·
notebook `backend/notebooks/ser_training_inesco.ipynb` bagian 13h–13i · rancangan dan praregistrasi: `AUDIT_E2C.md`,
`konfigurasi.json` · laporan tahap 1: `LAPORAN_E2C.md` (seed 42 saja; angkanya disalin di `tahap1_seed42/`).

Semua angka dari `hasil.csv`, `metrik_per_penutur.csv`, `kelayakan_per_model.csv`, `ringkasan.json`,
`perbandingan_protokol.csv`, dan `prob/*.npz`. "BA rata" = rata antarpenutur dari BA per penutur (prediksi 5 model per
penutur digabung; tiap file dinilai 1× sebagai kalimat baru dan 4× sebagai kalimat terlihat). Ambang dan aturan tafsir
adalah yang dipraregistrasi di `konfigurasi.json` sebelum seed mana pun dijalankan; **tidak ada yang diubah**.

## 0. Ringkasan

| pertanyaan praregistrasi | seed 42 | seed 7 | seed 2027 | gabungan 3 seed |
|---|---|---|---|---|
| Δ hafalan (terlihat − baru), rata 4 penutur | +0,011 | +0,008 | +0,003 | **+0,0075** (11/12 pasang positif) |
| tafsiran Δ (|d| < 0,02 tidak berarti; ≥ 0,05 + tanda ≥ 10/12 berarti) | tidak berarti | tidak berarti | tidak berarti | **tidak ada bukti hafalan berarti** (0/12 pasang ≥ 0,05) |
| pemakaian isi: kesesuaian berlebih CNN–teks | +0,018 (p = 0,020) | +0,011 (p = 0,106) | +0,013 (p = 0,060) | arah positif 3/3, p < 0,05 hanya 1/3 → **indikasi lemah** |
| AdaBN − snapshot_bn (kalimat baru) | +0,143 | +0,115 | +0,131 | **+0,130**, fcim & mbaz naik di 3/3 seed → **bertahan** |
| model B tanpa adaptasi TIDAK LAYAK (e20, kalimat baru) | 12/20 | 8/20 | 8/20 | **28/60** (adabn 0/60) |

Kesimpulan pendek: model **tidak tampak menghafal kalimat tertentu** (efek < 1 poin BA, jauh di bawah derau antar model);
**kenaikan AdaBN dari E2-A bukan artefak kebocoran kalimat**; masalah dominan tetap **ketidakstabilan model tanpa
adaptasi BN**, yang ternyata juga mengenai model kontrol A dan acak. Karena isi kalimat dan emosi terikat di tingkat kelas,
INESCO tetap **tidak bisa** membuktikan pengenalan emosi lepas dari isi.

## 1. Integritas run tahap 2

| pemeriksaan | hasil |
|---|---|
| waktu | 2 Des 2026 12.06.16 – 13.47.57 (101 mnt untuk 60 model, CPU 4 thread; ± 1,4–1,9 mnt per model) |
| kelengkapan | 90/90 model (30 per seed: 20 B, 5 A, 5 acak), 540 baris `hasil.csv` (180 per seed), 90 `prob/*.npz`, 90 checkpoint `model/*.pt` (tidak di-commit) |
| yang diubah sebelum run | hanya 2 baris notebook: `E2C_SEED = [7, 2027]` dan `E2C_JALANKAN = True` (dicek `git diff` terhadap `3567896`); sidik kode sel tetap `d10343876b` |
| kesamaan protokol | `konfigurasi_run_d10343876b.json` tahap 2 vs tahap 1: **satu-satunya beda** `seed_dijalankan` [42] → [7, 2027] dan nilai flag `E2C_SEED` di salinan config; split, epoch 20, epoch catat [10, 20], K = 5, ambang kelayakan, hiperparameter sama. `n_latih` dan `n_eval` tiap sel identik di ketiga seed |
| split | `verifikasi_split.json` ditulis ulang dengan SHA-256 **sama persis** dengan tahap 1 (30 model lulus; sidik isi `7ed66e1ff60adcec`) |
| seed 42 tidak dihitung ulang | 180 baris seed 42 di `hasil.csv` **identik byte demi byte** dengan commit `3567896`; 30 `prob_42_*.npz` dan 30 `model_42_*.pt` SHA-256 sama dengan `sidik_tahap1_seed42.json` |
| berkas E2-C lain | 85 berkas dicatat sebelum run: 75 sama persis; 10 berubah, **semuanya** ada di daftar "akan ditulis ulang" yang dibuat sebelum run (ringkasan 13i, grafik, `hasil.csv` lanjut, `provenans.json` + sesi, `konfigurasi_run`) |
| artefak lama | 135 berkas rujukan (LOSO `loso_209850ca5e`, E1-A `diag_e1_20261202_002213`, E1-B `e1b_a572ce1adc`, E2-A `e2a_a58f4dcbd1`) SHA-256 sama; `provenans.json` sesi ke-3: `rujukan_utuh` = `berkas_audit_utuh` = true |
| salinan tahap 1 | `tahap1_seed42/` (8 berkas) = isi commit `3567896` (beda hanya akhir baris CRLF dari `core.autocrlf`) |
| notebook | disimpan dengan output; 24/24 sel kode dijalankan, 0 error |
| verifikasi silang | Δ hafalan dihitung ulang langsung dari `prob/*.npz` (skrip terpisah): rata +0,0075, positif 11/12, **sama persis** dengan 13i |

AdaBN tetap tanpa label: statistik BN dihitung ulang dari log-mel seluruh ± 600 ucapan penutur test, tanpa label emosi dan
tanpa augmentasi (sama dengan tahap 1).

## 2. Hasil per seed

### 2a. Seed 42 (tahap 1, tidak dihitung ulang)

| kondisi | fcim | fyat | mbaz | mdpa | rata | macro-F1 | AUC |
|---|---|---|---|---|---|---|---|
| B_kalimat_baru | 0,503 | 0,675 | 0,532 | 0,592 | **0,575** | 0,554 | 0,826 |
| B_kalimat_terlihat | 0,504 | 0,685 | 0,549 | 0,606 | 0,586 | 0,566 | 0,832 |
| Δ hafalan e20 | +0,001 | +0,010 | +0,017 | +0,014 | **+0,011** | | |
| B snapshot_bn (baru) | 0,448 | 0,737 | 0,604 | 0,776 | 0,641 | | |
| B adabn (baru) | 0,767 | 0,735 | 0,837 | 0,799 | **0,785** | | |
| A (kalimat baru, penutur terlihat) | 0,808 | 0,818 | 0,915 | 0,813 | 0,839 | | |
| acak per file | 0,838 | 0,785 | 0,875 | 0,776 | 0,819 | | |

Pemakaian isi +0,018 (p = 0,020). AdaBN − snapshot_bn +0,143. TIDAK LAYAK per model: B e20 12/20, snapshot_bn 6/20,
adabn 0/20, A 0/5, acak 0/5. Rincian lengkap: `LAPORAN_E2C.md`.

### 2b. Seed 7

| kondisi | fcim | fyat | mbaz | mdpa | rata | macro-F1 | AUC |
|---|---|---|---|---|---|---|---|
| B_kalimat_baru | 0,630 | 0,605 | 0,616 | 0,580 | **0,608** | 0,594 | 0,815 |
| B_kalimat_terlihat | 0,653 | 0,606 | 0,625 | 0,581 | 0,616 | 0,603 | 0,821 |
| Δ hafalan e20 | **+0,023** | +0,000 | +0,009 | +0,002 | **+0,008** | | |
| B snapshot_bn (baru) | 0,571 | 0,736 | 0,541 | 0,815 | 0,666 | | |
| B adabn (baru) | 0,772 | 0,715 | 0,839 | 0,796 | **0,781** | | |
| A | 0,802 | 0,841 | 0,895 | 0,852 | 0,847 | | |
| acak per file | 0,614 | 0,719 | 0,735 | 0,683 | 0,688 | | |

- Δ positif 4/4; satu pasang (fcim +0,023) masuk kategori "kecil", sisanya "tidak berarti". Per model: +0,009, 13/20 positif.
- Pemakaian isi +0,011, p = 0,106 (tidak signifikan).
- AdaBN − snapshot_bn +0,115: fcim +0,202, mbaz +0,298, fyat −0,021, mdpa −0,019 → kriteria terpenuhi.
- TIDAK LAYAK per model: B e20 8/20, snapshot_bn 2/20, adabn 0/20, A 0/5, **acak 2/5** (acak_g0 runtuh ke sad 86%,
  acak_g2 recall happy 7%). Gabungan per penutur: hanya fcim di epoch 10 (93% prediksi angry).

### 2c. Seed 2027

| kondisi | fcim | fyat | mbaz | mdpa | rata | macro-F1 | AUC |
|---|---|---|---|---|---|---|---|
| B_kalimat_baru | 0,519 | 0,654 | 0,544 | 0,691 | **0,602** | 0,586 | 0,823 |
| B_kalimat_terlihat | 0,527 | 0,672 | 0,545 | 0,676 | 0,605 | 0,587 | 0,833 |
| Δ hafalan e20 | +0,008 | +0,018 | +0,001 | **−0,015** | **+0,003** | | |
| B snapshot_bn (baru) | 0,460 | 0,742 | 0,636 | 0,782 | 0,655 | | |
| B adabn (baru) | 0,744 | 0,743 | 0,844 | 0,812 | **0,786** | | |
| A | 0,653 | 0,657 | 0,638 | 0,622 | **0,643** | | |
| acak per file | 0,714 | 0,728 | 0,724 | 0,722 | 0,722 | | |

- Δ positif 3/4 (mdpa negatif), semua "tidak berarti". Per model: +0,003, 9/20 positif.
- Pemakaian isi +0,013, p = 0,060 (tidak signifikan pada α 0,05).
- AdaBN − snapshot_bn +0,131: fcim +0,284, mbaz +0,208, fyat +0,002, mdpa +0,029 → kriteria terpenuhi.
- TIDAK LAYAK per model: B e20 8/20, snapshot_bn 5/20, adabn 0/20, **A 1/5**, acak 1/5. Model A seed ini tidak stabil:
  A_g3 runtuh ke happy (86%, BA 0,475), A_g2 recall angry 17%, A_g4 recall angry 15%, A_g0 recall sad 13%. Akibatnya A
  rata hanya 0,643, **di bawah** acak (0,722) dan hampir sama dengan B (0,602).

## 3. Gabungan 3 seed

### 3a. Δ hafalan — 12 pasang (seed × penutur), tafsiran praregistrasi

| penutur | seed 7 | seed 42 | seed 2027 | rata |
|---|---|---|---|---|
| fcim | +0,023 | +0,001 | +0,008 | +0,011 |
| fyat | +0,000 | +0,010 | +0,018 | +0,010 |
| mbaz | +0,009 | +0,017 | +0,001 | +0,009 |
| mdpa | +0,002 | +0,014 | −0,015 | +0,000 |
| **rata** | +0,008 | +0,011 | +0,003 | **+0,0075** |

- Kategori praregistrasi: **11 pasang |d| < 0,02 (tidak berarti), 1 pasang 0,02–0,05 (kecil: 7/fcim), 0 pasang ≥ 0,05.**
  Syarat "berarti" (d ≥ 0,05 dan tanda sama ≥ 10/12) tidak terpenuhi → **"tidak ada bukti hafalan berarti"**.
- Tanda positif 11/12, median +0,009, sd +0,010. Ada keunggulan kalimat terlihat yang konsisten tetapi sangat kecil
  (≤ 1 poin BA). Batas atas yang wajar untuk efek hafalan kalimat di desain ini ± +0,02.
- **Tidak tumbuh dengan training:** epoch 10 +0,013 (12/12 positif, maks +0,034) → epoch 20 +0,0075.
- **Per model** (60 pasang, file test berbeda per model): rata +0,008, positif 36/60, sd 0,033, rentang −0,061 s.d. +0,133;
  7/60 model punya |d| ≥ 0,05 dengan tanda campur. Derau satu model jauh lebih besar daripada efeknya.
- **Pemeriksaan eksploratif (tidak dipraregistrasi, tidak dipakai untuk tafsiran):** Δ yang sama dihitung dari `prob/*.npz`
  untuk lengan yang lebih stabil: snapshot_bn +0,006 (8/12 positif), **adabn +0,004 (8/12 positif, maks |d| 0,018)**. Saat
  derau ketidakstabilan BN dihilangkan, efek kalimat terlihat makin kecil dan tandanya tidak lagi konsisten.

### 3b. Pemakaian isi bunyi (uji permutasi praregistrasi, per seed)

| seed | kesesuaian CNN–teks | rata nol (prediksi teks diacak di dalam kelas benar) | selisih | p satu sisi |
|---|---|---|---|---|
| 42 | 0,463 | 0,446 | +0,018 | 0,020 |
| 7 | 0,464 | 0,453 | +0,011 | 0,106 |
| 2027 | 0,475 | 0,462 | +0,013 | 0,060 |

Praregistrasi tidak menetapkan aturan penggabungan antar seed, jadi p-value **tidak** digabung. Ketiga seed juga tidak
independen (file test dan prediksi model teks sama), sehingga penggabungan gaya Fisher tidak sah. Tafsiran deskriptif:
selisih **positif di 3/3 seed** (rata +0,014, ± 1,4 poin kesesuaian), tetapi signifikan pada α 0,05 hanya di seed 42.
Ini **indikasi lemah** bahwa CNN ikut memakai isi bunyi kalimat. Hasil p = 0,02 di tahap 1 **tidak terkonfirmasi kuat**.

### 3c. AdaBN vs snapshot_bn pada kalimat baru (kriteria praregistrasi E2-A)

| penutur | seed 7 | seed 42 | seed 2027 | rata | adabn BA rata (sd antar seed) |
|---|---|---|---|---|---|
| fcim | +0,202 | +0,319 | +0,284 | **+0,268** | 0,761 (0,015) |
| fyat | −0,021 | −0,003 | +0,002 | −0,007 | 0,731 (0,014) |
| mbaz | +0,298 | +0,233 | +0,208 | **+0,246** | 0,840 (0,004) |
| mdpa | −0,019 | +0,023 | +0,029 | +0,011 | 0,802 (0,008) |
| **rata** | +0,115 | +0,143 | +0,131 | **+0,130** | **0,784** (0,003) |

- Kriteria (rata ≥ +0,03 **dan** fcim, mbaz naik) terpenuhi **di tiap seed** dan secara gabungan → **bertahan**.
- Polanya sama di ketiga seed: naik besar pada fcim dan mbaz (penutur stereo F dan M), datar di fyat dan mdpa (mono).
  Ini sesuai pola E2-A.
- AdaBN adalah lengan paling stabil: BA rata 0,781 / 0,785 / 0,786; 0/60 model TIDAK LAYAK; sd antar model per
  penutur 0,034–0,052. Bandingkan dengan 0,086–0,142 tanpa adaptasi.
- Sebanding dengan E2-A adabn_penutur (protokol LOSO, semua kalimat): 0,812 / 0,793 / 0,789 (rata 0,798). Pada kalimat
  yang belum pernah didengar, AdaBN hanya turun ± 0,01–0,03.

### 3d. Model collapse dan TIDAK LAYAK

Per model (sel ± 120 file; aturan `nilai_kelayakan` yang sama di semua seed):

| desain / lengan / evaluasi | seed 42 | seed 7 | seed 2027 | gabungan | BA min – median – maks |
|---|---|---|---|---|---|
| B snapshot e20, kalimat baru | 12/20 | 8/20 | 8/20 | **28/60** | 0,333 – 0,616 – 0,826 |
| B snapshot e20, kalimat terlihat | 12/20 | 6/20 | 8/20 | 26/60 | 0,333 – 0,629 – 0,793 |
| B snapshot e10, kalimat baru | 10/20 | 9/20 | 9/20 | 28/60 | 0,333 – 0,604 – 0,825 |
| B snapshot_bn, kalimat baru | 6/20 | 2/20 | 5/20 | 13/60 | 0,398 – 0,699 – 0,846 |
| B adabn_penutur, kalimat baru | 0/20 | 0/20 | 0/20 | **0/60** | 0,630 – 0,785 – 0,909 |
| A e20 | 0/5 | 0/5 | 1/5 | 1/15 | 0,475 – 0,805 – 0,907 |
| acak e20 | 0/5 | 2/5 | 1/5 | 3/15 | 0,474 – 0,743 – 0,921 |

TIDAK LAYAK per penutur, B e20 kalimat baru (seed 7 / 42 / 2027): fcim 1/4/2, fyat 1/0/1, mbaz 3/3/3, mdpa 3/5/2.

Pola collapse:
- **B snapshot e20: arah acak.** Kelas yang hilang (recall < 10%) berganti-ganti: happy 9×, sad 6×, angry 3×, dua kelas 4×.
  Kelas dominan juga berganti: happy 7×, angry 5×, sad 2×, tanpa dominasi > 80% 14×. Arahnya berubah antar seed dan
  antar lipatan. Ini tanda **ketidakstabilan**, bukan bias sistematis ke satu emosi.
- **snapshot_bn: arah sistematis pada fcim.** 11/15 model fcim TIDAK LAYAK di seed 42 dan 2027 (5/5 masing-masing), 9/13
  model TIDAK LAYAK dominan angry, sad hilang 11/13. Statistik BN dari data latih (3 penutur lain) cocok buruk untuk fcim.
  AdaBN memperbaikinya (fcim 0,49 → 0,76).
- Gabungan per penutur yang TIDAK LAYAK: fcim B e20 di seed 42 dan 2027 (recall sad 9–10%, tidak lebih baik dari durasi
  52,1%); fcim e10 di 3/3 seed (91–93% prediksi angry di seed 7 dan 42); fcim snapshot_bn di seed 42 dan 2027; mbaz e10
  di seed 2027 (87% happy).
- **Kontrol juga tidak kebal.** Di seed 2027, 4/5 model A punya satu kelas dengan recall ≤ 17%. Di seed 7, 2/5 model acak
  runtuh. Ketidakstabilan tanpa adaptasi BN (temuan E1-A/E1-B) mengenai semua desain, tidak hanya B.

### 3e. Variasi per penutur, seed, dan kelas

**Sebaran BA (B_kalimat_baru, e20):**

| sumber variasi | fcim | fyat | mbaz | mdpa |
|---|---|---|---|---|
| sd antar seed (BA gabungan per penutur) | 0,069 | 0,036 | 0,046 | 0,061 |
| sd antar 15 model (3 seed × 5 lipatan) | 0,115 | 0,086 | 0,131 | 0,142 |
| rentang 15 model | 0,333–0,717 | 0,456–0,758 | 0,376–0,781 | 0,342–0,826 |
| sd antar 15 model, adabn | 0,052 | 0,040 | 0,042 | 0,034 |

BA rata antar seed: B_kalimat_baru 0,608 / 0,575 / 0,602 (sd 0,017); A 0,847 / 0,839 / 0,643 (sd 0,116); acak 0,688 /
0,819 / 0,722 (sd 0,068); adabn 0,781 / 0,785 / 0,786 (sd 0,003).

**Per kelas (recall rata antarpenutur):**

| kondisi | seed | angry | happy | sad | porsi a / h / s |
|---|---|---|---|---|---|
| B_kalimat_baru | 42 | 0,634 | 0,578 | 0,514 | 0,32 / 0,39 / 0,29 |
| | 7 | 0,735 | 0,428 | 0,660 | 0,39 / 0,22 / 0,40 |
| | 2027 | 0,694 | 0,628 | 0,484 | 0,36 / 0,38 / 0,27 |
| | **gabungan** | 0,688 | 0,545 | 0,552 | 0,35 / 0,33 / 0,32 |
| B_snapshot_bn (baru) | gabungan | 0,807 | 0,653 | 0,502 | 0,43 / 0,36 / 0,22 |
| B_adabn (baru) | 42 / 7 / 2027 | 0,868 / 0,844 / 0,868 | 0,753 / 0,759 / 0,776 | 0,732 / 0,739 / 0,714 | 0,36 / 0,35 / 0,29 |
| A | gabungan | 0,744 | 0,803 | 0,782 | 0,29 / 0,39 / 0,32 |
| acak per file | gabungan | 0,742 | 0,690 | 0,796 | 0,30 / 0,34 / 0,37 |

- Angry paling mudah dikenali di semua lengan B. Happy dan sad bergantian menjadi kelas terlemah antar seed.
- Bias per penutur yang **berulang** antar seed (B_kalimat_baru): fcim kehilangan sad (recall 0,09 dan 0,10 di seed 42 dan
  2027), mbaz condong ke happy (porsi 0,75 dan 0,73 di seed 42 dan 2027), mdpa lemah di happy di 3/3 seed (0,22–0,49), dan
  fyat lemah di happy (0,25–0,52). AdaBN meratakan bias ini (recall tiap kelas ≥ 0,71 di tiap seed).

## 4. Kontrol dan baseline (gabungan)

| kondisi | penutur | kalimat | BA seed 42 / 7 / 2027 | rata 3 seed |
|---|---|---|---|---|
| A | terlihat | baru | 0,839 / 0,847 / 0,643 | 0,776 |
| acak per file | terlihat | terlihat | 0,819 / 0,688 / 0,722 | 0,743 |
| B_kalimat_terlihat | baru | terlihat | 0,586 / 0,616 / 0,605 | 0,602 |
| B_kalimat_baru | baru | baru | 0,575 / 0,608 / 0,602 | 0,595 |
| teks saja (TF-IDF n-gram huruf, tanpa audio) | – | baru | 0,633 | 0,633 |
| durasi saja | – | – | 0,50 | 0,50 |
| acak | | | 0,333 | 0,333 |

- **Koreksi atas tafsiran tahap 1.** Di seed 42, "A ≥ acak" dan "A − B = +0,26" dipakai sebagai indikasi bahwa penutur
  jauh lebih menentukan daripada kalimat. Dengan 3 seed, A − B = +0,26 / +0,24 / **+0,04** dan acak − A = −0,02 / −0,16 /
  **+0,08**. Perbandingan antar desain tanpa adaptasi BN didominasi ketidakstabilan model, jadi **tidak bisa dipakai** untuk
  mengukur efek penutur atau efek kalimat. Ukuran yang sah tetap Δ hafalan **di dalam model yang sama** (bagian 3a).
- B_kalimat_baru di bawah baseline teks saja di ketiga seed (0,575–0,608 < 0,633) dan di atas durasi saja.

## 5. Perbandingan dengan E1, E1-A, E1-B, E2-A — PROTOKOL BERBEDA

Rata 4 penutur per seed (42 / 7 / 2027 → rata):

| eksperimen / lengan | seed 42 | seed 7 | seed 2027 | rata |
|---|---|---|---|---|
| E1 LOSO (= E1-B snapshot = E2-A snapshot) | 0,718 | 0,581 | 0,708 | 0,669 |
| E1-B snapshot_bn (= E2-A snapshot_bn) | 0,720 | 0,669 | 0,649 | 0,679 |
| E1-B SWA | 0,676 | 0,653 | 0,631 | 0,653 |
| E2-A adabn_penutur | 0,793 | 0,812 | 0,789 | 0,798 |
| E2-C B_kalimat_terlihat | 0,586 | 0,616 | 0,605 | 0,602 |
| E2-C B_kalimat_baru | 0,575 | 0,608 | 0,602 | 0,595 |
| E2-C B_snapshot_bn (baru) | 0,641 | 0,666 | 0,655 | 0,654 |
| E2-C B_adabn (baru) | 0,785 | 0,781 | 0,786 | 0,784 |

E1-A hanya mengulang sebagian lipatan (rata di `perbandingan_protokol.csv` bukan 4 penutur penuh untuk seed 42), jadi
tidak dimasukkan ke tabel. Protokolnya berbeda: LOSO memakai 1 model per penutur, 3 penutur × semua kalimat, dan E*
dari validasi dalam. E2-C B memakai 5 model per penutur, 3 penutur × 80% kalimat, epoch tetap 20, dan prediksi digabung.
**Angka-angka ini tidak setara.** Selisih LOSO vs E2-C B_kalimat_terlihat (−0,07 rata; −0,13 di seed 42, +0,03 di seed 7)
bukan karena kebocoran kalimat, sebab kebocoran itu diukur langsung dan hasilnya ± 0,0075. Selisih itu datang dari
protokol dan ketidakstabilan. Yang sebanding: AdaBN E2-A 0,798 vs E2-C AdaBN pada kalimat baru 0,784.

## 6. Kesimpulan yang didukung data (3 seed)

1. **Kebocoran hafalan kalimat kecil dan tidak berarti** menurut ambang praregistrasi. Δ +0,0075 (11/12 positif, 0/12
   ≥ 0,05), tidak tumbuh dari epoch 10 ke 20, dan makin kecil (+0,004) bila derau BN dihilangkan (eksploratif). LOSO lama
   memang berisiko bocor secara desain (`AUDIT_E2C.md`), tetapi besar dampak hafalan yang terukur kecil.
2. **Pemakaian isi bunyi: indikasi lemah.** Arahnya positif di 3/3 seed, tetapi hanya 1/3 signifikan. Isi dan emosi tetap
   terikat di tingkat kelas (teks saja 0,633 > audio B 0,595 pada kalimat baru), jadi **INESCO tidak bisa membuktikan
   pengenalan emosi lepas dari isi.** Semua angka E1–E2-C adalah batas atas untuk "emosi dari suara".
3. **Hasil E2-A bertahan dan direplikasi**: AdaBN +0,130 di atas snapshot_bn pada kalimat yang belum pernah didengar,
   kriteria terpenuhi di 3/3 seed, dengan pola per penutur yang sama (fcim, mbaz). Mekanisme speaker shift bukan artefak
   kebocoran kalimat. Keterbatasan E2-A lain tetap berlaku: transduktif, butuh ± 600 ucapan penutur yang sama, kelas seimbang.
4. **Masalah dominan: ketidakstabilan model tanpa adaptasi BN** (28/60 model B TIDAK LAYAK, arah collapse acak). Masalah
   ini juga mengenai kontrol A dan acak, dan efeknya 10–20× lebih besar daripada efek kebocoran kalimat.
5. Yang **tidak** didukung: klaim bahwa model mengenali emosi dari ekspresi suara secara umum, klaim bahwa angka ini berlaku
   untuk curhatan spontan EchoMirror, dan klaim besar efek penutur dari perbandingan A vs B.

## 7. Keterbatasan

- 4 penutur (2 F, 2 M; stereo/mono berimpit dengan penutur), ucapan akting, 3 kelas; isi kalimat dan emosi terikat di
  tingkat kelas.
- Ketiga seed memakai split dan file test yang sama; variasi antar seed hanya mencerminkan inisialisasi dan urutan
  training, bukan sampel data baru. Uji permutasi per seed tidak independen.
- Perbandingan antar desain (A vs B, E2-C vs LOSO) tidak setara ukuran latih dan pemilihan epoch, dan didominasi
  ketidakstabilan.
- AdaBN transduktif; tidak bisa dipakai di aplikasi tanpa riwayat ucapan pengguna.
- RAM puncak tidak tercatat (run lewat VS Code).

## 8. Rekomendasi eksperimen berikutnya

1. **Tutup E2-C.** Pertanyaan praregistrasi sudah terjawab dengan 12 pasang. Seed tambahan tidak akan mengubah tafsiran,
   karena efeknya jauh di bawah ambang dan jauh di bawah derau model.
2. **Prioritas: stabilitas model tanpa adaptasi BN.** Ini masalah terbesar dan mengenai semua desain. Kandidat yang perlu
   dipraregistrasi sebagai eksperimen baru (bukan diterapkan ke hasil ini): normalisasi yang tidak bergantung statistik
   batch (GroupNorm/LayerNorm), rekalkulasi BN presisi di akhir training, ensembel lipatan, atau learning rate lebih rendah.
   Ukur dengan jumlah model TIDAK LAYAK dan sd antar model, memakai split E2-C (bebas kalimat) agar tidak ada kebocoran.
3. **Pertanyaan "emosi lepas dari isi" butuh data lain.** Pakai dataset dengan kalimat yang sama dalam beberapa emosi:
   CREMA-D (12 kalimat × 6 emosi) dan RAVDESS (2 kalimat) sudah ada di `backend/data/`. Bisa juga rekaman Indonesia baru
   dengan kalimat netral yang sama diucapkan dalam tiap emosi. INESCO secara desain tidak bisa menjawabnya.
4. **AdaBN untuk aplikasi** (jika ingin dikejar): uji kelayakan non-transduktif. Berapa ucapan pengguna yang dibutuhkan,
   dan apakah berlaku pada kelas tidak seimbang. E2-A `adabn_n20`/`adabn_ucapan` sudah menunjukkan ucapan tunggal gagal
   (0,44). Ini tetap riset; **produksi SER tidak diubah**.
5. Untuk publikasi atau juri: laporkan angka E2-C B_kalimat_baru + AdaBN (0,784) sebagai batas atas dalam kondisi akting
   INESCO, lengkap dengan catatan keterikatan isi–emosi, bukan angka LOSO lama.

## 9. Lokasi artefak

| berkas | isi |
|---|---|
| `hasil.csv` | 540 baris (3 seed × 30 model × lengan × evaluasi × epoch) |
| `metrik_per_penutur.csv`, `kelayakan_per_model.csv`, `perbandingan_protokol.csv`, `ringkasan.json` | ringkasan 13i untuk 3 seed |
| `prediksi_per_sampel.csv.gz`, `prob/prob_{seed}_{model}.npz` (90) | probabilitas per file per lengan |
| `confusion_matrix.png`, `ba_per_kondisi.png` | grafik 3 seed |
| `verifikasi_split.json`, `konfigurasi_run_d10343876b.json`, `provenans.json` (3 sesi) | verifikasi dan provenans |
| `tahap1_seed42/` + `sidik_tahap1_seed42.json` | salinan ringkasan seed 42 dan SHA-256 sebelum tahap 2 |
| `LAPORAN_E2C.md` | laporan tahap 1 (seed 42), tidak diubah |
| `model/model_{seed}_{model}.pt` (90) | checkpoint, hanya lokal (tidak di-commit) |
