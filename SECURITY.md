# Kebijakan keamanan

Keluh App menyimpan cerita yang sangat pribadi, jadi laporan soal keamanan dan privasi kami dahulukan
di atas pekerjaan lain. Terima kasih sudah meluangkan waktu untuk melapor.

## Versi yang didukung

| Versi | Mendapat perbaikan keamanan |
|:---|:---|
| Branch `main` (terbaru) | Ya |
| Commit lama dan fork | Tidak |

## Cara melapor

Tolong jangan laporkan celah keamanan lewat Issue publik. Issue bisa dibaca siapa saja sebelum celahnya ditutup.

1. Buka tab **Security** di repositori ini, lalu pilih **Report a vulnerability**. Laporan lewat jalur ini
   hanya terlihat oleh pengelola.
2. Kalau tombol itu belum muncul, buka Issue singkat yang meminta kontak pribadi, tanpa menyebut detail celahnya.
   Kami akan membalas dengan cara melapor secara tertutup.
3. Dalam laporan, sertakan bagian yang terdampak (misalnya `backend/app/sessions.py` atau
   `frontend/public/ruang/app.js`), langkah untuk mereproduksinya, dampaknya (data apa yang bisa terbaca, terubah,
   atau terhapus), dan saran perbaikan kalau ada.

Jangan lampirkan rekaman suara atau cerita pribadi orang lain sebagai bukti. Data contoh sudah cukup.

Kami membalas setiap laporan dalam 3 hari kerja dan terus memberi kabar sampai celahnya ditutup. Kalau kamu
setuju, namamu kami cantumkan di catatan rilis sebagai pelapor.

## Yang termasuk cakupan

Kami paling ingin tahu kalau kamu menemukan salah satu hal berikut:

- isi curhatan (audio, transkrip, atau hasil analisis) tersimpan ke disk, log, atau cache, atau terkirim ke
  layanan pihak ketiga;
- sesi milik orang lain bisa ditebak atau dibaca lewat API (`/api/...`);
- data masih tersisa setelah pengguna menghapus cerita dari server atau setelah batas waktu sesi habis;
- XSS atau injeksi lewat transkrip, kutipan, atau keluaran LLM yang ditampilkan di halaman;
- service worker yang menyimpan respons API atau halaman berisi data pengguna;
- prompt injection yang membuat LLM lolos dari validasi, misalnya id distorsi di luar katalog atau kutipan
  yang tidak ada di transkrip.

## Yang di luar cakupan

- Serangan yang butuh akses fisik ke perangkat korban dalam keadaan tidak terkunci.
- Riwayat curhat di `localStorage` browser pengguna sendiri. Riwayat ini memang sengaja disimpan di perangkat
  dan bisa dihapus dari Pengaturan.
- Kerentanan di dependensi yang tidak punya jalur serangan nyata ke Keluh App.
- Hasil pemindai otomatis tanpa bukti dampak.

## Cara kami menjaga data

Analisis AI (STT, emosi suara, LLM) berjalan di server sendiri. Suara balasan dibuat lewat ElevenLabs: yang dikirim
hanya teks balasan (termasuk ringkasan singkat cerita), bukan audio atau transkrip pengguna. Audio diproses di memori lewat pipa
ffmpeg; file sementara hanya dipakai sebagai cadangan dan langsung dihapus. Sesi hanya hidup di RAM, punya batas
waktu, dan bisa dihapus permanen oleh pengguna.

Respons API dikirim dengan `Cache-Control: no-store`, dan service worker hanya menyimpan cangkang aplikasi. Tidak
ada log yang berisi isi curhatan. Keluaran LLM selalu divalidasi: id distorsi harus ada di katalog, dan kutipan
harus persis ada di transkrip.

## Bukan layanan darurat

Keluh App adalah alat refleksi diri, bukan layanan krisis. Kalau kamu atau orang di sekitarmu sedang dalam
bahaya, hubungi Healing119 di 119 ext 8 (24 jam) atau healing119.id.
