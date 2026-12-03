# Checklist persiapan simulasi internal (1–2 anggota tim)

Pelengkap [CHECKLIST_PEREKAMAN.md](../CHECKLIST_PEREKAMAN.md). **Jangan mulai merekam sebelum semua butir bagian A dan B tercentang.**

## A. Keputusan dan persetujuan (manusia)

- [ ] Penanggung jawab data simulasi ditunjuk.
- [ ] Peserta membaca [FORM_PERSETUJUAN.md](../FORM_PERSETUJUAN.md) **dan** [lembar tambahan simulasi](PERSETUJUAN_SIMULASI.md), lalu menandatangani secara sukarela.
- [ ] Peran dibagi. Disarankan **1 peserta + 2 anotator** (menguji alur anotasi dan penyelesaian konflik). Dengan 2 peserta hanya tersisa 1 anotator, sehingga kesepakatan antar-anotator tidak bisa diuji.
- [ ] Kode peserta dipakai: `KSIM1` (urutan U1), `KSIM2` (U2). Tidak ada nama di berkas, folder, atau metadata.
- [ ] Tanggal hapus data simulasi ditetapkan (disarankan paling lambat 30 hari sesudah simulasi).

## B. Penyimpanan aman

- [ ] Folder data **di luar repositori** proyek dan di luar OneDrive, mis. `<drive>:\ser_sim_keluh\` (lihat temuan keamanan).
- [ ] Enkripsi aktif (device encryption, atau wadah terenkripsi yang disetujui tim). Saat ini belum ada.
- [ ] Hak akses folder hanya akun penanggung jawab (periksa dengan `icacls`).
- [ ] Rencana cadangan terenkripsi, atau keputusan tertulis bahwa data simulasi tidak dicadangkan.
- [ ] Cara menghapus semua data satu kode sudah disepakati.

## C. Perangkat (uji 10 detik sebelum sesi, dengan persetujuan peserta)

Laptop (mikrofon "Microphone Array (Realtek(R) Audio)"; mendukung 48 kHz 16-bit mono menurut daftar perangkat, **belum direkam**):
```powershell
ffmpeg -f dshow -sample_rate 48000 -channels 1 -sample_size 16 -i audio="Microphone Array (Realtek(R) Audio)" -c:a pcm_s16le "<folder-data>\uji\laptop_uji.wav"
# tekan q untuk berhenti
```
- [ ] Peningkatan audio Windows (peredam bising, efek) pada mikrofon dimatikan, atau dicatat bila tidak bisa.

Ponsel:
- [ ] Aplikasi yang **sudah terpasang** dipilih; cek apakah bisa menyimpan WAV. Bila hanya bisa m4a/AAC: catat, **jangan konversi lalu menyebutnya master WAV**; pasang aplikasi lain hanya setelah disetujui.

Pemeriksaan tiap berkas uji (sudah dicoba pada berkas dataset publik):
```powershell
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,bits_per_sample -show_entries format=duration,size -of default=noprint_wrappers=1 "<berkas>"
ffmpeg -hide_banner -nostats -i "<berkas>" -af astats=metadata=0 -f null -
```
- [ ] Codec PCM (`pcm_s16le`, `pcm_s24le`, atau `pcm_f32le`), sample rate ≥ 44100.
- [ ] Puncak sekitar −12 sampai −6 dBFS saat bicara wajar; tidak klip; derau latar terdengar wajar; berkas tidak kosong.

## D. Sesi

- [ ] Gunakan [lembar urutan KSIM1](lembar_urutan_KSIM1.md) / [KSIM2](lembar_urutan_KSIM2.md).
- [ ] **Catat jam** tiap bagian: persiapan, tiap blok, jeda, cerita bebas, penutup.
- [ ] Hentikan perekam saat obrolan di luar naskah.
- [ ] Catat setiap kebingungan: kalimat, kartu situasi, urutan, kelelahan (skala 1–5 sesudah tiap blok).
- [ ] Peserta boleh berhenti kapan saja.

## E. Sesudah sesi (ukur waktu masing-masing)

- [ ] Berkas asli: SHA-256 dicatat, dijadikan hanya-baca.
- [ ] Potong 8–10 ucapan sebagai contoh dengan perintah yang **akurat per sampel**:
```powershell
ffmpeg -i "<asli.wav>" -ss <mulai> -to <selesai> -c:a pcm_s16le "<potongan.wav>"
```
  (`-c copy` **tidak** akurat per sampel; lihat temuan.)
- [ ] Beri tiap potongan **ID acak** untuk anotasi; tabel pemetaan disimpan koordinator, tidak diberikan ke anotator.
- [ ] Isi `metadata_simulasi.csv` hanya dari berkas yang benar-benar ada.
- [ ] Anotator melabeli sendiri-sendiri; kasus sulit dicatat tanpa menyimpulkan kondisi psikologis.
- [ ] Hitung ukuran berkas rata-rata dan total.
