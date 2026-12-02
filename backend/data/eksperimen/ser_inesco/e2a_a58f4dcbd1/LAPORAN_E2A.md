# Laporan final E2-A — AdaBN per penutur (SER INESCO)

Folder: `backend/data/eksperimen/ser_inesco/e2a_a58f4dcbd1/` · sidik kode E2-A `9c82be4d1c` · sidik LOSO
`loso_209850ca5e` · kode E1-B `196c3ba888` · notebook `backend/notebooks/ser_training_inesco.ipynb` bagian 13f–13g.

Sumber semua angka di bawah: `hasil.csv` (336 baris), `ringkasan.json`, `provenans.json`, `verifikasi_protokol.json`,
dan output sel 13f/13g di notebook. Tidak ada angka yang dihitung di luar artefak ini.

## 1. Status eksperimen

**Selesai lengkap**: 28/28 lipatan (20 pengembangan: seed 42, 7, 2027, 11, 2026; 8 konfirmasi: seed 314, 2718), tanpa
error. Run: 2 Des 2026 07.48.57 – 10.11.54 WIB (sesi kedua di `provenans.json`; sesi pertama 07.45 dihentikan sebelum
lipatan apa pun selesai dan tidak meninggalkan hasil).

Pemeriksaan protokol (semua lulus):

| pemeriksaan | hasil |
|---|---|
| probabilitas `snapshot` vs E1-B (20 lipatan pengembangan) | selisih maks 0,0 (toleransi 1e-9) |
| probabilitas `snapshot_bn` vs E1-B (20 lipatan) | selisih maks 0,0 |
| `snapshot` vs E1-A epoch E* (5 lipatan yang punya prob E1-A) | selisih maks 0,0 |
| `pilih_e_star` ulang pada seed 42 / fcim | E* 20 = 20, puncak val dalam identik |
| SHA-256 artefak LOSO, E1-A, E1-B sebelum vs sesudah run | sama (`rujukan_utuh: true`); dicek ulang sesudahnya, tetap sama |
| sidik kode di semua baris | satu nilai, `9c82be4d1c` |
| E* lipatan pengembangan | diambil dari `e1b_a572ce1adc/hasil.csv` |
| E* lipatan konfirmasi | dihitung lewat LOSO bersarang penuh (tidak melihat test) |

Kebocoran: bobot final terbentuk sebelum audio test dibaca; statistik AdaBN hanya dari log-mel penutur test; label test
hanya dipakai menghitung metrik dan menyusun subset `adabn_timpang`. Tidak ada pemilihan model/parameter dari label test.

## 2. File yang berubah

- `backend/notebooks/ser_training_inesco.ipynb`: flag `E2A_*` di sel konfigurasi (dikecualikan dari sidik LOSO),
  `E1B_JALANKAN` kembali False, sel 13f (run) dan 13g (ringkasan/verdict) baru, output run. `E2A_JALANKAN` dikembalikan
  ke False sesudah run (13f/13g kini hanya membaca `hasil.csv`).
- Folder baru `e2a_a58f4dcbd1/` (artefak di bawah).
- Tidak ada perubahan pada pipeline produksi SER, TTS, folder E, konfigurasi suara, API, database, atau UI.
  Artefak E1, E1-A, E1-B tidak disentuh.

Artefak: `konfigurasi.json`, `provenans.json`, `verifikasi_protokol.json`, `hasil.csv`, `prob_<seed>_<test>.npz` (28),
`ringkasan.json`, `metrik_per_penutur.csv`, `kelayakan_per_lipatan.csv`, `perbandingan_e1_e1a_e1b.csv`,
`confusion_per_lengan.png`, `ba_per_lengan.png`, laporan ini. Bobot `model_snapshot_*.pt` disimpan lokal, tidak di-commit.

## 3. Waktu dan sumber daya (CPU)

| tahap | waktu |
|---|---|
| verifikasi protokol (`pilih_e_star` 42/fcim) | 7,7 mnt |
| 20 lipatan pengembangan | 50,9 mnt (1,9–3,1 mnt/lipatan) |
| 8 lipatan konfirmasi (LOSO bersarang) | 84,3 mnt (8,5–11,7 mnt/lipatan) |
| total | ± 2 jam 23 mnt |

RAM puncak tidak tercatat (run lewat VS Code, tanpa pengukur memori).

## 4. Hasil per lengan

BA = balanced accuracy, rata antarpenutur. TL = jumlah lipatan berstatus TIDAK LAYAK. Lengan sekunder dirata-rata per
lipatan atas undian dulu (TL-nya karena itu bisa pecahan).

| lengan | BA pengembangan | TL (dari 20) | std antar-seed maks | AUC makro | BA konfirmasi | TL (dari 8) |
|---|---|---|---|---|---|---|
| snapshot | 0,647 | 9 | 0,127 | 0,917 | 0,683 | 2 |
| snapshot_bn | 0,679 | 5 | 0,109 | 0,926 | 0,691 | 0 |
| **adabn_penutur** | **0,798** | **0** | **0,036** | 0,933 | **0,817** | **0** |
| adabn_n20 (5 undian) | 0,744 | 0,6 | 0,063 | 0,928 | 0,746 | 0,2 |
| adabn_timpang (3 arah) | 0,776 | 0 | 0,041 | 0,931 | 0,797 | 0 |
| adabn_ucapan | 0,442 | 16 | 0,089 | 0,724 | 0,521 | 5 |

Kontrol "durasi saja" per penutur: fcim 0,520, fyat 0,511, mbaz 0,463, mdpa 0,507.

AUC hampir tidak berubah (0,926 → 0,933): peringkat sudah baik sebelumnya; yang diperbaiki AdaBN adalah letak batas
keputusan. Ini sesuai temuan audit E2.

## 5. Perbandingan per penutur (adabn_penutur vs snapshot_bn)

| penutur | BA snapshot_bn → adabn (pengembangan) | Δ pengembangan | Δ konfirmasi |
|---|---|---|---|
| fcim | 0,554 → 0,778 | **+0,224** | +0,226 |
| fyat | 0,749 → 0,731 | −0,018 | −0,015 |
| mbaz | 0,590 → 0,849 | **+0,259** | +0,256 |
| mdpa | 0,822 → 0,835 | +0,013 | +0,035 |

Porsi prediksi dan recall (rata semua seed):

| penutur | lengan | porsi angry/happy/sad | recall angry/happy/sad |
|---|---|---|---|
| fcim | snapshot_bn | 0,74 / 0,22 / 0,03 | 0,98 / 0,60 / 0,09 |
| fcim | adabn_penutur | 0,24 / 0,47 / 0,30 | 0,61 / 0,95 / 0,79 |
| mbaz | snapshot_bn | 0,16 / 0,72 / 0,12 | 0,49 / 0,97 / 0,33 |
| mbaz | adabn_penutur | 0,34 / 0,33 / 0,33 | 0,94 / 0,78 / 0,85 |
| fyat | snapshot_bn | 0,35 / 0,29 / 0,36 | 0,83 / 0,63 / 0,80 |
| fyat | adabn_penutur | 0,43 / 0,29 / 0,28 | 0,92 / 0,61 / 0,68 |
| mdpa | snapshot_bn | 0,37 / 0,24 / 0,40 | 0,98 / 0,60 / 0,88 |
| mdpa | adabn_penutur | 0,36 / 0,35 / 0,29 | 0,98 / 0,80 / 0,73 |

Per lipatan: adabn_penutur > snapshot_bn pada 13/20 lipatan pengembangan dan 6/8 konfirmasi. Semua lipatan yang kalah
adalah fyat atau mdpa; selisih terburuk −0,039 (2027/fyat). Status adabn_penutur di semua 28 lipatan: ADA SINYAL (terbatas).
Tabel lengkap per lipatan: `perbandingan_e1_e1a_e1b.csv`; per penutur: `metrik_per_penutur.csv`.

## 6. Evaluasi kriteria (ditetapkan sebelum run, tidak diubah)

| kriteria | syarat | hasil | lulus |
|---|---|---|---|
| K1 | TL adabn_penutur (20 lipatan pengembangan) ≤ 2 | 0 | ✔ |
| K2 | BA ≥ snapshot_bn + 0,03 **dan** fcim, mbaz ≥ 0,65 | +0,120; fcim 0,778, mbaz 0,849 | ✔ |
| K3 | fyat, mdpa ≥ snapshot_bn − 0,02 | fyat 0,7307 vs batas 0,7289 (**margin 0,002**); mdpa 0,835 vs 0,802 | ✔ |
| K4 | konfirmasi: TL ≤ snapshot_bn **dan** BA ≥ snapshot_bn | TL 0 ≤ 0; 0,817 ≥ 0,691 | ✔ |
| K5 | std BA antar-seed maks per penutur (pengembangan) < 0,05 | 0,036 | ✔ |

## 7. Verdict

**BERHASIL** (K1–K5 terpenuhi). Catatan: K3 lulus dengan margin sangat tipis pada fyat.

## 8. Apakah hipotesis speaker shift didukung?

**Didukung.** Prediksi dari audit E2 adalah: fcim dan mbaz bergeser di statistik aktivasi lapis dalam (fcim bias ke
*angry*, mbaz ke *happy*), sedangkan fyat dan mdpa berada dalam rentang penutur latih. Hasil E2-A cocok di semua titik:

- perbaikan besar hanya pada fcim (+0,22) dan mbaz (+0,26); fyat dan mdpa praktis tidak berubah;
- bias yang hilang tepat searah prediksi (porsi *angry* fcim 0,74 → 0,24; porsi *happy* mbaz 0,72 → 0,33);
- terulang pada seed konfirmasi yang belum pernah dilihat;
- AUC nyaris tetap, jadi masalahnya pergeseran (offset), bukan peringkat.

**Yang tidak dibuktikan:** penyebab pergeseran (karakter suara, kanal mono/stereo, gaya baca, atau kombinasinya). E2-A
hanya menunjukkan bahwa pergeseran itu bisa dihapus lewat statistik BN penutur.

## 9. Apakah adabn_ucapan menjanjikan?

**Tidak.** BA 0,442 (pengembangan) / 0,521 (konfirmasi), di bawah kontrol durasi; TL 16/20; 70% prediksi jatuh ke
*happy*; AUC turun ke 0,72–0,77. Statistik BN dari satu ucapan ikut menormalkan variasi yang justru membawa sinyal emosi.
Lengan ini tidak layak untuk aplikasi.

## 10. Keterbatasan dan rekomendasi

Keterbatasan:

1. **Transduktif.** adabn_penutur memakai semua ± 600 ucapan penutur test dengan kelas seimbang. Dengan 20 ucapan
   (adabn_n20) BA turun ke 0,744 (masih +0,065 di atas snapshot_bn), rata std antar undian per lipatan 0,054, BA undian
   terendah 0,408, 4/140 undian TIDAK LAYAK.
2. **Sensitif komposisi emosi.** adabn_timpang per arah dominan: angry 0,794, happy 0,803, sad 0,749. Saat sad dominan,
   porsi prediksi sad turun ke 0,21: AdaBN cenderung menormalkan kelas dominan.
3. **Belum bisa ke produksi.** Aplikasi tidak menyimpan riwayat lintas sesi; statistik per penutur berarti menyimpan
   data per pengguna, yang mengubah kebijakan privasi. Rekaman curhat 30–45 dtk satu emosi mirip kasus adabn_ucapan.
4. **4 penutur saja**, dan isi kalimat sama di semua penutur serta terikat emosi: angka bisa terlalu optimistis.
5. **Biaya kecil di penutur yang sudah baik**: fyat −0,018 (K3 nyaris gagal).

Rekomendasi (belum dijalankan, butuh persetujuan):

- Kurva jumlah ucapan minimum (mis. 5, 10, 20, 50) dan komposisi emosi untuk statistik AdaBN.
- Menutup speaker shift saat training (bukan inferensi) agar tidak butuh riwayat pengguna, mis. normalisasi per penutur
  di data latih atau augmentasi yang meniru pergeseran fcim/mbaz.
- Produksi SER tetap tidak diubah sampai ada varian yang bekerja tanpa riwayat lintas sesi.
