# Bukti audit independen E3-D1 putaran 5

Harness dan hasil untuk `../AUDIT_INDEPENDEN_E3D1_PUTARAN_5.md`. Objek auditnya commit `cd34d3c`. Ketiga berkas disalin
**byte demi byte** dari scratchpad sesi audit. SHA ada di `SHA256SUMS.txt`, dan `.gitattributes` menandai folder ini
`-text`.

| berkas | isi |
|---|---|
| `audit_putaran5.py` | harness (clone git baru, driver sendiri, model tidak pernah di-unpickle) |
| `hasil_audit_putaran5.json` | 70 kasus: harapan, hasil aktual, temuan (BLOCKER/WARNING/BATAS/W), info (pin, diff, impor sebelum G7) |
| `audit5_log.txt` | keluaran konsol run final (`70/70 PASS, 150.0 dtk; temuan=[...]`) |

Run sebelumnya tidak disimpan (log ditimpa); alasannya ada di laporan §1.

## Menjalankan ulang (dan batasnya)

```
backend\data\tts-lab\.venv\Scripts\python.exe -I audit_putaran5.py <folder_kerja_kosong>
```

Syaratnya:
- Windows;
- repo di `C:\Users\NITRO 5\Downloads\echomirror\echomirror` (konstanta `REPO`), working tree tepat di commit
  **`cd34d3c`** (konstanta `TARGET`);
- venv lab;
- `git` di PATH;
- `backend/data/inesco/manifest.csv` dan `backend/data/fitur_cache.npz` sesuai pin. Kedua berkas ini **tidak ada** di
  repo publik, jadi tanpa keduanya harness **tidak dapat** direproduksi.

Hasil `.json` ditulis ke folder induk `<folder_kerja>`. Uji `git.cmd` (BP52) menghapus
`NoDefaultCurrentDirectoryInExePath` dari lingkungan proses anak untuk meniru PowerShell biasa.

## Informasi lokal di berkas

Isinya memuat path lokal Windows (`C:\Users\NITRO 5\...`, yang sudah ada di `CLAUDE.md`), path folder temp sesi, dan
identitas git palsu `auditor5` / `a5@sandbox.lokal`. Tidak ada email asli, token, atau kredensial. Isi tidak disunting.
