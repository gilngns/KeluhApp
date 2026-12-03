# Audit penyimpanan dan rancangan aman (TASK 16, 3 Desember 2026)

Hanya-baca. Tidak ada enkripsi, ACL, atau konfigurasi yang diubah; tidak ada folder dibuat di D:.

## 1. Kondisi aktual

| Aspek | Hasil | Sumber |
|---|---|---|
| Enkripsi D: | **tidak ada**: `BitLocker Version: None`, `Fully Decrypted`, 0%, `Protection Off`, tanpa key protector | `manage-bde -status D:` |
| Enkripsi C: | proteksi mati | `Win32_EncryptableVolume` |
| D: | NTFS, tetap, sehat, ±167,8 GB kosong dari 247,5 GB | `Get-Volume` |
| Disk fisik | D: berada pada disk yang sama dengan sistem (NVMe tunggal) | `Get-Partition`, `Get-Disk` |
| ACL akar D: | `Users` dan `Authenticated Users`: baca; `Administrators`, `SYSTEM`: penuh. Folder baru akan **mewarisi** akses baca itu | `icacls D:\` |
| ACL `backend\data` | tambahan `CodexSandboxUsers`: baca (diwarisi) | `icacls` |
| Akun lokal aktif | akun pemilik, `CodexSandboxOffline`, `CodexSandboxOnline` | `Get-LocalUser` |
| Anggota `CodexSandboxUsers` | dua akun sandbox di atas | `Get-LocalGroupMember` |
| Berbagi jaringan | hanya berbagi administratif bawaan (`C$`, `D$`, `ADMIN$`, `IPC$`) | `Get-SmbShare` |
| Hak proses audit ini | **administrator** | pemeriksaan peran |
| Sinkron cloud | tidak ada proses OneDrive/Dropbox/Google Drive terdeteksi; variabel lingkungan OneDrive ada | `Get-Process` |
| Isi D: | dipakai campuran (proyek, alat pengembangan, arsip, data lain) | daftar folder akar |
| Alat enkripsi pihak ketiga | VeraCrypt dan 7-Zip tidak terpasang (TASK 15) | |
| Repositori | di `C:\Users\...\Downloads\`, bukan di D: | |
| Dataset korpus lama | di `backend/data/` dalam repositori | |

## 2. Risiko

| Risiko | Dampak | Penanganan |
|---|---|---|
| D: tidak terenkripsi | laptop hilang atau disk dipindah: semua audio terbaca | **BLOCKER** |
| Folder baru di D: terbaca semua akun lokal, termasuk akun sandbox | proses lain membaca audio | matikan pewarisan pada folder data |
| Proses berhak administrator (termasuk asisten AI atau alat pengembang yang dijalankan begitu) | ACL tidak menghalanginya selama volume terbuka | buka volume hanya saat bekerja; jangan jalankan agen atau alat otomatis saat terbuka; tutup sesudahnya |
| Satu disk fisik | disk rusak: data dan cadangan di C:/D: hilang bersama | cadangan di perangkat fisik lain |
| Penghapusan biasa di SSD | data mungkin masih bisa dipulihkan | enkripsi sejak sebelum data ditulis |
| Salinan di ponsel, paket anotator, Recycle Bin | data tertinggal | prosedur hapus mencakup semuanya |

## 3. Rancangan yang direkomendasikan (belum dilaksanakan)

1. **Di luar repositori.** Master audio, manifest, dan metadata di volume data, bukan di folder proyek.
2. **Enkripsi sebelum rekaman.** Pilihan (butuh persetujuan; kelayakan di mesin ini belum diverifikasi):

| Pilihan | Catatan |
|---|---|
| Wadah terenkripsi VeraCrypt di D: | gratis; **perlu instalasi**; volume bisa dilepas sesudah sesi |
| Device encryption / BitLocker Windows | Windows 11 **Home** membatasi pengelolaan BitLocker; periksa Pengaturan → Privasi & keamanan → Enkripsi perangkat; mengubah enkripsi memengaruhi seluruh drive dan butuh kunci pemulihan disimpan terpisah |
| Drive eksternal berenkripsi perangkat keras | berbiaya |

Saran: wadah terenkripsi, karena hanya memengaruhi data penelitian dan bisa ditutup.

3. **Pembatasan akses** pada folder atau volume data. Contoh perintah, **jangan dijalankan sebelum disetujui**:
```powershell
icacls "X:\ser_pilot_data" /inheritance:r /grant:r "$($env:USERNAME):(OI)(CI)F" "SYSTEM:(OI)(CI)F"
icacls "X:\ser_pilot_data"   # verifikasi: tidak ada Users, Authenticated Users, CodexSandboxUsers
```
4. **Cadangan terenkripsi** pada perangkat fisik lain, disimpan terpisah; diperbarui sesudah tiap sesi; masuk prosedur hapus. Tanpa perangkat: tulis keputusan "tidak dicadangkan".
5. **Pemisahan identitas dan audio.** Lembar persetujuan (berisi nama) disimpan fisik di tempat terkunci atau wadah lain. Volume audio hanya berisi kode. Hash kode hapus di `participants.csv`. Manifest rahasia tidak ikut paket anotator.
6. **Penghapusan.** Ikuti [checklist](../CHECKLIST_PEREKAMAN.md) bagian E: master, potongan, turunan, paket, salinan ponsel, cadangan, baris metadata; catat hanya hash dan tanggal. Akhir masa simpan: hapus wadah beserta cadangannya.

## 4. Syarat membuka blocker

- [ ] Enkripsi aktif dan statusnya diperiksa.
- [ ] `icacls` pada folder data menunjukkan hanya pemilik dan `SYSTEM`.
- [ ] Kunci atau frasa sandi dan pemulihannya disimpan terpisah dari laptop.
- [ ] Keputusan cadangan tertulis.
- [ ] Uji buka, tutup, dan hapus dengan berkas teks biasa.
