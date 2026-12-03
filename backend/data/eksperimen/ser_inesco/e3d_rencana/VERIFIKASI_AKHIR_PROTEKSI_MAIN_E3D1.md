# Verifikasi akhir proteksi `main` dan integritas E3-D1 (commit `214834f`)

Waktu: 2026-12-03 10:25 (WIB+). Sifat: baca-saja.
- Tidak ada perubahan repo, commit, push, penguncian, pemuatan model, atau inferensi.
- API GitHub diakses lewat GET publik **tanpa autentikasi**, karena `gh` dan token tidak tersedia, dan kredensial push
  tidak dipakai.
- Laporan ditulis di luar repo (scratchpad) selama verifikasi, lalu disalin ke repo atas permintaan pemilik proyek. Objek verifikasi tetap commit `214834f`.

## Hasil per butir

| # | butir | status | bukti |
|---|---|---|---|
| 1 | ruleset `lindungi-main-e3d1` ada | **TERVERIFIKASI** | `GET /repos/gilngns/KeluhApp/rulesets/28628683` → `name: lindungi-main-e3d1`, `source_type: Repository` |
| 2 | aktif & menargetkan `main` | **TERVERIFIKASI** | `enforcement: active`, `target: branch`, `conditions.ref_name.include = ["refs/heads/main"]`, `exclude = []` |
| 3 | `bypass_actors` kosong | **BELUM DIVERIFIKASI** | respons tanpa autentikasi **tidak memuat** kunci `bypass_actors` (kunci yang dikembalikan: `_links, conditions, created_at, enforcement, id, name, node_id, rules, source, source_type, target, updated_at`). Kosong atau tidaknya tidak bisa dibuktikan dari sini |
| 4 | aturan force-push dan penghapusan aktif | **TERVERIFIKASI** | `rules` ruleset = `[deletion, non_fast_forward]`; `GET …/rules/branches/main` (aturan efektif untuk `main`) = `deletion` dan `non_fast_forward`, keduanya dari ruleset `28628683`; `GET …/branches/main` → `protected: true`, `protection.enabled: true` |
| 5 | tidak ada ruleset atau aturan lain yang memberi pengecualian | **SEBAGIAN** | `GET …/rulesets?includes_parents=true` → **hanya** ruleset `28628683` (aktif). Pemilik repo bertipe `User` (bukan organisasi), jadi tidak ada ruleset organisasi. Di GitHub, aturan dari ruleset dan proteksi klasik **digabung**: versi paling ketat yang berlaku, sehingga ruleset atau aturan lain tidak bisa melonggarkannya. Satu-satunya jalur pengecualian adalah bypass list ruleset itu sendiri (butir 3). Detail proteksi klasik (`…/branches/main/protection`) → **HTTP 401**, belum diverifikasi; tetapi proteksi klasik tidak dapat membatalkan aturan ruleset |
| 6 | HEAD = `origin/main` = `214834f` | **TERVERIFIKASI** | HEAD = `origin/main` lokal = `git ls-remote` server = `214834fd3e6e01f76e64a736cb7a6761d40be361`; cabang `refs/heads/main`; working tree bersih; 0 flag indeks; tidak shallow; tanpa grafts; 0 replace ref |
| 7 | pin skrip & integritas U_v7 | **TERVERIFIKASI** | `e3d1.py` SHA `4e1763d4…` = `skrip_terpatok` = `sha256_skrip` di v7. v7: lulus, `pra_kunci`, 27/27 cek `true`, `daftar_cek_sesuai`, 24/24 struktur; `sha256_protokol` = berkas (`1f772fe2…`); `sha256_input` = 4 pin `input_terpatok`. Ketiga berkas v7 tersentuh tepat 1 commit (`214834f`), byte = blob HEAD. Dengan kode gerbang sendiri: `repo_sah` lolos, `cabang_sah` lolos, v7 = blob HEAD, dan `ikatan_audit` lolos bila status diubah **di memori** (tidak ditulis) |

## Kesimpulan

- **Integritas commit, pin skrip, dan U_v7: TERVERIFIKASI.**
- **Proteksi `main`:** aktif, menargetkan `main`, dan memblokir force-push serta penghapusan (TERVERIFIKASI).
  **Tetapi `bypass_actors` BELUM DIVERIFIKASI**, karena API publik tidak menampilkannya. Kalau bypass list berisi
  aktor (mis. admin atau pemilik repo), aktor itu masih bisa force-push. Detail proteksi klasik juga belum
  terverifikasi (401), meskipun tidak dapat melonggarkan ruleset.
- Karena butir 3 menjadi syarat yang diminta, verifikasi proteksi **belum lengkap**.

## Cara melengkapi butir 3 (oleh pemilik repo; tidak dilakukan dari sini)

Pilih salah satu:
- **Antarmuka web:** buka `https://github.com/gilngns/KeluhApp/rules/28628683`. Bagian **Bypass list** harus
  menampilkan bahwa belum ada bypass yang ditambahkan (kosong). Simpan tangkapan layar sebagai bukti.
- **API terautentikasi** (dijalankan pemilik dengan `gh` yang sudah login):
  `gh api repos/gilngns/KeluhApp/rulesets/28628683 --jq '.bypass_actors'` → hasil yang diharapkan `[]`. Opsional:
  `gh api repos/gilngns/KeluhApp/branches/main/protection --jq '{force: .allow_force_pushes.enabled, delete: .allow_deletions.enabled}'`
  → keduanya `false`.

Setelah bukti butir 3 tersedia, tidak ada lagi pemeriksaan yang tertunda untuk proteksi `main`. Penguncian protokol dan
inferensi tetap menunggu persetujuan eksplisit pemilik proyek.
