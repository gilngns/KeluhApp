# E3-B B1 (VTLP): dihentikan di gerbang B1-0

| | |
|---|---|
| status | **B1 DIHENTIKAN** sebelum training. Uji pelestarian label B1-0 **GAGAL** menurut aturan yang dikunci |
| training | G1-B, pilot, dan seed lain **tidak** dijalankan. **Tidak ada model B1 yang dilatih** |
| notebook | `e3b_b1_vtlp.ipynb` |
| konfigurasi | `konfigurasi_b1.json`, dikunci dan di-commit di `f9567a1` sebelum langkah berat (SHA `d03786aa…`, sama dengan yang tercatat di status B1-0) |
| rencana | `AUDIT_RENCANA_B1_VTLP.md` |

Angka berasal dari INESCO (4 penutur, ucapan akting) dan bukan akurasi pengguna nyata.

## 1. Urutan yang dijalankan (pemilik proyek, 3 Des 2026)

| tahap | status | catatan |
|---|---|---|
| bagian0 | LOLOS | SHA rujukan cocok; kriteria final identik A1; 10 folder lama tidak berubah |
| bagian1 | LOLOS | split E2-C; 60 pasangan `latih_sha` identik E2-C; himpunan B1-0 terpisah dari penutur uji dan data latih |
| vtlp_uji | LOLOS | W(1) identitas; peta monoton, Nyquist tetap; sinus 1 kHz bergeser sesuai α (± 1 bin); α = 1 identik cache pada 24 ucapan |
| g3_cache | LOLOS | α = 1 lewat pipeline VTLP **identik** dengan `cache_logmel64.npz` untuk **2.398/2.398** ucapan (selisih maks 0,0); 183 dtk; cache α 0,95 dan 1,05 dibuat (sidik `f932f12b…`, `2606ecc6…`) |
| **b1_0** | **GAGAL** | lihat §2 |
| g1b, pilot_42, gonogo_42, seed_7, seed_2027, final | tidak dijalankan | gerbang menolak; persetujuan `g1b` dan seterusnya tetap `false` |

## 2. Hasil B1-0

**Himpunan uji:** checkpoint E2-C seed 42 (20 model), snapshot_bn `gabungan_berlapis` dari jendela latih α = 1, diuji
pada ucapan **penutur latih di lipatan kalimat g**. Ucapan ini tidak dilatih dan bukan penutur uji.

**Aturan terkunci:** untuk setiap α uji, rata BA turun ≤ 0,05 **dan** rata recall tiap kelas turun ≤ 0,10.

| α | BA | BA turun | recall angry | turun | recall happy | turun | recall sad | turun | hasil |
|---|---|---|---|---|---|---|---|---|---|
| 1,00 | 0,895 | – | 0,940 | – | 0,844 | – | 0,901 | – | acuan |
| **0,95** | 0,835 | **0,060** | 0,761 | **0,179** | 0,799 | 0,045 | 0,945 | −0,044 | **GAGAL** (BA dan angry) |
| 1,05 | 0,869 | 0,026 | 0,855 | 0,085 | 0,829 | 0,015 | 0,924 | −0,023 | lolos |

**Konsistensi.**
- BA di α = 0,95 lebih rendah daripada α = 1 pada **20/20 model**, dan polanya sama di keempat penutur ucapan.
- Penurunan recall *angry* pada α = 0,95: fcim 0,917 → 0,685, fyat 0,926 → 0,714, mbaz 0,942 → 0,740, mdpa 0,974 →
  0,904.

**Arah kesalahan.**
- Pada α = 0,95, porsi prediksi *sad* naik (0,324 → 0,390) dan *angry* turun (0,347 → 0,257).
- Menggeser spektrum ke bawah 5% membuat ucapan marah lebih sering dibaca sebagai sedih/senang.
- Warp ini **mengubah isyarat yang dipakai model untuk emosi**. Ini risiko yang sudah dicatat di rencana §2 butir 4:
  VTLP ikut menggeser harmonik/F0, padahal F0 di INESCO lebih membawa emosi daripada penutur.

**Ini bukan artefak pipeline:**
- α = 1 identik bit per bit dengan cache lama di seluruh 2.398 ucapan (G3);
- BA acuan 0,895 wajar untuk penutur yang dikenal model pada kalimat baru;
- penurunan terjadi konsisten di semua model dan penutur.

## 3. Keputusan

Sesuai aturan terkunci, B1-0 GAGAL berarti **B1 dihentikan**. Rentang cadangan {0,95; 1,05} sudah yang paling sempit
yang disetujui, sehingga tidak ada rentang lain yang boleh dicoba tanpa praregistrasi baru.

- Tidak ada verdict K1–K5 untuk B1, karena tidak ada model yang dilatih.
- Data penutur uji (kalimat baru) **tidak** dipakai di tahap mana pun.
- Varian asimetris α = {1,00; 1,05} lolos B1-0 secara teknis, tetapi **tidak** diusulkan:
  - itu bukan lagi variasi penutur yang simetris, melainkan pergeseran distribusi satu arah;
  - memilihnya setelah melihat B1-0 adalah keputusan yang bergantung pada data, sehingga butuh praregistrasi baru.

## 4. Catatan proses (untuk audit)

1. **Perbaikan kode setelah penguncian:** sel 2.3 diperbaiki karena MemoryError.
   - `z["flat"]` dibaca ulang dari `.npz` pada setiap iterasi.
   - Sekarang dibaca sekali (`flat_a, pj_a = z["flat"], z["panjang"]`).
   - Perubahan ini hanya mengubah cara memuat cache, tidak mengubah nilai fitur, sidik cache, konfigurasi, atau aturan
     B1-0.
   - Konfigurasi tidak berubah: SHA saat B1-0 = SHA di `f9567a1`.
2. Status setiap tahap (`run/status/*.json`) mencatat SHA konfigurasi, SHA persetujuan, dan SHA kode notebook saat
   dijalankan.
3. Cache VTLP (`run/cache/`, ± 331 MB) **tidak** di-commit karena terlalu besar. Cache ini dapat dibuat ulang lewat sel
   2.2, dengan sidik dan SHA tercatat di `run/status/g3_cache.json`.
4. Koreksi kecil: dokumen sebelumnya (tahap 1, pengaman A1, rencana B1) menulis "2.399 ucapan". Yang benar **2.398**.
   Tidak ada angka hasil yang terpengaruh.

## 5. Implikasi untuk E3-B

- VTLP dalam bentuk ini tidak bisa dipakai sebagai augmentasi yang aman label pada INESCO.
- Sisa masalah yang terlihat di A1 (fcim tertarik ke *angry*, mbaz ke *happy*) paling mungkin terkait rekaman.
  Kedua penutur itu direkam stereo dual-mono, dan VTLP memang tidak menyasar rekaman.
- Langkah berikutnya, bila ada, butuh rencana dan persetujuan baru.
