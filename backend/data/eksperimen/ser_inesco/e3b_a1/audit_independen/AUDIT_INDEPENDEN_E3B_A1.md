# Audit independen E3-B A1 (CMVN per pita), commit `edbf5e2`

**Sifat audit:** read-only. Working tree = `edbf5e2` (`git status` bersih sebelum dan sesudah audit). Semua angka
dihitung ulang dari bahan mentah oleh skrip terpisah `audit.py` (folder ini; jalankan dari folder `backend`: `python -I data/eksperimen/ser_inesco/e3b_a1/audit_independen/audit.py`), **tanpa** memakai fungsi
`verdict_60.py`.

Bahan mentah:
- 60 prob npz A1;
- 60 prob npz baseline tahap 0c;
- `hasil_a1_*.csv`, `e2c_*.csv` (0c), `e2c_77505a7fea/hasil.csv` (kontrol durasi, `latih_sha`).

## Kesimpulan

**Verdict GAGAL karena K5 didukung perhitungan yang benar.**
- sd BA fcim dihitung dari tepat 15 model (5 per seed × 3 seed).
- Nilainya 0,075888, sama sampai 16 digit dengan `verdict_60.json`. Ini di atas ambang 0,07, baik dengan simpangan
  sampel (ddof = 1: 0,0759) maupun populasi (ddof = 0: 0,0733).
- K1–K4 dan P1 lolos, dan aturan verdict yang dikunci menghasilkan "gagal".
- Tidak ditemukan bug yang mengubah angka atau verdict.

## 1. TERKONFIRMASI

| # | butir | bukti |
|---|---|---|
| T1 | **K5 = 0,075888 (fcim)** | sd 15 BA fcim (`pandas.std` ddof = 1 = `numpy.std` ddof = 1). n per penutur 15/15/15/15; fcim per seed 5/5/5. Nilai: 0,4575 … 0,7293 |
| T2 | K5 gagal dengan kedua konvensi sd | ddof = 1: 0,0759; ddof = 0: 0,0733. Keduanya ≥ 0,07 |
| T3 | K1 = 4/60 | aturan `nilai_kelayakan` diterapkan ulang dari prob + kontrol durasi `hasil.csv` E2-C: 60/60 status TL cocok dengan CSV. 3 runtuh + 1 hanya karena BA ≤ durasi |
| T4 | K2 = 0,695194; K3 fcim 0,5933 / mbaz 0,6413; K4 fyat 0,7603 / mdpa 0,7858 | BA dihitung ulang dari prob; 60/60 cocok dengan CSV (selisih < 1e-12). Rata per penutur = rata 60 model (desain seimbang) |
| T5 | **Pairing benar** | 60/60: himpunan evaluasi identik (path dan label, urutan sama); 60/60: `latih_sha` A1 = `latih_sha` E2-C (indeks latih identik); seed, penutur, lipatan cocok; 0 pasangan NaN di `berpasangan_60.csv` |
| T6 | Baseline benar | 60 baris `snapshot_bn` estimator `baru` (`gabungan_berlapis`) dari tahap 0c; BA baseline dihitung ulang 0,649342 dan TL 12, 60/60 cocok |
| T7 | Statistik berpasangan | 43 naik / 16 turun / 1 sama (2027/B_fyat_g3, BA identik 0,7696). Δ +0,045852. Uji tanda (43 dari 59, tie dibuang) p = 0,000584. Wilcoxon p = 2,07e-5 (pratt 2,12e-5) |
| T8 | Bootstrap CI 95% | klaster seed × penutur, RNG 20261202: [0,0220; 0,0705] tereproduksi persis. RNG lain: [0,0216; 0,0710]. Per model: [0,029; 0,064]. Klaster penutur saja (4 klaster, paling konservatif): [0,009; 0,083]. Semua > 0 |
| T9 | **P1** | BA gabungan 5 lipatan per (seed, penutur), terlihat − baru: d rata +0,0058, 9/12 positif, maks +0,016, 0 pasang ≥ 0,05 → tidak berarti. Sensitivitas pada snapshot EMA: d +0,0084, 0 pasang ≥ 0,05 → juga lolos |
| T10 | Aturan verdict | kode baris 158–165 sesuai `konfigurasi.json` baris 56. Dengan K1–K4 + P1 lolos dan K5 gagal → "gagal" |
| T11 | Konsistensi | `verdict_60.json` = `ringkasan_60.csv` = `berpasangan_60.csv` = laporan §1, §5, §8 = hitung ulang audit untuk K1–K5, P1, Δ, p, dan CI |
| T12 | Kebocoran data | evaluasi kalimat baru tidak beririsan dengan latih (split E2-C, `latih_sha` sama). P1 tidak memakai label untuk pemilihan. Kontrol durasi berasal dari E2-C (split identik) |
| T13 | Tipe kolom | `tidak_layak` bertipe bool di kedua sumber, sehingga filter boolean di baris 168 benar |

## 2. PERLU PERBAIKAN

Tidak ada butir yang memengaruhi angka atau verdict.

| # | berkas:baris | masalah | dampak |
|---|---|---|---|
| P1 | `kode/verdict_60.py:145-156` | ambang K1–K5 ditulis ulang di kode (hard-coded). Pengecekan ke konfigurasi hanya memeriksa **token terakhir** (`teks.split()[-1] in KONF[...]`), jadi ambang fcim 0,5411 (K3) dan fyat 0,7035 (K4) tidak dicek silang | tidak ada saat ini (nilai cocok dengan konfigurasi). Pengaman lemah bila konfigurasi berubah |
| P2 | `kode/verdict_60.py:75`, `konfigurasi.json:54` | konvensi sd (ddof) tidak disebut di konfigurasi maupun laporan | tidak ada untuk verdict (K5 gagal di kedua konvensi). Ambiguitas tafsir di masa depan |
| P3 | `kode/verdict_60.py:162` | bila K2/K3 **dan** K5 gagal bersamaan, kode memberi "sebagian". Teks konfigurasi ambigu untuk kasus ini | tidak relevan untuk hasil ini (K2/K3 lolos) |
| P4 | `kode/verdict_60.py:97-100` | tidak ada `assert` bahwa 60 pasangan lengkap. Pasangan hilang akan jadi NaN dan diabaikan diam-diam oleh `mean()` | tidak ada saat ini (0 NaN). Pengaman kurang |
| P5 | `verdict_60.json` (`per_seed`), `berpasangan_60.csv` | seed tersimpan float (`"7.0"`) karena concat | kosmetik |
| P6 | `LAPORAN_A1_FINAL.md:43` | "Menjalankan ulang skrip dengan seed yang sama menghasilkan bobot yang sama" terlalu kuat. Yang terbukti hanya G1: lengan **kontrol**, 2 model. Reproduksi lengan A1 belum diuji | klaim reproduksibilitas perlu dilunakkan; tidak memengaruhi verdict |
| P7 | proses (bukan berkas) | `konfigurasi.json` tidak disidik di keluaran run (`g1.json`, `a1_*.json` hanya mencatat SHA skrip dan folder lama) | lihat TV3 |

## 3. TIDAK DAPAT DIVERIFIKASI (dari repo saja)

| # | butir | alasan |
|---|---|---|
| TV1 | Prob A1 benar-benar dihasilkan checkpoint A1 | `model/` A1 dan checkpoint E2-C tidak di-commit. Konsistensi internal prob ↔ CSV terverifikasi, tetapi rantai checkpoint → prob tidak |
| TV2 | Determinisme training lengan A1 dan G1 | butuh training ulang (dilarang dalam audit ini). G1 hanya terdokumentasi lewat `g1.json` |
| TV3 | Konfigurasi dan kriteria dikunci **sebelum** training | git pertama kali mencatat `konfigurasi.json` di `6d88404` (22.02), **setelah** run seed 42 selesai (21.50). Bukti "sebelum" hanya mtime lokal dan pernyataan laporan. SHA `PENGAMAN_METODOLOGIS.md` dan rencana tahap 1 dicek oleh skrip saat run, tetapi SHA konfigurasi tidak dicatat di keluaran run |
| TV4 | Sembilan folder lama "utuh" | sidik dicatat di `a1_*.json`, tetapi beberapa folder (mis. checkpoint E2-C, cache) tidak ada di repo, sehingga auditor eksternal tidak bisa menghitung ulang sidik yang sama |
| TV5 | Kontrol durasi | diambil dari `e2c_77505a7fea/hasil.csv`; nilai cocok 60/60, tetapi model durasinya sendiri tidak dihitung ulang (butuh cache fitur) |

## Rekomendasi (tanpa mengubah verdict)

1. Bila laporan direvisi:
   - lunakkan klaim reproduksibilitas di `LAPORAN_A1_FINAL.md:43` (P6);
   - tambahkan catatan "sd = simpangan sampel, ddof = 1; K5 gagal juga dengan ddof = 0" (P2).
2. Untuk eksperimen berikutnya:
   - baca ambang dari konfigurasi, bukan ditulis ulang (P1);
   - tambahkan `assert` kelengkapan pasangan (P4);
   - catat SHA `konfigurasi.json` di setiap keluaran run (P7/TV3);
   - commit konfigurasi **sebelum** training agar waktu penguncian terbukti di git.
