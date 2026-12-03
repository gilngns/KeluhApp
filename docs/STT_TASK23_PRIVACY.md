# TASK 23: pengamanan pemrosesan audio dan persetujuan pengguna

> **Diperbarui oleh [TASK 23A](STT_TASK23A_PRIVACY.md):** jalur berkas sementara MP4 sudah dihapus, persetujuan kini divalidasi backend, dan rekaman panjang tidak lagi dipotong diam-diam. Isi di bawah menggambarkan keadaan sesudah TASK 23.

Tanggal: 4 Desember 2026. Basis: commit `cef6718` ditambah perubahan lokal yang **belum di-commit**. Dasar: [STT_TASK22_ARCHITECTURE.md](STT_TASK22_ARCHITECTURE.md).

Label: **[F]** fakta dari kode atau konfigurasi · **[U]** hasil pengujian · **[A]** asumsi atau perkiraan · **BELUM DIUJI / BELUM DIVERIFIKASI**.

## Ringkasan

| Hal | Status |
|---|---|
| Unggahan audio pindah ke disk di backend | **ditutup** [U] |
| Nginx menulis unggahan ke disk | **ditutup di konfigurasi repo**, diuji pada Nginx lokal [U]; server produksi belum ada |
| Berkas sementara saat decode | **dipersempit** ke wadah MP4 yang gagal dibaca lewat pipa; **masih menyentuh disk** pada kasus itu |
| Persetujuan sebelum audio dikirim | **diterapkan** di alur rekam React [U]; alur itu belum terpasang di halaman mana pun |
| Tes | backend 163 lulus (sebelumnya 141); typecheck dan build lulus; uji browser dan Nginx lulus |

**Audio tidak boleh diklaim "tidak pernah menyentuh disk".** Lihat bagian 8.

## 1. Kondisi awal

| Temuan | Bukti |
|---|---|
| Unggahan > 1 MiB pindah ke berkas sementara | [U] TASK 22 dengan parser Starlette 1.10.0 |
| Nginx: unggahan 200 KB ke atas ditulis ke berkas sementara; unggahan 9,5 MB diterima | [U] Nginx 1.22 lokal, konfigurasi lama |
| Nginx: jawaban besar (6 MB, klien lambat) ditulis ke berkas sementara | [U] idem |
| Semua kegagalan decode, termasuk data sampah, dicoba ulang lewat berkas di disk | [F] `decode_bytes` |
| Tidak ada batas ukuran sebelum badan permintaan ditampung | [F] batas 8 MB baru diperiksa sesudah parsing |
| Hasil decode tidak dibatasi durasinya | [F] potongan 90 dtk dilakukan sesudah decode penuh |
| Unggahan yang mengantre menahan RAM tanpa batas jumlah | [F] `_audio_gate` mengantre sesudah data dibaca |
| Berkas sementara tertinggal bila proses mati | [F] hanya dihapus di `finally` |
| Perekam yang ditutup di tengah rekaman tetap memicu pengiriman | [U] browser headless, kode lama: 1 pengiriman terpicu |
| Tidak ada persetujuan eksplisit | [F] hanya keterangan di `RecordStage` |
| Access log Uvicorn menyala saat pengembangan (URL memuat ID sesi) | [F] `dev.ps1`, `dev.sh` |

## 2. Alur audio sesudah perbaikan

```
Browser     persetujuan → MediaRecorder (potongan di RAM) → api.analyze (menolak tanpa persetujuan)
Nginx       badan ≤ 9 MB ditampung di RAM; lebih besar ditolak 413
UploadGuard badan > 8 MiB + 64 KiB ditolak 413; maksimal 6 unggahan tertunda, selebihnya 503
Starlette   berkas multipart di RAM (ambang spool dinaikkan di atas batas badan)
analyze     baca → lepas berkas unggahan → antre → decode → lepas byte mentah
FFmpeg      pipa stdin/stdout, maksimal 180 dtk
            hanya MP4/M4A yang gagal lewat pipa → berkas sementara "keluh-audio-*" → dihapus di finally
VAD, Whisper, model emosi   array di RAM → dilepas
Sesi        hanya transkrip dan hasil (RAM, TTL 30 menit, bisa dihapus)
```

| Hal | Nilai |
|---|---|
| Lokasi berkas sementara | `ECHO_TMP_DIR`; bawaan `/dev/shm` (Linux, RAM) atau folder temp sistem (Windows, disk) |
| Batas unggah | berkas 8 MiB; badan 8 MiB + 64 KiB; Nginx 9 MB (`analyze`), 64 KB (API lain) |
| RAM [A] | ≤ ±100 MB untuk 6 unggahan tertunda di aplikasi; ≤ ±11,5 MB hasil decode per analisis; Nginx ≤ 9 MB per unggahan yang sedang diterima |
| Pembatalan saat mengunggah | permintaan gagal, tidak ada hasil tersimpan [U] |
| Pembatalan sesudah unggahan diterima | **server tetap memproses** dan menyimpan transkrip sampai sesi dihapus atau kedaluwarsa [F] |
| Log aplikasi | nama model, durasi audio dari faster-whisper, jumlah, dan jenis error; tidak memuat transkrip, nama berkas, atau ID sesi [U] |

## 3. Risiko penyimpanan yang tersisa

| Lapisan | Menyentuh disk? |
|---|---|
| Starlette (unggahan) | tidak, pada jalur yang diuji |
| Nginx | tidak, pada Nginx lokal dengan konfigurasi baru; Linux dan HTTPS **BELUM DIUJI** |
| Cadangan MP4 | **ya** di Windows; di Linux ke RAM disk **[A]** |
| FFmpeg lewat pipa | tidak diharapkan menulis berkas **[A]**; pemantauan tingkat sistem operasi **BELUM DIUJI** |
| Swap atau pagefile, hibernasi, core dump | **mungkin**; tidak diatur oleh aplikasi |
| Browser | potongan rekaman di memori; perilaku internal browser **BELUM DIVERIFIKASI** |

## 4. Perbaikan yang dilakukan

| Berkas | Perubahan |
|---|---|
| `backend/app/uploads.py` (baru) | naikkan `MultiPartParser.spool_max_size`; gagal menyala bila atribut itu tidak ada; batas badan (termasuk chunked); batas unggahan tertunda |
| `backend/app/main.py` | pasang penjaga unggahan; bersihkan berkas sementara lama saat server menyala |
| `backend/app/audio.py` | batas durasi decode; cadangan berkas hanya untuk MP4 (`ftyp`); awalan `keluh-audio-`; peringatan bila gagal menghapus; `sweep_stale_temp` |
| `backend/app/config.py` | `ECHO_MAX_DECODE_SECONDS` (180), `ECHO_MAX_PENDING_UPLOADS` (6) |
| `backend/tests/test_privacy.py` (baru) | tes privasi dengan audio sintetis |
| `backend/tests/test_core.py` | tes cadangan berkas kini memakai MP4 |
| `deploy/nginx/echomirror.conf` | penyangga badan = batas ukuran; `proxy_max_temp_file_size 0`; batas API lain 64 KB |
| `.gitignore` | abaikan berkas audio dan `*.webm` |
| `dev.ps1`, `dev.sh` | `--no-access-log` |
| `frontend/lib/consent.ts`, `components/ConsentCard.tsx` (baru) | persetujuan |
| `frontend/components/RecordStage.tsx` | tombol rekam hanya muncul sesudah setuju; "Batalkan persetujuan"; teks privasi dibetulkan |
| `frontend/lib/api.ts` | `analyze` menolak tanpa persetujuan |
| `frontend/lib/useRecorder.ts` | menutup komponen = batal, tidak mengirim |
| `frontend/components/ProcessingStage.tsx` | klaim "nggak ada pihak lain yang ikut dengar" diganti |

Tidak diubah: model dan algoritma SER, F5-TTS, model, beam, dan prompt Whisper, VAD, reframe, alur percakapan. Tidak ada database atau dependensi baru.

### Perubahan perilaku yang perlu diketahui

- Jawaban baru **503** "Server sedang ramai" bila lebih dari 6 unggahan tertunda.
- Berkas non-MP4 yang rusak langsung ditolak (400) tanpa percobaan kedua.
- Audio lebih dari 180 detik dipotong saat decode. Antarmuka membatasi 60 detik.
- `.gitignore`: aset audio atau video `webm` **baru** harus ditambahkan dengan `git add -f`. Berkas yang sudah dilacak tidak terpengaruh.

## 5. Hasil pengujian

Semua audio sintetis (nada buatan, byte nol, atau mikrofon palsu Chrome). Tidak ada rekaman pengguna.

| # | Uji | Cara | Hasil |
|---|---|---|---|
| 1 | Upload kecil | pytest, WAV 4 dtk | lulus: tidak ada spool ke disk |
| 2 | Upload besar | pytest, WAV 10–42 dtk (sampai ±8 MB) dan berkas tepat di batas | lulus |
| 3 | Melewati batas | pytest: +1 byte, +200 KB, +4 MB, chunked tanpa `Content-Length` | lulus: 413, tanpa disk |
| 4 | Request gagal | berkas rusak (400), transkripsi melempar error (500) | lulus: tidak ada berkas tertinggal |
| 5 | Request dibatalkan | ASGI: koneksi putus di tengah unggahan | lulus: tidak ada berkas maupun hasil |
| 6 | Cleanup FFmpeg | MP4 `moov` di akhir; ffmpeg gagal; ffmpeg kehabisan waktu | lulus: berkas sementara terhapus |
| 7 | Direktori temp | folder temp tes kosong; sesudah uji browser tidak ada `keluh-audio-*` di temp sistem | lulus |
| 8 | Tidak ada audio sebelum setuju | Chrome headless | lulus: 0 permintaan ke API, mikrofon tidak dibuka |
| 9 | Log tanpa isi sensitif | pytest dengan penanda rahasia di transkrip dan nama berkas; log backend asli saat uji browser | lulus untuk log aplikasi |

**Uji browser [U]** (halaman uji sementara yang memuat `RecordStage` asli, backend asli dengan Whisper `small`, layanan suara dimatikan): kartu persetujuan tampil; tombol setuju mati sebelum dicentang; `api.analyze` paksa ditolak 403; sesudah setuju, rekaman sintetis 6 detik diproses; persetujuan bisa dibatalkan; perekam baru yang ditutup di tengah rekaman tidak mengirim. Halaman uji sudah dihapus. Tampilan diperiksa pada lebar ponsel; tangkapan layar lebar desktop tertutup animasi pembuka sehingga **tata letak desktop BELUM DIPERIKSA secara visual**.

**Uji Nginx [U]** (Nginx 1.22 di Windows, HTTP/1.1, server tiruan, byte nol):

| Kasus | Konfigurasi lama | Konfigurasi baru |
|---|---|---|
| Unggah 8 KB | di RAM | di RAM |
| Unggah 200 KB, 1,1 MB, 8 MB, 5 MB chunked | **ke disk** | di RAM |
| Unggah 9,5 MB | diterima, ke disk | 413 |
| Jawaban 6 MB, klien lambat | **ke disk** | tidak ada berkas sementara |

**Regresi:** 163 tes backend lulus; `tsc --noEmit` dan `next build` lulus. Skrip `build_ruang_css.mjs` tidak dijalankan (`/ruang/` tidak diubah). Alur penuh sampai reframe dan pesan suara **tidak diuji dengan layanan asli**.

**BELUM DIUJI:** server Linux, HTTPS dan HTTP/2, Safari iOS, ponsel Android, beban bersamaan nyata, pemantauan berkas tingkat sistem operasi.

## 6. Status persetujuan pengguna

- Isi kartu: audio dikirim ke server untuk transkripsi dan analisis nada; teks diolah model di server sendiri; rekaman tidak disimpan, termasuk pengecualian MP4; teks dan hasil di memori sampai sesi diakhiri atau 30 menit; bukan layanan darurat; hindari menyebut identitas orang.
- Berlaku per tab (`sessionStorage`), bisa dibatalkan.
- **Hanya ditegakkan di klien.** Server tidak memeriksa persetujuan; menambahkannya mengubah kontrak API.
- **Belum terlihat pengguna:** `RecordStage` belum dipasang di rute mana pun (menunggu integrasi). `/ruang/` tidak mengirim audio, sehingga tidak diubah.
- Teks persetujuan **perlu disetujui tim**; kecukupannya secara hukum **BELUM DITINJAU**.
- Bila isi persetujuan berubah, naikkan versi kunci di `consent.ts`.

## 7. Konfigurasi server yang masih diperlukan

Tidak ada server yang diubah. Saat deploy:

1. Pasang konfigurasi Nginx dari repo; sesudah certbot, pastikan baris penyangga tetap ada di blok HTTPS, lalu ulangi uji "ke disk" dengan `error_log ... warn`.
2. Pastikan `client_body_buffer_size` tidak lebih kecil dari `client_max_body_size`, dan `ECHO_MAX_UPLOAD_BYTES` tetap di bawah batas Nginx.
3. Pastikan `ECHO_TMP_DIR` mengarah ke RAM disk (`/dev/shm`).
4. Pertimbangkan mematikan swap atau mengenkripsinya, dan `LimitCORE=0`. Untuk systemd, `MemorySwapMax=0` perlu diuji dulu karena bisa membuat proses dimatikan saat memori penuh.
5. HTTPS wajib; verifikasi sebelum menulis klaim "terenkripsi".
6. Periksa log Ollama dan error log Nginx tidak memuat isi cerita (**BELUM DIVERIFIKASI**).
7. Enkripsi disk server.

## 8. Risiko yang belum terselesaikan

| Risiko | Dampak |
|---|---|
| Cadangan MP4 menulis berkas (disk di Windows) | audio sebentar berada di disk; bisa tersisa sampai server dinyalakan lagi bila proses mati |
| Swap, pagefile, core dump | isi RAM bisa tertulis ke disk |
| Server tetap memproses sesudah pengguna pergi | transkrip bertahan sampai TTL |
| Tidak ada tombol batal saat merekam | menekan selesai selalu mengirim |
| Persetujuan hanya di klien | klien lain bisa mengunggah tanpa kartu persetujuan |
| Akses sesi hanya bergantung pada ID | siapa pun yang tahu ID bisa membaca transkrip |
| Klaim di landing, footer, dan `/tentang/` | FAQ menyebut koneksi terenkripsi dan pengiriman ke server, padahal belum dideploy dan alur belum tersambung; **tidak diubah** |
| `/ruang/` menyimpan obrolan di localStorage | teks curhat menetap di perangkat |
| Bergantung pada atribut internal Starlette | versi baru bisa mengubahnya; tes dan pemeriksaan saat menyala akan menangkapnya |
| Pengiriman lambat atau banyak IP | batas 6 unggahan tertunda bisa menolak pengguna sah |

## 9. Rekomendasi sebelum integrasi STT server

1. Tim meninjau teks persetujuan dan perubahan perilaku di bagian 4.
2. Saat integrasi, pakai `RecordStage` dan `api.analyze` yang sudah dijaga; jangan membuat jalur unggah lain tanpa pemeriksaan persetujuan.
3. Bila `/ruang/` yang disambungkan, kartu persetujuan dan penjagaan yang sama harus dibuat di sana sebelum mengirim audio.
4. Tambahkan tombol batal rekaman dan hapus sesi otomatis saat pengguna meninggalkan halaman (alur lama pernah punya).
5. Samakan klaim publik dengan kondisi nyata.
6. Uji ulang di perangkat iPhone dan di server begitu tersedia.
