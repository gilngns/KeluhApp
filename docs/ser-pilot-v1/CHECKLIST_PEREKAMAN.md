# Checklist perekaman dan quality control (v1.1, draf)

## 0. Gerbang keamanan (wajib sebelum rekaman apa pun, termasuk uji)

- [ ] Volume/wadah penyimpanan **terenkripsi** dan statusnya diperiksa (mis. `manage-bde -status` atau keterangan alatnya).
- [ ] Hak akses folder data diperiksa dengan `icacls`: hanya pengelola data dan `SYSTEM`.
- [ ] Folder data di luar repositori dan di luar folder sinkron cloud.
- [ ] Cadangan terenkripsi di perangkat fisik lain siap, atau keputusan tertulis tanpa cadangan.
- [ ] Formulir persetujuan tanpa isian kosong dan sudah ditinjau.
- [ ] Peran terisi ([protokol](PROTOKOL_PENGUMPULAN_DATA.md) bagian 2a).

## A. Sekali sebelum pilot

- [ ] Keputusan di LAPORAN_TASK14 bagian 6 sudah diambil dan versi protokol dibekukan.
- [ ] Penanggung jawab data ditunjuk; formulir diisi lengkap dan ditinjau.
- [ ] Penyimpanan terenkripsi eksternal siap (±3 GB untuk 10 penutur, belum termasuk cadangan).
- [ ] Aplikasi perekam di ponsel dan laptop menghasilkan **WAV PCM**; satu berkas uji diperiksa:
      `ffprobe -hide_banner -show_streams uji.wav` → `codec_name=pcm_s16le` (atau `pcm_s24le`/`pcm_f32le`), 1 channel, 48000 atau 44100 Hz. Ponsel Android: ikuti [panduan](simulasi-internal/PANDUAN_ANDROID.md).
- [ ] Peredam bising, gain otomatis, dan efek dimatikan bila bisa (catat bila tidak).
- [ ] Percobaan penuh dengan 1–2 anggota tim: ukur waktu sesi nyata, uji pemotongan, uji kartu situasi. Data tim **tidak** masuk pilot.
- [ ] Kalibrasi anotator (24 rekaman latihan) selesai.

## B. Sebelum tiap sesi

- [ ] Peserta ≥ 18 tahun, membaca lembar, kedua izin dicentang atau tidak; kartu kode hapus diberikan; hash kode dicatat.
- [ ] `participant_id` acak dibuat; nama tidak diketik ke data.
- [ ] Kelompok urutan (U1–U4) ditetapkan sesuai nomor daftar.
- [ ] Ruang cukup tenang; kipas, TV, musik dimatikan; notifikasi dan nada dering mati; mode pesawat di ponsel perekam.
- [ ] Jarak ponsel ±20–30 cm, laptop ±40–60 cm; dicatat.
- [ ] Baterai cukup; ruang penyimpanan cukup.
- [ ] Tes 10 detik di kedua perangkat: terdengar, tidak klip (puncak ±−12 sampai −6 dBFS), derau latar wajar.
- [ ] Air minum tersedia; peserta diingatkan boleh berhenti kapan saja.

## C. Selama sesi

- [ ] Tiap blok: mulai laptop, lalu ponsel; sebut **nomor blok saja** (tanpa nama emosi); tepuk sinkron.
- [ ] Hentikan perekam bila ada obrolan di luar naskah. Anotator tidak berada di ruangan.
- [ ] Kartu situasi dibacakan sekali per blok, tanpa memberi contoh suara.
- [ ] Sebut ID kalimat, diam ±1 detik, ucapan, diam ±1 detik.
- [ ] Kata sesuai naskah; bila salah baca atau ada gangguan: "ulang" (maks. 3 percobaan), lalu "oke" untuk yang dipilih.
- [ ] Jangan menilai atau mengoreksi emosi peserta.
- [ ] Jeda setelah blok negatif; tanyakan apakah masih nyaman.
- [ ] Hentikan bila peserta tampak tertekan; tawarkan bantuan (Healing119 119 ext 8); jangan lanjutkan hanya demi kelengkapan data.
- [ ] Hentikan kedua perekam di akhir blok; cek berkas ada dan berukuran wajar.

## D. Sesudah sesi: quality control

- [ ] Salin berkas blok ke `raw/` (kabel, bukan cloud), hitung SHA-256, jadikan **hanya-baca**. Berkas asli tidak disunting (satu-satunya pengecualian: permintaan hapus peserta, bagian E).
- [ ] Potong per ucapan ke `processed/` dengan [skrip potong buta](PROSEDUR_ANOTASI_BUTA.md) (enkode ulang ke PCM yang sama; **bukan** `-c copy`, yang tidak akurat per sampel); tanpa normalisasi, peredam bising, atau konversi lossy; sisakan ±0,3–0,5 detik hening di tepi.
- [ ] Dengarkan cerita bebas; bila memuat nama atau data pribadi, jangan masukkan ke paket anotator.
- [ ] Isi `metadata.csv`.
- [ ] Periksa tiap potongan:

| Pemeriksaan | Aturan | Bila gagal |
|---|---|---|
| File rusak | tidak bisa dibaca ffmpeg/ffprobe | `tolak`; potong ulang dari raw |
| Audio kosong | puncak < −50 dBFS atau tanpa ucapan | `tolak` / rekam ulang |
| Clipping | > 0,1% sampel mendekati skala penuh | `ulang` |
| Derau berlebihan | SNR perkiraan (ucapan vs hening tepi) < 15 dB, atau suara lain jelas terdengar | `ulang`; bila tetap, `tolak` dan catat ruang |
| Durasi | < 2,0 detik bersuara, atau > 2 × perkiraan kalimat; cerita bebas < 20 atau > 60 detik | periksa; `ulang` |
| Kalimat tidak sesuai | kata hilang, tambah, atau diganti | `ulang` |
| Metadata/label prompt salah | tidak cocok dengan urutan sesi | perbaiki metadata (catat), jangan ubah audio |
| Duplikasi | SHA-256 sama, atau potongan sama dipakai dua kali | sisakan satu, catat |
| Rekaman tidak lengkap | ucapan terpotong di awal/akhir; satu perangkat hilang | potong ulang; bila tidak ada di raw, tandai |
| Suara fasilitator ikut | kata fasilitator di potongan | potong ulang |

- [ ] **Jangan menghapus apa pun otomatis.** Isi `qc_status` dan `qc_reason`.
- [ ] Rekam ulang dilakukan pada sesi lain bila peserta bersedia; take baru mendapat `take_number` baru.
- [ ] Take yang tidak dipilih tetap hanya ada di berkas blok `raw/`, kecuali peserta meminta dihapus (bagian E).
- [ ] Cadangkan `raw/` dan `metadata/` terenkripsi.

## E. Penghapusan dan penarikan persetujuan

**Sebagian (satu take atau segmen):**
- [ ] Buat berkas blok baru dari bagian yang tersisa (PCM sama), lalu hapus permanen berkas blok lama, potongan, turunan, salinan paket, dan cadangannya.
- [ ] Catat tanggal, hash lama, dan hash baru di `penghapusan.log` (tanpa isi).

**Seluruhnya:**

- [ ] Cocokkan hash kode hapus → hapus `raw/`, `processed/`, `derived/`, `paket/`, baris manifest, metadata, dan anotasi, salinan di ponsel, dan cadangan, dalam 7 hari. Penghapusan biasa di SSD tidak menjamin data tak terpulihkan; enkripsi volume yang melindunginya.
- [ ] Catat di `penghapusan.log` (hash dan tanggal saja).
- [ ] Bila penutur sudah ada di split terkunci atau model terlatih: tandai, buat versi split baru, latih ulang atau pensiunkan model.
