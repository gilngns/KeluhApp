# Laporan TASK 16: audit keamanan dan revisi protokol SER Pilot v1

## Status akhir: **A. DOKUMEN SIAP, KEAMANAN BELUM SIAP**

"Dokumen siap" berarti draf v1.1 sudah direvisi dengan isian kosong yang jelas. Itu **bukan** persetujuan pembimbing, bukan pernyataan patuh hukum, dan bukan izin merekam.

## 1. Temuan keamanan
- Repositori publik memuat 894 berkas terlacak, 76 di antaranya audio ([rincian](AUDIT_REPOSITORY.md)).
- INESCO tidak tercantum di `docs/ATRIBUSI.md` walau 600 teks kalimat dan turunannya ikut terlacak; `seru.wav` dan `tts-lab/ref/` kurang atribusi; pernyataan "dataset tidak didistribusikan ulang" tidak tepat untuk 13 potongan audio.
- 46 berkas memuat path lokal akun komputer.
- Tidak ditemukan rahasia pada pola yang dipindai (bukan audit menyeluruh; riwayat git tidak dipindai).

## 2. Status 72 audio `tts-lab/`
- 9 rekaman suara **asli** aktris "f" dari dataset publik (tiga folder: `suara`, `_bersih`, `ref`); enam di antaranya dicocokkan lewat korelasi dengan berkas sumber, tiga `_bersih` menurut dokumentasi.
- 63 audio **sintetis** atau keluaran uji (F5-TTS meniru suara itu). `duh.wav` tidak punya catatan asal per berkas.
- Lisensi dataset CC BY 4.0 dan model CC BY-NC 4.0: **terverifikasi**.
- Izin aktris untuk peniruan dan publikasi suara tiruan: **BELUM TERVERIFIKASI**. Ini bukan bukti pelanggaran.

## 3. Enkripsi D:
**Tidak aktif** (`Fully Decrypted`, `Protection Off`). Folder baru di D: juga terbaca semua akun lokal. D: satu disk fisik dengan sistem. ([audit](AUDIT_PENYIMPANAN.md))

## 4. Blind annotation
Direvisi: [prosedur](../PROSEDUR_ANOTASI_BUTA.md), ID acak, manifest rahasia, paket per anotator, adjudikasi. Dua skrip PowerShell diuji pada salinan sementara satu berkas dataset publik: nama acak, tag "positif" terbuang, stempel waktu seragam, lembar tanpa emosi dan kode peserta. Salinan uji sudah dihapus. **Belum diuji dengan manusia.**

## 5. Formulir persetujuan
Direvisi (versi 1.1). Placeholder belum diisi; butir bertanda ⚖ belum ditinjau pembimbing/kampus.

## 6. Pembagian peran
Jelas di protokol bagian 2a. Nama belum diisi. **Kendala:** pengelola data + 1 peserta + 2 anotator = 4 orang, tim 3 orang; adjudikator belum ada. Pengelola data tidak boleh menilai.

## 7. Android
[Panduan](PANDUAN_ANDROID.md) tersedia. Model ponsel dan aplikasi **BELUM DITENTUKAN**; kemampuan WAV belum diverifikasi.

## 8. Blocker (sebelum rekaman apa pun)
1. Enkripsi belum aktif.
2. Pembatasan akses folder data belum diterapkan atau diverifikasi.
3. Formulir belum diisi dan ditinjau; persetujuan belum ada.
4. Aplikasi perekam Android belum ditentukan dan diuji.
5. Anotator belum ditentukan (dan kekurangan satu orang).

Tidak memblokir simulasi tetapi perlu keputusan: audio TTS publik dan atribusi.

## 9. Tahap berikutnya yang disarankan
1. Keputusan di [changelog](CHANGELOG_TASK16.md) (bagian akhir).
2. Dengan izin: pasang/aktifkan enkripsi, atur ACL, verifikasi dengan berkas teks biasa.
3. Isi dan tinjau formulir.
4. Periksa aplikasi Android; rekaman uji hanya sesudah langkah 2–3.
5. Simulasi internal satu peserta, ukur waktu dan ukuran, lalu nilai ulang A/B/C.
6. Terpisah dari pengumpulan data: perbaiki atribusi sebelum pengumpulan hackathon (18 Desember 2026), karena menyangkut repositori yang dilihat juri.

## 10. Yang tidak dilakukan
Tidak ada rekaman, instalasi, perubahan enkripsi/ACL/Windows, perubahan Git tracking/`.gitignore`/riwayat, perubahan audio, kode, model, TTS, training, commit, atau push. Akses jaringan hanya membaca metadata lisensi publik (DataCite, Hugging Face) dan status publik repositori (API GitHub).
