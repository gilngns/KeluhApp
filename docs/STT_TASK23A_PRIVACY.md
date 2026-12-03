# TASK 23A: pengerasan privasi dan penyelesaian persetujuan

Tanggal: 4 Desember 2026. Basis: commit `cef6718` ditambah perubahan TASK 23 dan 23A yang **belum di-commit**. Melanjutkan [STT_TASK23_PRIVACY.md](STT_TASK23_PRIVACY.md).

Label: **[F]** fakta dari kode · **[U]** hasil pengujian · **[A]** asumsi · **BELUM DIUJI**.

**Catatan cakupan.** Naskah tugas yang diterima terpotong di tengah Bagian 3. Bagian 1–3 dikerjakan sesuai naskah. Bagian 4 dan 5 dibatasi pada yang jelas dari daftar tujuan. Batasan dan format laporan memakai milik TASK 23.

## Ringkasan

| Hal | Status |
|---|---|
| Persetujuan divalidasi backend | **diterapkan** [U] |
| Berkas sementara untuk MP4 | **dihapus**: MP4 disusun ulang di RAM [U] |
| Pemotongan durasi diam-diam | **dihapus**: diberi tahu di browser, ditolak di server [U] |
| Kebijakan penghapusan sesi | ditetapkan di bagian 4; pembatalan persetujuan kini menghapus sesi [U] |
| Teks persetujuan | disesuaikan dengan perilaku, versi `audio-2` [U] |
| Tes | backend 189 lulus (sesudah TASK 23: 163); typecheck dan build lulus; uji Chrome headless webm dan MP4 lulus |

Alur rekam React yang diubah **masih belum terpasang di halaman mana pun** (lihat [HACKATHON_READINESS_AUDIT.md](HACKATHON_READINESS_AUDIT.md)). Uji browser memakai halaman sementara yang sudah dihapus.

## 1. Persetujuan di backend

`POST /api/sessions/{id}/consent` dengan badan `{"version": "audio-2", "agree": true}`.

| Aturan | Hasil |
|---|---|
| `agree` bukan boolean `true` (`false`, `"true"`, `1`, `"ya"`), kolom kurang atau berlebih | ditolak 400/422 [U] |
| Versi bukan yang berlaku | ditolak 409 [U] |
| Unggah tanpa persetujuan | 403, badan permintaan tidak dibaca, decode dan Whisper tidak dipanggil [U] |
| Penanda dari klien pada unggahan (query, header, kolom form) | diabaikan [U] |
| Persetujuan sesi lain, atau sesi yang sudah dihapus | 403 / 404 [U] |
| Sesi diakhiri selagi audio atau reframe diproses | hasil dibuang, 404, pesan suara tidak dibuat [U] |

Persetujuan dicatat pada sesi di RAM (`{version, at}`) dan terhapus bersama sesi. Tanpa database. Frontend mencatatnya otomatis di `api.analyze`, sesudah pengguna mencentang kotak.

**Batas yang harus dipahami:** server tidak bisa membuktikan seseorang membaca teksnya. Klien buatan sendiri bisa memanggil endpoint persetujuan lalu mengunggah. Yang dijamin hanyalah tidak ada audio diproses tanpa pernyataan setuju eksplisit atas versi yang berlaku. Catatannya hilang bersama sesi, jadi **tidak ada bukti persetujuan jangka panjang**.

**Perubahan kontrak API:** klien yang langsung memanggil `/analyze` kini mendapat 403. Skrip riset lokal `backend/data/tts-lab/riset/skrip/e2e_suara.py` termasuk, dan tidak diubah.

## 2. MP4 tanpa berkas sementara

Dipilih pendekatan A. `app/mp4.py` memindahkan kotak `moov` ke depan `mdat` di memori dan menyesuaikan tabel `stco`/`co64`, lalu ffmpeg yang sama membaca lewat pipa. Pendekatan B (menolak) akan membuang MP4 sah yang `moov`-nya di akhir. Decoder lain (PyAV) tidak dipakai agar decode training dan serving tetap sama. `decode_file` (training) dan `features.py` tidak berubah.

| Kasus | Hasil [U] |
|---|---|
| `moov` di akhir (4, 20, 150 dtk; stereo 48 kHz), `.mov`, `.3gp`, ALAC, faststart, fragmented | sampel identik dengan decode dari berkas; tidak ada berkas dibuat |
| MP4 dengan jalur video, `moov` di akhir | identik |
| Chrome MediaRecorder `audio/mp4;codecs=opus`, 7 dtk dan 60 dtk, backend asli | diproses |
| Terpotong, tabel posisi palsu, sampah, byte acak | 400 "Rekaman MP4 ini tidak bisa dibaca. Coba rekam ulang." |
| 400 variasi kerusakan acak pada metadata | penyusun ulang hanya berhasil atau melempar `Mp4Error` |
| ffmpeg gagal atau timeout | galat, tidak ada berkas dibuat |

Ditolak: metadata terkompresi (`cmov`, format QuickTime lama) dan lebih dari satu `moov`.

Ikut dihapus karena tidak terpakai: jalur berkas sementara, `sweep_stale_temp`, setelan `ECHO_TMP_DIR`.

**Yang boleh diklaim:** pada jalur unggah dan decode yang diuji, aplikasi tidak membuat berkas audio. **Yang belum bisa diklaim:** audio tidak pernah menyentuh disk. Swap atau pagefile, crash dump, dan penyangga internal browser tidak diperiksa. **BELUM DIUJI:** rekaman dari Safari/iPhone asli.

## 3. Batas durasi

| Lapisan | Batas | Perilaku |
|---|---|---|
| Browser | peringatan pada 50 dtk | teks status dan hitung mundur |
| Browser | berhenti pada 60 dtk | **tidak langsung dikirim**: pemberitahuan, lalu "Kirim rekaman ini" atau "Buang dan rekam ulang" |
| Server | bagian bersuara lebih dari 90 dtk | 422 dengan pesan, tidak diproses |
| Server | seluruh rekaman lebih dari 180 dtk | 422 dengan pesan, tidak diproses |

Sebelumnya server memotong di 90 dtk tanpa memberi tahu. Ditambahkan juga pengatur waktu cadangan, karena `requestAnimationFrame` berhenti di tab latar.

[U] Chrome headless: peringatan muncul, berhenti pada 60–62 dtk, tidak ada permintaan sebelum pengguna memilih, rekaman 60 dtk diterima penuh, dan batas tetap berlaku saat `requestAnimationFrame` dimatikan. **BELUM DIUJI:** tab latar sungguhan dan ponsel dengan layar terkunci.

`ml/eval_ser.py` masih meniru pemotongan 90 dtk yang lama. Tidak diubah (SER di luar cakupan).

## 4. Kebijakan penghapusan sesi dan transkrip

| Pemicu | Yang terhapus | Dasar |
|---|---|---|
| "Akhiri sesi dan hapus data" (`DELETE`) | persetujuan, transkrip, skor, reframe, pesan suara | [F][U] |
| "Batalkan persetujuan" | sama, untuk sesi yang dibuat dari tab itu | [U] |
| 30 menit tanpa akses | sama; pembersih berjalan tiap 60 dtk | [F] |
| Sesi ke-51 dibuat | sesi yang paling lama tidak disentuh | [F] |
| Server dimulai ulang | semua sesi | [F] |

Rekaman mentah tidak disimpan di sesi. Di perangkat: persetujuan dan ID sesi di `sessionStorage` (selama tab terbuka); catatan waktu, skor akhir, dan jeda di `localStorage`.

Batasnya:
- Tiap akses memperpanjang 30 menit. Tidak ada umur maksimum.
- Menutup tab **tidak** menghapus sesi; ia menunggu 30 menit.
- Bila server tidak terjangkau saat pembatalan, pengguna diberi tahu; sesi terhapus oleh batas waktu.
- "Dihapus" berarti referensinya dilepas. Memori tidak ditimpa nol.

Usulan yang **belum dikerjakan** dan perlu keputusan: hapus sesi saat halaman ditutup, umur maksimum sesi, tombol "Akhiri sesi" di semua layar.

## 5. Teks persetujuan

Pengecualian berkas sementara MP4 dihapus. Ditambahkan: batas 1 menit, penghapusan saat membatalkan persetujuan, dan catatan kecil di perangkat. Footer layar rekam menyebut batas 30 menit. Versi dinaikkan ke `audio-2`; satu tes memastikan versi frontend dan backend sama serta angka di teks cocok dengan setelan. Bila `ECHO_SESSION_TTL` diubah, teks harus ikut diubah.

## 6. Risiko tersisa

- Alur rekam React belum terpasang; klaim di landing belum tentu menggambarkan yang bisa dicoba pengguna.
- Nginx: batas `/api/` 20 permintaan per menit (burst 20) kemungkinan memicu 429 pada polling "Pesan untukmu" tiap 700 ms. [A] dari konfigurasi, belum diuji. TASK 23A menambah satu permintaan (persetujuan) per rekaman.
- Server produksi belum ada; konfigurasi Nginx baru diuji lokal pada TASK 23.
- Swap atau pagefile belum diperiksa.
- Uji browser memakai mikrofon sintetis: yang diuji alurnya, bukan mutu transkripsi.

## 7. Berkas yang berubah pada TASK 23A

Baru: `backend/app/consent.py`, `backend/app/mp4.py`, `backend/tests/test_consent.py`, dokumen ini.

Diubah: `backend/app/{audio,config,main,sessions,uploads}.py`, `backend/tests/{test_api,test_core,test_privacy}.py`, `frontend/lib/{api,consent,useRecorder}.ts`, `frontend/components/{ConsentCard,RecordStage}.tsx`.

Tidak ada dependensi, model, atau dataset baru. Tidak ada commit, push, atau deployment.
