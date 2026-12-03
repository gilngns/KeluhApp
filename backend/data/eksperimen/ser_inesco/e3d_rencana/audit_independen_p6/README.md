# Bukti audit independen E3-D1 putaran 6 (penutup)

Harness dan hasil untuk `../AUDIT_INDEPENDEN_E3D1_PUTARAN_6.md`. Objek auditnya commit `01ef15f`. Ketiga berkas disalin
**byte demi byte** dari scratchpad sesi audit. SHA ada di `SHA256SUMS.txt`, dan `.gitattributes` menandai folder ini
`-text`.

| berkas | isi |
|---|---|
| `audit_putaran6.py` | harness: remote bare + clone `autocrlf`; driver memaksa `load` menjadi perekam, sehingga model tidak pernah di-unpickle |
| `hasil_audit_putaran6.json` | 31 kasus: harapan, hasil aktual, temuan; `info.bypass_grafts` / `bypass_shallow` |
| `audit6_log.txt` | keluaran konsol run final (`31/31 PASS, 161.5 dtk`) |

Pemeriksaan di luar harness (identitas repo, API proteksi cabang GitHub, uji grafts/shallow di repo mini, analisis
statis kode dan opcode model) dijalankan langsung lewat perintah terminal. Perintah dan hasilnya dicatat di laporan §2,
§5, dan §6; keluaran mentahnya tidak disimpan.

## Menjalankan ulang (dan batasnya)

```
backend\data\tts-lab\.venv\Scripts\python.exe -I audit_putaran6.py <folder_kerja_kosong>
```

Syaratnya:
- Windows;
- repo di path konstanta `REPO`, dengan HEAD tepat di **`01ef15f`** (konstanta `TARGET`; commit sesudahnya akan gagal
  di cek identitas);
- venv lab;
- `git` di PATH;
- `C:\Windows\System32\whoami.exe` (disalin sebagai `git.exe` palsu);
- izin membuat junction (`mklink /J`);
- `backend/data/inesco/manifest.csv` dan `backend/data/fitur_cache.npz` sesuai pin. Keduanya **tidak ada** di repo
  publik, jadi tanpa keduanya harness **tidak dapat** direproduksi.

## Informasi lokal di berkas

Isinya memuat path lokal Windows (`C:\Users\NITRO 5\...`, yang sudah ada di `CLAUDE.md`), path folder temp sesi, dan
identitas git palsu `auditor6` / `a6@sandbox.lokal`. Tidak ada email asli atau kredensial. Isi tidak disunting.
