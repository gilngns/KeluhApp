# Perbaikan blocker P6 dan verifikasi terarah E3-D1

| | |
|---|---|
| dasar | `AUDIT_INDEPENDEN_E3D1_PUTARAN_6.md` (commit `f23fa97`, atas `01ef15f`) |
| lingkup | B-P6-1 (grafts / shallow) dan B-P6-2 (proteksi cabang `main`, diaktifkan manual oleh pemilik repo). **Bukan** audit penuh putaran 7 |
| tidak dilakukan | memuat/unpickle model, inferensi, training, mengunci protokol, mengubah metodologi/ambang/seed/definisi U/data/kriteria, menyentuh TTS atau folder E, mengunduh/memasang apa pun, mengubah bukti audit P1–P6 atau praujian v3–v6, commit/push |

## 1. Ringkasan perubahan

| berkas | perubahan |
|---|---|
| `e3d1.py` | B-P6-1 (§2); `PRAUJIAN_PRA` → `run/praujian_U_v7`; satu cek struktur AST baru (`git_tanpa_grafts_dan_shallow`). SHA `4e1763d4…eb94af` |
| `protokol_e3d1.json` | hanya `skrip_terpatok` (pin baru), `gerbang_inferensi` (+ syarat 3c), `prosedur_penguncian` dan `prosedur_pemulihan` (rujukan folder v6 → v7, pemulihan berikutnya → v8), `rujukan` (+ laporan P6). Field metodologi identik dengan HEAD (dicek otomatis) |
| `.gitattributes` | `-text` untuk `run/praujian_U_v7/**` dan `uji_blocker_p6/**` |
| baru | `run/praujian_U_v7/` (3 berkas), `uji_blocker_p6/` (harness + hasil), laporan ini |

## 2. Perbaikan B-P6-1

1. **`GRAFT_KOSONG`**: path **absolut acak** (`<temp>/e3d1-tanpa-grafts-<uuid4>`), dibuat sekali saat start.
2. **`git()`** membuang semua `GIT_*` dari lingkungan, termasuk `GIT_GRAFT_FILE` lama, lalu menetapkan
   `GIT_GRAFT_FILE = GRAFT_KOSONG` (dan `GIT_NO_REPLACE_OBJECTS=1`). Path itu dicek **tidak ada** di setiap pemanggilan;
   bila ternyata ada, `GIT DITOLAK`. Karena diset setelah pembersihan, nilai ini tidak bisa diganti dari lingkungan.
   Tidak lagi hanya bergantung pada `--no-replace-objects`, yang terbukti tidak mematikan grafts.
3. **`repo_sah()`** dipakai oleh semua pemeriksaan blob HEAD, sehingga berlaku di G3, G5, praujian pasca-kunci, ikatan
   audit, dan pemeriksaan `backend/app`. Fungsi ini kini juga menolak:
   - repo shallow (`git rev-parse --is-shallow-repository` ≠ `false`, atau berkas `.git/shallow` ada), dengan pesan
     `repositori shallow (clone dangkal) ditolak: riwayat tidak utuh; gunakan clone penuh (git fetch --unshallow)`;
   - keberadaan `.git/info/grafts`, dengan pesan `berkas .git/info/grafts ditemukan: riwayat lokal dimanipulasi; …`.
4. **Pemeriksaan git lain dari P4/P5 tidak berubah:** byte = blob HEAD, executable git terverifikasi, `.git`
   tidak dialihkan, `main` = `origin/main`.

## 3. Status B-P6-2: **TERTUTUP (diverifikasi lewat API GitHub)**

- **Akses untuk mengubah pengaturan:** `gh` tidak terpasang, dan tidak ada `GITHUB_TOKEN` / `GH_TOKEN` / `GITHUB_PAT`.
  Kredensial push di Git Credential Manager sengaja tidak dipakai. Karena itu **pemilik repo mengaktifkan proteksi secara
  manual** lewat GitHub Settings: ruleset dan aturan cabang klasik. Asisten tidak mengubah pengaturan apa pun.
- **Sebelum** (2026-12-03 10:19): `branches/main` → `"protected": false`; `rules/branches/main` → `[]`.
- **Sesudah** (2026-12-03 10:21, API publik GitHub, GET tanpa autentikasi):
  - `GET /repos/gilngns/KeluhApp/branches/main` → **`"protected": true`**, `protection.enabled: true` (commit `f23fa97`);
  - `GET /repos/gilngns/KeluhApp/rules/branches/main` → **`{"type": "deletion"}`** dan
    **`{"type": "non_fast_forward"}`**, keduanya dari ruleset `28628683`;
  - `GET /repos/gilngns/KeluhApp/rulesets/28628683` → nama `lindungi-main-e3d1`, `enforcement: active`, target
    `refs/heads/main`, rules `['deletion', 'non_fast_forward']`.
- **Belum dapat diverifikasi dari sini:**
  - isi **bypass list** ruleset, karena tidak ditampilkan tanpa autentikasi. Pemilik repo harus memastikan bypass list
    **kosong** (Settings → Rules → `lindungi-main-e3d1`). Kalau tidak kosong, aktor yang ada di daftar itu masih bisa
    force-push;
  - rincian aturan klasik (mis. `allow_force_pushes`), karena butuh autentikasi. Ruleset di atas sudah memblokir
    force-push dan penghapusan secara mandiri;
  - uji force-push sungguhan, karena merusak.

## 4. Pengujian (`uji_blocker_p6/hasil_uji_blocker_p6.json`): **21/21 benar**, 87 dtk

**Metode:**
- remote bare + clone kerja (`core.autocrlf=true`) dari HEAD `f23fa97`, ditambah versi kerja tiga berkas dan v7 yang
  di-commit di sandbox;
- penguncian disimulasikan di sandbox;
- driver `python -I` nyata tanpa `NoDefaultCurrentDirectoryInExePath`: gerbang berjalan apa adanya, dan `load` pada
  objek joblib yang dikembalikan G7 dipaksa menjadi perekam. **Model tidak pernah di-unpickle.**

| pemeriksaan | hasil | kriteria |
|---|---|---|
| v7 sandbox: lulus, 27/27 cek tepat, 24/24 struktur (termasuk `git_tanpa_grafts_dan_shallow`); CSV v7 = v6 | ✓ | — |
| **repo normal**: kunci status saja → praujian pasca-kunci lulus → G0–G8 + G7 lolos, joblib asli, byte model = pin | ✓ | Repo normal **diterima** |
| kontrol serangan P6 tanpa trik (v7 tersentuh 3 commit) | ditolak (ikatan audit) | — |
| **`.git/info/grafts`** (git naif + `--no-replace-objects` melihat v7 disentuh **1** commit) → praujian pasca-kunci / inferensi | DITOLAK ("berkas .git/info/grafts ditemukan") / G3 DITOLAK; tidak ada keluaran tertulis | Grafts lokal **ditolak** |
| **`GIT_GRAFT_FILE` dari lingkungan** → berkas graft di luar repo (git naif melihat 1 commit) → praujian pasca-kunci / inferensi | dinetralkan: riwayat asli terlihat → DITOLAK (v7 disentuh 3 commit) / G5; tidak ada keluaran tertulis | **Dinetralkan** |
| **clone `--depth 2`** dari riwayat serangan (git naif melihat 1 commit) → praujian / inferensi | DITOLAK ("repositori shallow …") / G3 | Shallow **ditolak** |
| clone `--depth 1` **sah** (mis. CI) → inferensi; lalu `git fetch --unshallow` | G3 shallow (pesan jelas) → setelah unshallow **lolos** | — |
| regresi: skrip + `assume-unchanged` (P4); `app/emotion.py` diubah (P5); `git.cmd` di root + `backend/` (P5); keluaran inferensi ada (P5); kunci + `penutur_lain` (P5) | G3 / G7 / git asli dipakai & lolos / G8 / ikatan audit | tidak ada regresi |
| bukti lama repo utama (80 berkas) | tidak berubah | ✓ |

Harness P6 (`audit_independen_p6`) **tidak** dijalankan ulang, karena terkunci ke commit `01ef15f` (cek identitas).
Regresi yang relevan sudah tercakup di tabel di atas.

**Praujian pra-kunci repo utama (`run/praujian_U_v7/`):**
- lulus, `daftar_cek_sesuai`, 27/27 cek, 24/24 cek struktur, tahap `pra_kunci`;
- SHA skrip = berkas = `skrip_terpatok`; SHA protokol = berkas; `sha256_input` = 4 pin protokol;
- git `C:\Program Files\Git\mingw64\bin\git.exe` 2.43.0, `main` = `origin/main` = `f23fa97`.

## 5. SHA-256 skrip dan artefak U_v7

| berkas | SHA-256 |
|---|---|
| `e3d1.py` (= `skrip_terpatok`) | `4e1763d499a867e2cb7d9237b8b34c230dfe1e307c3f8e5fe359896af3eb94af` |
| `protokol_e3d1.json` (= `sha256_protokol` di v7) | `1f772fe2af2b69c073cec3a5da55e0586dc2c84131e7d3072f3d91389fda268e` |
| `run/praujian_U_v7/praujian_e3d1.json` | `5f4d154ef1d430d4712af599f1889bd5461081928adad9a9e7b63ee226013711` |
| `run/praujian_U_v7/praujian_pergeseran_per_kondisi.csv` | `218dc638481cf0caff8ec44c4b32105be7c8d5d91a91ee38f102da2a83d55399` (= v6 = v5 = v4 = v3) |
| `run/praujian_U_v7/praujian_ringkas_per_kondisi.csv` | `00fb642e1db7d9b0a0099daab738db541c8d024beb2c8307d6cdfb1087ab6651` (= v6 = v5 = v4 = v3) |
| `uji_blocker_p6/uji_blocker_p6_e3d1.py` | `89fc730dd9bc6cf70e16d249583e05c4c56549bc9ad6b3a55b85236579e51825` |
| `uji_blocker_p6/hasil_uji_blocker_p6.json` | `81fa3a09563a152dbfc524f636c9658ad75184fb758bed4bcfd2cd15a5b7cefb` |

Pin input tidak berubah: model `f5a8c246…`, manifest `cf15808e…`, fitur_cache `95b4cc83…`, fitur_inesco `b272f8d6…`.

## 6. Metodologi tidak berubah

- Protokol vs HEAD: berubah hanya `gerbang_inferensi`, `prosedur_pemulihan`, `prosedur_penguncian`, `rujukan`, dan
  `skrip_terpatok`. Identik: `kriteria`, `rng`, `acuan_populasi`, `fitur`, `evaluasi`, `kondisi`, `revisi_definisi`,
  `keputusan_pemilik`, `model`, `input_terpatok`, `status`.
- Fungsi analisis tidak disentuh. Perubahan skrip hanya di `git()`, `repo_sah()`, konstanta, docstring, dan satu cek
  struktur.
- v7 vs v6: **kedua CSV identik byte**; `oracle`, `bobot_ucapan`, `n_kondisi`, `fitur`, dan `silang` identik. Tidak ada
  perbedaan yang perlu ditelusuri.

## 7. Bukti lama tidak diubah

- SHA 79 berkas `e3d_rencana/` dicatat sebelum mengedit, lalu dibandingkan sesudahnya.
- Yang berbeda hanya `e3d1.py` dan `protokol_e3d1.json`; yang bertambah hanya `run/praujian_U_v7/`, `uji_blocker_p6/`,
  dan laporan ini.
- Yang identik:
  - `praujian_U_v3` … `praujian_U_v6`, `praujian_U_v2`, `praujian_U`;
  - `audit_independen_p4/p5/p6`;
  - semua laporan dan `uji_*` lama.

## 8. Belum dapat diverifikasi

- **B-P6-2:** isi bypass list ruleset dan rincian aturan klasik (butuh autentikasi), serta uji force-push sungguhan (merusak). Lihat §3.
- **Force-push sungguhan ke GitHub** tidak diuji, karena merusak; cukup bukti dari API.
- **Jalur sesudah `joblib.load` sungguhan** (unpickle, prediksi, GERBANG 7b atas model nyata) tidak dijalankan
  (dilarang).
- **Penguncian nyata di repo utama** tidak dilakukan (dilarang); hanya disimulasikan di sandbox.

## 9. Kesimpulan

- **B-P6-1: TERTUTUP.** Grafts lokal ditolak, `GIT_GRAFT_FILE` berbahaya dinetralkan, clone shallow ditolak, dan repo
  normal diterima. v7 valid; SHA skrip dan artefak konsisten dengan protokol; metodologi tidak berubah; bukti lama utuh.
- **B-P6-2: TERTUTUP**, terverifikasi lewat API GitHub: `protected: true`, dan ruleset aktif `lindungi-main-e3d1`
  dengan `deletion` + `non_fast_forward` pada `main`. Satu syarat konfirmasi: bypass list ruleset harus kosong (dicek
  pemilik di halaman Settings, karena tidak terlihat tanpa autentikasi).
- **Rekomendasi:** setelah perubahan ini di-commit dan di-push (satu commit, lihat di bawah), protokol **siap ditinjau
  dan disetujui untuk dikunci**. Penguncian dan inferensi tetap menunggu persetujuan eksplisit pemilik proyek.
- **Untuk commit nanti:** `e3d1.py`, `protokol_e3d1.json`, `.gitattributes`, dan `run/praujian_U_v7/` **wajib satu
  commit** (ikatan audit mengambil protokol acuan dari commit yang menambahkan v7). Folder data di-gitignore, jadi pakai
  `git add -f`.
