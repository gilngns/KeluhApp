# Audit independen E3-D1, putaran 2 (commit `d9bdaee`)

| | |
|---|---|
| sifat | **READ-ONLY** |
| tidak dilakukan | memuat model, inferensi, training, mengubah atau mengunci berkas, commit/push |
| yang diperiksa | working tree = `d9bdaee2fd7998ab0f2f22593077c4e2694a788f` (`git status` bersih); kode dibaca langsung |
| verifikasi independen | harness milik auditor (`scratchpad/audit_e3d1/audit_putaran2.py`), **bukan** skrip uji implementer. Harness memasang penjaga impor sendiri: impor `joblib`, `sklearn`, atau `torch` → `RuntimeError` |
| uji proses | hanya jalur yang ditolak sebelum menulis; isi `run/` diverifikasi tidak berubah |

## Kesimpulan akhir: **BELUM LAYAK DIKUNCI**

- Kedua FAIL putaran 1 **tertutup** dan diverifikasi independen (PASS).
- Audit ini menemukan **satu kelompok celah integritas baru yang wajib ditutup sebelum penguncian**: tiga input yang
  menentukan hasil **tidak dipatok** oleh gerbang:
  - model `models/emotion.joblib`;
  - label `data/inesco/manifest.csv`;
  - acuan populasi dan 127 acuan plasebo e1 `data/fitur_cache.npz`.
- Perbaikannya kecil (tambah SHA ke protokol, praujian, dan gerbang) dan tidak menyentuh metodologi maupun ambang. SHA
  itu harus masuk **sebelum** protokol dikunci, karena akan menjadi bagian dari protokol terkunci.

## 1. Hasil per pemeriksaan

| # | butir | hasil | bukti independen |
|---|---|---|---|
| 1 | FAIL 1 putaran 1 (gerbang `assert`, bypass `-O`) tertutup | **PASS** | `periksa_gerbang_inferensi` (`e3d1.py:374–402`): tidak ada `assert`; setiap syarat `raise SystemExit`. Uji proses: `-O inferensi`, `-OO inferensi`, `-O praujian`, `-OO fitur`, **`PYTHONOPTIMIZE=1 inferensi`**, **`PYTHONOPTIMIZE=2 praujian`** (tanpa `-I` agar env berlaku): semua keluar kode 1 dengan "DITOLAK: … -O/-OO" |
| 2 | `sys.flags.optimize` di semua bagian | **PASS** | cek tingkat modul (`e3d1.py:29–31`) berjalan setelah `argparse` dan sebelum kode lain apa pun, sehingga berlaku untuk `fitur`, `praujian`, dan `inferensi`. `sys.flags` juga mencerminkan `PYTHONOPTIMIZE`. Cek ganda di gerbang (GERBANG 0) tidak terjangkau dalam praktik, tetapi tidak berbahaya |
| 3 | semua syarat gerbang eksplisit | **PASS** | GERBANG 1–5 memakai `if … raise SystemExit`. AST: 0 `ast.Assert` di gerbang dan `bagian_inferensi` |
| 4 | FAIL 2 putaran 1 (SHA fitur) tertutup | **PASS** | `e3d1.py:397–401`. Ditolak untuk semua varian: kunci hilang, `None`, `""`, 63 karakter, HURUF BESAR, spasi depan, angka, list, satu digit berbeda. Juga ditolak bila dipanggil lewat `bagian_inferensi` |
| 5 | byte yang di-SHA = byte yang dimuat | **PASS** | gerbang mengembalikan `data`; `bagian_inferensi` meneruskannya ke `muat_fitur(df, data)` (`np.load(BytesIO(data))`). Auditor memuat dari `data` saat `FITUR_NPZ` diarahkan ke berkas yang **tidak ada**: berhasil (tanpa membaca disk). Hasilnya identik bit per bit dengan memuat dari berkas |
| 6 | urutan eksekusi | **PASS** | pernyataan pertama `bagian_inferensi` = gerbang (`:406`). `import joblib`/`sklearn` (`:407–408`), `joblib.load` (`:409`), dan fitur (`:417`) setelahnya. Gerbang tidak mengimpor modul ML. Tidak ada modul ML di `sys.modules` selama seluruh audit |
| 7 | gerbang tidak dapat dilewati | **WARNING** | Lewat jalur skrip, tidak bisa dilewati (semua syarat wajib, urutan tetap). Batasan: (a) gerbang hanya melindungi jalur `--bagian inferensi`; orang yang mengimpor fungsi skrip lalu memuat model sendiri tidak dicegah (di luar cakupan skrip). (b) `PROT` dibaca saat impor, sedangkan gerbang memeriksa berkas di disk; perubahan di antaranya tidak terdeteksi (jendela sangat sempit). (c) gerbang **tidak** mewajibkan `e3d1.py` dan berkas praujian ter-commit: SHA skrip mengikat praujian ke skrip, tetapi skrip yang diubah lalu diujikan ulang tetap lolos tanpa jejak git |
| 8 | 21/21 dan 22/22 menguji yang diklaim | **WARNING** | lihat §2: sebagian bersifat statis atau tersimulasi |
| 9 | SHA praujian hilang / salah format / tidak cocok | **PASS / WARNING** | semua varian SHA fitur, SHA protokol hilang, SHA skrip hilang, `lulus` = `"true"`/`1`/hilang: ditolak dengan pesan gerbang. **WARNING:** JSON praujian rusak → `JSONDecodeError` (gagal-tertutup, model tidak dimuat), bukan `SystemExit` berpesan |
| 10 | konsistensi dokumen | **WARNING (dokumentasi)** | lihat §4 |
| 11 | input penentu hasil terpatok | **FAIL** | lihat §3 |
| — | praujian v2 = berkas | **PASS** | SHA protokol/skrip/fitur di `run/praujian_U_v2/praujian_e3d1.json` = berkas pada commit; `lulus = true` |
| — | git asli (tanpa mock) | **PASS** | `git ls-files --error-unmatch` = 0 dan `git diff --quiet HEAD` = 0 untuk protokol |

## 2. Apa yang benar-benar diuji oleh pengujian implementer

| pengujian | jenis | yang **dibuktikan** | yang **tidak** dibuktikan |
|---|---|---|---|
| praujian #20 (struktur gerbang) | **AST / statis** | pernyataan pertama memanggil gerbang; tidak ada `assert`; ada `if` modul tentang `sys.flags.optimize`; gerbang tanpa impor | bahwa setiap syarat **menolak** secara perilaku. Pemeriksaan "cek optimize dan SHA fitur" hanya **pencarian teks** (`"sys.flags.optimize" in src`, `"sha256_fitur_npz" in src`) |
| praujian #1–#19, #21 | **fungsi + AST** | integritas transformasi, RNG, bobot ucapan, tidak ada impor ML | apa pun tentang perilaku gerbang |
| 22/22 (`uji_gerbang`, bagian B) | **fungsi, tersimulasi** | kode gerbang asli menolak setiap syarat yang digagalkan, dan `bagian_inferensi` menolak sebelum ML | status "dikunci" dan `git` **di-mock di memori**; pemeriksaan git asli tidak pernah dieksekusi dalam keadaan protokol terkunci |
| 6 uji proses (bagian A) | **proses** | GERBANG 0 (`-O`, `-OO`), 1, dan 2 pada skrip asli | GERBANG 3–5 tidak terjangkau dalam proses, karena protokol belum dikunci |
| audit ini | proses + fungsi | `PYTHONOPTIMIZE`, varian SHA salah format, `lulus` bukan boolean, JSON rusak, byte = berkas tanpa disk, git asli | jalur lolos penuh sampai model, sengaja **tidak** diuji (akan memuat model) |

**Kesimpulan §2:** klaim 21/21 dan 22/22 jujur dalam cakupannya. Tetapi tidak ada uji yang menjalankan GERBANG 3–5
secara end-to-end pada protokol terkunci. Itu baru mungkin setelah penguncian, dengan praujian ulang.

## 3. Temuan wajib diperbaiki (sebelum protokol dikunci)

**W1. Input penentu hasil tidak dipatok SHA-nya.** Gerbang hanya memeriksa protokol, skrip, dan fitur INESCO. Tiga input
lain dibaca saat inferensi **tanpa** verifikasi:

| input | dipakai untuk | pengaman saat ini | risiko |
|---|---|---|---|
| `models/emotion.joblib` | **model yang dievaluasi** (protokol: "dibekukan") | hanya `feature_version` = em-feat-v1 setelah dimuat | model lain dengan versi fitur sama akan dievaluasi tanpa jejak |
| `data/inesco/manifest.csv` | **label evaluasi** (`emosi` → `y3`) dan urutan | `len == 2398`; `path` cocok dengan berkas fitur | label yang berubah mengubah semua metrik tanpa terdeteksi (urutan `path` tidak memeriksa label) |
| `data/fitur_cache.npz` | acuan populasi + **127 acuan plasebo e1** (K-plasebo) | acuan populasi dicek toleransi 10⁻⁶ terhadap nilai terkunci; 127 acuan **tidak** dicek saat inferensi (hanya di praujian, terhadap `r1`) | perubahan cache dapat menggeser e1 tanpa mengubah median populasi |

**Perbaikan** (tidak mengubah metodologi atau ambang):
1. Catat SHA-256 ketiga berkas di `protokol_e3d1.json`, sebelum penguncian.
2. Praujian memverifikasi dan mencatatnya.
3. Gerbang menolak bila berbeda, **sebelum** `import joblib`.

Membaca byte untuk SHA tidak sama dengan memuat model (tanpa unpickle). Untuk `fitur_cache.npz`, praktik yang sama
dengan fitur INESCO (muat dari byte terverifikasi) dianjurkan. Protokol `AUDIT_E3D` sudah pernah mencatat SHA
`manifest.csv` (`cf15808e…`), tetapi nilai itu tidak dipakai gerbang.

**Dianjurkan** (bukan syarat):
- gerbang mewajibkan `e3d1.py` dan berkas praujian ter-commit tanpa perubahan (jejak provenans);
- JSON praujian rusak → `SystemExit` berpesan.

## 4. Temuan dokumentasi

1. **Docstring `e3d1.py`** (baris 9–10) masih menggambarkan gerbang lama: tidak menyebut penolakan `-O` dan SHA fitur.
2. **`AUDIT_PRAINFERENSI_E3D1.md` §7** tidak diberi label historis. Bagian ini masih menyebut "gerbang inferensi
   membaca `run/praujian_U/praujian_e3d1.json`" dan "20/20". Keduanya sudah digantikan oleh `run/praujian_U_v2/` dan
   21/21. Label historis hanya dipasang pada status awal, §2, §3, dan §4.
3. **`protokol_e3d1.json` `rujukan`** belum memuat `PERBAIKAN_GERBANG_E3D1.md` dan kedua audit independen.
4. **`PERBAIKAN_GERBANG_E3D1.md` §2** menyebut GERBANG 0 sebagai pemeriksaan ganda. Benar, tetapi tidak menyebut bahwa
   cek di gerbang tidak terjangkau karena cek modul berjalan lebih dulu (tidak salah, hanya kurang jelas).
5. **Konsisten:**
   - `protokol.gerbang_inferensi` = implementasi (6 syarat, `praujian_U_v2`);
   - `kondisi.b_oracle` = definisi U;
   - riwayat P → U utuh.

## 5. Keterbatasan statistik

Ditinjau ulang dari putaran 1. Tidak ada yang berubah, dan ambang tidak disentuh.

1. Kriteria memakai estimasi titik; CI bootstrap hanya dilaporkan. Dengan 4 penutur, Δ ± 0,03 rentan oleh satu
   penutur.
2. K-plasebo bisa terlalu mudah lolos. e1 menggeser −6,1 sampai +7,6 st dan 15–31% potongan keluar dukungan latih
   (f0_max > 400). Bila plasebo merugikan karena itu, "oracle > 2 × e1" mudah terpenuhi.
3. Oracle hanya menggeser fcim (−6,18) dan fyat (−4,47); mbaz +0,36, mdpa −0,01. "BA rata ≥ +0,03" praktis ditentukan
   dua penutur perempuan.
4. Pada mbaz, oracle membuat 15,5% potongan f0_max > 400 Hz (di luar latih). Perubahan pada mbaz bisa berasal dari
   efek di luar distribusi.
5. Kontrol f hampir identitas untuk laki-laki.
6. Revisi P → U diputuskan setelah melihat statistik F0 penutur uji (bukan hasil model). Sudah terdokumentasi.
7. Dataset: 4 penutur akting, penutur ≡ jalur rekaman, isi kalimat terikat emosi, subset 3 kelas dari model 7 kelas
   lintas domain. Hasil bukan akurasi pengguna nyata.

## 6. Ringkasan

| kategori | jumlah | butir |
|---|---|---|
| PASS | 9 | FAIL-1 dan FAIL-2 tertutup; optimize di semua bagian (`-O`, `-OO`, `PYTHONOPTIMIZE`); syarat eksplisit; byte = yang dimuat; urutan; SHA salah format ditolak; praujian v2 = berkas; git asli |
| FAIL | 1 | W1: model, manifest, dan fitur_cache tidak dipatok SHA di gerbang |
| WARNING | 4 | jalur di luar skrip dan TOCTOU `PROT`; skrip/praujian tidak wajib ter-commit; JSON rusak tanpa pesan gerbang; cakupan uji implementer (§2) |
| Dokumentasi | 4 | docstring; AUDIT_PRAINFERENSI §7; `rujukan` protokol; kejelasan GERBANG 0 |

**BELUM LAYAK DIKUNCI.** Status ini berubah menjadi layak setelah W1 ditutup (SHA ketiga input masuk protokol,
praujian, dan gerbang) dan praujian diulang. Audit ini tidak mengubah berkas apa pun selain menambahkan laporan ini.
