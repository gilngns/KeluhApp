# Laporan akhir E3-B A1: CMVN per pita, 60 model (seed 42, 7, 2027)

Desain B E2-C, 20 epoch, estimator BN `gabungan_berlapis`. Kriteria dikunci di `konfigurasi.json` sebelum model A1
pertama dilatih dan **tidak diubah**.

Semua angka berasal dari INESCO: 4 penutur, ucapan akting, 3 kelas, dan penutur berimpit dengan kanal rekaman. Angka
ini **bukan akurasi pengguna nyata KeluhApp**.

## 1. Ringkasan eksekutif

- **Verdict praregistrasi: GAGAL.** K1, K2, K3, K4, dan P1 lolos. **K5 gagal**: sd BA antar 15 model fcim 0,0759,
  ambang < 0,07. Menurut aturan yang dikunci, "sebagian" hanya berlaku bila K2 atau K3 yang gagal; selain itu "gagal".
- **Efeknya nyata dan konsisten**, tetapi belum cukup stabil untuk lolos ambang sebaran. Dibanding baseline E2-C pada
  pasangan model yang identik (snapshot_bn, kalimat baru):

  | ukuran | baseline E2-C | A1 |
  |---|---|---|
  | BA | 0,649 | **0,695** |
  | macro-F1 | 0,620 | **0,680** |
  | TIDAK LAYAK | 12/60 | **4/60** |

  - Selisih berpasangan: **43 naik, 16 turun, 1 sama**. Δ +0,046 (CI 95% bootstrap klaster seed × penutur
    [0,022; 0,071]; uji tanda p = 0,0006).
  - Arah kenaikan sama di ketiga seed: +0,055, +0,040, +0,042.
- **Kenaikan terpusat pada dua penutur stereo** yang paling dirugikan baseline: fcim +0,102 dan mbaz +0,063.
  - fyat naik +0,027. mdpa turun sedikit (−0,009) tetapi tetap di atas ambang K4.
  - sd fcim turun dari 0,101 ke 0,076, tetapi belum di bawah 0,07.
- **Tidak ada tanda informasi emosi hilang:** AUC 0,913 → 0,922, dan recall ketiga kelas naik.

## 2. Integritas dan reproduksibilitas

| pemeriksaan | hasil |
|---|---|
| G1 (sebelum seed 42) | lulus: bobot epoch 10/20 identik bit per bit dengan checkpoint E2-C (2 model) |
| SHA-256 skrip | `bbfad1e9…` **sama** untuk run seed 42, 7, dan 2027, serta saat audit |
| konfigurasi | **satu** field diubah atas persetujuan pemilik sebelum seed 7: `tahap_2a.seed_diizinkan` [42] → [42, 7, 2027] (`persetujuan_seed_7_2027.json`, SHA `92ea48f0…` → `656a3748…`). Metode, kriteria, dan ambang tidak berubah |
| pengaman metodologis | SHA `9a276431…` tidak berubah |
| kelengkapan | 60/60 model, 240 baris, 60 checkpoint (epoch 10 dan 20), 60 prob npz. Tidak ada model gagal |
| waktu training | rata 77 / 73 / 72 dtk per model (seed 42 / 7 / 2027). Total per seed 31–33 menit |
| artefak seed 42 | berkas terlacak git sama dengan commit `6d88404`. Checkpoint dan prob seed 42 terakhir ditulis 21.50 (run seed 42); tidak ada yang tertimpa |
| folder lama (loso, diag_e1, e1b, e2a, e2c, e3a_tahap0/0b/0c, e3b_tahap1) | sidik SHA-256 **9/9 sama**: dicek skrip sebelum/sesudah setiap seed dan dihitung ulang independen oleh `verdict_60.py` |
| baseline | dibaca dari tahap 0c; cocok dengan konfigurasi (0,6493; TIDAK LAYAK 12) dan dicek otomatis |
| reproduksi | pipeline deterministik di mesin ini (G1 bit-identik). Menjalankan ulang skrip dengan seed yang sama menghasilkan bobot yang sama |
| git | tidak ada commit/push. Satu-satunya berkas terlacak yang berubah: `konfigurasi.json` (perubahan yang disetujui) |

Analisis gabungan memakai `kode/verdict_60.py` baru. Skrip ini hanya membaca, tanpa training, dan menolak menimpa
berkas. Ringkasan per seed 7 dan 2027 memakai `--bagian ringkas` yang sama dengan seed 42.

## 3. Hasil per seed (snapshot_bn, kalimat baru)

| seed | lengan | BA | fcim | fyat | mbaz | mdpa | macro-F1 | sd maks | TIDAK LAYAK |
|---|---|---|---|---|---|---|---|---|---|
| 42 | baseline | 0,629 | 0,434 | 0,723 | 0,582 | 0,776 | 0,590 | 0,089 | 5 |
| 42 | **A1** | **0,684** | 0,552 | 0,764 | 0,649 | 0,772 | 0,664 | 0,092 | 3 |
| 7 | baseline | 0,672 | 0,596 | 0,738 | 0,542 | 0,812 | 0,653 | 0,079 | 2 |
| 7 | **A1** | **0,712** | 0,670 | 0,763 | 0,618 | 0,796 | 0,703 | 0,049 | 0 |
| 2027 | baseline | 0,647 | 0,443 | 0,740 | 0,611 | 0,795 | 0,617 | 0,047 | 5 |
| 2027 | **A1** | **0,690** | 0,558 | 0,754 | 0,657 | 0,789 | 0,673 | 0,067 | 1 |

## 4. Baseline E2-C vs A1 (60 model, kalimat baru)

| kondisi | lengan | BA | macro-F1 | recall A / H / S | porsi A / H / S | AUC | TIDAK LAYAK |
|---|---|---|---|---|---|---|---|
| **snapshot_bn (verdict)** | baseline | 0,649 | 0,620 | .813 / .647 / .488 | .431 / .360 / .209 | 0,913 | 12 |
| | **A1** | **0,695** | **0,680** | **.829 / .688 / .568** | .401 / .356 / .243 | **0,922** | **4** |
| snapshot EMA (deskriptif) | baseline | 0,595 | 0,537 | .687 / .545 / .552 | .354 / .326 / .320 | 0,902 | 28 |
| | A1 | 0,611 | 0,562 | .643 / .549 / .641 | .316 / .314 / .370 | 0,903 | 21 |

- **Kalimat terlihat**, snapshot_bn: 0,653 → 0,701, TIDAK LAYAK 14 → 2.
- **BN EMA tetap tidak stabil** di kedua lengan: TL 28 → 21, sd per penutur sampai 0,147. Hitung ulang BN
  (snapshot_bn) tetap diperlukan.

## 5. Per penutur (snapshot_bn, rata 15 model)

| penutur | baseline | A1 | Δ berpasangan | ambang | status |
|---|---|---|---|---|---|
| fcim (F, stereo) | 0,491 | **0,593** | **+0,102** | K3 ≥ 0,5411 | lolos |
| mbaz (M, stereo) | 0,578 | **0,641** | **+0,063** | K3 ≥ 0,6284 | lolos (margin +0,013) |
| fyat (F, mono) | 0,733 | **0,760** | +0,027 | K4 ≥ 0,7035 | lolos |
| mdpa (M, mono) | 0,794 | 0,786 | −0,009 | K4 ≥ 0,7644 | lolos (margin +0,021) |
| **rata** | 0,649 | **0,695** | **+0,046** | K2 ≥ 0,6793 | lolos |

## 6. Recall, confusion, dan pola collapse

Confusion gabungan 15 model per penutur (snapshot_bn, kalimat baru; baris = label, recall):

| penutur | lengan | recall angry | recall happy | recall sad | kesalahan dominan |
|---|---|---|---|---|---|
| fcim | baseline | 0,984 | 0,359 | **0,131** | sad → angry (513/597), happy → angry (396/633) |
| fcim | A1 | 0,970 | 0,512 | **0,298** | sad → angry (419/597), happy → angry (283/633) |
| mbaz | baseline | 0,446 | 0,963 | **0,325** | sad → happy (403/597), angry → happy (301/570) |
| mbaz | A1 | 0,572 | 0,946 | **0,405** | sad → happy (355/597), angry → happy (230/570) |
| fyat | baseline → A1 | .846 → .805 | .638 → .641 | .717 → .834 | menyebar |
| mdpa | baseline → A1 | .977 → .968 | .629 → .654 | .777 → .735 | happy → sad |

- **Pola utama tetap sama dengan baseline (dan tahap 0):** fcim tertarik ke *angry*, mbaz tertarik ke *happy*.
- CMVN **mengurangi** tarikan itu (recall sad fcim 0,13 → 0,30; mbaz 0,33 → 0,41), tetapi **tidak menghapusnya**.
  Recall sad fcim masih 0,30.

Model TIDAK LAYAK (snapshot_bn):

| lengan | model |
|---|---|
| baseline (12) | fcim 10, semua dominasi *angry* 82–96%; mbaz 2, dominasi *happy* 86–87% (42/fcim_g1–g4, 42/mbaz_g0, 7/fcim_g1, 7/mbaz_g1, 2027/fcim_g0–g4) |
| A1 (4) | 42/fcim_g1 (82% angry), 42/fcim_g3 (84% angry, recall happy 0,05), 42/mbaz_g0 (81% happy), 2027/fcim_g3 (hanya BA 0,519 ≤ kontrol durasi; **tidak runtuh**) |

Model runtuh: baseline 12, **A1 3**.

## 7. Variasi antar-model

sd BA antar 15 model per penutur (snapshot_bn):

| penutur | baseline | A1 |
|---|---|---|
| fcim | 0,101 | **0,076** |
| fyat | 0,031 | 0,018 |
| mbaz | 0,069 | 0,066 |
| mdpa | 0,031 | 0,024 |

Sebaran turun di semua penutur, tetapi fcim masih di atas ambang:
- 15 model fcim A1 berkisar 0,458–0,729.
- Sebagian sebaran berasal dari **beda antar seed**: rata fcim seed 7 0,670 vs seed 42 0,552 dan seed 2027 0,558.
- sd di dalam seed 0,077 / 0,049 / 0,029 (42 / 7 / 2027).

## 8. Evaluasi K1–K5 dan P1 (kriteria terkunci)

| kriteria | syarat | nilai A1 (60 model) | hasil |
|---|---|---|---|
| K1 stabilitas | TIDAK LAYAK ≤ 6/60 | 4/60 | **lolos** |
| K2 BA rata | ≥ 0,6793 | 0,6952 | **lolos** |
| K3 penutur bergeser | fcim ≥ 0,5411 dan mbaz ≥ 0,6284 | 0,5933 / 0,6413 | **lolos** |
| K4 tidak merugikan | fyat ≥ 0,7035 dan mdpa ≥ 0,7644 | 0,7603 / 0,7858 | **lolos** |
| K5 sebaran | sd maks < 0,07 | **0,0759** (fcim) | **gagal** (lebih 0,006) |
| P1 hafalan | tidak "berarti" (d ≥ 0,05 dan tanda sama ≥ 10/12) | d rata +0,006; 9/12 positif; 12/12 pasang \|d\| < 0,02; 0 pasang ≥ 0,05 | **lolos** |

P1 memakai konvensi E2-C: BA gabungan prediksi 5 lipatan per (seed, penutur). Konvensi rata per model menghasilkan
+0,006 juga.

## 9. Verdict akhir

**GAGAL.**

Aturan praregistrasi:
- berhasil = K1–K5 + P1;
- sebagian = K1 dan K4 lolos, tetapi K2 atau K3 gagal;
- gagal = selain itu;
- tidak sah = P1 gagal.

A1 lolos K1–K4 dan P1, tetapi gagal K5. Karena kegagalannya bukan pada K2/K3, verdict yang berlaku adalah **gagal**.

Tafsiran (tidak mengubah verdict):
- A1 **tidak** gagal karena tidak berefek. A1 gagal pada syarat stabilitas antar model untuk fcim, yang dipasang
  ketat sejak awal: 0,07, sementara baseline 0,101.
- Peningkatan rata-rata, pengurangan model runtuh (12 → 3), dan perbaikan di penutur stereo bersifat konsisten dan
  signifikan pada pasangan yang identik.
- Klaim yang sah: *"CMVN per pita meningkatkan BA dan mengurangi model tidak layak secara konsisten pada INESCO, tetapi
  tidak memenuhi kriteria sebaran K5 yang dipraregistrasi."*
- Klaim yang **tidak** sah: "A1 berhasil" atau "A1 membuat model tahan perbedaan penutur".

## 10. Keterbatasan INESCO

1. **4 penutur saja**, ucapan akting, kalimat pendek, 3 kelas tanpa netral. Tidak mewakili curhatan nyata 30–45 detik.
2. **Penutur ≡ kanal rekaman** (fcim/mbaz stereo, fyat/mdpa mono). Kenaikan terbesar di dua penutur stereo bisa
   berasal dari ketahanan terhadap rantai rekaman, bukan fisiologi penutur. Dua sumber ini tidak bisa dipisahkan di
   data ini.
3. **Isi kalimat terikat emosi** (teks saja 0,633). P1 hanya pengaman sebagian.
4. **3 seed.** sd antar seed besar (fcim seed 7 vs 42/2027 ± 0,11), jadi estimasi sebaran sendiri tidak presisi.
5. Hasil berlaku untuk SERKecil pada log-mel, **bukan** SER produksi (MLP sklearn pada MFCC). Tidak ada yang
   diintegrasikan ke aplikasi.

## Berkas baru (folder `e3b_a1/`)

| berkas | isi |
|---|---|
| `persetujuan_seed_7_2027.json` | catatan perubahan satu field konfigurasi + pemeriksaan pra-training |
| `hasil_a1_7.csv`, `hasil_a1_2027.csv`, `a1_7.json`, `a1_2027.json` | metrik dan provenans run |
| `model/*_7_*`, `model/*_2027_*`, `prob/*_7_*`, `prob/*_2027_*` | 40 checkpoint + 40 prob |
| `ringkasan_{7,2027}.*`, `perbandingan_{7,2027}.csv`, `berpasangan_{7,2027}.csv`, `a1_vs_baseline_{7,2027}.png` | ringkasan per seed |
| `kode/verdict_60.py` | analisis gabungan (baca saja) |
| `verdict_60.json`, `ringkasan_60.csv`, `per_seed_60.csv`, `berpasangan_60.csv`, `hafalan_60.csv`, `tidak_layak_60.csv`, `confusion_60.csv`, `a1_vs_baseline_60.png` | hasil gabungan dan verdict |
