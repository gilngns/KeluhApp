# Laporan E3-A tahap 0b — berapa ucapan yang dibutuhkan kalibrasi AdaBN? (inferensi saja)

Folder `backend/data/eksperimen/ser_inesco/e3a_tahap0b/`. Rancangan dan kriteria dikunci di `konfigurasi.json`
**sebelum** run, dan tidak diubah sesudahnya. Kode: `kode/tahap0b.py`. Log: `log_seed{42,7,2027}.txt`, `log_gabung.txt`.

> **Bukan akurasi pengguna nyata.** Semua angka berasal dari INESCO: 4 aktor, ucapan akting, 3 emosi, isi kalimat
> terikat emosi. Model yang diuji adalah CNN riset E2-C, bukan model produksi KeluhApp (MLP MFCC).

## 0. Jawaban singkat

1. **Manfaatnya cepat muncul.** Dengan 3 ucapan campuran (± 8 detik audio), BA rata 0,705, sudah +0,05 di atas
   snapshot_bn (0,654). Hampir seluruh kenaikan datang dari fcim (+0,20) dan mbaz (+0,16).
2. **Tidak ada N yang lolos kriteria "stabil".** N_minimum = **tidak ada**, menurut kriteria yang dikunci. Ada dua
   penyebab:
   - sebaran antar undian baru ≤ 0,03 pada N = 50 (± 2,3 menit audio);
   - pada fyat dan mdpa, yang sudah cocok dengan model, kalibrasi dengan sedikit ucapan justru **menurunkan** hasil di
     semua N (fyat 0,667–0,710 vs snapshot_bn 0,738; mdpa 0,711–0,782 vs 0,791).
3. **Kalibrasi dari satu emosi merusak.** Hanya-angry dan hanya-sad memberi BA di bawah snapshot_bn di semua N
   (0,62–0,64). Hanya-happy mengurangi manfaat (0,68–0,70). Menambah N **tidak memperbaiki** keadaan: emosi yang dipakai
   untuk kalibrasi menjadi "titik nol", lalu model hampir berhenti mengenalinya (recall angry turun ke 0,32–0,36, recall
   sad ke 0,31–0,34).
4. **Untuk KeluhApp: belum realistis.** Pengguna merekam saat sedang tertekan, satu suasana hati per sesi. Kondisi itu
   mirip kalibrasi satu emosi negatif, yaitu kondisi yang terbukti merusak di sini, dan kerusakannya mengarah ke model
   yang **kurang mengenali tekanan**. Ditambah perubahan privasi (§6), kalibrasi tidak disarankan untuk dipertimbangkan
   sekarang.

## 1. Integritas

| pemeriksaan | hasil |
|---|---|
| training / fine-tuning | **tidak ada**. Bobot epoch 20 tidak berubah (diperiksa di tiap kalibrasi); hanya buffer BN salinan model yang dihitung ulang |
| model | 60 checkpoint E2-C desain B (seed 42, 7, 2027) |
| jumlah kalibrasi | 7.740 baris: 60 model × (4 pembanding + 50 campuran + 75 satu emosi) |
| non-transduktif | ucapan kalibrasi (penutur s, lipatan kalimat ≠ g) tidak pernah beririsan dengan ucapan yang dinilai (kalimat_baru, lipatan g); diperiksa per model |
| label | hanya untuk menyusun subset satu emosi dan menghitung metrik |
| reproduksi E2-C | snapshot_bn dan AdaBN ± 600 ucapan dihitung ulang dan dibandingkan dengan prob E2-C: selisih maks **2,7e-7** (180 pembanding, batas 1e-4) |
| determinisme | satu model (42/B_fcim_g0, 129 baris) dijalankan ulang ke folder scratch: **identik** (selisih 0,0) |
| E2-C | sidik SHA-256 216 berkas sama dengan saat tahap 0, dicek di awal dan akhir tiap run serta saat penggabungan |
| waktu | seed 42: 29 mnt; seed 7: 27 mnt; seed 2027: 26 mnt (CPU 4 thread) |

## 2. Pembanding

Semua angka di laporan ini adalah BA pada kalimat baru, rata per model, lalu rata 15 model per penutur. Pembanding
dihitung dengan cara yang sama, jadi sedikit berbeda dari angka gabungan di laporan E2-C.

| kondisi | butuh data pengguna | fcim | fyat | mbaz | mdpa | rata |
|---|---|---|---|---|---|---|
| snapshot (BN EMA) | tidak | 0,550 | 0,645 | 0,564 | 0,621 | 0,595 |
| **snapshot_bn** | **tidak** | 0,493 | **0,738** | 0,594 | **0,791** | **0,654** |
| AdaBN ± 480 ucapan (non-transduktif) | ± 480 ucapan | 0,760 | 0,728 | 0,837 | 0,802 | 0,782 |
| AdaBN ± 600 ucapan (E2-C, transduktif) | ± 600 ucapan | 0,761 | 0,731 | 0,841 | 0,802 | 0,784 |

Catatan: untuk fyat, AdaBN penuh pun sedikit **di bawah** snapshot_bn. Untuk mdpa, kenaikannya hanya +0,01.

## 3. Kalibrasi campuran (acak, tanpa memandang emosi)

![per penutur](ba_per_N_per_penutur.png)

| N | audio (median) | rata | fcim | fyat | mbaz | mdpa | % TIDAK LAYAK | sd antar undian |
|---|---|---|---|---|---|---|---|---|
| 3 | 8 dtk | 0,705 | 0,691 | 0,667 | 0,749 | 0,711 | 4,5% | 0,075 |
| 5 | 14 dtk | 0,728 | 0,714 | 0,691 | 0,772 | 0,734 | 1,7% | 0,059 |
| 10 | 28 dtk | **0,749** | 0,729 | 0,705 | 0,802 | 0,761 | 0,3% | 0,043 |
| 20 | 56 dtk | 0,733 ¹ | 0,701 | 0,688 | 0,796 | 0,745 | 0,8% | 0,050 |
| 50 | 137 dtk | **0,765** | 0,742 | 0,710 | 0,823 | 0,782 | 0,0% | **0,022** |

¹ Penurunan di N = 20 adalah artefak prosedur BN, bukan efek jumlah ucapan (lihat §5).

Persentil 10 BA (kalibrasi terburuk 10%), ditambah snapshot_bn sebagai perbandingan:

| N | fcim | fyat | mbaz | mdpa |
|---|---|---|---|---|
| 3 | 0,572 | 0,575 | 0,628 | 0,565 |
| 10 | 0,604 | 0,656 | 0,725 | 0,677 |
| 50 | 0,646 | 0,656 | 0,770 | 0,717 |
| snapshot_bn | 0,493 | 0,738 | 0,594 | 0,791 |

Konsisten antar seed: rata per seed berbeda ≤ 0,02 di tiap N.

### Kriteria (dikunci sebelum run)

| N | bermanfaat | stabil (i) TL ≤ 5% | stabil (ii) sd ≤ 0,03 | stabil (iii) fyat, mdpa p10 ≥ snapshot_bn − 0,05 | mendekati AdaBN penuh (≥ 0,762) |
|---|---|---|---|---|---|
| 3 | ✔ | ✔ | ✘ | ✘ | ✘ |
| 5 | ✔ | ✔ | ✘ | ✘ | ✘ |
| 10 | ✔ | ✔ | ✘ | ✘ | ✘ |
| 20 | ✔ | ✔ | ✘ | ✘ | ✘ |
| 50 | ✔ | ✔ | ✔ | ✘ | ✔ |

**N_minimum: tidak ada.** Kriteria (iii) gagal di semua N. Pada penutur yang sudah cocok dengan model, kalibrasi dengan
sedikit ucapan mengganti statistik BN yang baik (dihitung dari ± 1.440 ucapan latih) dengan statistik yang berisik.

Komposisi emosi di undian campuran ikut menjelaskan sebarannya: pada N = 3, 10,5% undian ternyata berisi satu emosi
saja, dan pada N = 5, 38,5% undian tidak memuat salah satu emosi.

## 4. Kalibrasi dari satu emosi saja

![TIDAK LAYAK](tidak_layak_per_N.png)

| emosi kalibrasi | N | rata | fcim | fyat | mbaz | mdpa | % TIDAK LAYAK | recall emosi itu | verdict (dikunci) |
|---|---|---|---|---|---|---|---|---|---|
| angry | 3 | 0,631 | 0,657 | 0,627 | 0,605 | 0,635 | 12,3% | 0,36 | **merusak** |
| angry | 10 | 0,640 | 0,677 | 0,642 | 0,599 | 0,643 | 3,3% | 0,35 | **merusak** |
| angry | 50 | 0,635 | 0,670 | 0,630 | 0,596 | 0,645 | 3,3% | 0,32 | **merusak** |
| happy | 3 | 0,681 | 0,680 | 0,651 | 0,739 | 0,655 | 10,3% | 0,39 | setara campuran |
| happy | 10 | 0,697 | 0,679 | 0,662 | 0,759 | 0,688 | 4,7% | 0,40 | mengurangi manfaat |
| happy | 50 | 0,703 | 0,692 | 0,660 | 0,766 | 0,694 | 2,3% | 0,41 | mengurangi manfaat |
| sad | 3 | 0,619 | 0,573 | 0,631 | 0,675 | 0,597 | 17,7% | 0,33 | **merusak** |
| sad | 10 | 0,633 | 0,586 | 0,650 | 0,678 | 0,620 | 8,3% | 0,33 | **merusak** |
| sad | 50 | 0,630 | 0,568 | 0,644 | 0,675 | 0,632 | 7,3% | 0,32 | **merusak** |

Sebagai perbandingan, recall per emosi dengan kalibrasi campuran adalah angry 0,80–0,86, happy 0,66–0,76, dan sad
0,61–0,69. N = 5 dan 20 ada di `ringkasan_per_N.csv` dan polanya sama: angry dan sad "merusak" di semua N, happy
"mengurangi manfaat" di N ≥ 5.

Mekanismenya: AdaBN menganggap rata-rata ucapan kalibrasi sebagai "suara normal orang ini". Kalau semuanya marah,
suara marah menjadi titik nol, dan model hanya menebak angry untuk 11–12% ucapan (seharusnya ± 33%). Kesalahan ini
**sistematis, bukan derau**, sehingga tidak hilang dengan menambah N.

Ada satu pengecualian penting. fcim tetap tertolong oleh kalibrasi satu emosi, karena pergeseran suaranya besar
(tahap 0): angry-saja 0,66–0,68 vs snapshot_bn 0,49. Pada fyat dan mdpa, kalibrasi satu emosi jelas merugikan.

## 5. Temuan metodologis: cara statistik BN dihitung ternyata penting

Prosedur `hitung_ulang_bn`, yang dipakai di E1-B, E2-A, dan E2-C dan disalin persis di sini, bekerja sebagai berikut:
- jendela diproses berurutan dalam batch 64;
- statistik setiap batch dirata-rata dengan bobot sama (`momentum = None`);
- di dalam satu penutur, urutan ucapan mengelompok per emosi (angry → happy → sad, hanya 2 pergantian), sehingga
  batch cenderung berisi **satu emosi**;
- varians yang tersimpan adalah rata-rata varians **di dalam batch**, jadi perbedaan antar emosi tidak ikut terhitung.

Buktinya di N = 20, yang jendelanya kadang muat satu batch, kadang dua:

| penutur | 1 batch (≤ 64 jendela) | 2 batch |
|---|---|---|
| fcim | 0,744 | 0,680 |
| mbaz | 0,821 | 0,769 |
| mdpa | 0,800 | 0,724 |
| fyat | (1 undian) | 0,688 |

Undian satu batch juga cenderung berisi ucapan yang lebih pendek, jadi angka ini tidak sepenuhnya setara.

Dampaknya:
- Kurva di §3 menurun palsu di N = 20.
- Angka N = 50 (3–4 batch) kemungkinan juga lebih rendah daripada seharusnya.
- **snapshot_bn dan AdaBN di E2-A/E2-C memakai estimator yang sama.** Perbandingan di eksperimen-eksperimen itu tetap
  sah (semua lengan memakai prosedur yang sama), tetapi angka absolutnya mungkin berubah bila statistik BN dihitung
  sebagai rata/varians gabungan semua jendela.

Prosedur sengaja **tidak** diubah di sini, karena sudah dikunci "sama persis dengan `hitung_ulang_bn`".

## 6. Apakah kalibrasi 3–50 ucapan realistis untuk KeluhApp?

**Belum.** Alasannya:

**Pengalaman pengguna**
- Satu ucapan INESCO pendek (± 2,8 dtk). N = 10 ≈ 28 dtk audio, kira-kira sepanjang satu curhatan KeluhApp, tetapi
  **dari 10 kalimat dengan emosi campuran**. Curhatan nyata adalah satu cerita dengan satu suasana hati, jadi lebih mirip
  kalibrasi satu emosi, yang di sini merusak.
- Kalibrasi campuran berarti meminta pengguna memerankan beberapa emosi. Itu tidak wajar, bertentangan dengan prinsip
  "rem cepat" (tanpa langkah wajib), dan ekspresi yang diperankan bukan ekspresi asli.
- Arah kegagalannya berbahaya untuk aplikasi kesejahteraan. Pengguna yang mengkalibrasi saat marah atau sedih membuat
  model **meremehkan** marah/sedih. Ketegangan justru paling tidak terlihat pada orang yang paling sering tertekan.
- Manfaat di INESCO hanya terjadi pada penutur yang suaranya jauh di luar data latih (2 dari 4). Pada penutur lain,
  kalibrasi merugikan. Dengan 4 aktor tidak bisa diperkirakan berapa persen pengguna nyata yang "seperti fcim".
- INESCO tidak punya kelas netral, jadi kalibrasi dengan **suara netral**, satu-satunya desain yang mungkin masuk akal,
  tidak bisa diuji di sini.

**Privasi**
- Yang perlu disimpan bukan audio, melainkan statistik BN: 352 angka (rata dan varians 176 kanal). Tetapi tahap 0
  menunjukkan statistik kanal di lapis tengah membawa identitas penutur (eta² penutur 0,27–0,36). Statistik ini adalah
  **turunan suara yang bisa mencirikan orang**, dan harus diperlakukan sebagai data pribadi yang sensitif. Kalau
  dipakai untuk identifikasi, data seperti ini dapat termasuk data biometrik, yang dalam UU PDP digolongkan data
  pribadi spesifik.
- Kebijakan KeluhApp saat ini: data hanya di RAM dan dihapus saat sesi diakhiri; yang disimpan di perangkat hanya
  {waktu, skor, jeda}. Kalibrasi butuh penyimpanan **lintas sesi**, jadi janji privasi itu harus diubah.
- Kalau suatu saat dikejar, syarat minimumnya:
  - disimpan di perangkat saja, tidak pernah dikirim ke server;
  - pengguna memilih ikut (opt-in) dengan penjelasan jelas;
  - bisa dihapus kapan saja;
  - teks privasi di footer, `/tentang/`, dan layar "Sesi selesai" diperbarui.

## 7. Rekomendasi

1. **Jangan pertimbangkan kalibrasi AdaBN untuk KeluhApp sekarang.** Tidak ada N yang stabil menurut kriteria. Kalibrasi
   satu emosi merusak, dan itu skenario paling realistis di aplikasi. Privasinya juga berubah.
2. **Tahap 0c (inferensi saja, perlu persetujuan):** hitung ulang snapshot_bn dan kurva N dengan **statistik BN gabungan
   yang tepat** (rata/varians seluruh jendela, bukan rata per batch). Ini bisa:
   - menaikkan pembanding tanpa data pengguna (snapshot_bn);
   - memperbaiki kurva N;
   - memberi angka absolut yang lebih benar untuk E2-A/E2-C.
   Biayanya ± 30–80 mnt, tergantung jumlah undian. Perlu dipraregistrasi sebagai prosedur baru, bukan mengganti hasil
   lama.
3. **Ide yang bisa diuji tanpa training: adaptasi bersyarat.** Kalibrasi hanya dipakai bila statistik penutur jauh di
   luar rentang data latih (tahap 0: fcim 1,34 vs jarak antar penutur latih 0,39–0,55). Ini bisa menghindari kerugian
   pada fyat/mdpa, tetapi tetap butuh beberapa ucapan dan tetap terkena masalah satu emosi.
4. **Jalur jangka panjang tetap training yang lebih kebal penutur (E3-B):** augmentasi ciri suara atau lebih banyak
   penutur, sehingga tidak perlu kalibrasi sama sekali.
5. Kalibrasi suara netral hanya bisa dinilai dengan data yang punya kelas netral, misalnya CREMA-D atau RAVDESS (sudah
   ada di `backend/data/`). Itu butuh rancangan lintas korpus tersendiri.

## 8. Berkas

| berkas | isi |
|---|---|
| `konfigurasi.json` | rancangan dan kriteria (dikunci sebelum run) |
| `kode/tahap0b.py` | skrip (SHA-256 di `provenans.json`) |
| `per_kalibrasi_{42,7,2027}.csv` | satu baris per kalibrasi: N, emosi, komposisi, detik, jendela, BA, F1, recall, porsi, kelayakan |
| `uji_reproduksi_{42,7,2027}.csv` | selisih vs prob E2-C per model |
| `ringkasan_per_N.csv`, `ringkasan.json` | tabel per N/kondisi, kriteria, verdict |
| `ba_per_N_per_penutur.png`, `tidak_layak_per_N.png` | grafik |
| `provenans.json`, `log_*.txt` | provenans dan output konsol |
