# Audit independen E3-D1, putaran 6 (penutup), commit `01ef15f`

## 1. Ringkasan keputusan: **BELUM LAYAK DIKUNCI**

- Ketiga blocker P5 tertutup untuk semua vektor yang dilaporkan sebelumnya.
- W-P4-1, W-P4-3, dan W-P5-1 tertutup.
- Metodologi tidak disentuh.

Namun audit ini menemukan **satu bypass nyata yang terbukti end-to-end** terhadap ikatan kunci (B-P5-3), ditambah
**satu kontrol operasional yang terbukti tidak aktif**:

- **B-P6-1.** `ikatan_audit` dapat diakali lewat **`.git/info/grafts`** atau **clone dangkal (shallow)**. Kriteria
  (`penutur_lain`) diubah lewat commit biasa **tanpa force-push**, lalu praujian pasca-kunci dan gerbang G0–G8 **lolos**.
  Perbaikannya dua baris, dan efektivitasnya sudah dibuktikan.
- **B-P6-2.** Cabang `main` di GitHub **tidak diproteksi** (diverifikasi langsung). Force-push dapat menulis ulang
  riwayat sehingga ikatan kunci lolos **tanpa jejak** di cabang.

Keduanya tidak menyentuh metodologi. §8 menjelaskan jalur penutupan yang sempit: perbaikan kecil dan verifikasi
terarah, tanpa putaran audit penuh baru.

## 2. Identitas commit dan kondisi repository (diverifikasi langsung)

| pemeriksaan | hasil |
|---|---|
| HEAD | `01ef15f643194e6e3be454caef0a3eddccc30735` |
| cabang | `refs/heads/main` (bukan detached) |
| `origin/main` lokal / di server (`git ls-remote`) | `01ef15f` / `01ef15f` |
| working tree | bersih; 0 flag indeks (`assume-unchanged`/`skip-worktree`); 0 replace ref; tanpa `info/grafts`; bukan shallow; stash kosong; tanpa alternates; tanpa `core.worktree` |
| berkas wajib dalam commit yang sama | `e3d1.py`, `protokol_e3d1.json`, `.gitattributes`, dan ketiga berkas `run/praujian_U_v6/` terakhir disentuh di `01ef15f`. Berkas v6 disentuh tepat 1 commit |
| byte working tree = blob commit (`hash-object --no-filters` = `HEAD:<path>`) | ya, untuk keenam berkas di atas |
| berkas bayangan di root/`backend/` (`git.*`, `joblib*`, `sklearn`, `sitecustomize.py`, `app/*.pyc`) | tidak ada. Hanya `backend/app/__pycache__/` (diabaikan, tidak relevan karena app tidak diimpor) |
| repo utama sesudah audit | 91 berkas identik; `git status` bersih; folder kerja audit dihapus |

## 3. Blocker P5

### B-P5-1: isolasi `backend/app` → **TERTUTUP**

Statis (dari blob `01ef15f`):
- tidak ada `exec`, `eval`, `compile`, `__import__`, `importlib.import_module`, `runpy`, atau `pickle.load(s)`;
- impor `app` hanya ada di `bagian_fitur`, yang menolak bila protokol terkunci **sebelum** impor itu;
- urutan pemanggilan: `periksa_gerbang_inferensi()` → `muat_pustaka_ml()` → `joblib.load`. Di dalam G7,
  `muat_stress_produksi` berjalan pertama.

Uji (proses nyata, clone baru):

| uji | hasil |
|---|---|
| `app/emotion.py` + 1 baris komentar (belum commit) | G7 DITOLAK |
| `.py` tak terlacak di `app/` | G7 DITOLAK |
| rumus `stress_from_probs` diubah + commit + push | G7 DITOLAK (rumus berbeda) |
| `app/emotion.py` beda **hanya** akhir baris | lolos (disengaja; app tidak dieksekusi) |
| **baru:** `.pyc` rekayasa di `app/__pycache__` + `backend/sitecustomize.py` + `usercustomize.py` yang menulis berkas penanda | **tidak ada satu pun yang dieksekusi** (0 penanda), gerbang lolos dengan joblib asli |

**Pemeriksaan statis model** dengan `pickletools` (dekompresi zlib lalu membaca opcode; **tanpa unpickle**, tanpa
membangun objek, tanpa impor). Model hanya merujuk `joblib.numpy_pickle`, `numpy.*`, dan `sklearn.pipeline` /
`preprocessing._data` / `_label` / `neural_network.*`. Tidak ada rujukan ke `app`, `ml`, atau `__main__`, sehingga
jalur unpickle setelah `sys.path` dibersihkan dan GERBANG 7b dapat dilalui.

### B-P5-2: executable git → **TERTUTUP**

Statis: satu-satunya `subprocess` adalah `git()`; git dicari `_cari_git()` dan divalidasi `_git_tidak_sah()` di setiap
pemanggilan.

| uji (lingkungan tanpa `NoDefaultCurrentDirectoryInExePath`) | hasil |
|---|---|
| `git.cmd`/`.bat`/`.exe` palsu di root **dan** `backend/`; PATH diawali `.`, `backend`, root, `backend` absolut | git asli `C:\Program Files\Git\mingw64\bin\git.exe` dipakai; log palsu tidak tersentuh; gerbang lolos |
| **baru:** junction **di luar repo** yang menunjuk ke `backend/` (berisi `git.exe` palsu) di awal PATH | dilewati; git asli dipakai |
| `GIT_EXE` relatif / di dalam repo / lewat junction ke dalam repo / `.cmd` | `GIT DITOLAK` ×4 |
| `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE`/`GIT_GRAFT_FILE` → repo lain berisi skrip yang diubah | G3 DITOLAK |

### B-P5-3: ikatan kunci → **TERTUTUP untuk perubahan langsung, TIDAK tertutup terhadap manipulasi riwayat lokal (B-P6-1)**

| uji | hasil |
|---|---|
| kunci **status saja** | praujian pasca-kunci lulus, gerbang lolos (kontrol positif) |
| kunci + `penutur_lain` / kunci + field baru | DITOLAK (ikatan audit menyebut field), tanpa keluaran |
| kunci + angka ditulis beda tetapi nilainya sama (`0.03` → `3e-2`) | diterima. Perbandingan atas JSON terurai, maknanya identik (INFO) |
| praujian v6 dibuat ulang lewat commit biasa (hapus v6 + ubah kriteria + v6 baru + kunci), **tanpa trik** | DITOLAK (v6 disentuh 3 commit) |
| **sama + `.git/info/grafts` lokal** | **praujian pasca-kunci LULUS, gerbang G0–G8 lolos, byte model = pin** → B-P6-1 |
| **sama + clone `--depth 2` dari remote itu** | **LULUS, gerbang lolos** → B-P6-1 |
| clone dangkal **sah** (`--depth 1`, mis. CI) dari repo terkunci | gagal-tertutup (G5 ikatan audit), bukan lolos |

## 4. Warning sebelumnya

| | hasil |
|---|---|
| **W-P4-1** | statis: `CEK_WAJIB` = 27. Uji: 1 cek wajib hilang → G5 DITOLAK. **Baru:** kunci cek ganda di JSON (`false` lalu `true`) → diterima, karena parser mengambil nilai terakhir. Ini hanya kosmetik: butuh berkas palsu yang di-commit, dan nilai efektifnya tetap `true` (INFO). **Tertutup** |
| **W-P5-1** | commit lokal belum di-push, detached HEAD, cabang lain → G3 DITOLAK. **Tertutup** (catatan: memeriksa ref lokal `origin/main`, jadi butuh `git fetch` sesuai `verifikasi_origin`) |
| **W-P4-3** | GERBANG 8 menolak bila `e3d1_verdict.json` sudah ada, **sebelum komputasi**. `prosedur_pemulihan` di protokol: tanpa reset/amend/rebase/force-push, bukti dipindah dengan `git mv` ke `*_gagal_<n>`, pengulangan di clone sekali-pakai. **Tertutup**. Pelarangan force-push masih bersifat tertulis; lihat B-P6-2 |

## 5. Force-push dan akar kepercayaan

**Force-push (diverifikasi langsung, API publik GitHub, GET tanpa autentikasi):**
- `GET /repos/gilngns/KeluhApp/branches/main` → `"protected": false` (commit `01ef15f`);
- `GET /repos/gilngns/KeluhApp/rules/branches/main` → `[]` (tidak ada ruleset aktif).

Jadi **tidak ada proteksi teknis**. Siapa pun yang punya akses push dapat menulis ulang riwayat (v6 baru untuk protokol
yang diubah) lalu `push -f`, dan ikatan kunci lolos tanpa jejak di cabang. Larangan di `prosedur_pemulihan` bukan
kontrol teknis. Klasifikasi: **blocker operasional (B-P6-2)**. Perbaikannya pengaturan, bukan kode.

Catatan: `gh` tidak terpasang, sehingga rincian proteksi klasik yang butuh autentikasi (mis.
`allow_force_pushes`) tidak dibaca. Kesimpulan "tidak diproteksi" cukup dari `protected: false` dan ruleset kosong.

**Akar kepercayaan** (interpreter, site-packages, `.pth`/`sitecustomize` di site-packages, `git.exe` di PATH sistem):
- pemalsuan in-process tetap mungkin bila salah satunya sudah dimodifikasi;
- jalur verdict mencatat versi paket dan path git, dan semua pintu masuk dari **dalam repo** (berkas bayangan, `app`,
  `sitecustomize` di `backend/`, git di cwd) sudah ditutup dan diuji.

Klasifikasi: **risiko lingkungan yang diterima dengan kontrol operasional**:
- jalankan dari venv lab yang sama;
- cocokkan `versi_lingkungan` dan `git_exe` di verdict dengan praujian.

## 6. Pengujian yang benar-benar dijalankan

| kelompok | bukti |
|---|---|
| identitas & integritas repo (§2) | perintah git langsung di repo utama (read-only) |
| proteksi cabang | `curl` GET ke API publik GitHub |
| grafts/shallow pada git 2.43 + efektivitas perbaikan | repo mini sementara: grafts dihormati walau `--no-replace-objects` (1 vs 2 commit); `GIT_GRAFT_FILE=<tak ada>` mengembalikan 2; `--is-shallow-repository` → `true` |
| statis kode | AST atas blob `01ef15f` |
| statis model | `pickletools` atas byte model terdekompresi, tanpa unpickle |
| harness `audit_putaran6.py` (SHA `156035af…`) | **31/31 kasus sesuai catatan**, 161,5 dtk. Hasil di `hasil_audit_putaran6.json` (`39ac8b2f…`), log `audit6_log.txt` (`f735dbeb…`). Remote bare + clone `autocrlf` dari repo utama; driver memaksa `load` pada objek joblib yang dikembalikan G7 menjadi perekam, **model tidak pernah di-unpickle** |

Bukti audit ditulis di scratchpad selama audit (repo read-only), lalu atas permintaan pemilik proyek disalin byte demi byte ke `audit_independen_p6/` (lihat `SHA256SUMS.txt`, `README.md`).

## 7. Bukti dan keterbatasan per pengujian

- **Hasil dari harness implementer (`uji_blocker_p5`, 77/77) tidak dijadikan bukti.** Semua kasus di atas dijalankan
  ulang dengan harness baru.
- **BELUM DIVERIFIKASI (dilarang):**
  - jalur sesudah `joblib.load` sungguhan (unpickle, `predict_proba`, GERBANG 7b atas model nyata, penulisan verdict).
    7b hanya dinalar dari analisis opcode statis;
  - perilaku force-push nyata di GitHub (dilarang push);
  - log audit GitHub.
- Uji grafts/shallow memakai remote bare lokal sebagai "server". Jejak di server dihitung dari remote itu (v6 tersentuh
  3 commit).
- Penguncian hanya disimulasikan di sandbox.

## 8. Temuan baru dan perbaikan minimal

**B-P6-1 (BLOCKER): ikatan kunci diakali lewat grafts atau shallow.**

- **Jalur reproduksi:**
  1. commit biasa: ubah `kriteria.K_oracle.penutur_lain` dan `git rm run/praujian_U_v6`, lalu push;
  2. `--bagian praujian` (pra-kunci) menulis v6 baru untuk protokol yang diubah; commit dan push;
  3. kunci status; commit dan push;
  4. **(a)** tulis `.git/info/grafts` lokal yang membuat induk commit v6-baru = induk `01ef15f`, **atau (b)** clone
     `--depth 2`;
  5. praujian pasca-kunci → LULUS; commit dan push; gerbang G0–G8 lolos.
- **Dampak:** protokol dengan kriteria berbeda dari yang diaudit lolos semua pemeriksaan otomatis. Jejaknya hanya
  di riwayat server (v6 tersentuh 3 commit), dan bisa dihapus bila digabung dengan force-push (B-P6-2).
- **Perbaikan minimal**, terbukti di git 2.43:
  - di `git()`, tambahkan `env["GIT_GRAFT_FILE"] = <path yang dijamin tidak ada>`;
  - di `repo_sah()`, tolak bila `git rev-parse --is-shallow-repository` = `true`.

  Karena skrip berubah, pin berubah, sehingga butuh praujian pra-kunci di folder baru (`PRAUJIAN_PRA` →
  `praujian_U_v7`), di-commit bersama skrip dan protokol. Metodologi tidak berubah.

**B-P6-2 (BLOCKER operasional): proteksi cabang `main` tidak aktif.**

- **Perbaikan:** GitHub → Settings → Rules/Branches: untuk `main`, **blokir force-push** dan **larang penghapusan
  cabang**.
- **Verifikasi:** `GET /repos/gilngns/KeluhApp/rules/branches/main` memuat aturan `non_fast_forward` dan `deletion`,
  atau `branches/main` → `"protected": true`.

**Jalur penutupan yang disarankan:** setelah kedua perbaikan, cukup verifikasi terarah.
- Ulangi uji grafts, shallow, dan kontrol positif dengan skrip baru, lalu cek API proteksi.
- Tidak perlu putaran audit penuh, karena bagian lain tidak berubah.

## 9. Risiko yang diterima

| risiko | alasan | kontrol |
|---|---|---|
| akar kepercayaan (interpreter, site-packages, git sistem) | di luar jangkauan skrip; semua pintu masuk dari repo tertutup | venv lab yang sama; cocokkan `versi_lingkungan` dan `git_exe` di verdict dengan praujian |
| `backend/app` dibandingkan modulo CRLF | app tidak dieksekusi; akhir baris tidak mengubah isi yang dibaca | rumus dipatok AST |
| bobot `STRESS_WEIGHT` yang di-commit ulang diterima | skor stress hanya deskriptif; perubahannya terlihat di riwayat | — |
| format angka berbeda bernilai sama di protokol; kunci JSON ganda di praujian | makna/nilai efektif identik; butuh commit | — |
| `origin/main` diperiksa sebagai ref lokal | gerbang tidak melakukan fetch | `git fetch` sesuai `verifikasi_origin` |

Keterbatasan statistik dari putaran 1–5 tetap berlaku dan tidak disentuh:
- 4 penutur;
- ujaran akting, subset 3 kelas;
- estimasi titik;
- K-plasebo;
- mbaz di luar rentang latih;
- dominasi fcim/fyat;
- kontrol non-F0 terbatas;
- revisi P → U.

## 10. Keputusan akhir: **BELUM LAYAK DIKUNCI**

Alasannya: ada bypass nyata terhadap gerbang (B-P6-1, terbukti end-to-end), dan kontrol force-push terbukti tidak aktif
(B-P6-2).

Tidak ada masalah metodologi, artefak, atau integritas commit. Kedua blocker memiliki perbaikan kecil yang sudah
dibuktikan efektif.

Protokol tidak dikunci dan inferensi tidak dijalankan. Langkah berikutnya menunggu persetujuan pengguna.
