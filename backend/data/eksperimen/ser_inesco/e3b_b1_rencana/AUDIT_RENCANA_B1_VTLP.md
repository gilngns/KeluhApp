# E3-B B1 (VTLP): audit dan rencana eksperimen

| | |
|---|---|
| sifat | studi kelayakan. **Tidak ada training, pilot, unduhan, atau perubahan berkas lama.** Satu-satunya berkas baru adalah laporan ini |
| pemeriksaan baru | satu pemeriksaan baca-saja pada 30 berkas audio stereo (§2) |
| status | **usulan**. Belum dikunci. Eksperimen tidak dimulai sebelum pemilik proyek menyetujui desain dan kriteria secara eksplisit |

Rujukan:
- `e3b_a1/LAPORAN_A1_FINAL.md` (`edbf5e2`, verdict A1 **GAGAL karena K5**, tidak diubah);
- `e3b_a1/audit_independen/AUDIT_INDEPENDEN_E3B_A1.md` (`e10d201`);
- `e3b_tahap1/LAPORAN_E3B_TAHAP1.md`;
- `e2c_77505a7fea/LAPORAN_E2C_FINAL.md`;
- `e3a_tahap0/LAPORAN_TAHAP0.md`;
- `e3a_tahap0c/LAPORAN_TAHAP0C.md`.

Semua angka berasal dari INESCO (4 penutur, ucapan akting, 3 kelas) dan bukan akurasi pengguna nyata.

## 1. Tujuan dan hipotesis

**Tujuan.** Menguji apakah augmentasi VTLP saat training, **tanpa data pengguna dan tanpa kalibrasi**, mengurangi
ketergantungan SERKecil pada karakteristik penutur/rekaman. Fokusnya bias yang tersisa di A1 dan baseline:
- fcim tertarik ke *angry*;
- mbaz tertarik ke *happy*.

**Hipotesis.**

| | hipotesis | dinilai lewat |
|---|---|---|
| H1 (utama) | B1 menaikkan BA kalimat baru (snapshot_bn `gabungan_berlapis`) dibanding baseline E2-C berpasangan **dan** memenuhi K1–K5 + P1 | verdict |
| H2 (sekunder, deskriptif, dipraregistrasi) | bias penutur berkurang: porsi prediksi *angry* pada fcim turun, porsi *happy* pada mbaz turun, recall *sad* keduanya naik | dilaporkan, bukan verdict |
| H0 | VTLP tidak mengubah, atau memperburuk, BA, sebaran, atau stabilitas | – |

## 2. Bukti yang mendukung dan menentang VTLP

**Mendukung:**
1. **Bias arah tetap ada setelah A1.** Confusion gabungan 15 model (snapshot_bn, kalimat baru):
   - fcim: *sad* → *angry* 419/597 (recall *sad* 0,298), *happy* → *angry* 283/633;
   - mbaz: *sad* → *happy* 355/597, *angry* → *happy* 230/570.

   Arah ini sama dengan tahap 0 (pergeseran fcim searah *angry* cos 0,94; mbaz searah *happy* cos 0,95). Normalisasi
   per pita (CMN/CMVN) belum menghapusnya.
2. **Pergeseran penutur ada di representasi tengah** (tahap 0: η² penutur 0,27–0,28 di blok 2–3), bukan hanya di
   skala input.
   - Augmentasi yang memvariasikan sumbu frekuensi menyasar pola spektral, bukan hanya statistik per pita.
3. **Keragaman penutur latih sangat kecil.** Di desain B setiap model hanya melihat 3 penutur, dan hanya **1** yang
   segender dengan penutur uji.
   - VTLP memperluas cakupan panjang saluran suara tanpa data baru.
   - Ini motivasi yang lazim di literatur ASR (Jaitly & Hinton 2013).
4. **Pita tinggi membawa identitas penutur** (rata per pita 48–63: η² penutur 0,30 vs emosi 0,11; tahap 1).
   - VTLP paling banyak menggeser isi pita tengah–tinggi.
5. **Murah dan tanpa dependensi baru.** librosa 1.0.1 dan numpy sudah ada, audio mentah INESCO lokal (1,4 GB), dan
   durasi atau jumlah frame tidak berubah.

**Menentang** (harus diakui sebelum mulai):
1. **Penutur tersulit bukan satu gender:** fcim perempuan, mbaz laki-laki. Yang membedakan mereka dari fyat/mdpa adalah
   **rekaman stereo**, dan VTLP tidak memodelkan rantai rekaman.
   - Pemeriksaan baru (baca-saja, 15 berkas per penutur): stereo fcim dan mbaz ternyata **dual-mono**. Kanal kiri dan
     kanan identik (korelasi 1,0000, lag 0, rasio RMS 1,000), jadi bukan artefak downmix.
   - Perbedaannya kemungkinan dari sesi atau mikrofon, yang tidak bisa dipisahkan dari penutur.
2. **F0 tidak membedakan penutur tersulit** dari pasangan segendernya: fcim–fyat 0,07 st, mbaz–mdpa −1,4 st,
   gender 5,3 st.
   - Formant **tidak bisa diukur langsung**: tidak ada pustaka pelacak formant (parselmouth/pyworld tidak terpasang,
     unduhan dilarang).
   - Jadi tidak ada bukti langsung bahwa beda panjang saluran suara adalah sumber bias.
3. **CMN per ucapan sudah menghapus selubung spektral rata-rata** per pita. Sebagian perbedaan formant statis ikut
   ternormalkan, sehingga efek marginal VTLP bisa kecil.
4. **VTLP ikut menggeser harmonik.** Peta frekuensi berlaku untuk seluruh spektrum: α 1,10 ≈ +1,65 st dan α 0,95 ≈
   −0,9 st. Sebagian kontras F0 antaremosi di dalam penutur hanya 1,0–1,1 st (mbaz *happy*–*sad*, fcim *angry*–*sad*).
   Risiko sinyal emosi tercampur ada, walau kecil karena resolusi log-mel di bawah 300 Hz terbatas.
5. **Pelajaran A1:** rata-rata bisa naik tanpa sebaran antar model turun di bawah 0,07 (K5). Augmentasi menambah
   keacakan training dan bisa **menaikkan** sebaran.
6. **Satu sumber rekaman per penutur dan 4 penutur saja.** Hasil positif pun tidak membuktikan ketahanan terhadap
   penutur baru di luar INESCO.

**Penilaian.** Bukti target-masalah **sedang**. Bias terarah ada dan tidak dihapus oleh normalisasi, tetapi kecocokan
dengan "panjang saluran suara" tidak terbukti. VTLP layak diuji sebagai pilot murah, dengan ekspektasi efek kecil dan
pengaman yang ketat.

## 3. Implementasi teknis yang diusulkan

**Prinsip.** Satu perubahan saja terhadap baseline E2-C, yaitu augmentasi frekuensi pada data latih. CMN baseline
**tetap**; B1 **tidak** digabung dengan CMVN A1, karena gabungan butuh praregistrasi terpisah.

| komponen | rancangan |
|---|---|
| warp | VTLP piecewise-linear (Jaitly & Hinton 2013) pada **spektrum daya STFT** sebelum filterbank mel. f' = α·f untuk f ≤ f₀ = f_hi·min(α,1)/α; di atasnya linear ke Nyquist (8 kHz tetap 8 kHz). f_hi = 4.800 Hz. S_α(f) = S(φ⁻¹(f)), interpolasi linear per frame |
| fitur | identik dengan notebook sel 11: `decode_bytes` → `voiced_bounds` → `peak_normalize` → STFT (n_fft 400, hop 160) → `librosa.feature.melspectrogram(S=S_α, sr 16k, n_mels 64, fmin 50, fmax 8000)` → log(· + 1e-6). Fungsi notebook diambil lewat AST seperti A1 |
| nilai α | {0,90; 0,95; 1,00; 1,05; 1,10}, peluang sama per ucapan per epoch (rentang klasik [0,9; 1,1]) |
| cache | 4 cache baru (α ≠ 1) di folder B1, ± 4 × 173 MB. α = 1 memakai `cache_logmel64.npz` lama (hanya dibaca). Jumlah frame identik untuk semua α |
| pemilihan α | **RNG terpisah** `default_rng([seed, 17, 1])` milik dataset B1. Stream RNG baseline (`SetUcapan.rng` untuk potongan dan SpecAugment, generator `DataLoader`, `torch.manual_seed`) **tidak tersentuh**, sehingga potongan, masker, urutan batch, dan inisialisasi identik dengan E2-C |
| normalisasi | statistik global dari data latih α = 1 (sama dengan baseline). CMN per ucapan diterapkan ke ucapan ter-warp |
| evaluasi | α = 1 saja: kalimat baru dan terlihat; snapshot EMA dan snapshot_bn `gabungan_berlapis` (BN dari jendela latih α = 1, lewat AST dari `tahap0c.py`). Kontrol durasi dari `e2c_77505a7fea/hasil.csv` tetap sah karena frame tidak berubah |
| kode | skrip baru di folder B1, kerangka sama dengan `e3b_a1.py` (AST dari notebook dan tahap0c). Lengan B1 hanya mengganti `fitur[i]` pada `SetUcapan` latih dengan versi α terpilih |

**Gerbang sebelum pilot** (semua harus lolos, kegagalan dilaporkan dan tidak diperbaiki diam-diam):

| gerbang | isi | biaya |
|---|---|---|
| G1-B (kesetaraan kontrol) | kode B1 dengan himpunan α = {1,00} (RNG α tetap ditarik) melatih ulang 42/B_fcim_g0 dan 7/B_mbaz_g2 → bobot epoch 10/20 **identik bit per bit** dengan checkpoint E2-C. Membuktikan RNG α tidak mengganggu stream baseline | ± 3 menit training |
| G3 (kesetaraan cache) | pipeline B1 pada α = 1,00 untuk 2.399 ucapan = `cache_logmel64.npz` (selisih maks ≤ 1e-4; target 0) | ± 5–10 menit |
| G3b (kewarasan warp) | untuk α ≠ 1: jumlah frame sama; puncak spektrum sinus uji 1 kHz berpindah ke α·1 kHz (± 1 bin); tidak ada NaN/inf | detik |
| G4 | `cek_sel_e2c` untuk 20 sel | detik |

**B1-0, uji pelestarian label** (inferensi saja, sebelum pilot, perlu persetujuan):
- Checkpoint E2-C seed 42 (20 model, snapshot_bn `gabungan_berlapis`) dievaluasi pada ucapan yang di-warp α ∈
  {0,90; 0,95; 1,05; 1,10}.
- **Himpunan ujinya bukan penutur uji**, melainkan ucapan **penutur latih pada lipatan kalimat g**. Desain B
  mengecualikan lipatan g untuk semua penutur, jadi ucapan ini tidak dilatih, dan tidak ada informasi penutur uji yang
  dipakai untuk memilih α.

Aturan (dikunci sebelum B1-0):
- **rentang α dipertahankan** bila, untuk α = 0,90 dan 1,10, rata BA ≥ BA(α = 1) − 0,05 dan tidak ada recall kelas
  yang turun > 0,10;
- **bila gagal**, pakai rentang yang sudah ditetapkan sekarang: {0,95; 1,00; 1,05};
- **bila rentang itu pun gagal, B1 dihentikan** (augmentasi tidak melestarikan label menurut model baseline).

Deskriptif tambahan: porsi *angry* fcim dan porsi *happy* mbaz sebagai fungsi α pada kalimat baru. Ini diagnostik
H2 saja dan **tidak** dipakai untuk memilih α.

## 4. Risiko dan pengamanan metodologis

| risiko | pengaman |
|---|---|
| perbandingan tercampur perubahan lain | satu perubahan (α latih); RNG α terpisah; G1-B bit-identik; evaluasi pada α = 1 dengan kode tahap 0c; CMN, epoch, hyperparameter, split tidak berubah |
| warp mengubah informasi emosi (harmonik/F0 ikut bergeser) | B1-0 dengan aturan terkunci pada data non-uji; rentang cadangan {0,95; 1,05} ditetapkan **sekarang**; recall per kelas dan AUC dipantau (go/no-go) |
| artefak warp (tepi spektrum, interpolasi) | warp piecewise menjaga Nyquist; G3b sinus uji; tidak ada pengisian nol di pita atas |
| kebocoran data | α hanya untuk indeks latih; evaluasi, statistik normalisasi, kontrol durasi, dan snapshot_bn memakai α = 1; split E2-C sama (`latih_sha` dicek) |
| distribusi kelas berubah | α ditarik independen dari label; jumlah (α, kelas) per epoch dicatat dan diuji χ² (dilaporkan); jumlah sampel per epoch tetap |
| memorisasi isi kalimat | P1 (Δ hafalan aturan E2-C) sebagai syarat sah verdict; uji pemakaian isi 13i deskriptif |
| model collapse | aturan `nilai_kelayakan` tanpa perubahan (recall < 10%, dominasi > 80%, BA < acak + 5%, BA ≤ kontrol durasi); daftar model runtuh dan pola prediksinya dilaporkan |
| konvergensi lebih lambat (epoch terkunci 20) | epoch 10 dicatat; train loss dilaporkan; epoch **tidak** diubah demi keadilan dengan baseline |
| sebaran naik (K5) | K5 tetap < 0,07 (tidak dilonggarkan walau A1 gagal di K5); sd antar seed dan dalam seed dilaporkan |
| temuan audit A1 | ambang dibaca dari konfigurasi (bukan ditulis ulang); `assert` 60 pasangan lengkap; konvensi sd = sampel (ddof = 1) ditulis eksplisit, ddof = 0 dilaporkan; SHA konfigurasi dicatat di setiap keluaran run; **konfigurasi di-commit sebelum training** agar waktu penguncian terbukti di git; klaim reproduksi dibatasi pada yang diuji |
| penutur ≡ rekaman | dinyatakan sebagai batasan; hasil tidak diklaim sebagai "tahan penutur" umum |

## 5. Rancangan pilot seed 42

| hal | rancangan |
|---|---|
| urutan | konfigurasi dikunci dan di-commit → G3, G3b, G4 → B1-0 → G1-B → pilot |
| model | 20 model B (4 penutur × 5 lipatan), seed 42, 20 epoch, desain B E2-C |
| pembanding berpasangan | checkpoint E2-C seed 42 + snapshot_bn `gabungan_berlapis` tahap 0c: BA 0,6288 (fcim 0,434, fyat 0,723, mbaz 0,582, mdpa 0,776), macro-F1 0,590, recall .808/.597/.481, AUC 0,914, TIDAK LAYAK 5/20 |
| pembanding deskriptif (bukan verdict) | A1 seed 42: BA 0,684, TIDAK LAYAK 3/20 |
| keluaran | metrik per model (BA, macro-F1, recall/porsi kelas, AUC, TIDAK LAYAK, kontrol durasi, train loss); checkpoint epoch 10/20 (tidak di-commit); prob npz; jumlah (α, kelas) per epoch; SHA skrip dan konfigurasi |
| pelaksana | pemilik proyek menjalankan training (sesuai kebiasaan); asisten menyiapkan kode, pemeriksaan statis, dan audit |

## 6. Kriteria go/no-go untuk seed 7 dan 2027

Dinilai pada B1 seed 42 vs baseline E2-C seed 42 (snapshot_bn, kalimat baru). Ini **rekomendasi**; keputusan akhir di
pemilik proyek.

| | syarat |
|---|---|
| **NO-GO** bila salah satu terjadi | (a) futility: BA < 0,5988 (baseline − 0,03) **dan** TIDAK LAYAK ≥ 5; (b) hilang informasi emosi: AUC makro < 0,894 (baseline − 0,02) **atau** rata recall salah satu kelas < baseline − 0,05 (angry < 0,758, happy < 0,547, sad < 0,431); (c) Δ berpasangan rata < 0; (d) gerbang mana pun gagal |
| **GO** | tidak ada butir NO-GO |
| dilaporkan apa pun hasilnya | indikasi K1–K5 dan P1 untuk 20 model, H2 (porsi *angry* fcim, porsi *happy* mbaz, recall *sad*), pola collapse |

## 7. Rancangan evaluasi final (60 model)

Dinilai pada snapshot_bn B1, kalimat baru, 3 seed. Ambang **identik dengan A1**, relatif ke baseline E2-C (0,6493;
fcim 0,4911, fyat 0,7335, mbaz 0,5784, mdpa 0,7944; TIDAK LAYAK 12/60).

| kriteria | syarat |
|---|---|
| K1 | TIDAK LAYAK ≤ 6/60 |
| K2 | BA rata ≥ 0,6793 |
| K3 | fcim ≥ 0,5411 dan mbaz ≥ 0,6284 |
| K4 | fyat ≥ 0,7035 dan mdpa ≥ 0,7644 |
| K5 | sd BA antar 15 model per penutur (sampel, ddof = 1), maks < 0,07 |
| P1 | Δ hafalan tidak "berarti" (BA gabungan 5 lipatan per seed × penutur; d rata ≥ 0,05 dan tanda sama ≥ 10/12 = berarti) |

Verdict, dengan aturan A1 diperjelas tanpa mengubah maknanya:
- **berhasil** = K1–K5 + P1;
- **sebagian** = K1 dan K4 lolos, dan K2 atau K3 gagal (K5 tidak menentukan "sebagian");
- **gagal** = selain itu;
- **tidak sah** = P1 gagal.

Dilaporkan tanpa verdict:
- macro-F1, recall dan porsi per kelas, AUC;
- confusion per penutur;
- sd dalam dan antar seed;
- selisih berpasangan (uji tanda, Wilcoxon, bootstrap klaster seed × penutur **dan** klaster penutur);
- snapshot EMA, kalimat terlihat, kontrol durasi, H2.

Perbandingan B1 vs A1 hanya deskriptif. Tidak ada "pemenang" yang dipilih dari kalimat baru.

**Komputasi dan waktu** (berdasarkan run A1: 73–77 dtk training per model, ± 31–33 menit per 20 model termasuk
evaluasi):

| langkah | perkiraan |
|---|---|
| G3 + 4 cache α (decode ffmpeg 2.399 berkas + STFT + warp) | ± 10–20 menit sekali (perkiraan; waktu build cache asli tidak tercatat) |
| B1-0 (20 model × 4 α, inferensi) | ± 10 menit |
| G1-B (2 model) | ± 3 menit |
| pilot seed 42 | ± 35 menit |
| seed 7 + 2027 | ± 70 menit |
| RAM | ± 0,9 GB untuk 5 cache (float32) + training seperti A1 |
| dependensi | tidak ada yang baru (librosa 1.0.1, numpy, scipy, torch 2.11 CPU di venv lab); tanpa unduhan |

## 8. Rekomendasi

B1 layak dilakukan **sebagai pilot satu seed dengan revisi** terhadap rencana tahap 1. Ekspektasi efeknya kecil, karena
target masalah (rekaman/penutur) hanya sebagian cocok dengan apa yang dimodelkan VTLP (panjang saluran suara).

Revisi yang wajib sebelum mulai:
1. **RNG α terpisah**, dan **G1-B** membuktikan kode B1 dengan α = 1 bit-identik dengan E2-C. Tanpa ini, perbandingan
   berpasangan tidak sah.
2. **B1-0 uji pelestarian label** pada data non-uji, dengan aturan dan rentang cadangan yang dikunci sekarang.
3. **H2 (bias fcim/mbaz)** dipraregistrasi sebagai hasil deskriptif, karena itulah tujuan utama B1.
4. **Perbaikan dari audit A1:** ambang dibaca dari konfigurasi, `assert` pasangan, ddof eksplisit, SHA konfigurasi di
   keluaran run, konfigurasi di-commit sebelum training.
5. K1–K5 dan P1 **tidak** dilonggarkan. K5 tetap < 0,07.

Yang perlu disetujui eksplisit oleh pemilik proyek:
- (1) desain §3 dan rentang α + cadangan;
- (2) aturan B1-0;
- (3) go/no-go §6;
- (4) kriteria final §7;
- (5) penguncian dan commit konfigurasi sebelum training;
- (6) urutan langkah §5.

## Kesimpulan: **LAYAK DENGAN REVISI**
