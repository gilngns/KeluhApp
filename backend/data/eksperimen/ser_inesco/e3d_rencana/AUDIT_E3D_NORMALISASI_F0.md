# E3-D: audit kelayakan normalisasi F0 per penutur

| | |
|---|---|
| sifat | **READ-ONLY.** Tanpa training, fine-tuning, atau inferensi model |
| model | `models/emotion.joblib` dan checkpoint SERKecil **tidak dimuat** |
| yang dijalankan | satu skrip audit (`audit_f0.py`) yang menghitung F0 dengan fungsi produksi dan statistik deskriptif dari hasil E3-C |
| unduhan / dependensi baru | tidak ada |
| perubahan | tidak ada perubahan kode, konfigurasi, atau eksperimen lama |

Pertanyaan audit: *apakah normalisasi F0 per penutur layak diuji sebagai pendekatan untuk meningkatkan generalisasi SER
pada pengguna baru?*

Angka berasal dari INESCO (4 penutur, ucapan akting, 3 kelas) dan bukan akurasi pengguna nyata.

## 1. Ringkasan eksekutif

**Jawaban: layak diuji, tetapi hanya dalam bentuk sempit, dan harus siap ditolak.**

1. **Tempat ujinya adalah model fitur produksi, bukan SERKecil.**
   - Model produksi (`em-feat-v1`, StandardScaler + MLP) **memakai F0 langsung** sebagai 5 fitur dalam Hz
     (`f0_mean`, `f0_std`, `f0_min`, `f0_max`, `f0_range`) ditambah `voiced_ratio` dan `f0_jitter`. F0 dapat dinormalkan
     **tanpa menyentuh 93 fitur lain**.
   - SERKecil (log-mel) tidak punya fitur F0. Menormalkan F0 di SERKecil berarti mengubah audio (pitch shift/warp),
     dan B1-0 sudah menunjukkan bahwa ini merusak isyarat emosi (α 0,95: recall *angry* −0,179).
2. **Normalisasi oracle membantu secara statistik.** Dengan acuan semua ucapan penutur, porsi variasi F0 karena penutur
   turun dari 0,293 ke 0,015, dan porsi karena emosi naik dari 0,258 ke 0,360.
   - Tetapi **pola emosi per penutur tetap tidak konsisten setelah dinormalkan**. *sad* fcim tetap di atas *angry*-nya
     (+1,40 vs +0,40 st), sedangkan pada mbaz/fyat/mdpa *angry* jauh di atas *sad*.
   - Jadi normalisasi F0 **tidak bisa** menghilangkan bias fcim yang berasal dari gaya ekspresinya.
3. **Skenario realistis berisiko besar.** Kalibrasi dari ucapan **satu emosi** menggeser acuan secara sistematis:
   - *angry* saja: +0,6 sampai +6,9 st; *happy* saja: −0,5 sampai −3,6 st;
   - galat ini **tidak berkurang dengan N**, dan bisa lebih besar daripada beda antarpenutur yang ingin dihapus (rentang
     acuan 4 penutur ± 6,9 st).

   Curhatan KeluhApp biasanya satu suasana hati, sehingga kalibrasi naif per sesi berisiko merusak sinyal yang justru
   ingin dibaca.
4. **Estimator F0 produksi (autokorelasi, batas atas 400 Hz)** sepakat dengan `pyin` (Spearman 0,98), tetapi **meremehkan
   F0 *angry* bernada tinggi**:
   - fyat *angry*: 38% ucapan beda > 1 st; 22,6% ucapan ber-F0 median > 400 Hz menurut `pyin`; salah oktaf 9,5%.
   - Normalisasi berbasis estimator produksi akan bias pada suara perempuan yang sedang marah.

**Rekomendasi satu langkah:** **E3-D1**, uji **inferensi-saja** pada model produksi yang dibekukan.
- Hanya 5 fitur F0 (Hz) ucapan INESCO yang digeser ke acuan populasi dengan beberapa sumber statistik penutur:
  oracle, kalibrasi campuran, kalibrasi satu emosi, dan plasebo.
- Kriteria GO/NO-GO ditetapkan di §7 **sebelum** dijalankan.
- Tanpa training, tanpa mengubah produksi.
- **Belum dijalankan** dan menunggu persetujuan.

## 2. Audit pipeline dan fitur

| aspek | model produksi (`app/emotion.py`) | SERKecil (riset E2–E3) | analisis E3-C |
|---|---|---|---|
| input | vektor 100 fitur `em-feat-v1` per potongan 3 dtk | log-mel 64 per ucapan (CMN + z-score) | – |
| F0 | **langsung**: `pitch_track` (autokorelasi ternormalisasi, jendela 40 ms, hop 10 ms, **60–400 Hz**, voiced bila puncak > 0,45 dan energi > 10% p90) → mean, std, min, max, range (Hz), voiced_ratio, jitter | **tidak ada**; hanya implisit lewat struktur harmonik di pita mel rendah | `librosa.pyin` 60–600 Hz, median per ucapan |
| normalisasi | `StandardScaler` **global** (fit pada 127 penutur latih); tidak ada normalisasi per penutur | CMN per ucapan + z-score global | – |
| preprocessing | `decode` → `trim_silence` (−35 dB) → `peak_normalize` (0,95) → potong 3 dtk | `decode` → `voiced_bounds` → `peak_normalize` → log-mel | sama dengan SERKecil |
| data latih | RAVDESS, CREMA-D, indowave, indo_actor: 10.022 berkas, 127 penutur, 7 kelas; **INESCO tidak ikut** | INESCO (desain B E2-C) | – |
| cache fitur | `data/fitur_cache.npz`: X 34.905 × 100, y, g (penutur), is_aug (sama dengan `n_rows` metrik produksi) | `cache_logmel64.npz` | – |

**Kesimpulan pipeline:**
- F0 **hanya** dapat dipisahkan bersih di model fitur produksi.
- Indeks fitur `f0_mean`..`f0_range` adalah posisi 93–97 dari 100 (`FEATURE_NAMES`). Menggeser kelima fitur itu dalam
  domain log (kali faktor rasio untuk mean/min/max/range; std ikut diskala) tidak mengubah 93 fitur lain.
  `voiced_ratio` dan `jitter` (rasio) invarian terhadap skala F0, jadi dibiarkan.
- Mengubah fitur produksi **saat training** mewajibkan `FEATURE_VERSION` baru dan latih ulang (aturan CLAUDE.md). Itu
  di luar cakupan langkah ini.

## 3. Bukti yang mendukung dan menentang

Sumber: `audit_f0.py` → `t1`–`t4`; E3-C `hasil_per_ucapan.csv` dan `t8`/`t10`.

**Mendukung:**
- E3-C: arah bias model (fcim → *angry* 0,74; mbaz → *happy* 0,60) direproduksi pusat kelas dengan F0 saja
  (0,67 / 0,49), dan turun menjadi 0,27 / 0,21 bila F0 dinormalkan per penutur. Akurasi pusat kelas naik (0,495 → 0,609).
- `t3`: normalisasi oracle menghapus hampir semua variasi penutur pada F0 (η² 0,293 → 0,015) dan **menaikkan** porsi emosi
  (0,258 → 0,360). Informasi emosi tidak hilang; malah lebih terpisah.
- AdaBN (E2-C, 0,781 vs 0,649) menunjukkan bahwa koreksi offset tingkat penutur memang menolong. F0 adalah offset
  tingkat penutur yang paling mudah ditafsirkan.

**Menentang:**
- **Pola emosi per penutur tetap berbeda setelah normalisasi** (`t3b`, semiton relatif median penutur):

  | penutur | angry | happy | sad |
  |---|---|---|---|
  | fcim | +0,40 | −2,50 | **+1,40** |
  | fyat | +3,75 | −3,70 | +0,50 |
  | mbaz | +3,88 | −0,60 | −2,20 |
  | mdpa | +6,95 | −1,95 | −1,35 |

  *sad* fcim tetap di atas *angry*-nya, dan *angry* fcim hanya +0,40 st. Normalisasi tingkat penutur **tidak** mengubah
  urutan ini, sehingga bias fcim ke *angry* kemungkinan hanya berkurang sebagian.
- Analisis pusat kelas bukan bukti bahwa model (SERKecil atau produksi) **memakai** F0.
- **INESCO tidak punya kelas netral.** Acuan "median penutur" selalu tercampur emosi. Pada pengguna nyata, acuan ideal
  (suara netral/biasa) tidak terjamin ada.
- 4 penutur dan isi kalimat terikat emosi. Penutur ≡ jalur rekaman (E3-C).

## 4. Risiko metodologis

| risiko | bukti | pengaman di protokol |
|---|---|---|
| estimator F0 produksi meremehkan F0 tinggi (batas 400 Hz) | `t1`: fyat *angry* 22,6% ucapan median `pyin` > 400 Hz; beda > 1 st 38%; salah oktaf 9,5%. Semua ucapan: beda > 1 st 8,4%, salah oktaf 1,1% | estimator produksi dipakai **apa adanya** (yang dilihat model); `pyin` hanya pembanding; hasil dilaporkan per (penutur, emosi) |
| acuan dari satu emosi | `t2` (N = 10): bias acuan *angry*-saja +0,61 / +3,78 / +3,88 / +6,92 st; *happy*-saja −2,60 / −3,61 / −0,47 / −1,96 st (fcim / fyat / mbaz / mdpa); tidak mengecil dengan N | kondisi satu emosi wajib diuji dan **tidak boleh merugikan** (§7) |
| ukuran kalibrasi | `t2` campuran: MAE 0,8–1,9 st (N = 10), 0,6–1,4 st (N = 20); `t4` urutan acak: 0,8–1,7 st (n = 10) | N kalibrasi dikunci (10 dan 20) |
| transduktif / kebocoran | acuan oracle memakai ucapan uji sendiri | oracle hanya batas atas; kondisi kalibrasi mengeluarkan ucapan kalibrasi dari evaluasi |
| "perbaikan" karena perubahan apa pun | – | plasebo: acuan penutur **lain**; kontrol: pergeseran setara pada fitur non-F0 (centroid) |
| banyak perbandingan | 5 kondisi × 4 penutur | verdict hanya dari kriteria utama §7; lainnya deskriptif |
| domain silang | model produksi 7 kelas, dilatih di korpus lain | metrik 3 kelas (argmax di antara angry/happy/sad); yang dinilai adalah **selisih berpasangan**, bukan angka absolut |

## 5. Perbandingan tiga skenario adaptasi

| aspek | 1. Oracle (semua rekaman penutur) | 2. Kalibrasi awal (sedikit audio) | 3. Estimasi adaptif bertahap |
|---|---|---|---|
| kebutuhan data | seluruh ucapan penutur, termasuk yang dinilai | N ucapan pertama (N = 10 → ± 25–30 dtk ucapan pendek INESCO; satu curhatan 30–45 dtk ≈ 10–15 potongan 3 dtk) | statistik ringkas F0 per sesi, terkumpul lintas sesi |
| penyimpanan | – (analisis saja) | nol bila hanya dalam sesi (RAM) | **perlu** menyimpan statistik suara pengguna lintas sesi (mis. median log-F0 + n); bukan audio |
| privasi | tidak relevan untuk deployment | rendah bila tetap di RAM dan dihapus saat sesi berakhir (sesuai aturan saat ini) | **sedang–tinggi**: median F0 adalah ciri biometrik suara; bertentangan dengan prinsip "data hanya di RAM" kecuali disimpan lokal di perangkat, opt-in, dan dapat dihapus; butuh perubahan kebijakan privasi |
| risiko bias | tidak ada bias acuan (tetapi transduktif) | **tinggi**: curhatan biasanya satu suasana hati; bias acuan satu emosi hingga 6,9 st (`t2`), sehingga emosi dominan sesi tampak "netral" | sedang: konvergen bila sesi beragam emosi (MAE 0,3–0,8 st setelah 60 ucapan acak, `t4`), tetapi pengguna yang selalu sedih/marah membuat acuan bergeser ke emosi itu |
| kelayakan pengguna baru | tidak layak (butuh masa depan) | layak secara teknis, tetapi sesi pertama sendiri yang menjadi acuannya | tidak membantu sesi pertama; manfaat baru muncul setelah banyak sesi |
| risiko menghilangkan sinyal emosi | rendah (`t3`: η² emosi naik) | **tinggi** bila kalibrasi satu emosi | sedang; bergantung keragaman sesi |
| peran dalam riset | batas atas manfaat | uji realisme utama | hanya dapat disimulasikan di INESCO (urutan acak); urutan nyata tidak diketahui |

## 6. Protokol eksperimen berikutnya: **E3-D1** (inferensi saja, model produksi dibekukan)

| unsur | rancangan |
|---|---|
| hipotesis | H1: menggeser 5 fitur F0 (Hz) setiap penutur INESCO ke acuan populasi latih produksi menaikkan BA 3 kelas dan mengurangi bias arah (fcim → *angry*, mbaz → *happy*), **tanpa** merugikan fyat/mdpa. H0: tidak ada perbaikan melebihi plasebo |
| model | `models/emotion.joblib` (em-feat-v1) **dibekukan**; tidak dilatih ulang; produksi tidak diubah (fitur dihitung offline dengan `features.extract` apa adanya) |
| data uji | 2.398 ucapan INESCO, potongan per `features.segments` (sama dengan produksi), probabilitas dirata per ucapan dengan bobot energi seperti `analyze()` |
| acuan populasi | median log-F0 (`f0_mean` > 0) dari `fitur_cache.npz`, **hanya baris non-augmentasi**, dihitung sekali dan dikunci sebelum evaluasi |
| transformasi | faktor r = acuan populasi / acuan penutur (domain log); f0_mean/min/max/range × r, f0_std × r; fitur lain **identik** (diverifikasi `array_equal`) |
| kondisi | (a) **baseline** tanpa pergeseran; (b) **oracle**: acuan dari semua ucapan penutur (transduktif, batas atas); (c) **kalibrasi campuran** N = 10 dan 20, 20 undian, ucapan kalibrasi dikeluarkan dari evaluasi; (d) **kalibrasi satu emosi** N = 10 per emosi, 20 undian; (e) **plasebo**: acuan penutur lain (permutasi tetap); (f) **kontrol non-F0**: pergeseran log setara besarnya pada `centroid_mean` |
| seed / undian | inferensi deterministik; undian kalibrasi `default_rng([20261204, indeks_penutur, kondisi, undian])` |
| metrik utama | BA 3 kelas (argmax dibatasi ke angry/happy/sad), rata antarpenutur, berpasangan per ucapan terhadap baseline |
| metrik sekunder | macro-F1; recall per kelas per penutur; porsi prediksi kelas bias (fcim → *angry*, mbaz → *happy*); confusion per penutur; AUC; skor tekanan vokal produksi (`stress_from_probs`) per penutur |
| statistik | bootstrap 1.000× dengan klaster penutur × nomor kalimat; selisih berpasangan dan CI 95% |
| pencegahan kebocoran | acuan populasi hanya dari data latih produksi; INESCO tidak pernah dipakai memilih apa pun; kondisi kalibrasi tidak mengevaluasi ucapan kalibrasinya |
| batasan tafsir | 4 penutur; domain silang (7 kelas → 3); akting; penutur ≡ jalur rekaman; hasil **tidak** dapat diklaim sebagai akurasi pengguna nyata, dan **tidak** membuktikan bahwa SERKecil memakai F0 |

## 7. Kriteria keputusan (ditetapkan sebelum E3-D1, tidak diubah setelah melihat hasil)

Ambang mengikuti skala yang sudah dipakai di E2–E3 (+0,03 BA rata, +0,05 per penutur sasaran, −0,03 penutur lain),
bukan dipilih dari data E3-D1.

| gerbang | syarat | bila gagal |
|---|---|---|
| G-integritas | fitur non-F0 identik bit per bit; baseline (a) direproduksi 2× identik | berhenti, laporkan |
| **K-oracle** (manfaat ada) | (b) − (a): BA rata ≥ +0,03 **dan** porsi bias fcim → *angry* serta mbaz → *happy* masing-masing turun ≥ 0,05 **dan** BA fyat/mdpa masing-masing ≥ (a) − 0,03 | **hipotesis ditolak**: bila oracle pun tidak menolong, normalisasi F0 tidak layak dikejar |
| **K-plasebo** (bukan artefak) | manfaat oracle > 2 × manfaat plasebo (e) dan > 2 × manfaat kontrol (f) | **ditolak**: perbaikan bukan dari informasi penutur yang benar |
| **K-realistis** (layak deployment) | (c) N = 10 mempertahankan ≥ 50% manfaat BA oracle | tidak layak untuk pengguna baru; hanya catatan riset |
| **K-satu-emosi** (aman) | (d) untuk setiap emosi: BA rata ≥ (a) − 0,01 **dan** tidak ada recall kelas yang turun > 0,10 | **tidak aman** untuk curhatan satu suasana hati; kalibrasi per sesi ditolak |

Verdict:
- **GO ke rancangan training**, dengan fitur ternormalisasi di CV per penutur produksi, `FEATURE_VERSION` baru, dan
  persetujuan terpisah: hanya bila K-oracle, K-plasebo, K-realistis, **dan** K-satu-emosi lolos.
- **Riset saja:** K-oracle dan K-plasebo lolos, tetapi K-realistis atau K-satu-emosi gagal.
- **Hentikan hipotesis:** K-oracle atau K-plasebo gagal.

## 8. Rekomendasi satu langkah selanjutnya

**Jalankan E3-D1 (inferensi saja) setelah disetujui.**

Alasan:
- Ini satu-satunya uji yang memisahkan F0 dari fitur lain tanpa mengubah audio dan tanpa training.
- Memakai model yang benar-benar dipakai aplikasi.
- Langsung menguji skenario realistis (kalibrasi satu emosi) yang paling berisiko.
- Biaya: ekstraksi fitur 2.398 ucapan (± 5–10 menit) + inferensi MLP (detik).

**Hipotesis normalisasi F0 dihentikan atau ditolak bila:**
1. K-oracle gagal, karena batas atasnya pun tidak menolong;
2. K-plasebo gagal, karena manfaat bukan dari statistik penutur yang benar;
3. K-satu-emosi gagal **dan** tidak ada sumber acuan netral yang realistis, karena kalibrasi per sesi merusak sinyal
   pada pemakaian nyata;
4. normalisasi tetap tidak mengubah bias fcim (porsi → *angry* turun < 0,05), yang berarti bias itu berasal dari pola
   ekspresi, bukan level F0.

## 9. File yang dibaca dan dibuat

**Dibaca** (tidak diubah):
- `app/features.py`, `app/emotion.py`, `app/audio.py`, `ml/train_emotion.py` (cuplikan);
- `models/emotion.metrics.json` (hanya metadata; model **tidak** dimuat);
- `data/fitur_cache.npz` (hanya kunci dan bentuk array);
- `data/inesco/manifest.csv` dan audio INESCO;
- `e3c_audit_kanal/AUDIT_DIAGNOSTIK_KANAL.md` dan `hasil_per_ucapan.csv`.

**Dibuat** di `backend/data/eksperimen/ser_inesco/e3d_rencana/`:

| berkas | isi |
|---|---|
| `AUDIT_E3D_NORMALISASI_F0.md` | laporan ini |
| `audit_f0.py` | skrip audit (tanpa model) |
| `f0_produksi_per_ucapan.csv` | F0 estimator produksi per ucapan + F0 `pyin` E3-C |
| `t1_estimator_f0.csv` | kesepakatan estimator per penutur × emosi |
| `t2_kalibrasi_n.csv` | galat acuan penutur vs N dan komposisi kalibrasi (500 undian) |
| `t3_informasi_emosi.csv`, `t3b_f0_norm_per_penutur_emosi.csv` | η² dan F0 ternormalisasi per penutur × emosi |
| `t4_adaptif.csv` | konvergensi median berjalan (200 urutan acak) |
| `ringkasan_audit_f0.json` | ringkasan + parameter `pitch_track` produksi |

Reproduksi dari folder `backend`: `python -I data/eksperimen/ser_inesco/e3d_rencana/audit_f0.py` (± 3 menit; RNG
`default_rng(20261203)`).

## 10. Bukti tidak ada file lama yang diubah

- `git status --short` kosong sebelum dan sesudah. Folder baru `e3d_rencana/` di-gitignore (`backend/data/*`).
- Skrip tidak memuat model atau checkpoint dan tidak menulis di luar `e3d_rencana/`. Setiap keluaran dicek
  "tidak menimpa".
- Sidik SHA-256 sembilan folder eksperimen lama dicek ulang terhadap `e3b_a1/a1_42.json` (lihat ringkasan di jawaban).
