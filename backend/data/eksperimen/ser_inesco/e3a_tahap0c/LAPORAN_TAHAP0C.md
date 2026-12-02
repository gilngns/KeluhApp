# Laporan E3-A tahap 0c: audit dan perbaikan estimator statistik BatchNorm

Inferensi saja, tanpa training. Konfigurasi, metode, dan kriteria dikunci di `konfigurasi.json` sebelum eksperimen
dijalankan dan tidak diubah setelah melihat hasil. Semua angka berasal dari INESCO (4 penutur, ucapan akting, 3 kelas)
dan **bukan akurasi pengguna nyata KeluhApp**.

## Ringkasan

- **Metode lama (`hitung_ulang_bn`) memang cacat**, tetapi besarnya dampak bergantung pada jumlah batch:
  - **1 batch (≤ 64 jendela):** hasilnya praktis sama dengan metode baru. Selisih rata BA 0,0000; ini berlaku untuk semua
    undian N = 3 dan 5, serta hampir semua undian N = 10.
  - **2–5 batch dengan urutan mengelompok per emosi:** metode lama merugikan, terutama recall *sad*.
- **Metode baru (`gabungan_berlapis`) tidak bergantung urutan:**
  - selisih probabilitas maksimum 1,8 × 10⁻⁷ dan BA identik di 192 uji (4 kondisi × 12 model × 4 varian urutan/ukuran batch);
  - pada 144 uji yang sama, metode lama bergeser sampai 0,75 probabilitas dan 0,106 BA.
- **Angka utama E2-C hampir tidak berubah:**

  | kondisi | lama | baru |
  |---|---|---|
  | snapshot_bn | 0,654 | 0,649 |
  | AdaBN ± 600 | 0,784 | 0,781 |
  | AdaBN ± 480 | 0,782 | 0,782 |

  Tidak ada yang memenuhi syarat "perubahan berarti". "AdaBN bertahan" tetap terpenuhi (Δ +0,130 → +0,132).
- **Yang berubah berarti adalah kalibrasi ± 20 ucapan:**
  - tahap 0b, N = 20 campuran: 0,733 → 0,767;
  - E2-A adabn_n20: 0,744 → 0,786 (konfirmasi 0,746 → 0,799), dengan TIDAK LAYAK 4/140 → 0/140 dan BA undian terendah
    0,408 → 0,587.

  Kurva N sekarang naik monoton. Penurunan di N = 20 terbukti artefak estimator.
- **Verdict studi asal tidak ada yang berubah:**
  - E2-A tetap "berhasil" (K1–K5 sama);
  - E2-C tetap "AdaBN bertahan";
  - 0b tetap tanpa N_minimum, dan verdict satu emosi identik 15/15;
  - E1-B tetap "gagal". K3-nya berbalik dari lolos ke gagal, tetapi verdictnya sudah "gagal".

  Yang berubah: dua sub-kriteria 0b di N = 20 dan satu kalimat keterbatasan di laporan E2-A (lihat §4).

## 1. Kesalahan dan keterbatasan metode lama

`hitung_ulang_bn` (notebook sel 37) dipakai di E1-B (swa), E2-A, E2-C, dan disalin persis di E3-A 0b. Caranya:
- reset buffer BN dan set `momentum = None`;
- hanya modul BN dalam mode train;
- jendela diproses berurutan menurut indeks df, dalam batch 64.

| | keterbatasan | akibat |
|---|---|---|
| K-a | `running_mean/var` = rata **berbobot sama** dari statistik per batch (faktor 1/`num_batches_tracked`) | batch terakhir yang kecil (mis. 6 jendela) berbobot sama dengan batch penuh 64 jendela |
| K-b | `running_var` = rata varians **di dalam** batch; varians **antar** batch hilang | urutan df mengelompok per penutur lalu per emosi (angry → happy → sad), jadi batch cenderung satu emosi dan varians antar emosi tidak terhitung |
| K-c | semua BN mode train saat kalibrasi; lapis 1–3 menormalkan dengan statistik batch itu sendiri | statistik lapis 2–4 diukur pada aktivasi yang berbeda dari saat evaluasi (evaluasi memakai running stats) |
| K-d | akibat K-a..K-c | hasil bergantung pada urutan dan ukuran batch |

Dari data, cacat ini hanya muncul bila ada **≥ 2 batch**. Dengan satu batch:
- statistik batch = statistik populasi, jadi K-a dan K-b tidak berlaku;
- K-c hanya menyisakan beda varians bias vs tak bias.

| N (tahap 0b, campuran + satu emosi) | rata jendela | porsi undian 1 batch | Δ BA baru − lama per undian (rata) |
|---|---|---|---|
| 3 | 10,6 | 100% | 0,0000 (maks \|Δ\| 0,009) |
| 5 | 17,7 | 100% | 0,0000 |
| 10 | 35,4 | 99,8% | 0,0001 (3 undian 2 batch: +0,047) |
| 20 | 71,0 | 37,7% | 1 batch: 0,0000 · **2 batch: +0,025** |
| 50 | 176,9 | 0% | +0,007 |

**Mekanisme yang paling sesuai dengan data** (diamati, bukan dibuktikan terpisah per komponen):
- Di N = 20 dengan 2 batch, ucapan *sad* berada di akhir urutan df, jadi sering mengisi batch kedua yang kecil.
- Karena K-a, batch kecil itu berbobot setengah. Karena K-b, perbedaan antara batch "angry/happy" dan batch "sad" tidak
  masuk ke varians.
- Akibatnya **recall sad** turun:

  | | lama | baru |
  |---|---|---|
  | 0b N = 20 campuran | 0,606 | 0,716 |
  | E2-A adabn_n20 | 0,611 | 0,748 |

  Recall angry dan happy hampir tidak berubah.

Untuk kalibrasi besar (± 480–600 ucapan, ± 1.500 jendela, puluhan batch), kesalahan per batch saling meredam. Ablasi
`gabungan_satu_lintasan` (perbaiki K-a dan K-b, biarkan K-c) di E2-C menunjukkan efek K-a dan K-b di sini ≤ 0,001.
Sisa selisih lama vs baru (−0,005 snapshot_bn) berasal dari K-c dan masih di bawah ambang berarti.

## 2. Metode baru: `gabungan_berlapis`

Prosedur, lapis demi lapis l = 1..4:
1. Semua BN dalam **mode eval**. BN sebelum l sudah memakai statistik gabungan dari langkah sebelumnya, sehingga lapis
   dalam diukur pada aktivasi yang dinormalkan **persis seperti saat evaluasi**. Ini memperbaiki K-c.
2. Masukan BN l (keluaran Conv2d blok l) dari **seluruh** jendela dijumlah per kanal dalam float64:
   - jumlah;
   - jumlah kuadrat;
   - cacah = jendela × F × T.
3. Statistik dihitung dan disalin ke `running_mean/var` BN l:
   - mean = jumlah / cacah;
   - var = (jumlah kuadrat / cacah − mean²) × cacah / (cacah − 1), tak bias seperti PyTorch.

Sifat:
- **Statistik populasi seluruh jendela**, termasuk varians antar batch/emosi/penutur. Ini memperbaiki K-a dan K-b.
- **Tidak bergantung urutan atau ukuran batch:** ukuran batch hanya menentukan memori, bukan hasil.
- Bobot model tidak disentuh (`cek_bobot` di setiap pemanggilan); yang berubah hanya buffer BN pada salinan model.

Kode: `kode/tahap0c.py`, fungsi `kalibrasi_baru` (metode baru), `kalibrasi_lama` (salinan persis `hitung_ulang_bn`) dan
`kalibrasi_lama(pooled=True)` (ablasi).

## 3. Integritas

| pemeriksaan | hasil |
|---|---|
| Reproduksi metode lama vs prob tersimpan (E2-C, E2-A, E1-B; 456 pembanding) | selisih maks **3,9 × 10⁻⁷** (batas 1 × 10⁻⁴) |
| Subset N kecil = tahap 0b | RNG diputar ulang; n_jendela, detik, komposisi cocok untuk seluruh 7.500 undian (dicek `assert`) |
| Uji urutan, metode baru (12 model g0 × 4 kondisi × {3 permutasi, batch 17}) | selisih prob maks **1,8 × 10⁻⁷**, selisih BA **0** di 192/192 uji → **tidak bergantung urutan** (kriteria ≤ 1 × 10⁻⁵) |
| Determinisme (42/B_fcim_g0 dijalankan ulang penuh ke folder scratch) | CSV, uji urutan, uji reproduksi, dan prob npz **identik bit per bit** |
| Folder e1b, e2a, e2c, e3a_tahap0, e3a_tahap0b | SHA-256 sama sebelum dan sesudah setiap bagian (`provenans.json`) |
| Waktu | E2-C 3 × ± 56 menit, E2-A 36 menit, E1-B 11 menit, CPU 4 thread |

## 4. Perbandingan hasil lama dan baru

Konvensi:
- BA dihitung per model, dirata per penutur, lalu dirata antarpenutur.
- TL = jumlah TIDAK LAYAK (aturan `nilai_kelayakan`).
- "Berarti" mengikuti `kriteria_perubahan`: |Δ rata| ≥ 0,02, atau |Δ| ≥ 0,05 pada satu penutur, atau TL berubah
  ≥ 3 (dari 60) / ≥ 2 (dari 20 atau 28).

### 4a. Uji ketergantungan urutan (metode lama)

12 model E2-C lipatan g0, urutan asli vs 3 permutasi acak:

| kondisi | BA rata (urutan asli) | rentang BA per model, rata / maks | selisih prob maks |
|---|---|---|---|
| snapshot_bn | 0,652 | 0,022 / 0,067 | 0,10 |
| AdaBN ± 600 | 0,772 | 0,012 / 0,025 | 0,08 |
| campuran N = 20 (undian 0) | 0,742 | 0,035 / **0,106** | **0,75** |
| campuran N = 50 (undian 0) | 0,759 | 0,029 / 0,052 | 0,36 |

Metode baru: rentang 0 di semua kondisi.

### 4b. E2-C (kalimat baru, 60 model)

| kondisi | estimator | fcim | fyat | mbaz | mdpa | rata | recall A/H/S | TL | berarti? |
|---|---|---|---|---|---|---|---|---|---|
| snapshot (EMA, tidak dihitung ulang) | – | 0,550 | 0,645 | 0,564 | 0,621 | 0,595 | .687/.545/.552 | 28 | – |
| snapshot_bn | lama | 0,493 | 0,738 | 0,594 | 0,791 | 0,654 | .807/.653/.502 | 13 | |
| | ablasi | 0,495 | 0,738 | 0,593 | 0,795 | 0,655 | .806/.655/.504 | 13 | |
| | **baru** | 0,491 | 0,733 | 0,578 | 0,794 | **0,649** | .813/.647/.488 | 12 | tidak (Δ −0,005, maks −0,016 mbaz) |
| AdaBN ± 600 | lama | 0,761 | 0,731 | 0,841 | 0,802 | 0,784 | .860/.763/.728 | 0 | |
| | ablasi | 0,762 | 0,731 | 0,840 | 0,803 | 0,784 | .860/.761/.729 | 0 | |
| | **baru** | 0,761 | 0,727 | 0,837 | 0,799 | **0,781** | .860/.749/.734 | 0 | tidak (Δ −0,002) |
| AdaBN ± 480 | lama | 0,760 | 0,728 | 0,837 | 0,802 | 0,782 | .859/.762/.725 | 0 | |
| | **baru** | 0,764 | 0,729 | 0,837 | 0,799 | **0,782** | .861/.752/.733 | 0 | tidak (Δ +0,000) |

- Kalimat terlihat juga serupa:
  - snapshot_bn 0,660 → 0,653, TL 12 → 14;
  - AdaBN 0,787 → 0,788.
- Δ hafalan (terlihat − baru) pada lengan BN tetap kecil dengan kedua estimator:
  - snapshot_bn +0,006 → +0,003;
  - AdaBN +0,004 → +0,006;
  - 0/12 pasang ≥ 0,05.
- Angka resmi E2-C (+0,0075) tidak tersentuh estimator.

![E2-C lama vs baru](e2c_lama_vs_baru.png)

### 4c. Tahap 0b diulang (subset ucapan identik, 7.500 undian)

Campuran, rata antarpenutur. snapshot_bn: lama 0,654, baru 0,649. AdaBN ± 480: lama 0,782, baru 0,782.

| N | ± detik | lama | **baru** | fcim | fyat | mbaz | mdpa | recall sad lama → baru | sd antar undian lama → baru |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 8 | 0,705 | 0,705 | 0,692 | 0,667 | 0,749 | 0,711 | 0,656 → 0,656 | 0,075 → 0,075 |
| 5 | 14 | 0,728 | 0,728 | 0,714 | 0,691 | 0,772 | 0,734 | 0,676 → 0,676 | 0,059 → 0,059 |
| 10 | 28 | 0,749 | 0,749 | 0,729 | 0,705 | 0,802 | 0,761 | 0,693 → 0,693 | 0,043 → 0,043 |
| 20 | 56 | 0,733 | **0,767** | 0,743 | 0,715 | 0,822 | 0,786 | **0,606 → 0,716** | 0,050 → **0,029** |
| 50 | 140 | 0,765 | **0,774** | 0,754 | 0,723 | 0,830 | 0,790 | 0,670 → 0,722 | 0,022 → 0,020 |

(Kolom per penutur = estimator baru.)

- N = 20: **berarti** (Δ +0,034; fcim +0,042, mdpa +0,041).
- N = 50: Δ +0,009, tidak berarti.
- N ≤ 10: identik.
- Kurva baru naik monoton dan mendekati AdaBN penuh mulai N = 20.

Satu emosi:
- Hampir identik. Perubahan terbesar angry N = 50: 0,635 → 0,647, TL 3,3% → 1,0%.
- Recall emosi yang dipakai kalibrasi tetap jatuh: angry-saja recall angry 0,35; sad-saja recall sad 0,32; happy-saja
  recall happy 0,41.
- Ini memang sifat AdaBN (statistik menyerap emosi kalibrasi), **bukan** artefak estimator.

![Tahap 0b lama vs baru](tahap0b_lama_vs_baru.png)

### 4d. E2-A (28 model snapshot E*, seluruh ucapan penutur test)

| lengan | kelompok | lama | **baru** | Δ per penutur (fcim/fyat/mbaz/mdpa) | TL | berarti? |
|---|---|---|---|---|---|---|
| snapshot_bn | pengembangan (20) | 0,679 | 0,671 | −.016/−.002/−.009/−.001 | 5 → 5 | tidak |
| | konfirmasi (8) | 0,691 | 0,683 | −.019/−.002/−.018/+.005 | 0 → 0 | tidak |
| AdaBN penutur | pengembangan | 0,798 | 0,799 | +.004/−.002/−.002/+.005 | 0 → 0 | tidak |
| | konfirmasi | 0,817 | 0,818 | +.005/.000/−.002/+.001 | 0 → 0 | tidak |
| **adabn_n20** | pengembangan | 0,744 | **0,786** | **+.077**/+.033/+.024/+.032 | 0,6 → 0 | **ya** |
| | konfirmasi | 0,746 | **0,799** | **+.082**/+.043/+.049/+.038 | 0,2 → 0 | **ya** |

Rincian adabn_n20 (140 undian, lama → baru):
- BA undian terendah 0,408 → **0,587**;
- TIDAK LAYAK 4 → **0**;
- sd antar undian per lipatan 0,054 → **0,025**;
- recall sad 0,611 → **0,748**.

### 4e. E1-B (20 checkpoint SWA)

| lengan | kelompok seed | lama | baru | Δ per penutur (fcim/fyat/mbaz/mdpa) | TL | berarti? |
|---|---|---|---|---|---|---|
| swa | lama (12) | 0,653 | 0,644 | −.017/−.004/−.013/−.003 | 4 → 4 | tidak |
| swa | baru (8) | 0,667 | 0,652 | −.036/−.004/−.013/−.007 | 2 → 3 | tidak |

Lengan snapshot E1-B memakai statistik EMA, jadi tidak terpengaruh. Lengan snapshot_bn E1-B berada di luar cakupan yang
dikunci dan tidak dihitung ulang.

## 5. Apakah kesimpulan penelitian sebelumnya berubah?

Verdict praregistrasi studi asal dihitung ulang dengan semua lengan BN memakai metode baru.

| studi | verdict lama | verdict dengan estimator baru | kriteria yang bergeser | **kesimpulan berubah?** |
|---|---|---|---|---|
| E2-A | berhasil (K1–K5 lolos) | **berhasil** (K1–K5 lolos) | tidak ada. Margin K3 fyat +0,0018 → +0,0019 (tetap tipis) | **tidak** |
| E2-C "AdaBN bertahan" | ya: Δ +0,130, fcim +0,268, mbaz +0,247 | **ya**: Δ +0,132, fcim +0,270, mbaz +0,259 | tidak ada | **tidak** |
| E2-C hafalan | tidak ada bukti hafalan berarti | sama (diukur pada snapshot EMA; lengan BN juga Δ ≤ +0,006) | – | **tidak** |
| E3-A 0b N_minimum | tidak ada | **tidak ada** | stabil (iii) gagal di semua N untuk kedua estimator. Contoh N = 50 baru: p10 fyat 0,679 < 0,683, p10 mdpa 0,732 < 0,744 | **tidak** |
| E3-A 0b per N | N = 20: stabil (ii) gagal, mendekati_penuh gagal | N = 20: **stabil (ii) lolos** (sd 0,029), **mendekati_penuh lolos** (0,767 ≥ 0,762) | 2 sub-kriteria di N = 20 | sub-kriteria berubah, verdict tidak |
| E3-A 0b satu emosi | angry & sad merusak di semua N; happy mengurangi manfaat (N3 setara) | **identik 15/15** | – | **tidak** |
| E1-B | gagal (K1 ✗, K2 ✗, K3 ✓, K4 ✓) | **gagal** (K1 ✗, K2 ✗, **K3 ✗**, K4 ✓) | K3: swa 0,653 ≥ 0,649 lolos tipis → 0,644 < 0,649 gagal | **tidak** (sudah gagal) |

Pernyataan di laporan lama yang perlu dikoreksi (file lama **tidak** diubah, sesuai batasan):
1. **`LAPORAN_E2A.md` §10 butir 1:**
   - Tertulis: "dengan 20 ucapan BA turun ke 0,744, std 0,054, BA undian terendah 0,408, 4/140 TIDAK LAYAK".
   - Dengan estimator yang benar: **0,786, sd 0,025, terendah 0,587, 0/140**. Pengembangan maupun konfirmasi berubah.
   - Kesimpulan "kalibrasi 20 ucapan jauh lebih buruk dari penuh" **melemah**: selisih ke penuh tinggal ± 0,013 (dulu
     0,054).
2. **`LAPORAN_TAHAP0B.md`:**
   - Tabel §3 N = 20 (0,733) dan N = 50 (0,765) terlalu rendah. Dugaan di §5 terkonfirmasi.
   - Kalimat "angka absolut E2-A/E2-C mungkin berubah" terjawab: untuk kalibrasi besar **tidak berubah berarti**.
3. **`LAPORAN_E2C_FINAL.md`:** tidak ada angka yang perlu dikoreksi.

Yang **tidak** berubah dan justru diperkuat:
- **Speaker shift tanpa data pengguna itu nyata, bukan artefak estimator.** snapshot_bn dengan estimator benar tetap
  0,649, fcim 0,491 dan mbaz 0,578.
- Kalibrasi satu emosi tetap merusak.
- Keputusan "AdaBN tidak diintegrasikan ke KeluhApp" tidak terpengaruh. Kalibrasi tetap butuh ± 20 ucapan dengan emosi
  **campuran**, yang tidak wajar untuk curhatan satu suasana hati.

## 6. Rekomendasi untuk E3-B

Semua butir di bawah belum dijalankan dan butuh persetujuan.

1. **Jadikan `gabungan_berlapis` estimator BN standar** untuk setiap hitung ulang BN berikutnya (snapshot_bn, AdaBN,
   SWA).
   - Kunci di konfigurasi E3-B.
   - `hitung_ulang_bn` lama hanya dipertahankan untuk uji reproduksi.
   - Notebook sel 37 sebaiknya diberi catatan atau diganti. Ini mengubah notebook, jadi perlu izin.
2. **Perbarui pembanding utama E3-B ke snapshot_bn estimator baru:**
   - E2-C kalimat baru 0,649 (fcim 0,491, fyat 0,733, mbaz 0,578, mdpa 0,794), TL 12/60;
   - E2-A pengembangan 0,671.

   Ambang K1–K5 di `AUDIT_E3_NORMALISASI.md` ditulis relatif ke 0,654 lama. Selisihnya kecil, tetapi angka acuannya
   sebaiknya diganti agar tidak tercampur estimator.
3. **Fokus E3-B tetap pada speaker shift tanpa data pengguna.** Masalah ini terbukti bukan artefak. Kandidat sesuai
   keputusan sebelumnya:
   - GN(4) ditunda;
   - AdaBN tidak dipakai di aplikasi.

   Yang paling relevan adalah intervensi saat training yang tidak butuh statistik per pengguna, misalnya:
   - normalisasi per ucapan yang lebih kuat pada input (mis. CMVN per pita, bukan hanya CMN);
   - augmentasi penutur (perturbasi panjang saluran suara / pitch).

   Ukur dengan desain B E2-C yang sama dan bandingkan dengan snapshot_bn estimator baru.
4. **Selalu laporkan snapshot (EMA) dan snapshot_bn (estimator baru)** sebagai dua pembanding. Selisihnya (0,595 vs 0,649,
   TL 28 vs 12) menunjukkan bahwa statistik BN akhir training sendiri sudah sumber ketidakstabilan.
5. **Uji urutan cukup jadi pemeriksaan rutin ringan** (1 model, 1 permutasi) di setiap studi yang menghitung ulang BN.
   Biayanya ± 2 menit.
6. **Bila suatu saat AdaBN dikaji ulang** (bukan untuk KeluhApp saat ini):
   - Angka yang benar adalah N = 20 campuran ≈ 0,767, sd 0,029.
   - Kriteria stabil (iii) tetap gagal karena fyat/mdpa: persentil 10 masih 0,01–0,05 di bawah batas.
   - Kalibrasi satu emosi tetap merusak.

## Berkas

| berkas | isi |
|---|---|
| `konfigurasi.json` | metode, cakupan, dan kriteria (dikunci sebelum run) |
| `kode/tahap0c.py` | seluruh kode (`--bagian e2c/e2a/e1b/gabung`) |
| `e2c_{42,7,2027}.csv` | 2.820 baris per seed: lama/ablasi/baru × semua kondisi, plus kurva N dengan estimator baru |
| `e2a.csv`, `e1b.csv` | 420 dan 60 baris |
| `e2c_reproduksi_*.csv`, `e2a_reproduksi.csv`, `e1b_reproduksi.csv` | uji reproduksi metode lama |
| `e2c_urutan_*.csv`, `ringkasan_urutan.csv` | uji ketergantungan urutan |
| `e2c_lama_vs_baru.csv`, `tahap0b_lama_vs_baru.csv`, `e2a_lama_vs_baru_per_penutur.csv`, `e1b_lama_vs_baru_per_penutur.csv` | tabel perbandingan |
| `ringkasan.json` | semua verdict lama vs baru |
| `prob/` | probabilitas per model (lama, ablasi, baru) |
| `e2c_lama_vs_baru.png`, `tahap0b_lama_vs_baru.png` | grafik |
| `provenans.json`, `log_*.txt` | sidik skrip/konfigurasi/folder dilindungi, versi pustaka, log run |
