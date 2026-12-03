# Laporan TASK 15: simulasi internal SER Pilot v1

## Ringkasan

**Simulasi dengan manusia belum dilakukan.** Pelaksanaan berhenti di tahap persiapan sesuai prosedur, karena belum ada persetujuan internal, perangkat ponsel belum dipastikan, dan penyimpanan belum aman. Tidak ada rekaman, label, atau metadata yang dibuat.

Yang dikerjakan: audit dokumen TASK 14, pemeriksaan alat dan keamanan (hanya-baca), uji perintah pada satu berkas dataset publik, dan perlengkapan simulasi. Temuan terpenting: **anotasi pada protokol sekarang tidak buta** dan **penyimpanan belum aman**.

## Hasil per tahap

| Tahap | Status | Hasil |
|---|---|---|
| A. Audit protokol | selesai | 23 temuan ([TEMUAN_DAN_REVISI.md](TEMUAN_DAN_REVISI.md)): 5 sebelum simulasi, 14 sebelum pilot, 4 diuji dengan manusia |
| B. Persiapan | selesai | [checklist](CHECKLIST_SIMULASI.md), [lembar persetujuan simulasi](PERSETUJUAN_SIMULASI.md), lembar urutan [KSIM1](lembar_urutan_KSIM1.md) dan [KSIM2](lembar_urutan_KSIM2.md) |
| C. Perangkat | sebagian | laptop: mikrofon terdeteksi, mendukung 8–96 kHz 16-bit mono/stereo (daftar perangkat, tanpa merekam); ponsel: belum |
| D. Naskah | belum | butuh peserta |
| E. Metadata | hanya template | kekurangan kolom dan ID; `metadata_simulasi.csv` tidak dibuat |
| F. Anotasi | belum | cacat kebutaan harus diperbaiki dulu |
| G. Pengukuran operasional | belum | tidak ada angka aktual |
| H. Keamanan | selesai, **gagal** | lihat bawah |

### Pemeriksaan alat
- `ffprobe` pada berkas aktor publik: `pcm_f32le`, 48 kHz, mono, 32-bit, 4,36 dtk, 838 KB. `astats`: puncak −15,0 dBFS, RMS −29,2 dBFS. Ini **uji perintah**, bukan data pilot.
- Pemotongan 0,50–2,00 dtk: `-c copy` menghasilkan 1,536 dtk (tidak akurat); enkode ulang `pcm_f32le` menghasilkan 1,500 dtk, identik per sampel.

### Pemeriksaan keamanan
| Aspek | Temuan |
|---|---|
| Lokasi rancangan | `backend/data/ser_indonesia_collection/` di dalam repo publik |
| Diabaikan git | ya (`.gitignore` baris 9), **tetapi** 694 berkas di `backend/data/` sudah dilacak git, termasuk 72 audio di `tts-lab/` |
| OneDrive | repo tidak di bawah OneDrive; tidak ada proses sinkronisasi cloud yang terdeteksi berjalan |
| Enkripsi | proteksi BitLocker C: dan D: mati; Windows 11 Home; tidak ada VeraCrypt atau 7-Zip |
| Akses | `SYSTEM`, `Administrators`, akun pengguna: penuh; `CodexSandboxUsers`: baca |
| Cadangan terenkripsi | tidak ada |
| Penghapusan | prosedur ada, tetapi konflik take vs berkas asli (T9) |
| Ruang disk | C: ±13 GB, D: ±168 GB kosong |

## Estimasi waktu vs TASK 14

| Bagian | Estimasi TASK 14 | Aktual TASK 15 |
|---|---|---|
| Sesi per peserta | ±55–65 menit | **belum diukur** |
| Pemotongan dan metadata per peserta | ±30–45 menit | **belum diukur** |
| Anotasi per anotator (10 penutur) | ±4,5–5 jam | **belum diukur** |
| Penyimpanan per peserta | ±103 MB potongan; ±200–300 MB dengan berkas blok | **belum diukur** |

Tidak ada estimasi yang diganti; semuanya tetap berstatus estimasi.

## Kendala
1. Tidak ada persetujuan peserta dan penanggung jawab data.
2. Penyimpanan belum aman.
3. Kemampuan WAV ponsel dan perekam bawaan belum diketahui.
4. Perlu keputusan sebelum memasang apa pun (perekam, enkripsi, penyunting audio).

## Keputusan yang dibutuhkan dari manusia
1. Siapa penanggung jawab data, siapa peserta simulasi (disarankan 1), siapa dua anotator.
2. Folder data di luar repo (mis. di D:) dan cara enkripsinya; boleh memasang alat enkripsi atau tidak.
3. Isi formulir (kontak, lokasi, tanggal hapus).
4. Ponsel yang dipakai dan aplikasi perekam yang sudah ada; boleh memasang aplikasi baru atau tidak.
5. Setuju revisi P0 (T1–T5) sebelum simulasi, dan apakah saya diminta membuat revisinya.

## Status akhir TASK 15

**C. BELUM SIAP** untuk pilot 10 penutur. Alasan: belum ada bukti dari simulasi (naskah, perangkat, metadata, anotasi, waktu belum diuji), anotasi tidak buta (T1), dan penyimpanan tidak memenuhi syarat (T2, T3). Setelah P0 diperbaiki dan simulasi internal dijalankan, statusnya dinilai ulang.
