# E3-C: audit diagnostik kanal rekaman vs penutur (INESCO, SERKecil)

| | |
|---|---|
| sifat | **READ-ONLY.** Tanpa training, fine-tuning, pilot, cache fitur, unduhan, atau dependensi baru |
| prediksi yang dipakai | hanya yang sudah ada: E2-C (snapshot_bn `gabungan_berlapis`, tahap 0c) dan A1 (snapshot_bn) |
| cakupan | semua **2.398** WAV valid diukur |
| pustaka | numpy, scipy, pandas, librosa, soundfile (sudah terpasang) |

Angka berasal dari INESCO: 4 penutur, ucapan akting studio, 3 kelas. Angka ini **bukan** akurasi pengguna nyata. Dengan
4 penutur, semua hubungan di bawah adalah **korelasi**, bukan bukti sebab-akibat.

## 1. Ringkasan eksekutif

**Tiga temuan terkuat**
1. **Ada dua jalur produksi audio yang berbeda, dan pembagiannya persis sama dengan kanal**, bukan dengan gender.
   - Metadata WAV (BWF):
     - fyat dan mdpa (mono): `Pro Tools`, tanggal 31 Mar–4 Apr 2019, struktur chunk `bext/fmt/minf/elm1/data/regn/umid/DGDA`;
     - fcim dan mbaz (stereo): originator kosong, 29 Apr–11 Mei 2019, chunk `JUNK/fmt/fact/bext/acid/data`.
   - Sidik noise di segmen non-ucapan juga mengelompok per jalur: jarak antarpenutur sejalur 0,90 vs segender 2,09.
   - "Stereo" ternyata **dual-mono**: L/R berbeda ≤ 2–5 LSB pada 1.196/1.198 berkas, sehingga downmix tidak mengubah
     sinyal secara material. Pengecualiannya 2 berkas mbaz dengan lonjakan di satu kanal (§4a).
2. **Arah bias (fcim → *angry*, mbaz → *happy*) sudah dapat direproduksi dari F0 saja**, fitur yang praktis kebal
   respons mikrofon. Arah itu hilang bila F0 dinormalkan per penutur.

   | | fcim → angry | mbaz → happy |
   |---|---|---|
   | model E2-C | 0,74 | 0,60 |
   | pusat kelas LOSO memakai F0 saja | 0,67 | 0,49 |
   | F0 dinormalkan per penutur | 0,27 | 0,21 |

   Mekanismenya konsisten dengan **pola ekspresi penutur** relatif terhadap penutur latih:
   - *sad* fcim ber-F0 tertinggi di antara kelasnya (308 Hz, lebih tinggi dari *angry*-nya 290 Hz), sehingga mirip
     "angry" penutur lain;
   - *angry* mbaz ber-F0 rendah (238 Hz vs 290–312 Hz pada penutur lain), sehingga mirip "happy" penutur lain.

   Di dalam sel yang sama, korelasi probabilitas bias dengan F0 sangat kuat:
   - mbaz *angry*: P(happy) vs F0 ρ = −0,75;
   - fcim *sad*: P(angry) vs F0 ρ = +0,52.
3. **Kanal/sesi tetap tidak bisa dikesampingkan, dan emosi berimpit dengan blok produksi.**
   - Di dalam setiap penutur, tiap emosi direkam/diekspor dalam blok tanggal-jam tersendiri.
   - Fitur "noise non-ucapan" juga mereproduksi bias (fcim 0,52; mbaz 0,64), karena ikut membawa jejak emosi/sesi.
     Contohnya level noise di tepi ucapan (η² emosi dalam penutur 0,16).
   - Pada kelas *happy*, satu-satunya kelas yang direkam lintas ≥ 2 tanggal, efek tanggal terhadap prediksi model
     **kecil** (selisih rata P(angry) antar tanggal ≤ 0,11) dan sebagian besar tidak signifikan setelah Bonferroni.

**Kesimpulan:** bukti **lebih mendukung faktor penutur (ekspresi/F0 relatif) sebagai penjelas utama arah bias**, karena
arah itu muncul dari fitur yang kebal kanal. **Kontribusi kanal/sesi belum bisa dipisahkan** dan tidak bisa dibuktikan
nol, karena penutur ≡ jalur produksi dan emosi ≡ blok sesi. Keduanya bisa berinteraksi.

## 2. Provenans dan SHA sumber

| sumber | SHA-256 |
|---|---|
| `data/inesco/manifest.csv` | `cf15808e…cb598` |
| `app/audio.py` (dipakai apa adanya) | `1b9e42c8…fe9b1` |
| prob E2-C `e3a_tahap0c/prob/*.npz` (60) | sidik daftar `cd64932fc977311f` |
| prob A1 `e3b_a1/prob/*.npz` (60) | sidik daftar `c14b085f4380c08b` |
| `analisis_kanal.py` | `07bb7a38…2fc` |
| `analisis_sesi.py` | `22cd44bc…e1a` |
| `analisis_tambahan.py` | `0d1d38c1…35e0c` |
| `metadata_riff.py` | `a2da0ad6…58073` |
| `hasil_per_ucapan.csv` (2.398 baris) | `4288260c…1628` |
| `t0_metadata_riff_per_berkas.csv` | `d1e5f9bd…352b` |

Commit repo saat audit: `44e46cf`. Lingkungan: venv lab (Python 3.12.16, librosa 1.0.1, numpy 2.5.5, pandas 3.1.1).

## 3. Metode dan rumus

Cara mereproduksi, dari folder `backend`:
```
python -I .../e3c_audit_kanal/metadata_riff.py
python -I .../analisis_kanal.py ukur        # ± 12 menit
python -I .../analisis_kanal.py analisis
python -I .../analisis_tambahan.py
python -I .../analisis_sesi.py
```

**A. Metadata dan kanal**, dari WAV mentah (soundfile, 44,1 kHz):
- Format: sr, kanal, subtype (bit), jumlah sampel, durasi.
- Level: peak dBFS = 20·log₁₀ max|x|; RMS dBFS; DC = rata sampel.
- Clipping: porsi sampel dengan |x| ≥ 1 − 1/32768.
- Stereo:
  - identik persis (`array_equal`);
  - porsi sampel L ≠ R;
  - maks |L−R| dalam LSB (×32768);
  - korelasi L/R;
  - rasio energi L/R (dB);
  - maks |rata(L,R) − L| dalam LSB, yaitu dampak downmix.
- Noise:
  - noise floor = persentil 10 RMS frame 20 ms (dBFS);
  - rentang dinamis = p95 − p10;
  - segmen non-ucapan = sampel di luar `voiced_bounds` produksi (−35 dB relatif frame terkeras), dihitung pada sr asli;
  - pada segmen itu: RMS, PSD Welch, porsi energi per pita (20–250, 250–1k, 1–4k, 4–8k, 8–16k, 16–22 kHz; dB), dan
    puncak hum 45–65 Hz relatif median 70–400 Hz.

**B. Sinyal yang dilihat model**, lewat jalur produksi `decode_bytes` → `voiced_bounds` → `peak_normalize`, 16 kHz:
- Level sebelum normalisasi puncak: peak/RMS segmen bersuara. Ini **campuran gain kanal dan usaha vokal**.
- Setelah normalisasi: RMS, crest factor.
- Spektrum (STFT n_fft 400, hop 160, sama dengan model): centroid, bandwidth, rolloff 85%, ZCR, porsi energi per pita
  (0–0,5; 0,5–1; 1–2; 2–4; 4–8 kHz).
- Jeda: porsi frame 20 ms < maks − 30 dB.
- F0: `librosa.pyin` 60–600 Hz → median Hz, IQR semiton, porsi voiced.

**C. Kesalahan model.**
- Prediksi kalimat baru dari 3 seed × 20 model per lengan: setiap ucapan muncul tepat 1× per seed (diverifikasi
  `assert`).
- Confusion per penutur dijumlah atas 3 seed.
- Korelasi Spearman antara fitur dan P(kelas bias) **di dalam sel (penutur, label benar)**, sehingga perbedaan label
  tidak dikira perbedaan penutur.
- Ada 216 uji; Bonferroni dilaporkan.

**D. Pemisah hipotesis tanpa training.**
- **Jarak antarpenutur per keluarga fitur.** Pusat per penutur = rata pusat per emosi (komposisi label disamakan).
  Fitur di-z-score global, lalu dihitung jarak Euclid.
- **Pusat kelas leave-one-speaker-out.**
  - Fitur di-z-score dengan statistik 3 penutur lain.
  - Pusat kelas = rata z per emosi pada 3 penutur itu.
  - Tiap ucapan penutur uji diberi kelas terdekat.
  - **Tidak ada parameter yang dioptimasi.** Ini alat deskriptif untuk melihat keluarga fitur mana yang **sudah**
    menghasilkan arah bias yang sama dengan model.
  - Varian "dinormalkan per penutur" memakai statistik penutur uji sendiri (transduktif), untuk menguji apakah bias
    adalah offset tingkat penutur.
- **Sesi = (penutur, tanggal `bext`).** Diuji hanya di kelas *happy* (emosi tetap), memakai Kruskal–Wallis.

## 4. Hasil

### 4a. Metadata audio (2.398 berkas, `t1`, `t0`)

| penutur | gender | kanal | format | jalur (BWF) | tanggal `bext` | berkas clipping | L/R |
|---|---|---|---|---|---|---|---|
| fcim | F | 2 | PCM 16, 44,1 kHz | tanpa nama + `acid` | 3–4 Mei 2019 | 0 | beda ≤ 5 LSB di semua berkas; ± 50% sampel beda; korelasi 1,0000 |
| mbaz | M | 2 | PCM 16, 44,1 kHz | tanpa nama + `acid` | 29 Apr–11 Mei 2019 | 1 | ≤ 2 LSB kecuali `mbaz_a381` (32.767 LSB) dan `mbaz_s584` (27.647 LSB): lonjakan di satu kanal |
| fyat | F | 1 | PCM 16, 44,1 kHz | Pro Tools | 31 Mar–2 Apr 2019 | 15 (10 angry, 5 happy) | – |
| mdpa | M | 1 | PCM 16, 44,1 kHz | Pro Tools | 1–4 Apr 2019 | 69 (68 angry, 1 sad) | – |

Catatan:
- DC offset ≤ 4·10⁻⁴ di semua berkas.
- Downmix: selisih rata(L,R) − L ≤ 2,5 LSB kecuali dua berkas mbaz di atas.
- Tanggal `bext` dapat berarti waktu ekspor atau penyuntingan, bukan waktu rekam.

Blok tanggal per emosi (`t0_metadata_riff_ringkas.csv`):

| penutur | blok |
|---|---|
| fcim | *happy* 3–4 Mei; *angry* 4 Mei 10.00–13.11; *sad* 4 Mei 13.15–17.04 |
| fyat | *happy* 31 Mar + 2 Apr; *angry* 2 Apr 18.07–18.56; *sad* 2 Apr 18.56–19.27 |
| mbaz | *happy* 5 tanggal; *angry* 2 Mei; *sad* 2–3 Mei |
| mdpa | *happy* 1–2 Apr; *angry* 2 + 4 Apr; *sad* 4 Apr |

### 4b. Karakteristik sinyal per penutur × emosi

Median, `t2`:

| penutur | emosi | level pra-norm (dBFS) | noise floor p10 | noise non-ucapan | F0 (Hz) | centroid (Hz) | rolloff 85% | jeda | durasi (dtk) |
|---|---|---|---|---|---|---|---|---|---|
| fcim | angry | −18,5 | −78,4 | −67,2 | 290 | 1.676 | 2.921 | 0,12 | 1,90 |
| fcim | happy | −25,6 | −77,1 | −71,2 | 246 | 1.551 | 2.662 | 0,13 | 2,52 |
| fcim | sad | −21,1 | −78,6 | −68,5 | **308** | 1.703 | 3.025 | 0,14 | 3,25 |
| fyat | angry | −21,8 | −73,1 | −63,7 | 312 | 1.584 | 2.839 | 0,13 | 2,17 |
| fyat | happy | −27,3 | −67,6 | −63,2 | 203 | 1.257 | 2.330 | 0,20 | 3,12 |
| fyat | sad | −29,8 | −66,7 | −62,6 | 259 | 1.239 | 2.284 | 0,27 | 4,03 |
| mbaz | angry | −17,8 | −78,7 | −68,1 | **238** | 1.854 | 3.481 | 0,15 | 1,81 |
| mbaz | happy | −25,6 | −78,7 | −72,5 | 184 | 1.658 | 3.065 | 0,16 | 2,50 |
| mbaz | sad | −29,2 | −79,8 | −74,1 | 168 | 1.488 | 2.652 | 0,16 | 2,82 |
| mdpa | angry | −18,6 | −88,8 | −62,3 | 292 | 2.040 | 4.031 | 0,08 | 1,86 |
| mdpa | happy | −27,9 | −83,4 | −66,8 | 175 | 1.378 | 2.574 | 0,10 | 2,58 |
| mdpa | sad | −27,0 | −88,8 | −68,6 | 181 | 1.315 | 2.479 | 0,10 | 3,22 |

η² (porsi variasi; `t3`, petikan):

| fitur | penutur | emosi dalam penutur | stereo vs mono | gender |
|---|---|---|---|---|
| noise floor p10 | **0,344** | 0,049 | 0,003 | 0,205 |
| noise non-ucapan RMS | **0,393** | 0,162 | 0,330 | 0,062 |
| noise 8–16 kHz | **0,375** | 0,013 | **0,364** | 0,004 |
| level pra-norm RMS | 0,107 | **0,536** | 0,061 | 0,002 |
| F0 median | 0,265 | **0,347** | 0,000 | 0,241 |
| centroid | 0,141 | 0,255 | 0,089 | 0,031 |
| energi 0–500 Hz | 0,115 | **0,410** | 0,025 | 0,006 |

Tafsiran: noise floor dan noise pita atas terutama milik penutur/jalur. Level, F0, dan bentuk spektrum terutama milik
emosi. Noise 8–16 kHz (tidak terlihat model, karena model hanya ≤ 8 kHz) adalah sidik jalur yang paling bersih
(η² kanal 0,364 ≈ η² penutur 0,375).

### 4c. Efek kanal

Jarak antarpenutur (`t4`):

| keluarga | fcim–mbaz (stereo) | fyat–mdpa (mono) | fcim–fyat (F) | mbaz–mdpa (M) | rata sejalur | rata segender |
|---|---|---|---|---|---|---|
| noise non-ucapan | 1,02 | 0,77 | 2,22 | 1,95 | **0,90** | 2,09 |
| level rekaman | 0,55 | 2,23 | 1,29 | 1,28 | 1,39 | 1,28 |
| vokal | 1,42 | 1,32 | 1,36 | 0,68 | 1,37 | 1,02 |
| spektral ucapan | 1,51 | 2,20 | 2,26 | 0,77 | 1,86 | 1,52 |

- **Noise mengelompok per jalur:** dua lingkungan rekaman yang terukur, sejalan dengan metadata.
- **Vokal dan spektral ucapan mengelompok per gender** pada laki-laki (mbaz–mdpa dekat), tidak per jalur.

Karakteristik kanal per emosi di dalam penutur (`t5`):
- noise floor relatif stabil antar emosi (selisih ≤ 6,4 dB; terbesar fyat);
- level pra-normalisasi berubah besar per emosi (*angry* tertinggi), dan ini usaha vokal;
- clipping hampir hanya pada *angry* jalur Pro Tools.

### 4d. Hubungan dengan kesalahan model

Confusion snapshot_bn kalimat baru, dijumlah 3 seed (`t6`):

| penutur | lengan | recall A / H / S | kesalahan dominan |
|---|---|---|---|
| fcim | E2-C | .984 / .359 / **.131** | sad → angry 513/597; happy → angry 396/633 |
| fcim | A1 | .970 / .512 / **.298** | sad → angry 419/597; happy → angry 283/633 |
| mbaz | E2-C | .446 / .963 / **.325** | sad → happy 403/597; angry → happy 301/570 |
| mbaz | A1 | .572 / .946 / **.405** | sad → happy 355/597; angry → happy 230/570 |
| fyat | E2-C / A1 | .846/.638/.717 · .805/.641/.834 | menyebar |
| mdpa | E2-C / A1 | .977/.629/.777 · .968/.654/.735 | happy → sad |

Porsi prediksi kelas bias pada label lain:

| | fcim → angry | mbaz → happy | fyat → angry | mdpa → happy |
|---|---|---|---|---|
| E2-C | 0,739 | 0,603 | 0,160 | 0,075 |
| A1 | 0,571 | 0,501 | 0,124 | 0,113 |
| E2-C EMA | 0,438 | 0,527 | 0,166 | 0,102 |

**Korelasi di dalam sel** (Spearman, `t7`; 216 uji, Bonferroni):

| sel | fitur | ρ (E2-C / A1) | keluarga |
|---|---|---|---|
| mbaz *angry*, P(happy) | F0 median | **−0,75 / −0,69** | vokal |
| fcim *sad*, P(angry) | level pra-norm RMS | +0,60 / +0,59 | level (vokal + gain) |
| fcim *sad*, P(angry) | rentang dinamis | +0,57 / +0,52 | level |
| fcim *sad*, P(angry) | F0 median | +0,52 / +0,43 | vokal |
| mbaz *angry*, P(happy) | level pra-norm RMS | −0,47 / −0,46 | level |
| fcim *happy*, P(angry) | F0 median | +0,35 / +0,36 | vokal |
| fitur noise non-ucapan (64 uji) | – | 1 dari 64 lolos Bonferroni (fcim *sad*, noise RMS, ρ 0,28, A1) | kanal |

Polanya tetap terlihat setelah kelas emosi dipisah. Ucapan *sad* fcim yang lebih tinggi nadanya dan lebih keras lebih
sering dibaca *angry*. Ucapan *angry* mbaz yang lebih rendah nadanya dan lebih pelan lebih sering dibaca *happy*.

**Pusat kelas LOSO** (`t8`, `t10`): porsi kelas bias pada label lain.

| keluarga fitur | fcim → angry | mbaz → happy | fyat → angry | mdpa → happy | recall rata |
|---|---|---|---|---|---|
| **F0 saja** (kebal mikrofon) | **0,673** | **0,488** | 0,283 | 0,419 | 0,495 |
| F0, dinormalkan per penutur | 0,271 | 0,208 | 0,171 | 0,175 | 0,609 |
| vokal (8 fitur) | 0,544 | 0,429 | 0,095 | 0,249 | – |
| vokal, dinormalkan per penutur | 0,193 | 0,231 | 0,161 | 0,219 | – |
| noise non-ucapan | 0,522 | **0,638** | 0,334 | 0,039 | 0,418 |
| noise, dinormalkan per penutur | 0,302 | 0,188 | 0,278 | 0,219 | 0,467 |
| level | 0,368 | 0,440 | 0,044 | 0,298 | 0,524 |
| spektral ucapan | 0,456 | 0,116 | 0,034 | 0,213 | 0,551 |

- F0 saja sudah menghasilkan arah bias model. Normalisasi per penutur menghapusnya, dan **akurasinya naik** (0,495 →
  0,609). Ini konsisten dengan keberhasilan AdaBN (E2-C) sebagai koreksi offset tingkat penutur.
- Noise non-ucapan juga mereproduksi arah bias, tetapi daya pisah emosinya hampir acak (recall 0,418), dan "noise" ini
  ikut membawa jejak emosi/sesi. Ini **bukan** bukti bahwa model memakai kanal.

### 4e. Sesi (tanggal `bext`) dengan emosi tetap: hanya kelas *happy* (`t9`)

| penutur | sesi *happy* | beda fitur antar sesi (Bonferroni < 0,05) | beda prediksi model antar sesi |
|---|---|---|---|
| fcim | 3 Mei (93), 4 Mei (118) | tidak ada | P(angry) A1 0,41 vs 0,46 (p 0,044, tidak lolos Bonferroni) |
| fyat | 31 Mar (100), 2 Apr (111) | noise RMS (−62,8 vs −63,6 dB) | P(angry) 0,26 vs 0,16 (p 0,007, tidak lolos) |
| mbaz | 29 Apr (20), 30 Apr (72), 1 Mei (114) | level pra-norm, peak, rentang dinamis, noise 4–8 kHz, jeda, durasi | P(angry) 0,09 / 0,04 / 0,02 (lolos Bonferroni; efek absolut kecil) |
| mdpa | 1 Apr (200), 2 Apr (11) | tidak ada | tidak ada |

Sesi bisa menggeser fitur kanal/level, tetapi pengaruhnya pada prediksi model kecil dibanding besarnya bias (0,50–0,74).

## 5. Keteridentifikasian faktor

| faktor | status | alasan |
|---|---|---|
| penutur vs jalur rekaman (stereo/mono, Pro Tools/lainnya) | **terkonfounded** | setiap penutur hanya satu jalur; tiap jalur hanya 2 penutur |
| penutur vs gender | **terkonfounded** (2 per gender) | perbandingan sejalur-beda-gender dan segender-beda-jalur hanya **dapat diamati**, tidak dapat diuji |
| jalur vs sesi/tanggal/studio | **terkonfounded** | dua kampanye (Mar–Apr vs Apr–Mei 2019); kelompok teater (Surabaya/Bandung) per penutur tidak didokumentasikan |
| emosi vs isi kalimat | **terkonfounded** | nomor kalimat terikat emosi (teks saja 0,633, E2-C) |
| emosi vs blok sesi di dalam penutur | **terkonfounded** untuk *angry*/*sad*; **dapat diuji sebagian** untuk *happy* (≥ 2 tanggal) | §4e |
| karakteristik vokal (F0) vs mikrofon | **dapat diuji sebagian** | F0 praktis kebal respons mikrofon, sehingga reproduksi bias oleh F0 adalah bukti bahwa faktor non-kanal cukup untuk menghasilkan arah bias; **tidak** membuktikan model memakai F0 |
| bentuk spektrum vokal (formant) vs respons mikrofon | **tidak dapat disimpulkan dari INESCO** | perlu penutur sama di mikrofon berbeda atau sebaliknya; pelacak formant tidak terpasang |
| downmix stereo → mono | **dapat diuji: tidak material** | ≤ 2–5 LSB (kecuali 2 berkas mbaz) |
| clipping sebagai isyarat label | **hanya dapat diamati** | clipping terkumpul di *angry* jalur Pro Tools (mdpa 68, fyat 10) |

## 6. Keterbatasan

- 4 penutur. Semua kesimpulan antarpenutur bersifat korelasional.
- Tanggal `bext` mungkin waktu ekspor, bukan waktu rekam.
- Segmen "non-ucapan" pendek dan dapat berisi napas atau ekor gema. Fitur noise karena itu bukan sidik kanal yang
  murni (η² emosi dalam penutur noise RMS 0,16).
- F0 dari `pyin` dapat salah pada suara kasar/berteriak (*angry*). Nilai median per ucapan dipakai untuk meredam.
- Analisis pusat kelas bukan model SER. Analisis ini menunjukkan informasi apa yang **cukup** untuk menghasilkan arah
  bias, bukan isyarat apa yang **dipakai** SERKecil.
- **Tidak dapat dilakukan tanpa dependensi atau data baru:**
  - pelacakan formant (parselmouth/pyworld tidak terpasang);
  - pembacaan transkripsi kalimat (`INESCO_sentences.xls` butuh `xlrd`);
  - pemisahan penutur dan mikrofon (butuh data multi-mikrofon).

## 7. Kesimpulan (tidak melebihi bukti)

1. **Dua jalur rekaman berbeda itu nyata dan terukur** (metadata + sidik noise), dan berimpit sempurna dengan pasangan
   penutur tersulit (fcim, mbaz).
2. **Arah bias model dapat dijelaskan oleh pola F0/usaha vokal penutur relatif terhadap penutur latih, tanpa informasi
   kanal.** Bukti ini lebih kuat daripada bukti untuk kanal:
   - F0 kebal mikrofon dan mereproduksi arah bias;
   - korelasi F0 di dalam sel paling kuat (|ρ| 0,52–0,75);
   - fitur noise hanya 1/64 uji yang lolos Bonferroni.
3. **Belum bisa dibuktikan** bahwa model **memakai** F0, atau bahwa kanal **tidak** berperan. Faktor penutur, jalur,
   sesi, dan isi kalimat tidak bisa dipisahkan sepenuhnya di INESCO.

## 8. Rekomendasi (kecil, informatif, tanpa augmentasi baru)

Semua butir di bawah perlu persetujuan dan tidak memerlukan training.

1. **Uji kontrafaktual kanal pada checkpoint yang ada** (inferensi saja). Pada ucapan fcim/mbaz, terapkan transformasi
   **khas kanal saja** ke arah jalur Pro Tools:
   - samakan noise floor (tambah noise berwarna setara p10 jalur mono);
   - samakan kemiringan spektrum rata-rata non-ucapan.

   Lalu ukur pergeseran porsi bias.
   - Bila bias hampir tidak berubah, kontribusi kanal kecil.
   - Bila turun besar, kanal berperan.

   Tidak mengubah F0 maupun formant. Biaya: inferensi 20 model, ± 10 menit.
2. **Uji ketergantungan model pada F0** (inferensi saja). Bandingkan prediksi model pada subset ucapan fcim/mbaz yang
   F0-nya paling mirip penutur latih (berdasarkan `hasil_per_ucapan.csv`) dengan subset yang paling jauh, pada label
   yang sama. Ini memperluas §4d tanpa transformasi audio.
3. **Data lokal yang sudah ada untuk memisahkan penutur dari kanal:**
   - RAVDESS (24 aktor, satu studio/rantai) dan indo_actor (840 berkas) tersedia di `backend/data/`;
   - bias arah per aktor pada data satu-kanal akan menunjukkan apakah faktor penutur saja cukup menghasilkan pola
     serupa;
   - ini butuh rencana terpisah (domain/bahasa berbeda).
4. **Catatan data:** dua berkas mbaz (`mbaz_a381`, `mbaz_s584`) memiliki lonjakan di satu kanal. Sebaiknya ditandai
   pada eksperimen berikutnya, tidak dihapus diam-diam.

## 9. Berkas yang dibuat dan bukti tidak ada berkas lama berubah

Semua berkas baru ada di `backend/data/eksperimen/ser_inesco/e3c_audit_kanal/`:

| berkas | isi |
|---|---|
| `AUDIT_DIAGNOSTIK_KANAL.md` | laporan ini |
| `metadata_riff.py` → `t0_metadata_riff_per_berkas.csv`, `t0_metadata_riff_ringkas.csv` | metadata BWF |
| `analisis_kanal.py` → `hasil_per_ucapan.csv`, `log_ukur.txt`, `t1`–`t8`, `ringkasan_analisis.json` | pengukuran 2.398 berkas + analisis |
| `analisis_tambahan.py` → `t10_pusat_kelas_keluarga_murni.csv`, `t10_ringkas.json` | keluarga fitur murni |
| `analisis_sesi.py` → `t9_sesi_happy.csv`, `t9_sesi_ringkas.json` | efek sesi |

Integritas:
- **Folder lama:** sidik SHA-256 sembilan folder eksperimen lama sama dengan `e3b_a1/a1_42.json`.
- **Git:** `git status --short` kosong; tidak ada berkas terlacak yang berubah (folder baru di-gitignore).
- **Skrip audit:** tidak mengimpor torch dan tidak memuat atau melatih model; prediksi hanya dibaca dari npz.
- **Cache:** tidak ada cache fitur baru. `run/cache/` B1 sudah ada sejak B1-0 dan tidak disentuh.
- **B1:** konfigurasi dan persetujuan B1 tidak berubah.
