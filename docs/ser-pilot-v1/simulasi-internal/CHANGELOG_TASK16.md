# Catatan revisi TASK 16 (3 Desember 2026)

Salinan asli 11 berkas TASK 14 ada di [arsip_task14/](arsip_task14/). Dokumen EMSE-1 (`docs/ser-dataset/`), laporan TASK 14, dan laporan TASK 15 tidak diubah.

## Dokumen yang diubah (`docs/ser-pilot-v1/`)

| Dokumen | Bagian | Perubahan | Alasan (temuan TASK 15) |
|---|---|---|---|
| `PROTOKOL_PENGUMPULAN_DATA.md` | daftar dokumen | tautan prosedur dan panduan baru | |
| | 2a (baru) | tabel peran; catatan kebutuhan orang keempat | T5 |
| | 5 | ponsel Android; codec PCM yang diterima | T16, keputusan pengguna |
| | 6–7 | prosedur buta; adjudikator; data di luar repo; larangan rekam sebelum enkripsi | T1–T3 |
| | 8 | struktur direktori dan penamaan diganti: volume terenkripsi di luar repo, `recording_id` acak | T1, T3, T6 |
| | skema metadata | `bebas` untuk cerita bebas; kolom baru; metadata dinyatakan rahasia | T7, T8 |
| `PEDOMAN_ANOTASI.md` | 1, 2, 6, 7 | hanya paket; larangan akses; independensi; perangkat anotasi; adjudikator bukan pengelola data | T1, T5 |
| `FORM_PERSETUJUAN.md` | seluruhnya ditata ulang | peran pengelola data; tujuan, jenis rekaman, risiko, larangan, akses, hak, penarikan, penghapusan; tanda ⚖; placeholder | T4, T9, T10 |
| `CHECKLIST_PEREKAMAN.md` | 0 (baru), A, C, D, E | gerbang keamanan; sebut nomor blok saja; potong tanpa `-c copy`; hapus sebagian; periksa cerita bebas | T2, T9–T11, T16 |
| `RENCANA_EVALUASI_SER.md` | prasyarat, 2 | label via manifest; data simulasi dikecualikan; T18 ditandai belum diputuskan | T1, T16, T18 |
| `NASKAH_REKAMAN.md` | 4, 5 | jangan sebut data pribadi; penanda blok tanpa nama emosi (**temuan baru**: nama emosi terucap di rekaman asli) | T10 |
| `annotations_template.csv` | kolom | `utterance_id` dan `device_heard` diganti `recording_id` saja | T1 |
| `metadata_template.csv` | kolom | +`raw_file,start_s,end_s,recorder_app,os_version,processing_off,protocol_version` | T7 |

Berkas baru: `PROSEDUR_ANOTASI_BUTA.md`, `manifest_rahasia_template.csv`, `sessions_template.csv`; di `simulasi-internal/`: `AUDIT_REPOSITORY.md`, `AUDIT_PENYIMPANAN.md`, `PANDUAN_ANDROID.md`, `CHANGELOG_TASK16.md`, `LAPORAN_TASK16.md`, `arsip_task14/`.

`clip_id` yang diusulkan TASK 15 tidak dipakai: sesuai instruksi TASK 16, `recording_id` sendiri yang dibuat acak.

## Status temuan TASK 15

| Temuan | Status |
|---|---|
| T1, T6 | diperbaiki di dokumen; skrip diuji pada satu berkas dataset publik, belum dengan manusia |
| T2 | **belum selesai** (blocker): hanya rancangan |
| T3 | rancangan dipindah ke luar repo; hook pre-commit tidak dibuat |
| T4 | struktur selesai; isian dan tinjauan **belum** |
| T5 | peran ditulis; **orang belum ditentukan** |
| T7, T8, T10, T11, T16 | diperbaiki (T8: `naskah.csv` tidak diubah; S1/S2 didefinisikan di protokol) |
| T9 | prosedur ditulis |
| T12 | **belum**: skrip QC dan kolom durasi perkiraan |
| T13 | sebagian: paket dan lembar acak lewat skrip; pengisian tetap manual |
| T14, T17, T18, T19 | **belum** |
| T15 | belum ditulis di protokol; lembar KSIM1/2 sudah memakai cara itu |
| T20–T23 | menunggu simulasi dengan manusia |

Dokumen TASK 15 `CHECKLIST_SIMULASI.md` masih berlaku sebagai pelengkap; bila berbeda dengan protokol v1.1, **v1.1 yang berlaku**.

## Keputusan yang masih dibutuhkan

1. Nama, kontak, pembimbing/instansi, lokasi simpan, lokasi lembar, tanggal hapus untuk formulir.
2. Cara enkripsi (dan izin memasang alat bila perlu); cadangan.
3. Izin mengubah ACL folder data.
4. Siapa Peserta-1, Anotator-1, Anotator-2, adjudikator (butuh satu orang di luar tim).
5. Simulasi: Android saja, atau Android + laptop.
6. Model ponsel, versi Android, aplikasi perekam yang sudah ada.
7. Apakah audio TTS tetap publik; izin memperbaiki atribusi.
8. Apakah pembimbing atau kampus meninjau formulir.
