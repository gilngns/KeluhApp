# Kebijakan Keamanan

Keluh App menampung cerita yang sangat pribadi. Karena itu, laporan celah keamanan dan privasi
kami tangani lebih dulu daripada pekerjaan lain.

## Versi yang didukung

| Versi | Didukung |
|:---|:---:|
| Branch `main` (terbaru) | ✅ |
| Commit atau fork lama | ❌ |

## Melaporkan celah keamanan

**Jangan laporkan celah keamanan lewat Issue publik.** Issue bisa dibaca siapa saja sebelum celahnya ditutup.

1. Buka tab **Security** di repositori ini, lalu pilih **Report a vulnerability**
   (GitHub Private Vulnerability Reporting). Laporan hanya terlihat oleh pengelola.
2. Tuliskan:
   - bagian yang terdampak (mis. `backend/app/sessions.py`, `frontend/public/ruang/app.js`),
   - langkah untuk mereproduksi,
   - dampaknya (data apa yang bisa terbaca, terubah, atau terhapus),
   - saran perbaikan bila ada.
3. Jangan menyertakan rekaman suara atau cerita pribadi orang lain sebagai bukti. Data contoh sudah cukup.

Kami menanggapi laporan dalam **3 hari kerja** dan memberi kabar perkembangannya sampai celah ditutup.
Pelapor yang setuju namanya dicantumkan akan kami sebut di catatan rilis.

## Cakupan

Yang paling kami perhatikan:

- **Kebocoran isi curhatan**: audio, transkrip, atau hasil analisis tersimpan ke disk, log, cache,
  atau terkirim ke layanan pihak ketiga.
- **Akses sesi orang lain**: menebak atau membaca sesi lewat API (`/api/...`) tanpa hak.
- **Penghapusan data yang gagal**: data tetap ada setelah pengguna menekan "Akhiri sesi" atau TTL habis.
- **XSS atau injeksi** lewat transkrip, kutipan, atau keluaran LLM yang ditampilkan di halaman.
- **Service worker** yang menyimpan respons API atau halaman berisi data pengguna.
- **Prompt injection** yang membuat LLM melewati validasi (id distorsi di luar katalog, kutipan palsu).

Di luar cakupan:

- Serangan yang butuh akses fisik ke perangkat korban yang sudah tidak terkunci.
- Riwayat curhat di `localStorage` browser pengguna sendiri (memang disimpan di perangkat, bisa dihapus dari Pengaturan).
- Kerentanan pada dependensi tanpa jalur serangan yang nyata di Keluh App.
- Laporan hasil pemindai otomatis tanpa bukti dampak.

## Prinsip yang kami jaga

- Seluruh inferensi AI berjalan di server sendiri, tanpa API AI pihak ketiga.
- Audio diproses di memori lewat pipa ffmpeg. File sementara hanya dipakai sebagai cadangan dan langsung dihapus.
- Sesi hanya ada di RAM, punya batas waktu (TTL), dan bisa dihapus permanen oleh pengguna.
- Respons API memakai `Cache-Control: no-store`. Service worker hanya menyimpan cangkang aplikasi.
- Tidak ada log yang berisi isi curhatan.
- Keluaran LLM selalu divalidasi: id distorsi harus ada di katalog, kutipan harus persis ada di transkrip.

## Bukan layanan darurat

Keluh App adalah alat refleksi diri, bukan layanan krisis. Bila kamu atau orang di sekitarmu sedang dalam
bahaya, hubungi **Healing119 di 119 ext 8** (24 jam) atau [healing119.id](https://www.healing119.id/).
