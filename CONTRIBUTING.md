# Berkontribusi ke Keluh App

Terima kasih sudah tertarik membantu. Keluh App adalah aplikasi refleksi diri berbasis suara, jadi setiap
perubahan perlu menjaga dua hal: privasi pengguna dan nada yang hangat tanpa menghakimi.

## Tim

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/tim-gelap.png"/>
    <img src="docs/images/tim-terang.png" width="560" alt="gilngns, AI Engineer · azbytex, Frontend Engineer dan UI/UX Desainer"/>
  </picture>
</p>

## Menyiapkan proyek

Kamu butuh Python 3.11+, Node.js 20+, FFmpeg, dan Ollama.

```bash
git clone https://github.com/gilngns/KeluhApp.git && cd KeluhApp
ollama pull qwen2.5:3b
ollama pull gemma3:4b
./dev.sh setup && ./dev.sh      # Windows: .\dev.ps1 setup  lalu  .\dev.ps1
```

Aplikasi berjalan di http://localhost:3000. Detail arsitektur ada di `docs/TEKNIS.md`.

## Alur kerja

1. Buat branch dari `main` dengan nama yang menjelaskan isinya, misalnya `fitur/statistik-mood` atau
   `perbaikan/konfirmasi-hapus`.
2. Buat satu commit untuk satu perubahan. Tulis judul commit dalam Bahasa Indonesia, dimulai dengan bagian yang
   diubah, contohnya `Ruang curhat: dialog konfirmasi hapus permanen`.
3. Sebelum membuka Pull Request, pastikan pemeriksaan ini lulus:

   ```bash
   cd backend && pytest -q
   cd frontend && npm run typecheck && npm run build
   ```

4. Buka Pull Request ke `main`. Jelaskan apa yang berubah dan alasannya. Untuk perubahan tampilan, sertakan
   tangkapan layar di HP dan desktop.

## Aturan proyek

- Analisis AI berjalan lokal. Pengecualian: klip suara tiap giliran disalin Groq Whisper (Whisper lokal jadi cadangan), dan TTS ElevenLabs hanya menerima teks balasan. Jangan mengirim transkrip pengguna ke API AI pihak ketiga.
- Jangan menulis isi curhatan ke log, disk, atau layanan luar. Audio diproses di memori.
- Keluaran LLM harus divalidasi: id distorsi ada di katalog, kutipan ada persis di transkrip.
- Teks antarmuka memakai Bahasa Indonesia yang hangat dan tidak menghakimi, dengan huruf biasa (bukan huruf kapital semua).
- Kalau mengubah `backend/app/features.py`, naikkan `FEATURE_VERSION` dan latih ulang model emosi.

## Melaporkan masalah

Untuk bug biasa dan usulan fitur, buka Issue dan ceritakan langkah untuk mereproduksinya. Untuk celah keamanan
atau privasi, jangan pakai Issue publik; ikuti `SECURITY.md`.

## Lisensi

Dengan berkontribusi, kamu setuju kontribusimu dirilis dengan Lisensi MIT (`LICENSE`). Materi pihak ketiga
mengikuti lisensinya sendiri, seperti dijelaskan di `NOTICE`.
