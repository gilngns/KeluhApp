# Perbaikan blocker audit independen E3-D1 putaran 5

| | |
|---|---|
| dasar | `AUDIT_INDEPENDEN_E3D1_PUTARAN_5.md` (commit `e07b972`, atas `cd34d3c`) |
| ditutup | B-P5-1, B-P5-2, B-P5-3 (blocker); W-P4-1, W-P4-3, W-P5-1 (warning) |
| uji | `uji_blocker_p5/` (harness baru, terpisah dari semua harness sebelumnya): **77/77 benar**, 809 dtk |
| tidak dilakukan | memuat model asli, inferensi, training, mengunci protokol repo, mengubah ambang/seed/metrik/bootstrap/metodologi, mengubah produksi SER (`backend/app` hanya **dibaca**), menyentuh TTS/folder E, mengunduh apa pun, menghapus bukti lama, menyentuh `praujian_U_v3/v4/v5`, commit/push |

## 1. Berkas yang berubah

| berkas | status | SHA-256 |
|---|---|---|
| `e3d1.py` | diubah (+282/−58 baris bersama protokol & `.gitattributes`) | `1d0f762c3cc40b5061ead0cf71b5ef8cbee46c357f134239a6c6ee9fa9a3622c` (= `skrip_terpatok`) |
| `protokol_e3d1.json` | diubah: `skrip_terpatok`, `gerbang_inferensi`, `prosedur_penguncian`, `rujukan`, **baru** `prosedur_pemulihan`. Semua field lain identik dengan HEAD (dicek otomatis) | `7f935e37dc9fa426e86622c96cd99b6e0867f452d7b7bfa89c03ee2d725d0d07` |
| `.gitattributes` | `-text` untuk `run/praujian_U_v6/**` (dibandingkan byte dengan blob HEAD) dan `uji_blocker_p5/**` | |
| `run/praujian_U_v6/` | **baru**: praujian pra-kunci = acuan ikatan kunci | JSON `a43d3c4d32d2e315a3febccc9e3359b3b46701db05153305996e33bc07f7e923` |
| `uji_blocker_p5/uji_blocker_p5_e3d1.py` | baru | `d62f46559fd68efe4bc22fb0ff671fbbfc237cc78f37fc6c69d2879709f5ef2f` |
| `uji_blocker_p5/hasil_uji_blocker_p5.json` | baru | `9b972d02d0c776f826b4700e6a5be232ed253b2936a427ef0f9693eaf814a8e7` |
| laporan ini | baru | |

Pin input tidak berubah: model `f5a8c246…`, manifest `cf15808e…`, fitur_cache `95b4cc83…`, fitur_inesco `b272f8d6…`.

## 2. Solusi per temuan

### B-P5-1: kode `backend/app` dieksekusi sebelum verifikasi (opsi B)

- **Paket `app` tidak lagi diimpor sama sekali** di jalur inferensi. Pemeriksaan AST di praujian
  (`tanpa_impor_app_di_jalur_inferensi`) memastikan tidak ada `import app` di gerbang, `muat_pustaka_ml`,
  `muat_stress_produksi`, `periksa_modul_termuat`, maupun `bagian_inferensi`.
- **`muat_stress_produksi()`** (dipanggil pertama kali di GERBANG 7, sebelum `joblib`):
  1. setiap `backend/app/**/*.py` harus = blob HEAD. Berkas yang berubah atau **tak terlacak** ditolak;
  2. `STRESS_WEIGHT` dibaca dengan `ast.literal_eval` dari isi blob `app/emotion.py`. Harus ada tepat satu definisi dan
     tepat dua pemakaian nama itu;
  3. fungsi `stress_from_probs` produksi harus **identik AST** dengan rumus yang dipatok di skrip
     (`100.0 * sum(STRESS_WEIGHT.get(k, 0.3) * p …)`). Bila rumus produksi diubah, gerbang menolak, bukan diam-diam
     menyimpang;
  4. skor dihitung di skrip dengan rumus yang sama. Uji: beda maksimum terhadap fungsi produksi = **0,0** pada
     500 vektor acak.
- **Akhir baris di `backend/app`.** Repo memakai `autocrlf`, sehingga working tree `backend/app` berakhir-baris CRLF,
  sedangkan blob LF (diverifikasi: `i/lf w/crlf`). Pemeriksaan app karena itu membandingkan **modulo CRLF→LF**, persis
  seperti git menyimpan berkas teks. Tanpa ini, gerbang akan selalu menolak di repo nyata; masalah ini ditemukan oleh
  uji. Skrip, protokol, dan praujian tetap dibandingkan **byte-persis**.
- **`.pyc` dan `__pycache__` tidak relevan lagi**, karena tidak ada impor app.
- **Pemindai `sys.modules` diperketat.** Pengecualian untuk `backend/app` dihapus; hanya stdlib, site-packages, dan
  skrip ini yang boleh.
- **`ast`, `inspect`, dan `sysconfig` kini diimpor di puncak skrip**, sebelum `backend/` masuk `sys.path`.

### B-P5-2: executable git

- **`_cari_git()` menggantikan `shutil.which`.** Git dicari hanya di entri PATH yang **absolut** dan **di luar repo**,
  dan hanya berkas `git.exe` (Windows) / `git` (POSIX). Folder kerja dan entri relatif tidak pernah dipakai, sehingga
  tidak bergantung pada `NoDefaultCurrentDirectoryInExePath`.
- **`_git_tidak_sah()` divalidasi ulang di setiap pemanggilan `git()`.** Syaratnya: path absolut, berkas ada, di luar
  repo, dan berekstensi `.exe` (`.cmd`/`.bat` ditolak). Proses dijalankan dengan path hasil resolve itu.
- **Jalur, versi, cabang, dan `origin/main` dicatat** di praujian dan verdict (`info_git`).

### B-P5-3: protokol terkunci harus = protokol yang diaudit

- **`ikatan_audit()`** dipanggil di praujian pasca-kunci (sebelum menulis apa pun) dan di GERBANG 5. Isinya:
  1. `run/praujian_U_v6/praujian_e3d1.json` harus = blob HEAD, valid (validator W-P4-1, tahap `pra_kunci`), dan
     dijalankan dengan skrip = `skrip_terpatok`;
  2. berkas itu harus **ditambahkan tepat sekali** di riwayat HEAD (`git rev-list`), tidak pernah diubah atau dibuat
     ulang;
  3. protokol acuan = blob protokol **di commit yang menambahkan v6** (dibaca dengan `git cat-file`), dan SHA-256-nya
     harus = `sha256_protokol` yang dicatat v6;
  4. JSON protokol terkunci harus = protokol acuan untuk **semua field kecuali `status`**. Protokol acuan sendiri tidak
     boleh berstatus dikunci.
- **Kenapa acuannya `praujian_U_v6`, bukan `praujian_U_v5`.** Protokol yang divalidasi v5 (`6bd77cea…`) masih memuat pin
  skrip lama. Perbaikan ini mengubah skrip, sehingga v5 tidak mungkin lagi menjadi acuan sah. `PRAUJIAN_PRA` kini
  `run/praujian_U_v6/`; v5, v4, dan v3 tetap utuh sebagai bukti.
- **Urutan commit menjadi syarat.** Ikatan menuntut `run/praujian_U_v6/` di-commit **bersama** (atau sesudah) protokol
  dan skrip versi ini, dalam satu commit. Lihat §6.

### W-P4-1: isi praujian

`praujian_tidak_sah()` (G5 dan ikatan) mensyaratkan:
- objek dict, `lulus is True`, `tahap` benar;
- `cek` berupa dict tak kosong berisi **tepat** 27 kunci `CEK_WAJIB` (tidak ada yang hilang atau asing);
- setiap nilai `is True` (bool).

Praujian sendiri mengonversi nilai cek ke bool dan menetapkan `lulus` hanya bila daftar cek tepat sesuai
(`daftar_cek_sesuai`).

### W-P5-1: cabang

`cabang_sah()` di GERBANG 3 dan di praujian pasca-kunci mensyaratkan:
- `git symbolic-ref HEAD` = `refs/heads/main` (detached HEAD dan cabang lain ditolak);
- `refs/remotes/origin/main` ada dan = HEAD, artinya commit kunci dan praujian **sudah di-push**.

Prosedur `verifikasi_origin` mewajibkan `git fetch` sebelum langkah 4 dan 6, karena gerbang memeriksa ref lokal.

### W-P4-3: pemulihan

- **GERBANG 8** di akhir `periksa_gerbang_inferensi` menolak bila salah satu dari 3 berkas keluaran inferensi sudah ada,
  **sebelum** komputasi apa pun.
- **Protokol mendapat field `prosedur_pemulihan`:**
  - `prinsip`: setiap pemulihan adalah commit baru berawalan `PEMULIHAN E3-D1:` beserta alasannya. Tanpa
    reset/amend/rebase/force-push atas commit yang sudah di-push. Bukti tidak dihapus, hanya dipindah dengan
    `git mv` ke folder `*_gagal_<n>` lalu di-commit. Metodologi tidak berubah;
  - `kesalahan_saat_kunci`: praujian pasca-kunci menolak tanpa menulis. Perbaikannya commit baru yang mengembalikan
    field selain `status` dari protokol acuan v6 (`git show <commit v6>:protokol_e3d1.json`);
  - `praujian_pasca_kunci_gagal`: commit bukti gagal, `git mv` ke `praujian_terkunci_gagal_<n>`, perbaiki penyebab
    lingkungan, lalu ulang. Bila perbaikan butuh perubahan kode, input, atau field selain status, tempuh jalur pra-kunci
    baru (v7, skrip baru) dengan audit ulang;
  - `inferensi_gagal`: keluaran parsial di-commit lalu `git mv` ke `run/inferensi_gagal_<n>/`, kemudian ulangi;
  - `pengulangan_inferensi_sah`: keluaran asli tidak ditimpa. Pengulangan dilakukan di **clone sekali-pakai** pada
    commit yang sama, dengan keluaran asli dipindah ke luar clone tanpa commit, lalu dibandingkan dan dilaporkan
    terpisah.

## 3. Pengujian (`uji_blocker_p5/hasil_uji_blocker_p5.json`): **77/77 benar**

**Metode.**
- Sandbox memakai remote **bare** per skenario dan clone kerja (`core.autocrlf=true`), sehingga syarat `origin/main`
  diuji dengan push sungguhan.
- Basisnya HEAD repo utama, ditambah versi kerja tiga berkas (di-commit di sandbox) dan praujian v6 (di-commit).
- Semua inferensi lewat driver (`python -I` nyata) dengan lingkungan **tanpa** `NoDefaultCurrentDirectoryInExePath`
  (= PowerShell biasa). Gerbang 0–8 dan 7 berjalan apa adanya; hanya `load` pada objek joblib yang **dikembalikan**
  G7 yang dipaksa menjadi perekam SHA yang berhenti.
- **Model tidak pernah di-unpickle.**

| blok | n | isi (semua sesuai harapan) |
|---|---|---|
| ALUR | 12 | v6 lulus 27/27 + struktur 23/23; kunci belum commit → praujian / G3; commit kunci belum push → praujian ditolak (origin/main); kunci **status saja** → ikatan lolos, praujian pasca-kunci lulus; praujian belum commit → G5; belum push → G3; **kontrol positif** (PowerShell biasa dan dengan variabel diset): joblib asli, byte model = pin; v3/v4/v5 utuh; clone segar (autocrlf) lolos |
| MET | 1 | CSV praujian v6 = v3 (byte) |
| BP51 | 10 | `app/emotion.py` diubah (injeksi joblib tiruan skenario P5) → G7; `.py` tak terlacak di `app/` dan `app/sub/` → G7; `.pyc` rekayasa di `app/__pycache__` + `app/hantu.pyc` → **tidak pernah dieksekusi**, gerbang lolos; joblib tiruan di `sys.modules` (kosong, spec disalin) → G7; tiruan in-process dengan `co_filename` palsu → BATAS (dicatat); stress = produksi (beda 0,0); rumus produksi diubah + commit → G7; bobot diubah + commit → diterima (INFO) |
| BP52 | 9 | `git.cmd` + `git.bat` + `git.exe` palsu di `backend/` **dan** root, PATH diawali `.`, `backend/`, root, entri relatif → diabaikan, git asli dipakai, gerbang lolos; `GIT_EXE` relatif (`git`, `.\git.exe`) / di dalam repo (`backend/`, root) / `.cmd` di luar repo / tidak ada → `GIT DITOLAK`; PATH tanpa git sah → `GIT DITOLAK`; **bypass penuh audit P5** (`git.cmd` mengalihkan blob ke repo lain) → G3 |
| BP53 | 19 | kunci + ubah: `penutur_lain`, ambang `ba_naik_min`, seed kalibrasi, seed bootstrap, `revisi_definisi` (definisi U), pin input model, field baru → **semua ditolak** praujian pasca-kunci (ikatan audit, menyebut field) dan **tidak ada keluaran tertulis**; + praujian terkunci PALSU ter-commit untuk protokol yang diubah → G5 (ikatan); v6 diubah setelah ditambahkan → ditolak; v6 dihapus lalu dibuat ulang PALSU → ditolak; v6 tidak ter-commit → ditolak; **BATAS**: penulisan ulang riwayat + force-push → lolos (dicatat, §5) |
| W41 | 9 | praujian terkunci ter-commit+push dengan: kunci cek hilang, kunci asing, cek false, cek 1, cek `"true"`, cek list, cek kosong, `lulus: "true"` → semua G5; kontrol dipulihkan → lolos |
| W51 | 4 | detached HEAD, cabang lain, `origin/main` tidak ada → G3; kontrol → lolos |
| W43 | 7 | keluaran parsial ada → **G8 sebelum komputasi**; pemulihan inferensi terputus (commit + `git mv` → `inferensi_gagal_1` + push) → lolos, bukti tetap ada; ulang di repo berkeluaran → G8; pengulangan sah di clone sekali-pakai → lolos; kesalahan kunci → praujian ditolak tanpa menulis → commit PEMULIHAN dari acuan v6 → lulus; praujian pasca-kunci gagal → commit bukti + `git mv` → `praujian_terkunci_gagal_1` → perbaiki → ulang lulus → gerbang lolos |
| REG | 5 | P4: skrip+pin + `assume-unchanged` → G3; B1: skrip 1 byte ter-commit → G4; B2: fitur 1 byte → G6; B-P4-2: `backend/joblib.py` → G7; B3: isi v6 disalin ke terkunci → G5 |
| BUKTI | 1 | bukti lama repo utama tidak berubah |

**Proses jujur.**
- Run pertama berhenti di tengah karena dua masalah:
  - 11 kasus gagal akibat cacat CRLF `backend/app` yang dijelaskan di §2. Itu cacat nyata di skrip dan sudah
    diperbaiki;
  - asumsi format `revisi_definisi` di harness salah (bug harness).
- Run final melewati batas 10 menit alat, sehingga berjalan di latar belakang sampai selesai (809 dtk).
- Folder temp sisa run pertama sudah dihapus.

**Praujian pra-kunci repo utama (`run/praujian_U_v6/`):**
- lulus, 27/27 cek wajib tepat (`daftar_cek_sesuai`), 23/23 cek struktur gerbang;
- SHA skrip dan protokol = berkas;
- git `C:\Program Files\Git\mingw64\bin\git.exe` 2.43.0, cabang main, HEAD = `origin/main` = `e07b972`;
- kedua CSV **identik byte** dengan v5 (dan v3/v4);
- `oracle`, `bobot_ucapan`, dan `n_kondisi` identik.

**Metodologi:** tidak berubah. Field protokol `kriteria`, `rng`, `acuan_populasi`, `fitur`, `evaluasi`, `kondisi`,
`revisi_definisi`, `keputusan_pemilik`, `model`, `input_terpatok`, dan `status` identik dengan HEAD. Fungsi analisis
tidak disentuh.

## 4. Bukti lama tetap utuh

- SHA 67 berkas `e3d_rencana/` dicatat sebelum mengedit, lalu dibandingkan sesudahnya.
- Yang berbeda hanya `e3d1.py` dan `protokol_e3d1.json`.
- Yang bertambah hanya `run/praujian_U_v6/` (3 berkas), `uji_blocker_p5/` (2), dan laporan ini.
- Yang identik:
  - `praujian_U_v3/`, `praujian_U_v4/`, `praujian_U_v5/`, `praujian_U_v2/`, `praujian_U/`;
  - `audit_independen_p4/` dan `audit_independen_p5/`;
  - semua laporan dan `uji_*` lama;
  - fitur, model, manifest, cache, dan `backend/app`.

## 5. Keterbatasan yang tersisa

1. **Force-push / penulisan ulang riwayat** (uji BP53, BATAS). Ikatan audit berjalan di atas riwayat HEAD lokal,
   sehingga orang yang menulis ulang riwayat (v6 baru untuk protokol yang diubah) lalu `push -f` akan lolos.
   `prosedur_pemulihan` melarangnya, tetapi penegakannya ada di server. **Disarankan:** aktifkan proteksi cabang `main`
   di GitHub (tolak force-push dan penghapusan cabang). Pemeriksa juga sebaiknya mencocokkan hash commit v6 dan commit
   kunci yang tercatat di praujian/verdict dengan riwayat server.
2. **Tiruan in-process** (`co_filename` atau `__module__` palsu) tetap bisa lolos G7/7b. Syaratnya kode sudah berjalan
   di proses, dan pintu masuknya kini tinggal akar kepercayaan: interpreter, site-packages, `.pth`/`sitecustomize`, dan
   `git.exe` di PATH sistem.
3. **Ref `origin/main` diperiksa secara lokal**, karena gerbang tidak melakukan fetch. Kebenarannya bergantung pada
   `git fetch` sesuai `verifikasi_origin`.
4. **Bobot `STRESS_WEIGHT` yang di-commit ulang diterima**, karena skor stress hanya deskriptif dan perubahannya
   terlihat di riwayat. Rumusnya dipatok.
5. **Kode app dibandingkan modulo CRLF**, disengaja karena kode itu tidak dieksekusi.
6. **Harness lama tidak lagi lolos di skrip baru:** `uji_blocker_p3/p4` dan `audit_independen_p4/p5` (G7 kini
   menolak stub berkas; G3 kini butuh `origin/main`). Ini diharapkan; harness itu tetap bukti untuk commit lamanya.
7. **Penguncian hanya disimulasikan.** `joblib.load` asli tidak pernah dijalankan.
8. **Keterbatasan statistik tetap, tidak disentuh:**
   - 4 penutur;
   - ujaran akting, subset 3 kelas;
   - estimasi titik;
   - K-plasebo;
   - mbaz di luar rentang latih;
   - dominasi fcim/fyat;
   - kontrol non-F0 terbatas;
   - revisi P → U.

## 6. Kesiapan audit independen putaran 6: **SIAP**

- Semua blocker dan warning P5 ditangani dan diuji (77/77). Belum ada commit, push, penguncian, atau inferensi.
- **Penting untuk commit nanti:**
  - `e3d1.py`, `protokol_e3d1.json`, `.gitattributes`, dan `run/praujian_U_v6/` harus masuk **commit yang sama**,
    karena ikatan audit mengambil protokol acuan dari commit yang menambahkan v6;
  - folder data di-gitignore, jadi pakai `git add -f` untuk `run/praujian_U_v6/`, `uji_blocker_p5/`, dan laporan ini;
  - commit itu harus di-push sebelum penguncian (`origin/main` = HEAD).
