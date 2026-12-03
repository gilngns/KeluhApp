# Bukti audit independen E3-D1 putaran 4

Berkas di folder ini adalah harness dan hasil yang dipakai untuk `../AUDIT_INDEPENDEN_E3D1_PUTARAN_4.md` (commit
`a5e1d8a`). Objek auditnya adalah commit `d81d7d9`. Ketiga berkas disalin **byte demi byte** dari scratchpad sesi audit,
tanpa perubahan isi. SHA-256 ada di `SHA256SUMS.txt`, dan `.gitattributes` menandai folder ini `-text` agar akhir baris
tidak dikonversi.

| berkas | isi |
|---|---|
| `audit_putaran4.py` | harness audit (SHA `31d19137…`, sama dengan yang dikutip laporan P4) |
| `hasil_audit_putaran4.json` | 86 kasus: nama, harapan, hasil aktual, PASS/FAIL, catatan; `info` berisi pin, diff `bagian_inferensi`, dan daftar fungsi identik/berubah (AST) |
| `audit4_log.txt` | keluaran konsol run final (`86/86 PASS, 132.0 dtk; bypass_assume_unchanged=True; praujian_tidak_konsisten_diterima=True`) |

Run pertama memberi 81/84 karena tiga harapan harness yang salah. Perbaikan harness dan alasannya ada di laporan P4 §1.
Log run pertama tidak disimpan; yang ada di sini hanya run final.

## Cara menjalankan (dan kapan TIDAK bisa direproduksi)

```
backend\data\tts-lab\.venv\Scripts\python.exe -I audit_putaran4.py <folder_kerja_kosong>
```

Syarat, semuanya terkodekan keras di harness:

- **Windows**, repo di `C:\Users\NITRO 5\Downloads\echomirror\echomirror` (konstanta `REPO`), `git` di PATH, dan venv
  lab `backend/data/tts-lab/.venv` (Python 3.12, numpy, pandas).
- Working tree repo harus berada di commit **`d81d7d9`** (konstanta `TARGET`). Di commit lain, cek SHA, pin, dan HEAD
  akan gagal, karena harness ini menguji commit itu secara khusus.
- Berkas yang **tidak** ada di repo publik (di-gitignore, data penelitian): `backend/data/inesco/manifest.csv` dan
  `backend/data/fitur_cache.npz` dengan SHA sesuai `input_terpatok`. Tanpa keduanya, harness **tidak dapat**
  direproduksi.
- Hasil berkas `.json` ditulis ke folder induk dari `<folder_kerja>`.

Harness membuat `git clone` ke `<folder_kerja>`, tidak mengubah repo utama, dan **tidak memuat model**: stub
`joblib.py` di sandbox hanya mencatat SHA byte. Catatan: commit sesudah `d81d7d9` (perbaikan B-P4-2) sengaja
**menolak** stub berbasis berkas seperti itu, sehingga harness ini tidak lagi dapat mencapai `joblib.load` pada
skrip yang lebih baru.

## Informasi lokal di berkas

Isinya memuat path lokal Windows (`C:\Users\NITRO 5\...`, termasuk folder temp sesi `...\AppData\Local\Temp\claude\...`)
dan nama pengguna git palsu `auditor4` / `a4@sandbox.lokal`. Path `C:\Users\NITRO 5\...` sudah tercantum di
`CLAUDE.md` repo. Tidak ada email asli, token, kata sandi, atau kredensial. Isi tidak disunting, agar bukti tetap utuh.
