# Laporan TASK 17A: audit sumber, lisensi, dan atribusi (3 Desember 2026)

Catatan: teks tugas yang diterima terpotong pada langkah 6 sesudah `docs/ATRIBUSI.md`. Dokumen lain yang diperbaiki hanya catatan sumber audio.

## 1. Metode bukti

- Dokumen, skrip, log, dan riwayat git di repositori.
- Salinan dataset lokal: audio repositori didekode **ke memori** (8 kHz) dan potongan 1 detiknya dicari pada 840 klip subset aktor. Tidak ada audio ditulis atau diubah.
- SHA-256 sepuluh klip sumber yang cocok sama dengan `file_list.csv` rilis dataset.
- Metadata publik DOI (DataCite) untuk judul, pencipta, dan lisensi. Tidak ada dataset diunduh.

## 2. INESCO: terverifikasi

| Butir | Hasil |
|---|---|
| Nama | INESCO Dataset: Indonesian Expressive Speech Corpus for Emotion Speech Synthesis, versi 1, 2026 |
| Pencipta | Anggrayni E., Muhamad Hatta A., Arifianto D., Wirawan (Institut Teknologi Sepuluh Nopember); Sarwono J. (Institut Teknologi Bandung) |
| Sumber resmi | Mendeley Data, https://doi.org/10.17632/hzrznx3xs5.1 |
| Lisensi | CC BY 4.0 (DataCite; catatan unduhan lokal menyebut lisensi dari API resmi) |
| Atribusi yang diperlukan | pencipta, judul, tautan sumber, tautan lisensi, keterangan perubahan |
| Yang ada di repo | teks kalimat, metadata, fitur, prediksi, hasil ASR, laporan; tidak ada audio INESCO di antara 76 audio terlacak (berdasarkan lokasi dan pencocokan di bawah) |

Ditambahkan ke `docs/ATRIBUSI.md`.

## 3. `seru.wav`: sumber terverifikasi

`tts/suara/seru.wav`, cuplikan **rekaman asli** dataset (bukan sintetis, bukan rekaman internal): `f_35_happiness` + `f_45_happiness`. Bukti: skrip `buat_ref_seru.py`, commit `d998914`, teks `seru.txt` sama dengan teks di skrip, 8/8 potongan cocok (median r ≈ 0,98). Lisensi sumber CC BY 4.0. Izin peniruan suara: **BELUM TERVERIFIKASI**.

## 4. `tts-lab/ref/`

| Berkas | Sumber | Jenis | Lisensi | Atribusi | Belum diketahui |
|---|---|---|---|---|---|
| `ref_D_santai.wav` | f_50_neutral + f_05_neutral (6/6 potongan cocok; identik dengan `suara/netral.wav`) | rekaman asli | CC BY 4.0 | ditambahkan | skrip pengolahan; izin kloning |
| `ref_F_senang.wav` | f_45_happiness + f_29_happiness (7/7) | rekaman asli | CC BY 4.0 | ditambahkan | sama |
| `ref_G_sedih.wav` | f_37_sadness + f_58_sadness (5/5) | rekaman asli | CC BY 4.0 | ditambahkan | sama |

Koreksi atas audit TASK 16, yang menyebut satu sumber per berkas: tiap berkas memuat dua klip.

## 5. Tiga belas cuplikan dataset

Semua: Amalia dkk. (2026), subset aktor, aktris "f", CC BY 4.0. Semua potongan yang diperiksa cocok (r median 0,96–1,00).

| Lokasi | Berkas | Klip sumber | Atribusi sebelumnya | Sekarang |
|---|---|---|---|---|
| `tts/suara/` | `netral` | f_50_neutral + f_05_neutral | ada | dilengkapi lisensi dan verifikasi |
| | `senang` | f_48_happiness + f_14_happiness | ada | sama |
| | `sedih` | f_14_sadness | ada | sama |
| | `seru` | f_35_happiness + f_45_happiness | **tidak ada** | ditambahkan |
| `tts-lab/suara/` | `netral`, `senang`, `sedih` | sama dengan `tts/suara/` (netral terbukti identik per bita) | ada | dilengkapi |
| `tts-lab/suara/_bersih/` | `netral`, `senang`, `sedih` | sama, sesudah pengurangan derau | tidak dijelaskan | ditambahkan |
| `tts-lab/ref/` | `ref_D_santai`, `ref_F_senang`, `ref_G_sedih` | lihat bagian 4 | **tidak ada** | `SUMBER.md` baru |

## 6. Tujuh puluh dua audio `tts-lab/`

| Jenis | Jumlah | Bukti |
|---|---:|---|
| Rekaman asli (cuplikan) | 9 | pencocokan di atas |
| Sintetis (`contoh/`, `banding/`, `E/`) | 59 | `riset/README.md` dan skrip |
| Keluaran uji `riset/audio/` | 4 | `e2e_pesan*`: skrip `e2e_suara.py`; `duh.wav`: **BELUM TERVERIFIKASI** |

- Pada 63 audio non-cuplikan, tidak ditemukan potongan sumber sepanjang 2 detik atau lebih: korelasi tertinggi 0,29. Beberapa potongan 1 detik mencapai 0,6–0,78 tetapi tidak bertahan pada rentang lebih panjang. Hanya tiga potongan per berkas yang diperiksa, sehingga ini bukan bukti mutlak.
- `duh.wav` (1 dtk, sangat pelan, puncak 0,011): tidak ada skrip yang tercatat menulisnya; tidak cocok dengan klip aktor (r ≤ 0,23). Jenis dan asalnya tidak disimpulkan.
- Dokumentasi sebelumnya menyebut **semua** audio lab sebagai turunan model dan rekaman; sekarang dibedakan asli, sintetis, dan uji.
- Persetujuan aktris untuk peniruan suara: **BELUM TERVERIFIKASI**.

## 7. Dokumen yang diubah

| Berkas | Perubahan |
|---|---|
| `docs/ATRIBUSI.md` | pernyataan distribusi ulang diperbaiki; INESCO; daftar 13 cuplikan; penjelasan audio sintetis dan status izin |
| `tts/suara/SUMBER.md` | `seru.wav`; verifikasi; status izin |
| `backend/data/tts-lab/suara/SUMBER.md` | `_bersih/`; verifikasi; status izin |
| `backend/data/tts-lab/ref/SUMBER.md` | **baru, belum dilacak git** |
| `backend/data/tts-lab/riset/README.md` | bagian lisensi: tabel jenis audio |

Tidak ada audio, kode, konfigurasi, `.gitignore`, tracking, atau riwayat yang diubah; tidak ada commit atau push. Repositori publik **belum berubah** sampai perubahan ini di-commit dan di-push dengan persetujuan.

## 8. Belum selesai / perlu keputusan

1. Izin peniruan suara aktris: tanyakan kepada penulis dataset (kontak ada di README dataset) atau pembimbing. Keputusan mempertahankan audio sintetis di repo publik ada pada tim.
2. Asal `duh.wav`: ditanyakan kepada pembuatnya.
3. Halaman `/tentang/` menyebut rekaman referensi "dipotong dan dibersihkan dari derau" (benar saat layanan berjalan) dan tidak menyebut status izin; berada di kode aplikasi, tidak diubah.
4. INESCO belum disebut di halaman `/tentang/`; tidak diubah. `backend/ml/README.md` mencantumkan TESS yang tidak ada di `docs/ATRIBUSI.md`; tidak diaudit.
5. Atribusi RAVDESS, CREMA-D, IndoWaveSentiment, dan vocoder tidak diverifikasi ulang dalam tugas ini.
