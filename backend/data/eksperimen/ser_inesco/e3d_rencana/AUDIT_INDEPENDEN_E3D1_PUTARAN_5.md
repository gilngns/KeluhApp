# Audit independen E3-D1, putaran 5 (commit `cd34d3c`)

## 1. Commit dan kondisi yang diaudit

| | |
|---|---|
| commit | `cd34d3c99473e232ba9c4559f0c9955fc23e9fe9` (`main`), working tree bersih sebelum dan sesudah |
| dibaca | `AUDIT_INDEPENDEN_E3D1_PUTARAN_4.md`, `PERBAIKAN_BLOCKER_E3D1_PUTARAN_4.md`, `e3d1.py`, `protokol_e3d1.json`, `.gitattributes`, `run/praujian_U_v3/v4/v5`, `audit_independen_p4/`; pembanding: `b654e01`, `d81d7d9` |
| harness | `audit_putaran5.py` (SHA `0fce3c83…`), terpisah dari `uji_blocker_p4/` dan memakai driver sendiri dengan titik kait berbeda. Hasil: `hasil_audit_putaran5.json` (`638848a1…`), log `audit5_log.txt` (`b352b936…`). Ditulis di scratchpad selama audit (repo utama tidak diubah); atas permintaan pemilik proyek, disalin byte demi byte ke `audit_independen_p5/` (lihat `SHA256SUMS.txt`, `README.md`) |
| perintah | `backend\data\tts-lab\.venv\Scripts\python.exe -I audit_putaran5.py kerja` (150 dtk) |
| sandbox | `git clone` baru dari repo utama (HEAD = `cd34d3c`, `core.autocrlf=true`), **tanpa** salinan berkas kerja. Penguncian disimulasikan di sandbox |
| model | tidak pernah di-unpickle. Driver mengganti `load` pada objek joblib **yang dikembalikan** GERBANG 7, apa pun objeknya, dengan perekam SHA yang berhenti |
| read-only | SHA 79 berkas (`e3d_rencana/`, input, `.gitattributes`, `backend/app/*.py`) identik sebelum/sesudah; `git status` bersih |

**Konflik kepentingan:** perbaikan P3/P4 ditulis oleh asisten yang sama. Karena itu audit ini sengaja mencari vektor
yang **belum** diuji implementer.

**Kejujuran proses (run sebelum run final, log ditimpa):**
- **Run pertama:** uji `git.cmd` tidak sah. Di Windows, kunci `os.environ` berhuruf besar, sehingga filter
  `NoDefaultCurrentDirectoryInExePath` di harness tidak bekerja.
- **Run kedua:** dengan filter yang benar, hanya `backend/git.cmd` → gerbang **gagal-tertutup** (lihat BP52-1).
- **Run final:** menambah varian `git.cmd` di root repo → bypass penuh.

Hasil final: **70/70 kasus berperilaku sesuai yang dicatat**, termasuk 9 temuan.

## 2. Hasil B-P4-1 (integritas git)

**Mekanisme dasar benar.** Kode:
- membandingkan byte yang dipakai (`PROT_BYTES`, `SKRIP_BYTES`, byte praujian) dengan entri pohon `HEAD:<path>`;
- menghitung id blob sendiri, lalu `cat-file`;
- memeriksa `repo_sah` (toplevel dan `.git` direktori);
- membuang `GIT_*`;
- memakai `--no-replace-objects`.

Hasil uji per vektor:

| vektor | hasil |
|---|---|
| skenario bypass P4 (skrip + pin + praujian, `assume-unchanged`; `git status` kosong) | praujian PASCA-KUNCI DITOLAK; inferensi **G3** |
| `skip-worktree`; `git replace` blob protokol | G3; G3 |
| `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_NAMESPACE`, `GIT_CONFIG_COUNT/KEY/VALUE` → repo lain | G3 |
| **baru:** `core.worktree` di `.git/config` → repo lain | G3 (toplevel bukan repo ini) |
| **baru:** `objects/info/alternates` → repo lain | G3 |
| `.git` = berkas `gitdir:` → repo lain | G3 (`.git` dialihkan) |
| **baru:** commit skrip + pin di **HEAD terlepas** (tidak di `main`) + praujian ulang | **diterima**. Jejaknya hanya hash HEAD di praujian/verdict → **W-P5-1** |
| **baru:** `git.cmd` tak terlacak di `backend/` saja, terminal biasa | `shutil.which` memilih `.\git.CMD`, tetapi `cmd.exe` mencarinya di root repo (cwd proses git) → gagal-tertutup (G3) |
| **baru:** `git.cmd` tak terlacak di `backend/` **dan** root repo, terminal biasa | **gerbang memakai `git.cmd`** (log palsu terisi) → **B-P5-2** |
| **baru:** sama, dan `git.cmd` mengalihkan pertanyaan blob ke repo lain; skrip + pin berbeda dari HEAD repo ini; **tanpa commit di repo ini** | **G0–G7 lolos, bypass penuh** → **B-P5-2** |

**Kesimpulan B-P4-1: TIDAK sepenuhnya tertutup.** Vektor P4 dan semua variasinya ditolak. Namun ada vektor baru:
`GIT_EXE = shutil.which("git")`. Di Windows, fungsi ini mencari **folder kerja lebih dulu** bila
`NoDefaultCurrentDirectoryInExePath` tidak diset, dan variabel itu **tidak** diset di level user/mesin komputer ini.
Akibatnya, executable git ditentukan oleh berkas tak terlacak di repo, sehingga jaminan "tidak lolos tanpa commit yang
terlihat" gugur.

Kontrol: di lingkungan alat ini variabel itu diset, sehingga git asli yang dipakai. Kerentanannya bergantung pada
terminal.

## 3. Hasil B-P4-2 (pembayangan pustaka)

| vektor | hasil |
|---|---|
| `backend/joblib.py`; `backend/sklearn/`; **baru:** `backend/joblib/` (paket) | G7 ×3 |
| `sys.path[0]` → folder luar berisi `joblib.py`/`sklearn/`; `PYTHONPATH` tanpa `-I` | diabaikan, pustaka asli, palsu tak pernah diimpor |
| impor yang dicari saat `backend/` masih `sys.path[0]` (sebelum pembersihan G7), dicatat `meta_path` | **kosong**: tidak ada impor yang bisa dibayangi sebelum G7 |
| 7b: pipeline sklearn asli / kelas lokal di `__main__` | lolos / ditolak |
| G7 sebelum `joblib.load` | ya (AST v5 + urutan dinamis driver) |
| **baru:** `backend/app/emotion.py` **dimodifikasi tanpa commit** (`git status`: `M backend/app/emotion.py`) | **G7 menerima joblib tiruan** → **B-P5-1** |
| **baru:** joblib tiruan in-process (`__file__`/`__spec__` asli, `co_filename` dipalsukan) | diterima → BATAS (butuh kode yang sudah berjalan di proses) |
| **baru:** 7b kelas lokal yang mengaku `__module__ = sklearn.preprocessing._data` | lolos → BATAS (sama) |

**Kesimpulan B-P4-2: TIDAK sepenuhnya tertutup.** Pembayangan lewat berkas, `sys.path`, dan PYTHONPATH tertutup dengan
benar. Namun GERBANG 7 **mengeksekusi paket `backend/app`** (`from app.emotion import …`: `app/__init__`, `emotion`,
`features`, `config`) **sebelum** memverifikasi joblib, dan kode `app/` tidak diperiksa terhadap HEAD maupun dipatok.

Modifikasi lokal tanpa commit pada `app/emotion.py` (8 baris) cukup untuk menaruh joblib tiruan, dengan `__spec__`
asli dan `co_filename` palsu, di `sys.modules`. Semua pemeriksaan G7 lalu lolos. Dua BATAS di atas hanya teoretis
**setelah** pintu masuk kode in-process ini ditutup.

## 4. Status B1–B3 (regresi)

| | hasil |
|---|---|
| **B1** | pin skrip = `412ae750…` = berkas = blob HEAD; skrip 1 byte ter-commit (pin tetap) → G4; skrip dari luar repo → gagal. **PASS**, kecuali B-P5-1/B-P5-2 dan W-P5-1 |
| **B2** | 4 pin input = berkas; fitur 1 byte → G6; manifest 1 byte → G6; `--bagian fitur` saat terkunci → ditolak; analisis dari byte terverifikasi (G6 → loader byte). **PASS** |
| **B3** | alur lengkap di clone baru: v5 tidak ditimpa; dikunci belum commit → praujian ditolak / G3; praujian terkunci belum ada / belum commit → G5; ulang → ditolak; **kontrol positif** G0–G7 lolos, joblib asli, byte model = pin; clone segar (autocrlf) lolos; isi v5 disalin ke terkunci → G5. **PASS** |
| bukti | v3 = v4 = v5 (CSV byte, oracle, bobot, n_kondisi); `audit_independen_p4` = `SHA256SUMS` (juga di clone, berkat `-text`); v3/v4/v5 tidak berubah setelah alur |

## 5. Evaluasi tiga warning P4

| warning | uji | penilaian |
|---|---|---|
| **W-P4-1** gerbang hanya membaca `lulus` | praujian ter-commit dengan satu cek `false` tetapi `lulus: true` → **diterima** | **tetap WARNING.** Butuh berkas palsu yang di-**commit** (kini wajib blob HEAD, sehingga terlihat di riwayat), dan praujian deterministik (2,5 dtk), jadi menjalankannya ulang langsung membongkar. Perbaikan satu baris (`lulus is True and cek and all(cek.values())`) **disarankan bersamaan** dengan blocker |
| **W-P4-2** commit kunci tidak dibatasi pada `status` | commit kunci yang juga menghapus `"fyat"` dari `kriteria.K_oracle.penutur_lain` (dipakai kode di L836) → praujian pasca-kunci **LULUS**, gerbang **lolos** | **naik menjadi BLOCKER (B-P5-3).** Alasan: (1) penguncian adalah langkah persis sesudah audit ini, dan tidak ada mekanisme yang mengikat protokol terkunci dengan protokol yang diaudit (`praujian_U_v5.sha256_protokol` = `6bd77cea…`); (2) field kriteria yang **memengaruhi verdict** bisa berubah tanpa tertangkap. Cek ambang praujian hanya mencocokkan 7 angka dengan teks AUDIT, sedangkan `penutur_lain` / `penutur_bias` tidak; (3) jejaknya hanya diff di dalam commit kunci, yang memang diharapkan berisi perubahan, sehingga mudah terlewat |
| **W-P4-3** tanpa prosedur pemulihan | kunci dengan salah ketik ambang → praujian pasca-kunci `lulus: false` → protokol diperbaiki dan di-commit → praujian ulang **ditolak** (folder berisi). Tidak ada jalan keluar resmi selain menghapus berkas secara manual | **tetap WARNING** karena gagal-tertutup dan tidak ada risiko integritas. Tetapi **wajib didokumentasikan sebelum penguncian**: setelah B-P5-3 diperbaiki, kegagalan saat mengunci menjadi skenario yang realistis |

## 6. Metodologi

**Hasil: PASS.** Tidak ada perubahan metodologi.
- Protokol `b654e01 → cd34d3c`: hanya `gerbang_inferensi`, `input_terpatok` (+`fitur_inesco`, `catatan`),
  `prosedur_penguncian`, `rujukan`, `skrip_terpatok`. Protokol `d81d7d9 → cd34d3c`: hanya `gerbang_inferensi`,
  `prosedur_penguncian`, `rujukan`, `skrip_terpatok`.
- Identik dengan `b654e01`: `kriteria` (semua ambang GO/NO-GO), `rng` (seed), `acuan_populasi`, `fitur`, `evaluasi`
  (metrik, bootstrap), `kondisi`, `revisi_definisi` (definisi U), `keputusan_pemilik`, `model`, `status`.
- Fungsi `acuan_penutur`, `rencana_kondisi` (kondisi, RNG, pembagian), `terapkan`, `ba_berbobot`, dan `metrik`
  identik AST dengan `b654e01`.
- Diff `bagian_inferensi` `d81d7d9 → cd34d3c` hanya 8 baris: impor pustaka lewat G7, `periksa_modul_termuat`,
  perpindahan impor `stress_from_probs`, dan catatan git di verdict.
- CSV praujian v3 = v4 = v5 (byte); `oracle`, `bobot_ucapan`, `n_kondisi` identik.

**Keterbatasan statistik (dipertahankan, tidak diubah):**
1. Hanya 4 penutur; estimasi titik; CI bootstrap hanya dilaporkan.
2. Ujaran akting, subset 3 kelas dari model 7 kelas; penutur ≡ jalur rekaman; isi kalimat terikat emosi; bukan
   akurasi pengguna nyata.
3. K-plasebo bisa terlalu mudah lolos: e1 menggeser −6,1…+7,6 st, dan 15–31% potongan di luar dukungan latih.
4. mbaz di luar rentang latih: 15,5% f0_max > 400 Hz.
5. Manfaat didominasi fcim/fyat.
6. Kontrol non-F0 hampir identitas untuk penutur laki-laki.
7. Revisi P → U diputuskan setelah melihat statistik F0 penutur uji.

## 7. Pengujian dan bukti

| blok | n | isi |
|---|---|---|
| R | 2 | HEAD + bersih; repo utama identik sebelum/sesudah (79 berkas) |
| SHA | 8 | pin skrip + 4 input; v5 27/27 + struktur 17/17; v3 = v4 = v5; bukti P4 |
| MET | 15 | §6 |
| N4 | 1 | clone baru: LF, pin, bukti P4 utuh |
| ALUR | 11 | alur kunci lengkap + kontrol positif + clone segar |
| INFO | 1 | impor saat `backend/` di depan `sys.path`: kosong |
| BP41 | 10 | §2 |
| BP52 | 4 | `git.cmd` (kontrol, `backend/` saja, `backend/` + root, bypass penuh) |
| BP42 | 10 | §3 |
| REG | 5 | §4 |
| W | 3 | §5 |

Rincian per kasus (harapan, hasil aktual, temuan) ada di `hasil_audit_putaran5.json`; keluaran konsol ada di
`audit5_log.txt`.

## 8. Blocker dan warning

### Blocker (wajib sebelum dikunci)

**B-P5-1. Kode `backend/app` tidak diverifikasi tetapi dieksekusi di dalam GERBANG 7, sebelum joblib diverifikasi.**
- Akibat: modifikasi lokal tanpa commit membuat G7 menerima joblib tiruan, sehingga tujuan B-P4-2 batal.
- Perbaikan minimum (pilih satu):
  - **(a)** sebelum impor `app`, pastikan setiap `backend/app/**/*.py` = blob HEAD (`sama_dengan_head`) dan tidak ada
    `.py` tak terlacak di sana. Atur juga `sys.pycache_prefix` ke folder temp baru, agar `.pyc` usang atau rekayasa di
    `__pycache__` tidak dipakai;
  - **(b)** jangan mengimpor `app` sama sekali. `stress_from_probs` (deskriptif) dihitung dari `STRESS_WEIGHT` yang
    dibaca dengan `ast.literal_eval` dari byte `app/emotion.py` yang diverifikasi terhadap HEAD. Rumusnya sama dan
    produksi SER tidak diubah.
- Uji ulang: skenario BP42 "app dimodifikasi" harus ditolak.

**B-P5-2. Executable git dapat dipilih dari folder kerja.**
- Akibat: `shutil.which("git")` di Windows mendahulukan cwd. `git.cmd`/`git.bat`/`git.exe` tak terlacak di `backend/`
  dan root repo mengambil alih semua pemeriksaan git, dan bypass penuh terbukti.
- Perbaikan minimum:
  - tolak `GIT_EXE` yang **tidak absolut** atau berada **di dalam repo**;
  - cari git hanya di entri PATH yang absolut dan berada di luar repo (tanpa cwd);
  - tolak ekstensi `.cmd`/`.bat`;
  - (opsional) samakan dengan jalur yang dicatat di praujian pasca-kunci.
- Uji ulang: kedua skenario BP52 harus ditolak, dengan `NoDefaultCurrentDirectoryInExePath` tidak diset.

**B-P5-3 (dari W-P4-2). Protokol terkunci tidak diikat ke protokol yang diaudit.**
- Perbaikan minimum: praujian pasca-kunci (dan sebaiknya juga gerbang) memverifikasi bahwa JSON protokol terkunci =
  JSON protokol yang divalidasi `praujian_U_v5` (dicari menurut `sha256_protokol` di riwayat git, dibaca dengan
  `cat-file`), **kecuali** field `status`.
- Uji ulang: commit kunci yang juga mengubah `penutur_lain` harus ditolak.

### Warning

- **W-P4-1** (tetap): `lulus` tanpa cek konsistensi `cek`. Perbaiki bersamaan; satu baris.
- **W-P4-3** (tetap; dokumentasikan **sebelum** kunci): prosedur pemulihan bila praujian pasca-kunci gagal atau
  inferensi harus diulang, mencakup berkas mana yang dihapus, commit apa, dan bahwa semuanya tercatat.
- **W-P5-1** (baru): HEAD terlepas atau cabang lain diterima. Jejaknya hanya hash HEAD di praujian/verdict. Saran:
  gerbang mewajibkan `git symbolic-ref HEAD` = `refs/heads/main`, dan pemeriksa mencocokkan `git.head` verdict dengan
  `origin/main`.
- **BATAS** (bukan blocker): tiruan in-process dengan `co_filename` dan `__module__` palsu. Keduanya hanya mungkin bila
  kode sudah berjalan di proses. Setelah B-P5-1 ditutup, satu-satunya jalan ke sana adalah akar kepercayaan
  (interpreter/site-packages), yang memang di luar jangkauan skrip.

## 9. Keterbatasan audit

- Penguncian hanya disimulasikan di clone. Repo utama tidak dikunci, dan `joblib.load` asli tidak pernah dijalankan.
- Kerentanan B-P5-2 bergantung pada `NoDefaultCurrentDirectoryInExePath`. Diuji dengan variabel itu dihapus dari
  lingkungan proses (mewakili PowerShell biasa, karena variabel itu tidak diset di level user/mesin).
- Tidak diuji: `.pyc` rekayasa di `backend/app/__pycache__` (satu kelas dengan B-P5-1), `git` palsu di PATH sistem
  (akar kepercayaan), dan modifikasi venv.
- Bukti audit ditulis di scratchpad dan baru disalin ke `audit_independen_p5/` setelah audit selesai, atas permintaan pemilik proyek.
- Auditor adalah asisten yang juga mengimplementasikan perbaikan sebelumnya (§1).

## 10. Keputusan akhir: **BELUM LAYAK DIKUNCI**

Metodologi tidak berubah. B1–B3 tetap tertutup terhadap perubahan tak sengaja. Semua vektor P4 ditolak.

Namun B-P4-1 dan B-P4-2 **tidak sepenuhnya tertutup**. Dua vektor baru yang terbukti, keduanya lewat berkas lokal tanpa
commit, menghasilkan bypass:
- `git.cmd` tak terlacak (B-P5-2);
- modifikasi `backend/app` (B-P5-1).

Selain itu, W-P4-2 terbukti memungkinkan perubahan kriteria yang memengaruhi verdict lolos saat penguncian (B-P5-3).

Ketiganya memiliki perbaikan kecil dan terarah. Audit berhenti di sini; tidak ada penguncian atau inferensi.
