# Verifikasi akhir proteksi `main` dan integritas E3-D1

| | |
|---|---|
| versi laporan | 2 (2026-12-03 10:38 WIB). Versi 1 (10:25, commit `0304b2b`) menyatakan `bypass_actors` BELUM DIVERIFIKASI |
| objek | skrip, protokol, dan praujian di commit `214834f`; repo saat diperiksa di commit `0304b2b` (`214834f` + laporan ini) |
| sifat | baca-saja: tidak ada perubahan selain berkas laporan ini, tanpa commit/push, tanpa penguncian, tanpa memuat model, tanpa inferensi |
| sumber bukti | (a) perintah git dan kode gerbang `e3d1.py` di repo lokal; (b) GET publik API GitHub **tanpa autentikasi**; (c) hasil `gh` **terautentikasi** yang dijalankan **pemilik repo** dan diberikan kepada asisten (butir 3) |

## Hasil per butir

| # | butir | status | bukti |
|---|---|---|---|
| 1 | ruleset `lindungi-main-e3d1` ada | **TERVERIFIKASI** (b) | `GET /repos/gilngns/KeluhApp/rulesets/28628683` → `name: lindungi-main-e3d1`, `source_type: Repository` |
| 2 | aktif & menargetkan `main` | **TERVERIFIKASI** (b) | `enforcement: active`, `target: branch`, `conditions.ref_name.include = ["refs/heads/main"]`, `exclude = []` |
| 3 | `bypass_actors` kosong | **TERVERIFIKASI** (c) | pemilik repo menjalankan GitHub CLI terautentikasi atas ruleset `lindungi-main-e3d1` dengan hasil **`bypass_actors = []`**. Asisten tidak punya akses terautentikasi, jadi tidak bisa mengulang pemeriksaan ini secara independen. Bukti pendukung (b): `updated_at` ruleset = `2026-12-03T03:19:56.398Z`, masih sama sejak dibuat, sehingga ruleset tidak diubah setelah bypass list diperiksa |
| 4 | force-push & penghapusan diblokir | **TERVERIFIKASI** (b) | `rules` = `[deletion, non_fast_forward]`; `GET …/rules/branches/main` (aturan efektif untuk `main`) = `deletion` + `non_fast_forward` dari ruleset `28628683`; `GET …/branches/main` → `protected: true` |
| 5 | tanpa ruleset/aturan lain yang memberi pengecualian | **TERVERIFIKASI** (b + c) | `GET …/rulesets?includes_parents=true` → hanya ruleset `28628683`. Pemilik repo bertipe `User`, jadi tanpa ruleset organisasi. Aturan ruleset dan proteksi klasik digabung (versi paling ketat yang berlaku), sehingga satu-satunya jalur pengecualian adalah bypass list, dan itu kosong (butir 3). Detail proteksi klasik (`…/branches/main/protection`) tetap HTTP 401 tanpa autentikasi, tetapi tidak dapat melonggarkan ruleset |
| 6 | HEAD = `origin/main` | **TERVERIFIKASI** (a) | HEAD = `origin/main` lokal = `git ls-remote` server = `0304b2b`; cabang `refs/heads/main`; working tree bersih (sebelum laporan ini diperbarui); 0 flag indeks; tidak shallow; tanpa grafts; 0 replace ref |
| 7 | pin skrip & integritas U_v7 | **TERVERIFIKASI** (a) | `e3d1.py` SHA `4e1763d499a867e2…` = `skrip_terpatok` = `sha256_skrip` di v7. v7: lulus, `pra_kunci`, 27/27 cek `true`, `daftar_cek_sesuai`, 24/24 struktur; `sha256_protokol` = berkas (`1f772fe2…`); `sha256_input` = 4 pin `input_terpatok`. Kode gerbang: `repo_sah` dan `cabang_sah` lolos; v7 = blob HEAD; `ikatan_audit` lolos dengan status diubah **di memori saja** |
| 8 | commit laporan tidak mengubah skrip/protokol/praujian | **TERVERIFIKASI** (a) | `git diff --name-status 214834f 0304b2b` → hanya `A VERIFIKASI_AKHIR_PROTEKSI_MAIN_E3D1.md`. Blob `e3d1.py`, `protokol_e3d1.json`, dan ketiga berkas `praujian_U_v7/` identik di `214834f` dan HEAD, dengan byte working tree = blob |

Catatan: commit yang memuat pembaruan laporan ini (bila nanti di-commit) juga hanya boleh menyentuh berkas ini. Ikatan
audit tidak terpengaruh, karena protokol acuan diambil dari commit yang menambahkan `praujian_U_v7` (`214834f`).

## Ringkasan kesiapan lock

| syarat | status |
|---|---|
| blocker P5 (B-P5-1/2/3) dan warning P4/P5 | tertutup (audit P6 + verifikasi terarah) |
| B-P6-1 grafts / shallow | tertutup (uji terarah 21/21, `uji_blocker_p6/`) |
| B-P6-2 proteksi `main` | tertutup: ruleset aktif, force-push & penghapusan diblokir, bypass list kosong (butir 1–5) |
| integritas commit, pin skrip, U_v7 | terverifikasi (butir 6–8) |
| metodologi (ambang, seed, definisi U, kondisi, metrik, bootstrap) | tidak berubah sejak `b654e01` (laporan P5/P6); CSV praujian v3 = v4 = v5 = v6 = v7 byte |
| status protokol | masih **BELUM DIKUNCI** (sesuai larangan) |

**Kesimpulan:** semua syarat teknis yang diminta audit untuk penguncian sudah terpenuhi. Protokol E3-D1 **siap
dikunci**, dan penguncian **hanya** dilakukan dengan persetujuan eksplisit pemilik proyek.

Bila disetujui, urutannya mengikuti `prosedur_penguncian` di protokol:
1. ubah **hanya** field `status` menjadi diawali `dikunci`;
2. commit dan push;
3. `git fetch`, pastikan HEAD = `origin/main`;
4. `--bagian praujian` (pasca-kunci) → `run/praujian_terkunci/`;
5. `git add -f` dan commit, lalu push;
6. inferensi (`--bagian inferensi --konfirmasi-inferensi`) **hanya** setelah persetujuan terpisah.

Keterbatasan yang tetap berlaku (risiko diterima, laporan P6 §9):
- akar kepercayaan: interpreter, site-packages, dan `git.exe` sistem;
- jalur sesudah `joblib.load` sungguhan belum pernah dijalankan;
- keterbatasan statistik:
  - 4 penutur;
  - ujaran akting, 3 kelas;
  - estimasi titik;
  - K-plasebo;
  - mbaz di luar rentang latih;
  - dominasi fcim/fyat;
  - kontrol non-F0 terbatas;
  - revisi P → U.
