# E3-B A1 (CMVN per pita): pengaman metodologis

Ditulis **sebelum** model A1 pertama dilatih. Isinya mengikat bersama `konfigurasi.json` folder ini, yang berstatus
dikunci. Perubahan setelah hasil terlihat harus dilaporkan dan disetujui pemilik proyek lebih dulu.

## 1. Beda CMN baseline dan CMVN per pita

Notasi: x = log-mel satu ucapan, berukuran 64 pita × T frame. μ_p(x) dan σ_p(x) = rata dan simpangan pita p di
seluruh T frame ucapan itu.

| | baseline E2-C (CMN) | A1 (CMVN per pita) |
|---|---|---|
| per ucapan | x − μ_p(x) | (x − μ_p(x)) / (σ_p(x) + 1e-5) |
| yang dihapus | rata per pita: tingkat energi dan bentuk spektrum jangka panjang | rata per pita **dan** skala variasi per pita (dinamika/kontras di dalam pita) |
| yang tetap | bentuk dan skala kontur di setiap pita | bentuk kontur di setiap pita, tetapi skalanya disamakan (sd = 1) |
| sesudahnya | z-score global per pita: (· − μ_latih) / σ_latih | sama; μ_latih dan σ_latih dihitung dari data latih **yang sudah di-CMVN** (≈ 0 dan ≈ 1) |

- σ_p(x) memakai simpangan populasi (`numpy.std`, ddof = 0) dalam float32. ε = 1e-5 sama dengan ε statistik global.
- Pemeriksaan data (tanpa training) atas 2.399 ucapan × 64 pita: σ_p terkecil 0,82 (persentil 0,1 = 1,37) dan
  |nilai CMVN| maksimum 7,7. ε tidak pernah dominan, dan tidak ada pita yang meledak.

## 2. Posisi CMVN dalam preprocessing

```
audio → app.audio.decode_bytes → voiced_bounds → peak_normalize → log-mel 64 (cache_logmel64.npz, TIDAK berubah)
      → [per ucapan, seluruh frame] CMN (baseline)  |  CMVN per pita (A1)        ← satu-satunya titik perubahan
      → z-score global dari indeks latih
      → potong 150 frame (training: acak; pendek diulang) + SpecAugment (training)
        | jendela geser 150/75 (evaluasi, snapshot_bn)
```

Implementasi:
- Di notebook, `normalisasi(x, stat) = (cmn(x) − stat[0]) / stat[1]` dan `statistik_normalisasi(idx)` memanggil
  `cmn` yang sama.
- Kode A1 mengambil fungsi-fungsi notebook apa adanya lewat AST dan hanya mengganti `cmn` di ruang nama lengan A1.
  Akibatnya training (`SetUcapan`), statistik global, jendela evaluasi, dan jendela snapshot_bn **semuanya** memakai
  CMVN secara konsisten.
- Statistik per ucapan dihitung pada ucapan utuh **sebelum** dipotong atau diulang, sama dengan CMN baseline.
- SpecAugment diterapkan **setelah** normalisasi, sama dengan baseline. Masker bernilai 0 = rata global.

## 3. CMN lama tetap dipakai atau digantikan?

**Digantikan.** CMVN per pita sudah mencakup pengurangan rata per pita, jadi CMN tidak dijalankan dua kali. Di lengan
A1, langkah normalisasi per ucapan sama dengan CMN baseline **ditambah** pembagian σ_p(x). Tidak ada perubahan lain:
- cache fitur sama;
- z-score global tetap ada;
- potongan, SpecAugment, bobot kelas, optimizer, seed, epoch, dan split sama.

## 4. Risiko hilangnya informasi emosi

Dari analisis tahap 1 (`e3b_tahap1/analisis/`):
- σ_p per ucapan (yang dibuang A1) dijelaskan terutama oleh penutur/rekaman: η² 0,23 vs emosi 0,04; emosi di dalam
  penutur 0,05.
- Risikonya **kecil tetapi tidak nol**. Emosi bisa membawa perbedaan dinamika per pita (mis. kontras energi pada
  ucapan marah).
- Bentuk kontur waktu dan pola antar pita di dalam ucapan tetap ada; yang hilang hanya skala absolut per pita.

Tanda yang akan dibaca bila informasi emosi hilang:
- recall per kelas turun tidak merata (terutama angry, yang dinamikanya paling besar);
- AUC makro turun;
- BA turun juga pada fyat dan mdpa, penutur yang sudah baik (kriteria K4).

## 5. Pembanding agar kenaikan dapat dikaitkan dengan CMVN

1. **Pasangan.** Setiap model A1 dipasangkan dengan checkpoint E2-C yang seed, penutur uji, lipatan kalimat, indeks
   latih, inisialisasi (torch.manual_seed(seed)), urutan batch, potongan acak, dan SpecAugment-nya sama.
   - Dengan demikian, satu-satunya perbedaan adalah fungsi normalisasi per ucapan, beserta statistik global yang
     mengikutinya.
   - Keduanya dievaluasi dengan kode evaluasi yang sama: estimator BN `gabungan_berlapis` dari tahap 0c, jendela
     150/75, metrik dan kontrol durasi E2-C.
2. **Gerbang G1** membuktikan klaim di atas. Pipeline baru dengan lengan *kontrol* (CMN) harus menghasilkan bobot
   epoch 10 dan 20 **identik bit per bit** dengan checkpoint E2-C untuk 42/B_fcim_g0 dan 7/B_mbaz_g2, juga statistik
   normalisasi yang identik.
   - Bila G1 gagal, perbandingan berpasangan dengan checkpoint E2-C **tidak sah**. Run berhenti dan penyebabnya
     dilaporkan; tidak diperbaiki diam-diam.
   - Probabilitas snapshot (EMA) dan snapshot_bn `gabungan_berlapis` model G1 juga dibandingkan dengan prob tersimpan
     E2-C dan tahap 0c, sebagai bukti bahwa jalur evaluasi sama.
3. **Pembanding verdict:** snapshot_bn `gabungan_berlapis` E2-C (0,6493; TIDAK LAYAK 12/60; seed 42: 0,6288, TL 5).
   snapshot EMA (0,5946) hanya deskriptif.
4. **Yang tidak bisa dipisahkan:**
   - Penutur ≡ kanal (fcim/mbaz stereo, fyat/mdpa mono). Kenaikan bisa berasal dari ketahanan terhadap rantai
     rekaman, bukan fisiologi penutur.
   - Isi kalimat terikat emosi (teks saja 0,633). P1 (Δ hafalan) menjadi pengaman.
