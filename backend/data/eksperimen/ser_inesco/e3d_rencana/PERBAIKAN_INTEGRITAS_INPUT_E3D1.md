# Perbaikan integritas input E3-D1 (menutup W1 dari `AUDIT_INDEPENDEN_E3D1_PUTARAN_2.md`)

| | |
|---|---|
| tidak dilakukan | memuat model asli (`emotion.joblib` hanya di-hash; uji jalur lolos memakai **stub** `joblib`), inferensi, training, mengunci protokol repo, mengubah ambang/kriteria/metodologi, mengubah hasil lama, commit/push |
| metodologi | tidak berubah. Pergeseran oracle identik: fcim −6,1842; fyat −4,4744; mbaz +0,3644; mdpa −0,0089 st |

## 1. SHA ketiga berkas

SHA-256 dari byte berkas aktual, dicatat di `protokol_e3d1.json` → `input_terpatok`.

| peran | berkas | SHA-256 | status git |
|---|---|---|---|
| **model yang dievaluasi** (dibekukan) | `backend/models/emotion.joblib` | `f5a8c24674ea5ec035603fdb7f752e9fbcf7e72997bf199f817b131ff5f79a60` | terlacak sejak `4838ac7` (30 Nov 2026) |
| **label evaluasi** + urutan/penutur (kolom `emosi` → `y3`) | `backend/data/inesco/manifest.csv` | `cf15808ea274326191a152cefae7e6670954b21e913ea268498a3e89e82cb598` | di-gitignore; sama dengan SHA di audit E3-D |
| acuan populasi + **127 acuan plasebo e1** (K-plasebo) | `backend/data/fitur_cache.npz` | `95b4cc8326c25bfe3a3f74da648f58b254ec905ec2b150a8a91e1e5a5f032794` | di-gitignore |

## 2. Perubahan kode dan protokol

**`protokol_e3d1.json`** (status **tetap belum dikunci**):
- blok baru `input_terpatok`: path, SHA, peran, dan catatan aturan;
- `rujukan` ditambah: `AUDIT_INDEPENDEN_E3D1.md`, `PERBAIKAN_GERBANG_E3D1.md`, `AUDIT_INDEPENDEN_E3D1_PUTARAN_2.md`, dan laporan ini;
- `gerbang_inferensi` ditambah syarat (6) dan penanganan JSON rusak; path praujian → `run/praujian_U_v3/`;
- ambang, kriteria, dan kondisi **tidak** disentuh.

**`e3d1.py`:**

| bagian | perubahan |
|---|---|
| docstring | menggambarkan gerbang terkini: penolakan `-O`/`PYTHONOPTIMIZE`, syarat 1–6, dan pemuatan dari byte terverifikasi |
| `INPUT` | peta tiga berkas input |
| `muat_manifest(data=None)`, `acuan_latih(data=None)` | dapat memuat dari **byte** (`BytesIO`) |
| `periksa_gerbang_inferensi()` | GERBANG 4: JSON rusak / bukan UTF-8 / bukan objek → `SystemExit` berpesan (bukan traceback). **GERBANG 6 (baru)**, per berkas: protokol memuat SHA hex-64 huruf kecil; praujian mencatat SHA yang sama; berkas ada; `sha256(byte)` = terpatok. Byte dikembalikan. Semua `raise SystemExit`, sebelum `import joblib` |
| `bagian_inferensi()` | `joblib.load(io.BytesIO(data_input["model"]))`, `muat_manifest(data_input["manifest"])`, `acuan_latih(data_input["fitur_cache"])`: model, label, dan acuan dari **byte terverifikasi**, tanpa membaca ulang disk |
| `bagian_praujian()` | memverifikasi SHA ketiga input terhadap protokol (pemeriksaan #3–#5), menolak bila berkas hilang, mencatat `sha256_input`, dan memakai byte terverifikasi untuk manifest dan cache. Model **hanya di-hash**. Pemeriksaan #23 (struktur, AST) diperluas: GERBANG 6 ada; JSON rusak ditangani; satu-satunya `joblib.load` memakai `io.BytesIO(data_input['model'])`; manifest dan cache dipanggil dengan byte terverifikasi dan tidak ada pemanggilan tanpa argumen di jalur inferensi |
| keluaran praujian | `run/praujian_U_v3/` (baru). `praujian_U_v2/`, `praujian_U/`, dan definisi P tetap utuh |

**Dokumentasi:** `AUDIT_PRAINFERENSI_E3D1.md` §7 diberi label **HISTORIS** dan merujuk status terkini. Isinya tidak
dihapus.

## 3. Hasil praujian terbaru

`run/praujian_U_v3/praujian_e3d1.json`: **24/24 PASS, `lulus = true`.**

| # | pemeriksaan | hasil |
|---|---|---|
| 1 | predict/joblib hanya di `bagian_inferensi` | PASS |
| 2 | ambang = AUDIT §7 | PASS |
| **3** | **SHA model = protokol** | PASS |
| **4** | **SHA manifest = protokol** | PASS |
| **5** | **SHA fitur_cache = protokol** | PASS |
| 6–22 | acuan populasi, rentang, 127 acuan, fitur, silang F0, determinisme, undian, identitas fitur, validitas, skala, nol, e1, e2, pergeseran oracle, bobot ucapan (×2) | PASS |
| 23 | struktur gerbang (AST; diperluas: GERBANG 6, JSON rusak, model/manifest/cache dari byte) | PASS |
| 24 | joblib/sklearn/torch tidak diimpor | PASS |

SHA yang dicatat praujian:

| berkas | SHA |
|---|---|
| protokol | `6a4b8b38fa0c04f5ce17900fcef32ce5fb84e00767bb7e69953436d288409359` |
| skrip | `8475dccc5244e442c83ce59b4a6c3e0349e6864ef80ce12b836be234c59a2614` |
| fitur INESCO | `b272f8d6…` |
| `sha256_input` | sama dengan §1 |

## 4. Bukti penolakan

Uji: `uji_integritas_input/uji_integritas_input_e3d1.py`; hasil: `uji_integritas_input/hasil_uji_integritas_input.json`.
Tiga tingkat uji dipisahkan dengan jelas.

### Tingkat 1: proses nyata, repo asli

Hanya jalur yang ditolak; `run/` repo tidak berubah.

| perintah | hasil |
|---|---|
| `-O inferensi`, `-OO inferensi`, `-O praujian` | DITOLAK (optimize 1/2) di tingkat modul |
| `PYTHONOPTIMIZE=1 inferensi`, `PYTHONOPTIMIZE=2 praujian` | DITOLAK (optimize 1/2) |
| normal tanpa flag | GERBANG 1 |
| normal + flag (protokol repo belum dikunci) | GERBANG 2 |

### Tingkat 2: fungsi

Kode gerbang asli; status "dikunci" dan git **disimulasikan di memori**; penjaga impor aktif. 30 kasus: 1 lolos dan 29
ditolak.

- **Per berkas** (model, manifest, fitur_cache):
  - berkas diubah 1 byte → GERBANG 6 (SHA aktual ≠ terpatok);
  - berkas tidak ada → GERBANG 6;
  - SHA protokol salah → GERBANG 6 (catatan praujian ≠ protokol);
  - SHA protokol kosong, hilang, HURUF BESAR, atau bukan hex → GERBANG 6 (bukan hex-64 huruf kecil);
  - catatan praujian berbeda → GERBANG 6.
- **Umum:**
  - protokol tanpa `input_terpatok` → GERBANG 6;
  - praujian tanpa `sha256_input` → GERBANG 6;
  - JSON rusak / bukan objek / bukan UTF-8 → GERBANG 4 **berpesan**.
- **Byte terverifikasi:** setelah gerbang, path input diarahkan ke berkas yang **tidak ada**. `muat_manifest(byte)` dan
  `acuan_latih(byte)` tetap memberi hasil identik dengan memuat dari berkas. SHA byte = protokol untuk ketiganya.

### Tingkat 3: proses NYATA + git NYATA di sandbox (scratchpad)

Sandbox berisi salinan skrip dan semua input (byte identik; SHA model sandbox = repo) serta salinan protokol berstatus
"dikunci (SIMULASI SANDBOX)", di-commit di repo git sandbox. **Protokol repo tidak dikunci.** Praujian dijalankan di
sandbox (LULUS). `joblib`/`sklearn` diganti **stub**:
- stub mencatat byte yang diterima `joblib.load`;
- stub **mengubah berkas model di disk setelah gerbang lolos**;
- lalu berhenti. Model asli tidak pernah di-unpickle.

| skenario | hasil | stub dipanggil |
|---|---|---|
| **P1 semua valid** | jalur lolos sampai `joblib.load` (stub): argumen `BytesIO`, **SHA byte diterima = `f5a8c246…` (terpatok)**, padahal SHA berkas disk setelah diubah = `b66f6ea9…` | ya (hanya stub) |
| P2 protokol diubah lokal (tidak di-commit) | GERBANG 3 (git nyata) | tidak |
| P3 praujian JSON rusak | GERBANG 4 berpesan | tidak |
| P4 fitur INESCO diubah 1 byte | GERBANG 5 | tidak |
| P5 model diubah 1 byte | GERBANG 6 (`701b6590…` ≠ `f5a8c246…`) | tidak |
| P6 manifest diubah 1 byte | GERBANG 6 | tidak |
| P7 fitur_cache diubah 1 byte | GERBANG 6 | tidak |
| P8 model tidak ada | GERBANG 6 | tidak |
| P9 manifest tidak ada | GERBANG 6 | tidak |

P1 membuktikan bahwa model yang akan dievaluasi adalah **byte yang SHA-nya diverifikasi**. Perubahan berkas setelah
pengecekan tidak berpengaruh (tidak ada celah cek-lalu-pakai).

## 5. Bukti model belum dimuat

- `emotion.joblib` hanya dibaca sebagai byte untuk SHA. Tidak ada `joblib.load` atas model asli di mana pun.
- Tingkat 1 dan 2 memakai penjaga impor. `joblib`/`sklearn`/`torch` tidak pernah ada di `sys.modules`
  (`T2_ml_diimpor = []`). Praujian #24 PASS.
- Tingkat 3 memakai stub `joblib`/`sklearn` di `sys.modules` sebelum skrip berjalan, sehingga `import joblib` di skrip
  mendapat stub, bukan pustaka asli.
- SHA model repo tetap `f5a8c246…` setelah semua uji (`repo_model_sha_tetap = true`). `run/` repo tidak berubah.
  `git status` hanya menunjukkan 3 berkas `e3d_rencana/` yang memang diubah.

## 6. Keterbatasan pengujian

| jenis | yang dibuktikan | yang tidak |
|---|---|---|
| AST (praujian #23) | struktur: gerbang pertama, GERBANG 6 ada, `joblib.load` hanya dengan `BytesIO(data_input['model'])`, pemanggilan manifest/cache dengan byte | sebagian berupa pencocokan teks hasil `ast.unparse`; bukan bukti perilaku |
| fungsi (tingkat 2) | perilaku setiap syarat GERBANG 4–6 pada kode asli | status "dikunci" dan git di-mock |
| proses sandbox (tingkat 3) | GERBANG 3–6 pada proses nyata dengan git nyata, berkas nyata, dan protokol terkunci (salinan); jalur lolos sampai `joblib.load` | protokol terkunci adalah **salinan simulasi**, bukan protokol repo; `joblib`/`sklearn` di-stub, jadi pemuatan model asli dan kompatibilitas pickle **tidak** diuji (sengaja; dilarang) |
| proses repo (tingkat 1) | `-O`, `-OO`, `PYTHONOPTIMIZE=1/2`, GERBANG 1–2 | GERBANG 3–6 tidak terjangkau sebelum protokol repo dikunci |

Masih terbuka (tidak diminta di tugas ini; dari audit putaran 2):
- gerbang tidak mewajibkan `e3d1.py` dan berkas praujian ter-commit;
- `PROT` dibaca saat impor (jendela sempit antara baca dan cek disk);
- gerbang hanya melindungi jalur `--bagian inferensi`.

Lain-lain:
- Bagian `fitur` (sudah selesai, tanpa model) membaca manifest dari disk tanpa cek SHA. Fitur INESCO sendiri terpatok
  lewat GERBANG 5.
- SHA berkas teks (`e3d1.py`, `protokol_e3d1.json`) bergantung pada akhir baris. Pada clone dengan `autocrlf`, praujian
  harus dijalankan ulang.

## 7. Status akhir: **SIAP AUDIT ULANG**

- W1 ditutup: model, manifest, dan fitur_cache dipatok SHA di protokol, praujian, dan gerbang, serta dimuat dari byte
  terverifikasi.
- Warning dokumentasi ditutup: docstring, §7 historis, `rujukan`, dan JSON rusak berpesan.
- Protokol **belum dikunci**; inferensi **belum** dijalankan.
- Setelah audit independen dan persetujuan:
  1. kunci dan commit protokol;
  2. jalankan ulang praujian (SHA protokol berubah setelah penguncian);
  3. baru kemudian inferensi.
