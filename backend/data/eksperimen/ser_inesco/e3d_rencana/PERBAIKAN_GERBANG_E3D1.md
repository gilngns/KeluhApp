# Perbaikan gerbang inferensi E3-D1 (menindaklanjuti `AUDIT_INDEPENDEN_E3D1.md`)

| | |
|---|---|
| tidak dilakukan | memuat model, inferensi, training, mengubah ambang/aturan verdict, mengubah data eksperimen, mengunci protokol, commit/push |
| metodologi | definisi U, acuan populasi, kondisi, RNG, kriteria, dan ambang **tidak berubah** |
| verifikasi | pergeseran oracle setelah perbaikan identik dengan sebelumnya (fcim −6,1842; fyat −4,4744; mbaz +0,3644; mdpa −0,0089 st) |

## 1. Daftar perubahan berkas

Semua di `backend/data/eksperimen/ser_inesco/e3d_rencana/`.

| berkas | status | isi perubahan |
|---|---|---|
| `e3d1.py` | diubah | penolakan `-O`/`-OO` di tingkat modul; fungsi baru `periksa_gerbang_inferensi()` (eksplisit, tanpa `assert`) dengan syarat SHA fitur; `bagian_inferensi` memanggil gerbang sebagai pernyataan pertama; fitur dimuat dari byte yang SHA-nya diverifikasi (`muat_fitur(df, data)`); `assert` lain di `bagian_inferensi` dan `muat_fitur` diganti `raise SystemExit`; keluaran praujian ke `run/praujian_U_v2/`; pemeriksaan praujian baru #20 (struktur gerbang) |
| `protokol_e3d1.json` | diubah (2 teks) | `kondisi.b_oracle` = definisi U; `gerbang_inferensi` = deskripsi gerbang baru. Status **tetap belum dikunci**; ambang/kriteria/kondisi tidak berubah (diff hanya 2 baris) |
| `AUDIT_PRAINFERENSI_E3D1.md` | diubah (4 judul) | judul status awal, §2, §3, §4 diberi label **HISTORIS**; isi riwayat P → U **tidak dihapus** |
| `PERBAIKAN_GERBANG_E3D1.md` | baru | laporan ini |
| `run/praujian_U_v2/` | baru | hasil praujian terbaru. `run/praujian_U/` dan hasil definisi P di `run/` tidak berubah (`git diff` kosong) |
| `uji_gerbang/uji_gerbang_e3d1.py`, `uji_gerbang/hasil_uji_gerbang.json` | baru | uji gerbang dan hasilnya. Berkas sementara uji hanya di scratchpad |

## 2. Perubahan setiap pemeriksaan gerbang

| # | sebelum (`395036f`) | sesudah |
|---|---|---|
| 0 | tidak ada; `-O` membuang semua `assert` gerbang | `if sys.flags.optimize: raise SystemExit` di **tingkat modul** (semua bagian: fitur, praujian, inferensi) **dan** di awal gerbang |
| 1 | `assert arg.konfirmasi_inferensi` | `if not …: raise SystemExit("GERBANG 1 …")` |
| 2 | `assert status.startswith("dikunci")` | `raise SystemExit("GERBANG 2 …")` |
| 3 | `assert git ls-files … and git diff --quiet …` | `raise SystemExit("GERBANG 3 …")` |
| 4 | `assert pu["lulus"] and sha protokol and sha skrip` (praujian yang tidak ada → `FileNotFoundError`) | empat pemeriksaan terpisah: berkas ada; `lulus is True`; SHA protokol; SHA skrip. Masing-masing `raise SystemExit("GERBANG 4 …")` |
| 5 | **tidak ada** | berkas fitur ada; `sha256(byte berkas)` = `sha256_fitur_npz` praujian (kunci hilang = ditolak). **Byte yang sama** dikembalikan dan dipakai `muat_fitur`, sehingga berkas tidak bisa diganti di antara pengecekan dan pemakaian |
| pasca-gerbang | `assert` feature_version, label, acuan populasi | `raise SystemExit` eksplisit |

Urutan dijamin: `bagian_inferensi` → pernyataan pertama `periksa_gerbang_inferensi()`. `import joblib`/`sklearn` dan
`joblib.load` baru terjadi setelahnya. Gerbang sendiri tidak mengimpor apa pun yang berhubungan dengan model. Ini
diperiksa AST di praujian (#20).

`assert` yang tersisa hanya ada di fungsi pembantu non-gerbang (manifest, acuan, rencana kondisi). Karena seluruh
skrip menolak `-O`, `assert` itu selalu aktif.

## 3. Bukti pengujian normal dan `python -O`

Uji proses: `uji_gerbang/uji_gerbang_e3d1.py`, bagian A. Skrip asli dijalankan sebagai proses terpisah dengan penjaga
impor yang mengubah impor `joblib`/`sklearn`/`torch` menjadi `RuntimeError`.

| perintah | hasil | joblib/sklearn dimuat |
|---|---|---|
| `python e3d1.py --bagian inferensi` | `GERBANG 1 DITOLAK: butuh --konfirmasi-inferensi` | tidak |
| `python e3d1.py --bagian inferensi --konfirmasi-inferensi` | `GERBANG 2 DITOLAK: protokol belum berstatus 'dikunci'` | tidak |
| `python -O e3d1.py --bagian inferensi --konfirmasi-inferensi` | `DITOLAK: … python -O/-OO (sys.flags.optimize = 1)` | tidak |
| `python -OO e3d1.py --bagian inferensi --konfirmasi-inferensi` | `DITOLAK: … (sys.flags.optimize = 2)` | tidak |
| `python -O e3d1.py --bagian praujian` | `DITOLAK: … (sys.flags.optimize = 1)` | tidak |
| `python -O e3d1.py --bagian fitur` | `DITOLAK: … (sys.flags.optimize = 1)` | tidak |

## 4. Bukti SHA fitur cocok dan tidak cocok, serta setiap syarat

Uji per syarat, bagian B: setiap syarat digagalkan satu per satu sementara syarat sebelumnya **disimulasikan**
terpenuhi.
- Status "dikunci" dan git bersih disimulasikan **di memori**. Berkas protokol tidak diubah.
- Setiap skenario diuji pada `periksa_gerbang_inferensi()` **dan** `bagian_inferensi()`, untuk membuktikan gerbang
  menolak sebelum apa pun.

| skenario | pesan (keduanya identik) | sesuai | model/ML dimuat |
|---|---|---|---|
| S1 tanpa `--konfirmasi-inferensi` | GERBANG 1 DITOLAK | ya | tidak |
| S2 protokol belum dikunci | GERBANG 2 DITOLAK | ya | tidak |
| S3 protokol tidak bersih di git | GERBANG 3 DITOLAK | ya | tidak |
| S4a berkas praujian tidak ada | GERBANG 4 DITOLAK: hasil praujian tidak ada | ya | tidak |
| S4b praujian tidak lulus | GERBANG 4 DITOLAK: praujian tidak lulus | ya | tidak |
| S4c SHA protokol berbeda | GERBANG 4 DITOLAK: SHA protokol … | ya | tidak |
| S4d SHA skrip berbeda | GERBANG 4 DITOLAK: SHA skrip … | ya | tidak |
| **S5a SHA fitur tervalidasi salah** | GERBANG 5 DITOLAK: SHA fitur aktual `b272f8d6…` != tervalidasi `ffffffff…` | ya | tidak |
| **S5b berkas fitur diubah 1 byte** | GERBANG 5 DITOLAK: SHA fitur aktual `605388b5…` != tervalidasi `b272f8d6…` | ya | tidak |
| S5c berkas fitur tidak ada | GERBANG 5 DITOLAK: berkas fitur tidak ada | ya | tidak |
| S5d praujian tanpa SHA fitur | GERBANG 5 DITOLAK | ya | tidak |
| **S6 semua syarat terpenuhi (SHA cocok)** | gerbang **lolos**; byte yang dikembalikan ber-SHA `b272f8d6…` = praujian. Hanya fungsi gerbang dipanggil; `bagian_inferensi` **tidak** dipanggil | ya | tidak |

Hasil: 22/22 pemanggilan bagian B sesuai harapan. Tidak satu pun berakhir dengan `RuntimeError` dari penjaga impor.

## 5. Bukti model tidak pernah dimuat

- Semua uji berjalan dengan penjaga impor. Andai ada jalur yang mencapai `import joblib` atau `sklearn`, hasilnya akan
  `RuntimeError: MODEL/ML DIIMPOR`, dan itu **tidak pernah** muncul.
- Akhir uji: `joblib_di_sys_modules = false`, `sklearn_di_sys_modules = false` (`hasil_uji_gerbang.json`).
- Praujian #21 `joblib_sklearn_torch_tidak_diimpor` PASS; praujian juga memasang penjaga impor sendiri.
- `bagian_inferensi` tidak pernah dipanggil dalam keadaan semua syarat terpenuhi.
- Model produksi (`models/`), `app/`, TTS, dan folder E tidak tersentuh (`git status` hanya menunjukkan 3 berkas di
  `e3d_rencana/`).

## 6. Hasil praujian terbaru

`run/praujian_U_v2/praujian_e3d1.json`: **21/21 PASS, `lulus = true`.**

| # | pemeriksaan | hasil |
|---|---|---|
| 1 | predict/joblib hanya di `bagian_inferensi` (AST) | PASS |
| 2 | ambang protokol = teks AUDIT §7 | PASS |
| 3 | acuan populasi = nilai terkunci | PASS |
| 4 | rentang latih = protokol | PASS |
| 5 | 127 acuan latih = r1 | PASS |
| 6 | semua ucapan punya potongan | PASS |
| 7 | fitur baseline tanpa NaN/inf | PASS |
| 8 | silang F0 vs audit E3-D | PASS |
| 9 | rencana kondisi deterministik | PASS |
| 10 | jumlah undian sesuai | PASS |
| 11 | fitur di luar kolom terubah identik bit per bit | PASS |
| 12 | fitur terubah tanpa negatif/NaN/inf | PASS |
| 13 | skala tepat r | PASS |
| 14 | potongan tak bersuara tetap 0 | PASS |
| 15 | e1 dari 127 acuan latih | PASS |
| 16 | e2 = 1/oracle | PASS |
| 17 | pergeseran oracle ≈ indikatif REVIEW | PASS |
| 18 | bobot ucapan sama (penggandaan potongan) | PASS |
| 19 | bobot ucapan sama (implementasi independen) | PASS |
| 20 | **baru:** gerbang eksplisit sebelum model: pertama panggil gerbang, tanpa `assert`, cek `-O` dan SHA fitur, tolak `-O` di modul, gerbang tanpa impor model | PASS |
| 21 | joblib/sklearn/torch tidak diimpor | PASS |

SHA tercatat di praujian, sama dengan berkas aktual:

| berkas | SHA |
|---|---|
| protokol | `cfb7e5022e7336c7f22736d48fded9b84c98590d6edcf0c42cb3d1f5f8a0eaaa` |
| skrip | `3654a6a83c8bc2c1b8fce72ff984b4a04e37a446e89dae6ad9a8072f0a6e0106` |
| fitur | `b272f8d6275dacb3e5085f878033d2ef2141382111a2bbf4807946d8fa4aa016` (tidak berubah sejak ekstraksi) |

**Catatan urutan:** mengunci protokol akan mengubah SHA protokol. Setelah dikunci dan di-commit, praujian **harus
dijalankan ulang** (ke folder baru) sebelum gerbang 4 bisa lolos. Ini disengaja.

## 7. Status akhir: **SIAP DIAUDIT ULANG**

- Kedua FAIL dari audit independen sudah ditutup:
  - gerbang berbasis `assert` / bypass `-O`;
  - SHA fitur tidak dicek.
- Inkonsistensi dokumentasi `b_oracle` sudah diperbaiki, dan bagian definisi P diberi label historis.
- Catatan validitas statistik di audit independen §3 **tidak** diubah, karena memang bukan perbaikan wajib.
- Protokol **belum dikunci**, dan inferensi **belum** dijalankan. Keduanya menunggu audit ulang dan persetujuan
  eksplisit pemilik proyek.
