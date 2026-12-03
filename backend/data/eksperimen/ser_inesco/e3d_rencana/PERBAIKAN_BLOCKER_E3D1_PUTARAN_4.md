# Perbaikan blocker B-P4-1 dan B-P4-2 audit independen E3-D1 putaran 4

| | |
|---|---|
| dasar | `AUDIT_INDEPENDEN_E3D1_PUTARAN_4.md` (commit `a5e1d8a`, atas `d81d7d9`) |
| dilakukan | bukti audit P4 dipublikasikan (A); B-P4-1 ditutup (B); B-P4-2 ditutup (C); 46 uji negatif/positif independen di sandbox clone; praujian pra-kunci `run/praujian_U_v5/` |
| tidak dilakukan | memuat model asli (hanya di-hash; jalur lolos memakai driver yang mengganti objek `joblib` **setelah** GERBANG 7), inferensi, training, mengunci protokol repo, mengubah ambang/seed/metrik/bootstrap/metodologi, menyentuh produksi SER, TTS, atau folder E, mengunduh apa pun, commit/push |

## 1. Berkas yang berubah

| berkas | status | isi |
|---|---|---|
| `e3d1.py` | diubah | B-P4-1, B-P4-2 (rinci §3–§4); SHA `412ae750…5e594e0` |
| `protokol_e3d1.json` | diubah | **hanya** `skrip_terpatok` (pin baru), `gerbang_inferensi`, `prosedur_penguncian` (pra-kunci → `praujian_U_v5`), `rujukan`. Diperiksa otomatis terhadap HEAD: field lain identik (`kriteria`, `rng`, `acuan_populasi`, `fitur`, `evaluasi`, `kondisi`, `input_terpatok`, `model`, `keputusan_pemilik`, `revisi_definisi`, status BELUM DIKUNCI) |
| `.gitattributes` (root) | diubah | `-text` untuk `run/praujian_terkunci/**` (gerbang kini membandingkan byte praujian dengan blob HEAD) dan `audit_independen_p4/**` (bukti P4 disalin byte demi byte) |
| `audit_independen_p4/` | baru | `audit_putaran4.py`, `hasil_audit_putaran4.json`, `audit4_log.txt` (salinan persis), `SHA256SUMS.txt`, `README.md` |
| `uji_blocker_p4/` | baru | `uji_blocker_p4_e3d1.py` + `hasil_uji_blocker_p4.json` |
| `run/praujian_U_v5/` | baru | praujian pra-kunci untuk skrip dan protokol ini (3 berkas) |
| laporan ini | baru | |

## 2. Bagian A: bukti audit P4

- **Asal dipastikan:**
  - SHA `audit_putaran4.py` = `31d19137…`, sama dengan yang dikutip laporan P4 §1;
  - log berakhir `86/86 PASS, 132.0 dtk; bypass_assume_unchanged=True; praujian_tidak_konsisten_diterima=True`;
  - stempel waktu 08:20–08:22, sebelum laporan P4 (08:24).
- **Disalin tanpa perubahan.** `sha256sum -c SHA256SUMS.txt` menghasilkan OK untuk ketiga berkas, dan `-text` mencegah
  konversi CRLF saat clone.
- **Pemeriksaan isi:**
  - tidak ada email asli, token, kata sandi, atau kredensial;
  - ada path lokal `C:\Users\NITRO 5\...` (sudah tercantum di `CLAUDE.md` repo) dan path folder temp sesi;
  - ada identitas git palsu `auditor4` / `a4@sandbox.lokal`.

  Semua ini dicatat di README dan tidak disunting, agar bukti utuh.
- **Batas reproduksi, dinyatakan di README:**
  - path repo dan venv terkodekan keras;
  - harness khusus untuk commit `d81d7d9`;
  - butuh `manifest.csv` dan `fitur_cache.npz` yang tidak ada di repo publik;
  - harness tidak lagi bisa mencapai `joblib.load` pada skrip baru, karena stub berbasis berkas kini ditolak GERBANG 7.

## 3. Bagian B: B-P4-1 (git dapat dibutakan)

`git diff`/`git ls-files` **tidak dipakai lagi** (diperiksa AST di praujian). Pemeriksaan baru `sama_dengan_head(path, data)`:

1. **`data` = byte yang benar-benar dipakai.** Untuk protokol dan skrip, itu `PROT_BYTES`/`SKRIP_BYTES` (dibaca sekali
   saat start). Untuk praujian, itu byte yang kemudian di-parse.
2. **Repo diverifikasi (`repo_sah`).** `git rev-parse --show-toplevel` harus = folder repo ini, dan
   `--absolute-git-dir` = `<repo>/.git` yang berupa **direktori**. `.git` yang dialihkan (berkas `gitdir:`) ditolak.
3. **Id blob dihitung sendiri:** `sha1("blob <panjang>\0" + data)` (atau sha256 untuk repo sha256), dibandingkan dengan
   entri pohon `HEAD:<path>` (`git rev-parse`). Lalu isi blob dibaca ulang dengan `git cat-file blob <oid>` dan harus
   = `data`. Indeks dan working tree tidak dilibatkan, sehingga `assume-unchanged`, `skip-worktree`, dan filter `clean`
   tidak berpengaruh.
4. **Lingkungan git dibersihkan.** Semua variabel lingkungan `GIT_*` dibuang (`GIT_DIR`, `GIT_WORK_TREE`,
   `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY`, `GIT_CONFIG_*`, …). Ditambah `--no-replace-objects` /
   `GIT_NO_REPLACE_OBJECTS=1` (melawan `git replace`), dan `cwd` = repo ini.
5. **Executable git** di-resolve sekali (`shutil.which`). Path, versi, dan HEAD dicatat di praujian dan verdict
   (`"git": {...}`).

Dipakai di:
- **GERBANG 3:** protokol dan skrip;
- **GERBANG 5:** praujian terkunci, dengan byte yang sama yang di-parse;
- **praujian pasca-kunci:** menolak berjalan bila protokol atau skrip ≠ blob HEAD.

## 4. Bagian C: B-P4-2 (pembayangan joblib/sklearn)

GERBANG 7 `muat_pustaka_ml()` dipanggil di `bagian_inferensi` tepat setelah gerbang 0–6 dan **sebelum** `joblib.load`
(urutan diperiksa AST di praujian). Urutan langkahnya:

1. **Berkas atau folder bayangan ditolak.** `joblib.py`, `sklearn/`, `threadpoolctl.py`, `scipy`, `numpy`, `pandas`
   (`.py`, `.pyc`, folder, `.pyd`, `.so`) di `backend/` atau cwd membuat GERBANG 7 menolak.
2. **`sys.path` dibersihkan permanen** menjadi stdlib interpreter dasar + site-packages interpreter yang berjalan. Yang
   dibuang: `backend/`, cwd, root venv, PYTHONPATH, dan entri sisipan. `backend/` ditambahkan di urutan **terakhir**
   hanya selama impor paket `app` (asalnya diverifikasi = `backend/app`), lalu dibuang lagi. Impor berikutnya, termasuk
   saat unpickle, tidak bisa dibayangi.
3. **`joblib` diverifikasi segera setelah diimpor**, sebelum `sklearn`:
   - `__file__` = `__spec__.origin`, berkasnya ada, dan berada di site-packages;
   - `__spec__.name` benar;
   - objeknya identik dengan `sys.modules`;
   - `co_filename` fungsi `joblib.load` harus di dalam paket joblib terpasang.

   Kemudian `sklearn` dan `sklearn.metrics` diperiksa dengan cara yang sama, termasuk `co_filename` `f1_score` dan
   `roc_auc_score` (`inspect.unwrap`). Pemeriksaan nama atau atribut saja tidak cukup: modul tiruan yang menyalin
   `__file__` dan `__spec__` asli tetap ditolak lewat `co_filename`.
4. **Seluruh `sys.modules` dipindai (`_pindai_modul`).** Setiap modul ber-`__file__` harus berasal dari stdlib dasar,
   site-packages, `backend/app`, atau skrip ini. `__main__` dan aliasnya `__mp_main__` dikenali lewat identitas objek,
   bukan nama.
5. **GERBANG 7b setelah unpickle (`periksa_modul_termuat`).** Pindai ulang seluruh `sys.modules`, dan kelas pipeline
   beserta setiap langkahnya harus berasal dari site-packages.

## 5. Pengujian (`uji_blocker_p4/hasil_uji_blocker_p4.json`): **46/46 benar**, 136 dtk

**Metode:**
- `git clone` baru dari repo utama (`core.autocrlf=true`), ditambah versi kerja skrip, protokol, dan `.gitattributes`
  yang di-commit di sandbox;
- penguncian **disimulasikan** di sandbox, dengan git nyata;
- semua jalur inferensi lewat **driver**, yaitu proses `python -I` nyata yang menjalankan G0–G7 apa adanya. Hanya
  objek `joblib` yang **dikembalikan** GERBANG 7 diganti proksi pencatat SHA, sehingga model asli tidak pernah
  di-unpickle, bahkan bila sebuah uji negatif tak terduga lolos;
- praujian (tanpa model) dijalankan langsung;
- sandbox dihapus setelahnya.

| blok | kasus | hasil |
|---|---|---|
| UTAMA (repo asli, aman) | tanpa flag / belum dikunci / `-O` / `--bagian fitur` | G1 / G2 / ditolak / FITUR DITOLAK |
| ALUR | 1 praujian pra-kunci → `praujian_U_v5` | lulus 27/27, pin skrip, 4 pin input, HEAD dicatat |
| | 2a/2b dikunci belum di-commit | praujian PASCA-KUNCI DITOLAK; inferensi G3 |
| | 3 belum ada praujian terkunci | G5 |
| | 4 praujian pasca-kunci | lulus; `git.head` = commit kunci |
| | 5 praujian terkunci belum di-commit | G5 ("tidak ada di commit HEAD") |
| | **6 kontrol positif** | **G0–G7 lolos**, joblib asli dari `.venv\Lib\site-packages\joblib`, byte model = pin `f5a8c246…` |
| | 7 v3/v4 setelah alur | isi tidak berubah |
| | **8 clone segar** dari repo terkunci (autocrlf) | **lolos**: byte praujian terkunci utuh berkat `-text` |
| **B-P4-1** | 1 skrip 1 byte + `assume-unchanged` (`git status` kosong) | **G3** (berbeda dari blob HEAD) |
| | 1b skrip 1 byte + `skip-worktree` | G3 |
| | 2 protokol 1 byte + `assume-unchanged` (`git status` kosong) | **G3** |
| | 2b/2c protokol berubah belum commit / di-stage saja | G3 / G3 |
| | 3a/3b **skenario bypass P4**: skrip + pin diubah + `assume-unchanged` pada 5 berkas | praujian pasca-kunci DITOLAK; inferensi **G3** |
| | 3c BATAS: skrip + pin diubah **dan di-commit** | praujian lama → G5. Setelah praujian ulang lolos, tetapi terlihat sebagai commit tambahan pada protokol terkunci (8 → 9) |
| | 4 `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE`/`GIT_OBJECT_DIRECTORY` → repo lain yang konsisten (git diff naif dengan env itu: rc 0, tertipu) | **G3**. Kontrol: repo lain itu sendiri lolos |
| | 5 `git replace` blob skrip → blob palsu (`cat-file` naif tertipu) | **G3** |
| | 6 `.git` diganti berkas `gitdir:` ke repo lain | **G3** (`.git` dialihkan) |
| | 7 praujian terkunci 1 byte + `assume-unchanged` | **G5** |
| REG | skrip ter-commit (pin tetap) / fitur 1 byte / manifest 1 byte / isi v5 disalin ke terkunci | G4 / G6 / G6 / G5 |
| **B-P4-2** | 1 `backend/joblib.py` | **G7** (membayangi joblib) |
| | 2 `backend/sklearn/` | **G7** |
| | 2b `backend/threadpoolctl.py` | G7 |
| | 3a joblib tiruan tanpa `__file__` di `sys.modules` | **G7** (modul tiruan) |
| | 3b joblib tiruan dengan `__file__` + `__spec__` **asli disalin** | **G7** (`joblib.load` bukan dari paket) |
| | 3c `sklearn.metrics` tiruan (spec asli disalin) | **G7** (`f1_score` bukan dari paket) |
| | 3d `scipy` palsu di entri `sys.path` lain | diabaikan; pustaka asli; palsu tak diimpor |
| | 4a/4b/4c `sys.path[0]` → folder luar / `backend/vendor` / PYTHONPATH tanpa `-I` | diabaikan; joblib asli dari site-packages; palsu tak pernah diimpor |
| | **5 kontrol positif** | **G7 lolos**, pustaka asli |
| | 6a/6b/6c GERBANG 7b: pipeline sklearn asli / langkah dari modul luar / modul dari `backend/` | lolos / ditolak / ditolak |
| BUKTI | v3/v4 di sandbox; bukti lama repo utama | tidak berubah |

**Praujian pra-kunci repo utama (`run/praujian_U_v5/`):**
- lulus **27/27** cek dan 17/17 cek struktur gerbang;
- SHA protokol dan skrip = berkas aktual;
- git `C:\Program Files\Git\mingw64\bin\git.EXE` 2.43.0, HEAD `a5e1d8a`;
- kedua CSV **identik byte** dengan v4 (dan v3);
- `oracle`, `bobot_ucapan`, dan `n_kondisi` identik dengan v4.

Jadi tidak ada perubahan metodologi.

## 6. Bukti lama tetap utuh

- SHA 50 berkas di `e3d_rencana/` dicatat sebelum mengedit, lalu dibandingkan sesudahnya.
- Yang berbeda hanya `e3d1.py` dan `protokol_e3d1.json` (disengaja).
- Yang bertambah hanya `run/praujian_U_v5/`, `uji_blocker_p4/`, `audit_independen_p4/`, dan laporan ini.
- Yang identik:
  - `run/praujian_U_v3/`, `praujian_U_v4/`, `praujian_U_v2/`, `praujian_U/`, dan `run/praujian_e3d1*.json`;
  - `fitur_inesco_em1.npz`;
  - semua laporan `.md` lama;
  - `uji_gerbang/`, `uji_integritas_input/`, dan `uji_blocker_p3/`.
- Harness juga memeriksanya otomatis untuk 56 berkas bukti, termasuk model, manifest, dan cache (kasus BUKTI: benar).

## 7. Keterbatasan

1. **Akar kepercayaan = interpreter + site-packages + executable git.** Hal-hal berikut tidak dapat dicegah dari dalam
   skrip dan hanya **dicatat**:
   - modifikasi pada instalasi Python atau site-packages venv (termasuk `.pth`/`sitecustomize` di sana);
   - executable `git` palsu di PATH (pathnya dicatat di praujian dan verdict).

   Id blob dihitung sendiri, sehingga git palsu tetap harus memalsukan entri pohon secara konsisten.
2. **Batas by design tetap berlaku** (uji 3c): mengubah skrip atau input bersama pin di protokol terkunci lalu meng-commit-nya
   akan lolos setelah praujian diulang. Satu-satunya jejaknya adalah commit tambahan pada protokol terkunci, sehingga
   pemeriksa wajib melihat `git log -- protokol_e3d1.json`. Kini jejak itu **tidak bisa disembunyikan** lewat flag
   indeks, env git, `git replace`, atau pengalihan `.git`.
3. **`.git` harus direktori.** `git worktree` (berkas `gitdir:`) ditolak dengan sengaja.
4. **`joblib.load` asli tidak pernah dijalankan dalam uji.** Tidak ada model yang dimuat. GERBANG 7b diuji dengan
   pipeline sklearn buatan (tidak di-fit), bukan dengan model produksi.
5. **Harness lama tidak lagi mencapai `joblib.load` pada skrip baru**, karena GERBANG 7 menolak stub berbasis berkas.
   Ini berlaku untuk `uji_blocker_p3/` dan `audit_independen_p4/`, yang keduanya bukti untuk commit lama. Hal ini
   diharapkan.
6. **Warning P4 yang tidak diminta di tugas ini masih terbuka:**
   - W-P4-1: gerbang hanya membaca `lulus`, tidak mencocokkannya dengan `cek`;
   - W-P4-2: commit kunci tidak dipaksa hanya mengubah `status`, sehingga `git diff` protokol wajib diperiksa saat
     mengunci;
   - W-P4-3: prosedur pemulihan belum ada.
7. **Keterbatasan statistik dari audit putaran 1–4 tetap berlaku, tidak disentuh:**
   - 4 penutur;
   - ujaran akting, subset 3 kelas;
   - estimasi titik;
   - kelemahan K-plasebo;
   - mbaz di luar rentang latih;
   - manfaat didominasi fcim/fyat;
   - kontrol non-F0 terbatas;
   - revisi P → U.

## 8. Status: **SIAP AUDIT INDEPENDEN PUTARAN 5**

- B-P4-1 dan B-P4-2 ditutup dan diuji negatif secara independen (46/46), termasuk skenario bypass persis dari audit P4.
- Bukti audit P4 sudah dipublikasikan.
- Protokol **belum dikunci**. Inferensi **belum** dijalankan. Belum ada commit atau push.
- Saat di-commit nanti, folder data di-gitignore, jadi perlu `git add -f` untuk `audit_independen_p4/`,
  `uji_blocker_p4/`, `run/praujian_U_v5/`, dan laporan ini.
