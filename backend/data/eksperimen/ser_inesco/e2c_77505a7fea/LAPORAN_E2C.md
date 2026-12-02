# Laporan E2-C tahap 1 (seed 42) — kebocoran isi kalimat pada SER INESCO

Folder `backend/data/eksperimen/ser_inesco/e2c_77505a7fea/` · sidik kode run `d10343876b` · notebook
`backend/notebooks/ser_training_inesco.ipynb` bagian 13h–13i · audit dan rancangan: `AUDIT_E2C.md`.

**Status: tahap 1 saja (seed 42, sesuai persetujuan).** Seed 7 dan 2027 belum dijalankan, jadi tafsiran praregistrasi
yang butuh 12 pasang (Δ hafalan "berarti") belum bisa dinilai penuh. Semua angka di bawah dari `hasil.csv`,
`metrik_per_penutur.csv`, `ringkasan.json`, `perbandingan_protokol.csv`, dan output sel 13h/13i.

## 1. Integritas run

| pemeriksaan | hasil |
|---|---|
| waktu | 2 Des 2026 11.00.19 – 11.52.30 (52 mnt, CPU); model B ± 1,7 mnt, A/acak ± 1,9 mnt |
| model | 30/30 (20 B, 5 A, 5 acak), 180 baris `hasil.csv`, 30 `prob/*.npz`, 30 checkpoint `model/*.pt` |
| split | `manifest_split.csv` sidik isi `7ed66e1ff60adcec` cocok; dicek ulang untuk 30 model sebelum training (`verifikasi_split.json`): tidak ada file, kelompok kalimat, atau nomor kalimat test di latih (B kalimat_baru, A); tidak ada penutur test di latih (B); ≥ 37 file per kelas per sel |
| praregistrasi | epoch 20, epoch catat [10, 20], seed ⊂ [42, 7, 2027], K = 5, split: dicocokkan otomatis dengan `konfigurasi.json` sebelum training |
| konfigurasi training | 28 nilai `config.json` LOSO (36 kunci minus flag mode, penutur split tetap, thread, path) `loso_209850ca5e` sama persis; SHA-256 `manifest.csv` sama; fungsi training lama tidak diubah (sidik E1-B `196c3ba888`) |
| artefak lama | SHA-256 LOSO, E1-A, E1-B, E2-A **dan** berkas audit E2-C sama sebelum & sesudah (`provenans.json`: `rujukan_utuh`, `berkas_audit_utuh` = true) |
| pemakaian test | tidak ada validasi, early stopping, atau seleksi; bobot terbentuk sebelum audio test dibaca; label dibaca setelah semua probabilitas dihitung; tiap evaluasi dicek tidak mengubah bobot, BN, atau RNG |
| git | commit `3adfc92` + perubahan notebook E2-C belum di-commit saat run (`dirty = true`, dicatat) |

**AdaBN (statistik BatchNorm).** Bobot epoch 20 tidak berubah. Statistik BN dihitung ulang dari **log-mel seluruh
ucapan penutur test s** (± 600 file: kalimat baru + kalimat terlihat), tanpa label emosi, tanpa augmentasi; normalisasi
input tetap dari data latih. `snapshot_bn`: statistik BN dihitung ulang dari file latih model itu.

## 2. Hasil utama: B_kalimat_baru vs B_kalimat_terlihat (model yang sama)

Prediksi lima model per penutur digabung (tiap file dinilai 1× sebagai kalimat baru, 4× sebagai kalimat terlihat).

| penutur | B_kalimat_baru | B_kalimat_terlihat | Δ hafalan (e20) | Δ hafalan (e10) |
|---|---|---|---|---|
| fcim | 0,503 | 0,504 | +0,001 | +0,019 |
| fyat | 0,675 | 0,685 | +0,010 | +0,004 |
| mbaz | 0,532 | 0,549 | +0,017 | +0,030 |
| mdpa | 0,592 | 0,606 | +0,014 | +0,003 |
| **rata** | **0,575** | **0,586** | **+0,011** | +0,014 |

- Δ hafalan positif di 4/4 penutur, tetapi kecil: rata +0,011 < 0,02 → tafsiran praregistrasi **"tidak ada bukti hafalan
  berarti"** (untuk seed 42). Per model (20 pasang, file test berbeda): rata +0,011, positif 14/20.
- Δ tidak membesar dari epoch 10 ke 20 (+0,014 → +0,011): tidak tampak pola hafalan yang tumbuh seiring training.
- Macro-F1 0,548 / 0,561; AUC makro (rata per penutur) 0,837 / 0,843.

## 3. Kontrol dan baseline

| kondisi | penutur | kalimat | BA rata | macro-F1 | AUC |
|---|---|---|---|---|---|
| acak per file | terlihat | terlihat (99,8%) | 0,819 | 0,815 | 0,944 |
| A | terlihat | **baru** | **0,839** | 0,839 | 0,952 |
| B_kalimat_terlihat | baru | terlihat | 0,586 | 0,561 | 0,843 |
| B_kalimat_baru | baru | **baru** | 0,575 | 0,548 | 0,837 |
| teks saja (TF-IDF n-gram huruf, tanpa audio) | – | baru | 0,633 | 0,632 | – |
| durasi saja (log-durasi) | – | – | 0,50 (semua kondisi) | – | – |
| acak | | | 0,333 | | |

- **A (kalimat baru, penutur terlihat) ≥ acak (kalimat terlihat):** saat penuturnya dikenal, kalimat baru pun tidak
  menurunkan performa. Ini konsisten dengan Δ hafalan kecil di desain B.
- **Penutur jauh lebih menentukan daripada kalimat:** A − B_kalimat_baru = +0,26. Catatan: tidak setara ukuran (A ± 1.918
  file latih, B ± 1.440), jadi angka ini indikasi, bukan ukuran bersih efek penutur.
- B_kalimat_baru (0,575) **di bawah** baseline teks saja (0,633) dan di atas durasi saja (0,50).
- **Pemakaian isi (uji praregistrasi):** pada B_kalimat_baru, prediksi CNN sama dengan prediksi model teks-saja pada 46,3%
  file vs 44,6% bila prediksi teks diacak di dalam kelas yang sama (selisih +0,018, p = 0,020, 10.000 permutasi). Ada
  indikasi **kecil tetapi nyata** bahwa CNN ikut memakai isi bunyi kalimat, bahkan untuk kalimat yang belum pernah didengar.

## 4. AdaBN pada kalimat baru

| penutur | snapshot (e20) | snapshot_bn | adabn_penutur | Δ adabn − snapshot_bn |
|---|---|---|---|---|
| fcim | 0,503 | 0,448 | **0,767** | +0,319 |
| fyat | 0,675 | 0,737 | 0,735 | −0,003 |
| mbaz | 0,532 | 0,604 | **0,837** | +0,233 |
| mdpa | 0,592 | 0,776 | 0,799 | +0,023 |
| **rata** | 0,575 | 0,641 | **0,785** | **+0,143** |

Kriteria praregistrasi (≥ +0,03 rata **dan** fcim, mbaz naik): **terpenuhi**. Polanya sama dengan E2-A (+0,12; naik besar
di fcim dan mbaz, datar di fyat/mdpa), dan BA adabn di kalimat baru (0,785) hampir sama dengan E2-A seed 42 (0,793).
Recall adabn: angry 0,87, happy 0,75, sad 0,73; AUC 0,917.

## 5. Per kelas (rata antarpenutur)

| kondisi | recall angry | recall happy | recall sad | porsi a/h/s |
|---|---|---|---|---|
| B_kalimat_baru | 0,634 | 0,578 | 0,514 | 0,32 / 0,39 / 0,29 |
| B_kalimat_terlihat | 0,654 | 0,583 | 0,522 | 0,32 / 0,38 / 0,29 |
| B_snapshot_bn (baru) | 0,807 | 0,611 | 0,506 | 0,44 / 0,34 / 0,23 |
| B_adabn (baru) | 0,868 | 0,753 | 0,732 | 0,36 / 0,34 / 0,29 |
| A | 0,833 | 0,843 | 0,840 | 0,30 / 0,36 / 0,34 |
| acak per file | 0,757 | 0,752 | 0,946 | 0,27 / 0,32 / 0,41 |

## 6. Model collapse dan sel TIDAK LAYAK

Gabungan per penutur (aturan `nilai_kelayakan` yang sama): hanya **fcim** TIDAK LAYAK di B_kalimat_baru (recall sad 9%,
tidak lebih baik dari durasi 52,1%), B_kalimat_terlihat, keduanya di epoch 10 (92% prediksi angry), dan snapshot_bn
(85% prediksi angry). AdaBN, A, dan acak: semua penutur ADA SINYAL (terbatas).

Per model (sel ± 120 file, berisik):

| lengan / evaluasi | TIDAK LAYAK | BA min – median |
|---|---|---|
| B snapshot e20, kalimat baru | **12/20** | 0,369 – 0,621 |
| B snapshot e20, kalimat terlihat | 12/20 | 0,375 – 0,642 |
| B snapshot_bn, kalimat baru | 6/20 | 0,398 – 0,715 |
| B adabn_penutur, kalimat baru | **0/20** | 0,686 – 0,787 |
| A e20 / acak e20 | 0/5 / 0/5 | 0,745 / 0,708 (min) |

Alasan TIDAK LAYAK B e20: runtuh ke satu kelas (happy 5×, angry 2×), recall satu kelas < 10%, kalah dari durasi.
Sebaran BA antar 5 model satu penutur besar (std 0,07–0,15; mis. mbaz 0,376–0,710): **ketidakstabilan model (bias
statistik BN EMA, temuan E1-A/E1-B) jauh lebih besar daripada efek kebocoran kalimat.**

## 7. Perbandingan dengan E1, E1-A, E1-B, E2-A (seed 42) — PROTOKOL BERBEDA

| penutur | E1 LOSO | E1-A (epoch E*) | E1-B snapshot_bn | E1-B SWA | E2-A adabn | E2-C B terlihat | E2-C B baru | E2-C B adabn baru |
|---|---|---|---|---|---|---|---|---|
| fcim | 0,631 | – | 0,614 | 0,541 | 0,766 | 0,504 | 0,503 | 0,767 |
| fyat | 0,715 | – | 0,712 | 0,737 | 0,705 | 0,685 | 0,675 | 0,735 |
| mbaz | 0,717 | 0,717 | 0,721 | 0,590 | 0,873 | 0,549 | 0,532 | 0,837 |
| mdpa | 0,810 | – | 0,833 | 0,835 | 0,827 | 0,606 | 0,592 | 0,799 |
| rata | 0,718 | | 0,720 | 0,676 | 0,793 | 0,586 | 0,575 | 0,785 |

Protokol LOSO lama: 1 model per penutur, 3 penutur × semua kalimat, E* dipilih dari validasi dalam. E2-C B: 5 model per
penutur, 3 penutur × 80% kalimat, epoch tetap 20, prediksi digabung. **Angka-angka ini tidak setara.** Yang bisa
dikatakan: B_kalimat_terlihat jauh di bawah LOSO (−0,13) padahal sama-sama berisi kalimat terlihat, jadi penurunan itu
**bukan** karena kebocoran kalimat (yang diukur langsung dan kecil), melainkan karena perbedaan protokol ditambah
ketidakstabilan model (bagian 6). Untuk AdaBN, angkanya sebanding: E2-A 0,793 vs E2-C kalimat baru 0,785.

## 8. Kesimpulan yang didukung data (seed 42)

1. **Nomor kalimat terikat sempurna pada label** dan LOSO lama memang berisiko bocor (audit, `AUDIT_E2C.md`).
2. **Besar kebocoran hafalan kalimat kecil**: Δ +0,011 (4/4 positif), A ≥ acak. Model tidak tampak menghafal kalimat
   tertentu. Belum final sampai 3 seed.
3. **Ada indikasi kecil pemakaian isi bunyi** (kesesuaian berlebih +0,018, p = 0,02). Karena isi dan emosi tetap terikat di
   tingkat kelas (teks saja 0,633 di kalimat baru), **INESCO tidak bisa membuktikan pengenalan emosi lepas dari isi.**
   Semua angka adalah batas atas.
4. **Hasil E2-A tetap bisa ditafsirkan**: kenaikan AdaBN bertahan pada kalimat yang belum pernah didengar (+0,143; fcim
   dan mbaz naik besar), jadi mekanisme speaker shift E2-A bukan artefak kebocoran kalimat. Keterbatasan E2-A lainnya
   (transduktif, butuh banyak ucapan penutur yang sama) tetap berlaku.
5. **Masalah dominan tetap ketidakstabilan model tanpa adaptasi BN** (12/20 model B TIDAK LAYAK), bukan kebocoran.
6. Yang **tidak** didukung: klaim bahwa model mengenali emosi dari ekspresi suara secara umum, atau bahwa performa ini
   berlaku untuk curhatan spontan EchoMirror.

## 9. Keterbatasan

- Satu seed; variasi antar model besar (std 0,07–0,15 per penutur), jadi Δ ± 0,01 bisa berubah tanda di seed lain.
- Perbandingan antar desain (A vs B, E2-C vs LOSO) tidak setara ukuran latih dan pemilihan epoch.
- 4 penutur, ucapan akting, 3 kelas; isi kalimat dan emosi terikat di tingkat kelas.
- AdaBN transduktif (seluruh ± 600 ucapan penutur test, kelas seimbang); tidak bisa dipakai di aplikasi tanpa riwayat.
- RAM puncak tidak tercatat (run lewat VS Code).

## 10. Rekomendasi seed 7 dan 2027

**Layak dijalankan** (± 52 mnt per seed, ± 1¾ jam total), tanpa perubahan apa pun: (a) tafsiran praregistrasi Δ hafalan
butuh 12 pasang; (b) Δ seed 42 (+0,011) jauh lebih kecil dari variasi antar model, jadi satu seed belum cukup; (c) uji
pemakaian isi p = 0,02 perlu dikonfirmasi; (d) Δ AdaBN perlu dicek konsistensinya. Cukup ubah `E2C_SEED = [7, 2027]`
lalu Run All; model seed 42 dilewati otomatis (hasil.csv lanjut, bukan ditimpa). Sesudah itu, untuk pertanyaan "emosi
lepas dari isi", gunakan data dengan kalimat sama dalam beberapa emosi (CREMA-D, RAVDESS, atau rekaman Indonesia baru).
