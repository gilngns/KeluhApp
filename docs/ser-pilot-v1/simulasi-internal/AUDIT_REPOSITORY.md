# Audit repositori publik (TASK 16, 3 Desember 2026)

Hanya-baca. Tidak ada berkas yang diubah, dihapus, diputar, atau diunggah. Repositori `gilngns/KeluhApp` dapat diakses publik (API GitHub menjawab 200); `main` lokal sejajar dengan `origin/main` (`ae93df9`).

## 1. Ringkasan

| | Jumlah |
|---|---|
| Berkas terlacak | 894 |
| Berkas audio (semuanya WAV) | **76**: 72 di `backend/data/tts-lab/`, 4 di `tts/suara/` |
| Video (`docs/media/`, mp4 dan webm) | 2, tanpa jalur audio |
| `backend/data/eksperimen/` | 577 (npz, csv, json, md, py, png, txt, gz, ipynb) |
| `backend/data/inesco/hasil/` | 4 (json, csv) |
| `.env` rahasia | tidak ditemukan yang berisi rahasia; yang terlacak `backend/.env.example` dan `frontend/.env.development` |

**Koreksi atas TASK 15:** (a) audio terlacak tidak hanya di `tts-lab/`, ada 4 lagi di `tts/suara/`; (b) `tts-lab/` bukan folder diabaikan yang dipaksa masuk: `.gitignore` memang **mengecualikannya** (`!backend/data/tts-lab/`). Yang masuk walau diabaikan adalah `eksperimen/` dan `inesco/hasil/`.

## 2. Audio

Metode: `ffprobe` (metadata), SHA-256, dokumentasi proyek, korelasi silang 2 detik pertama terhadap dataset aktor yang ada lokal, dan metadata lisensi publik dari DataCite dan Hugging Face.

| File/kelompok | Jumlah | Asal | Bukti izin publikasi | Risiko | Rekomendasi |
|---|---:|---|---|---|---|
| `tts-lab/suara/` | 3 | **suara asli** aktris "f", dataset Amalia dkk. (cocok: f_50 netral r=0,99; f_48 senang r=0,98; f_14 sedih r=1,00) | lisensi dataset CC BY 4.0 (DataCite dan README dataset); atribusi di `SUMBER.md`. Izin aktris untuk kloning suara: **BELUM TERVERIFIKASI** | sedang: suara orang yang bisa dikenali | pertahankan atribusi; hubungi penulis dataset soal pemakaian kloning |
| `tts-lab/suara/_bersih/` | 3 | versi dibersihkan dari tiga di atas | sama | sedang | sama; tandai sebagai diubah (CC BY mensyaratkan) |
| `tts-lab/ref/` | 3 | **suara asli** aktris "f" (cocok: f_50 r=0,99; f_45 r=0,98; f_37 r=0,99) | lisensi sama, tetapi **folder ini tidak punya `SUMBER.md`**; atribusi per berkas tidak tertulis | sedang | tambah atribusi, atau keluarkan dari repo bila tak dipakai |
| `tts-lab/contoh/` | 4 | **suara sintetis** F5-TTS yang meniru aktris "f" | model CC BY-NC 4.0 (Hugging Face); referensi CC BY 4.0. Izin kloning: **BELUM TERVERIFIKASI** | sedang–tinggi: suara tiruan orang nyata dipublikasikan | putuskan apakah perlu publik; beri label "suara sintetis" |
| `tts-lab/contoh/banding/` | 16 | sintetis (versi A–D, didokumentasikan di `riset/README.md`) | sama | sama | sama; sebagian duplikat |
| `tts-lab/contoh/banding/E/` | 39 | sintetis (perbandingan ekspresi; ada `hasil.json`) | sama | sama | sama |
| `tts-lab/riset/audio/` | 4 | `e2e_pesan*` (3): hasil uji lewat API; `duh.wav`: **tidak ada skrip atau catatan per berkas** | `riset/README.md` menyatakan audio di folder itu turunan model dan aktris; untuk `duh.wav` asal **BELUM TERVERIFIKASI** | rendah–sedang | catat asal `duh.wav` |
| **Subtotal `tts-lab/`** | **72** | 9 suara asli, 63 sintetis atau keluaran uji | | | |
| `tts/suara/` | 4 | suara asli aktris "f"; `netral` = salinan identik `ref_D_santai`; `seru.wav` dari f_35 + f_45 (menurut `buat_ref_seru.py`) | CC BY 4.0; **`SUMBER.md` tidak mencantumkan `seru.wav`** | sedang | lengkapi atribusi |

Tidak ditemukan bukti bahwa ada rekaman anggota tim atau pengguna aplikasi. Teks naskah demo dan log uji menyatakan curhatan uji dibuat sendiri.

## 3. Soal izin

- **Terverifikasi:** dataset sumber (DOI 10.17632/d65tc8fwcg.1) berlisensi CC BY 4.0; subset aktor dirilis sebagai WAV. Model F5 Indonesia berlisensi CC BY-NC 4.0.
- **Belum terverifikasi:** persetujuan aktris untuk **peniruan suara**. README dataset menjelaskan pembatasan persetujuan untuk subset konseling dan mahasiswa, tetapi tidak menyebut kloning suara. Lisensi hak cipta tidak otomatis mencakup hak atas suara atau pribadi seseorang. ⚖ Perlu pendapat pembimbing; kontak penulis dataset tercantum di README dataset.
- `docs/ATRIBUSI.md` menulis "Dataset tidak didistribusikan ulang di repo ini", padahal 13 berkas (9 + 4) adalah potongan rekaman dataset. Pernyataan itu perlu diperbaiki.

## 4. Data lain di repositori

| Kelompok | Isi | Asal / izin | Risiko | Rekomendasi |
|---|---|---|---|---|
| `eksperimen/ser_inesco/` (577) | prediksi, probabilitas, fitur, laporan, skrip, 600 teks kalimat, hasil ASR, metadata header WAV | INESCO DOI 10.17632/hzrznx3xs5.1, CC BY 4.0 (terverifikasi di DataCite) | rendah–sedang: **INESCO tidak tercantum di `docs/ATRIBUSI.md`** padahal teks kalimatnya ikut didistribusikan; metadata header memuat tanggal rekam dan penanda "Pro Tools" | tambah atribusi INESCO |
| `inesco/hasil/` (4) | hasil baseline | turunan INESCO | rendah | ikut atribusi |
| 46 berkas | path lokal `C:\Users\NITRO 5\...` | keluaran skrip, notebook, dokumen | rendah (nama akun komputer, struktur folder) | pakai path relatif ke depan; riwayat git tidak diubah tanpa persetujuan |
| Log `tts-lab/riset/log/` | log uji | dibuat tim; README menyatakan tanpa teks pengguna (tidak diperiksa baris per baris) | rendah | |
| `docs/images/` | tangkapan layar dan gambar tim | tidak diaudit isinya dalam tugas ini | belum dinilai | tim memastikan orang yang tampil setuju |

Pemindaian pola email penyedia umum tidak menemukan hasil; pemindaian pola kunci/rahasia hanya menandai `frontend/public/ruang/index.html` baris 520, yang setelah diperiksa adalah atribut desain (`data-design-text-token`), bukan rahasia. Dua berkas env terlacak tidak memuat baris bernama KEY/SECRET/TOKEN/PASSWORD. Ini bukan audit keamanan menyeluruh dan riwayat git lama tidak dipindai.

## 5. Tindakan yang menunggu persetujuan (tidak dilakukan)

1. Perbaiki `docs/ATRIBUSI.md`, `tts/suara/SUMBER.md`, dan tambah atribusi `tts-lab/ref/`.
2. Putuskan apakah audio sintetis dan `tts-lab/` tetap publik. Menghapus dari tracking **tidak** menghapus dari riwayat; menghapus riwayat adalah tindakan terpisah yang berisiko.
3. Pastikan persetujuan orang yang tampil di `docs/images/`.
