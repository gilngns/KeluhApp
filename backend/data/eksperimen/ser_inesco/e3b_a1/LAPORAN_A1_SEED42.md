# Audit E3-B A1 (CMVN per pita), seed 42

Audit saja, tanpa training tambahan. Satu-satunya yang dijalankan adalah `--bagian ringkas --seed 42` (membaca
artefak, menulis tabel dan grafik). Kode, konfigurasi, dan kriteria tidak diubah.

Angka berasal dari INESCO (4 penutur, ucapan akting) dan **bukan akurasi pengguna nyata**. Seed 42 = 20 dari 60
model. **Verdict praregistrasi K1–K5 + P1 baru sah setelah 3 seed**; yang di bawah adalah indikasi.

## Keputusan: **A. A1 layak dilanjutkan ke seed 7 dan 2027**

Dasar keputusan:
1. Aturan henti yang dikunci (BA < 0,5988 **dan** TIDAK LAYAK ≥ 5) **tidak terpenuhi**: BA 0,684, TIDAK LAYAK 3.
2. **Kenaikan konsisten pada pasangan yang sama.** Pasangannya memakai split, inisialisasi, urutan batch, dan
   augmentasi yang sama, dan G1 membuktikan pipeline identik.
   - 17/20 model naik.
   - Δ BA rata +0,055 (bootstrap 95% [0,024; 0,092]; uji tanda p = 0,003; Wilcoxon p = 0,002).
3. **Tidak ada tanda informasi emosi hilang:**
   - AUC naik dari 0,914 ke 0,928;
   - recall naik di **ketiga** kelas;
   - macro-F1 naik dari 0,590 ke 0,664;
   - fyat dan mdpa, penutur yang sudah baik, tidak dirugikan.
4. Ambang absolut K2, K3, dan K4 sudah terlampaui di seed yang paling sulit bagi baseline (seed 42 = seed terendah
   baseline: 0,629 vs 0,672 / 0,647).

Risiko yang harus diketahui sebelum lanjut (kriteria **tidak** diubah):
- **K5** (sd per penutur < 0,07) saat ini **tidak terpenuhi** (sd maks 0,092 pada mbaz, 0,077 pada fcim).
- **K1** (TIDAK LAYAK ≤ 6/60) hanya lolos bila seed 7 + 2027 menambah ≤ 3 model TIDAK LAYAK. Sebagai pembanding,
  baseline di kedua seed itu punya 2 + 5.
- Menurut aturan verdict yang dikunci, K5 gagal = **"gagal"** walau K2–K4 lolos ("sebagian" hanya berlaku bila K2 atau
  K3 yang gagal). Jadi kemungkinan verdict akhir "gagal" karena sebaran tetap nyata, walau rata-rata membaik.
- Lanjut ke seed 7 dan 2027 tetap perlu, karena kriteria hanya bisa dinilai pada 60 model.

## 1. Integritas

| pemeriksaan | hasil |
|---|---|
| G1 (42/B_fcim_g0, 7/B_mbaz_g2) | **lulus**: bobot epoch 10 dan 20 identik bit per bit (`torch.equal` semua tensor), statistik normalisasi identik, prob snapshot vs E2-C ≤ 3,6 × 10⁻⁷, prob snapshot_bn vs tahap 0c = 0 |
| A1 seed 42 | 20 model, 80 baris, 20 checkpoint, 20 prob npz. Training 77 dtk/model (73–80), total 33 menit |
| skrip | SHA-256 berkas saat audit = yang tercatat di `g1.json` dan `a1_42.json` (`bbfad1e9…`) |
| konfigurasi & pengaman | tidak diubah sejak dikunci (mtime 20.56–20.59, sebelum G1 21.13). SHA `PENGAMAN_METODOLOGIS.md` = konfigurasi |
| folder lama (loso, diag_e1, e1b, e2a, e2c, e3a_tahap0/0b/0c, e3b_tahap1) | sidik SHA-256 dihitung ulang independen saat audit: **9/9 sama**. Skrip juga mengeceknya sebelum dan sesudah setiap bagian |
| git | tidak ada perubahan pada berkas terlacak. Notebook SHA = `c5c302e9…` (tidak berubah) |

## 2. Agregat (kalimat baru, 20 model, seed 42)

BA = rata per model → per penutur → antarpenutur.

| lengan | kondisi | BA | macro-F1 | recall angry | recall happy | recall sad | AUC makro | TIDAK LAYAK |
|---|---|---|---|---|---|---|---|---|
| baseline E2-C | snapshot_bn (verdict) | 0,629 | 0,590 | 0,808 | 0,597 | 0,481 | 0,914 | 5 |
| **A1** | **snapshot_bn (verdict)** | **0,684** | **0,664** | **0,846** | **0,637** | **0,569** | **0,928** | **3** |
| baseline E2-C | snapshot EMA | 0,575 | 0,505 | 0,633 | 0,579 | 0,513 | 0,904 | 12 |
| A1 | snapshot EMA | 0,621 | 0,563 | 0,667 | 0,519 | 0,676 | 0,905 | 10 |

- BA gabungan prediksi 5 lipatan (konvensi laporan E2-C), snapshot_bn: baseline 0,629 → A1 **0,684** (sama).
- Kalimat terlihat, snapshot_bn: 0,641 → 0,688, TIDAK LAYAK 6 → 2.

## 3. Per penutur (snapshot_bn, kalimat baru, rata 5 model)

| penutur | baseline | A1 | Δ berpasangan | model naik | sd baseline | sd A1 |
|---|---|---|---|---|---|---|
| fcim (F, stereo) | 0,434 | **0,552** | **+0,118** | 5/5 | 0,085 | 0,077 |
| fyat (F, mono) | 0,723 | **0,764** | +0,042 | 5/5 | 0,038 | 0,020 |
| mbaz (M, stereo) | 0,582 | **0,649** | **+0,066** | 4/5 | 0,089 | **0,092** |
| mdpa (M, mono) | 0,776 | 0,772 | −0,004 | 3/5 | 0,032 | 0,022 |
| **rata** | 0,629 | **0,684** | **+0,055** | **17/20** | maks 0,089 | maks 0,092 |

Kenaikan terbesar ada pada dua penutur stereo, sesuai dugaan tahap 1. mdpa, yang sudah baik, tidak berubah. BA model
terendah naik dari 0,364 ke 0,458.

## 4. K1–K5 dan P1 (kriteria terkunci; indikasi seed 42, belum verdict)

| kriteria | ambang (60 model) | seed 42 A1 | status indikasi |
|---|---|---|---|
| K1 TIDAK LAYAK ≤ 6/60 | ≤ 2/20 proporsional | 3/20 | **belum** (perlu ≤ 3 dari 40 model sisanya) |
| K2 BA ≥ 0,6793 | | 0,684 | lolos |
| K3 fcim ≥ 0,5411 dan mbaz ≥ 0,6284 | | 0,552 / 0,649 | lolos (margin fcim tipis: +0,011) |
| K4 fyat ≥ 0,7035 dan mdpa ≥ 0,7644 | | 0,764 / 0,772 | lolos (margin mdpa tipis: +0,008) |
| K5 sd maks < 0,07 | | 0,092 (mbaz) | **tidak** |
| P1 Δ hafalan tidak "berarti" | d ≥ 0,05 dan tanda sama ≥ 10/12 | fcim +0,005, fyat −0,004, mbaz −0,000, mdpa +0,016 | lolos (0/4 ≥ 0,05; Δ lebih kecil dari baseline +0,006…+0,019) |

Aturan henti seed 42: **tidak terpenuhi** (0,684 ≥ 0,5988; TIDAK LAYAK 3 < 5).

## 5. Apakah CMVN menghilangkan informasi emosi?

Tidak ada bukti ke arah itu di seed 42:
- **AUC makro naik** (0,914 → 0,928 snapshot_bn; 0,904 → 0,905 EMA). Peringkat probabilitas tidak memburuk.
- **Recall ketiga kelas naik** pada snapshot_bn: angry +0,038, happy +0,040, sad +0,088. Tanda risiko yang dicatat di
  pengaman metodologis (turunnya angry) tidak muncul.
- fyat dan mdpa (penutur baik) tetap atau naik (K4).
- Train loss berjalan normal: 1,02 → 0,60 → 0,46 pada epoch 1, 10, 20; loss akhir 0,35–0,47.

Catatan EMA (deskriptif): recall happy turun (0,579 → 0,519) dan porsi prediksi sad naik (0,29 → 0,39). Ini bias
ambang BN EMA, bukan kehilangan informasi: AUC EMA tetap, dan setelah BN dihitung ulang recall happy justru naik.

## 6. Model yang collapse dan pola prediksinya (kalimat baru)

**snapshot_bn (dasar verdict):**

| model | baseline | A1 |
|---|---|---|
| fcim_g1 | **TL**: 92% prediksi angry, recall sad 0 | **TL**: 82% angry, recall sad 0,18, BA 0,495 ≤ durasi |
| fcim_g2 | **TL**: 96% angry | lolos, BA 0,650 (+0,285) |
| fcim_g3 | **TL**: 92% angry | **TL**: 84% angry, recall happy 0,05 |
| fcim_g4 | **TL**: 92% angry | lolos, BA 0,560 |
| mbaz_g0 | **TL**: 86% happy | **TL**: 81% happy, recall sad 0,10 |

Pola collapse **sama dengan baseline, hanya lebih jarang**:
- **fcim → angry**, **mbaz → happy**. Ini arah pergeseran penutur yang ditemukan di tahap 0 (fcim searah angry
  cos 0,94; mbaz searah happy cos 0,95).
- CMVN mengurangi dominasi, tetapi tidak menghapus pergeseran itu. 3 model TL tersisa semuanya dari dua penutur
  stereo.

**snapshot EMA (deskriptif):** A1 10 TL vs baseline 12, dengan pola yang lebih beragam:
- fyat → sad (2);
- mdpa happy tidak dikenali (2);
- mbaz sad tidak dikenali (3);
- fcim angry/happy (2).

Ini ketidakstabilan BN EMA yang sudah dikenal sejak E2-C. snapshot_bn memperbaikinya di kedua lengan.

## 7. Batasan tafsir

- 20 model dan 1 seed. Seed 42 adalah seed terburuk baseline, jadi kenaikan relatif bisa lebih kecil di seed lain.
- Penutur ≡ kanal (2 stereo, 2 mono). Kenaikan pada fcim/mbaz bisa berasal dari ketahanan terhadap rantai rekaman,
  bukan fisiologi penutur.
- Isi kalimat terikat emosi; P1 hanya pengaman sebagian.
- Grafik `a1_vs_baseline_42.png`: label sumbu-y sedikit terpotong di tepi kiri (kosmetik). Kode tidak diubah.

## Berkas (folder `e3b_a1/`)

| berkas | isi |
|---|---|
| `g1.json` | hasil gerbang G1 |
| `hasil_a1_42.csv`, `a1_42.json` | 80 baris metrik A1 + provenans run |
| `model/`, `prob/` | 20 checkpoint (epoch 10/20 + statistik normalisasi) dan 20 prob npz |
| `perbandingan_42.csv`, `ringkasan_42.csv`, `berpasangan_42.csv`, `ringkasan_42.json`, `a1_vs_baseline_42.png` | keluaran `--bagian ringkas` |
| `statis.json` | pemeriksaan statis sebelum training |
