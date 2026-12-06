# EchoMirror — konteks proyek

Hackathon Techcomfest 2027 (Web Application, sub-tema Smart Lifestyle & Digital Wellbeing, SDG 3).
Deadline pengumpulan: **18 Desember 2026, 23.59 WIB**. Tim 3 orang.
Fokus sekarang: proyek LOKAL sampai beres. Deploy VPS nanti saja.

Dokumen lain: `docs/TEKNIS.md` (arsitektur, keputusan STT, latensi, deploy), `docs/RISET.md`,
`docs/ATRIBUSI.md`, `backend/ml/README.md` (cara model dilatih),
`docs/RENCANA.md` (jadwal per anggota, ide poles visual, naskah video).

## Apa itu EchoMirror
Web app refleksi diri berbasis suara. Pengguna bercerita 30–45 detik, lalu aplikasi:
1. membaca ketegangan nada suara (model emosi yang dilatih sendiri),
2. mentranskripsi (faster-whisper lokal),
3. mendeteksi distorsi kognitif CBT dan membuat kartu reframing (LLM lokal Ollama qwen2.5:3b; jawaban di obrolan
   suara dari gemma3:4b lokal),
4. membandingkan "tekanan suara" vs "beban kata-kata" di kartu hasil ruang curhat.

Semua analisis AI jalan di server sendiri. Pengecualian: suara jawaban Nuvo di obrolan suara memakai ElevenLabs
(`ECHO_TTS_PROVIDER=elevenlabs`, atau `off`), hanya teks balasan yang dikirim. Data di server hanya di RAM.

## Lingkungan
- Windows (PowerShell), path ada spasi: `C:\Users\NITRO 5\...` (selalu beri tanda kutip).
- Python 3.14, venv di `backend\.venv` (pakai `backend\.venv\Scripts\python.exe`).
- Node 22, ffmpeg terpasang, Ollama jalan dengan qwen2.5:3b dan gemma3:4b.
- `python -m scripts.doctor --full` (dari `backend\`): 0 masalah. Whisper OK, LLM ~10 dtk/curhatan.
- Jalankan app: `.\dev.ps1` (backend :8000 + frontend :3000). `dev.sh` hanya untuk Linux/macOS.

## Struktur
- `backend/app/`: `main.py` (FastAPI), `audio.py` (ffmpeg via pipe), `features.py` (MFCC+prosodi,
  `FEATURE_VERSION`), `emotion.py`, `transcribe.py`, `reframe.py` (prompt + few-shot + validasi JSON),
  `distortions.py`, `safety.py` (krisis → Healing119), `scoring.py`, `voice.py` (Pesan untukmu + ElevenLabs),
  `consent.py`, `sessions.py` (RAM + TTL), `uploads.py`.
- `backend/ml/train_emotion.py`: cara model dilatih (bukti; TIDAK dilatih lagi, dataset sudah dihapus).
- `backend/scripts/`: `doctor.py`, `eval_reframe.py`, `bench.py`.
- `frontend/public/ruang/`: ruang curhat (produk utama, JS tanpa framework): `app.js` (alur chat, statistik),
  `api.js` (API + persetujuan), `hasil.js` (kartu hasil, rem jeda, krisis, pesan suara), `stt-local.js`
  (perekam saja; transkripsi di server). `ruang.css` dibangun `scripts/build_ruang_css.mjs`.
- `frontend/app/` + `components/`: landing, `/pasang/`, `/tentang/` (Next.js 15 static export).
- `frontend/public/sw.js` + `manifest.webmanifest`: satu PWA, scope `/`.
- `deploy/`: nginx, systemd, `setup_vps.sh` (pasang pertama, Ubuntu 24.04), `update.sh` (dipanggil job `deploy` di CI tiap push ke main; secret VPS di GitHub). Domain: keluhapp.my.id.

## Aturan yang jangan dilanggar
- Training dan serving harus memakai fungsi decode + fitur yang sama. Kalau `features.py` berubah, naikkan
  `FEATURE_VERSION` dan latih ulang.
- Uvicorn 1 worker saja (sesi & model ada di memori proses).
- Tidak ada training model lagi. Bobot skor 0,20 suara + 0,80 kata sudah final.
- Teks persetujuan ada di `ruang/api.js`; bila isinya berubah, naikkan `CONSENT_VERSION` di sana dan di
  `backend/app/consent.py`.
- Daftar cangkang di `public/sw.js` berubah → naikkan `VERSION`.
- Privasi: audio tidak ditulis ke disk kecuali fallback temp file yang langsung dihapus, tidak ada database,
  tidak ada log berisi isi curhatan.
- API luar hanya dua: Groq untuk STT (klip suara per giliran, Whisper lokal jadi cadangan; `ECHO_STT_PROVIDER=lokal`
  mematikannya) dan ElevenLabs untuk TTS (teks balasan saja). Transkrip tidak dikirim ke API AI pihak ketiga.
- Output LLM selalu divalidasi: id distorsi harus ada di katalog, kutipan harus ada persis di transkrip.
  Detektor pola adalah cadangan kalau Ollama mati.
- Semua teks UI dalam Bahasa Indonesia, kalimat biasa (bukan HURUF KAPITAL), hangat, tidak menghakimi.
- Jangan tampilkan hal teknis atau info yang tidak dibutuhkan pengguna (nama model, rumus, angka rincian, "dihitung
  di browser", aturan ambang). Pengecualian: teks persetujuan/privasi dan halaman Tentang.
- Desain halaman Next: palet mist `#EEF1F6`, ink `#1D2340`, dusk `#7B5EA7`, lagoon `#2B7A80`, amber `#E8B04B`;
  font Bricolage Grotesque (judul) + Atkinson Hyperlegible (isi). Kode harus orisinal, tanpa template.
- Jangan jalankan `npm audit fix --force`.
- Tanya dulu sebelum git push, menghapus file, atau mengubah dependensi besar.

## Git
- Repo PUBLIK: https://github.com/gilngns/KeluhApp, branch `main`, commit awal `4838ac7` (30 Nov 2026).
- `.gitattributes` mengunci LF untuk skrip deploy (`*.sh`, systemd, nginx). Dataset/`.env`/cache tidak ikut.
- `models/emotion.joblib` + `emotion.metrics.json` ikut di-commit (kecil, agar juri bisa langsung menjalankan).
- Tetap tanya dulu sebelum setiap push.

## Status (per 4 Des 2026, branch `rapikan`, belum di-push)
- Ruang curhat tersambung ke backend (sebelumnya hanya balasan siap pakai). Teruji di browser lokal: tulisan,
  suara (mikrofon tiruan), krisis server mati, Ollama mati, suara gagal, coba lagi, PWA offline.
- Obrolan bergiliran (5 Des): bicara → diam 1–1,7 dtk → Nuvo membalas (ucapan disalin selagi bicara lewat `/sahut/cicil`, jawaban disiapkan sejak jeda 0,35 dtk, suaranya dialirkan lewat `/sahut/suara`), tanpa tombol giliran; jawabannya bebas dari gemma3:4b, bukan template (`app/sahut.py`, `/sahut`) → "Aku udah lega"
  (`/selesai`) → ringkasan tanpa pesan suara. Curhat lewat tulisan juga tanpa suara (6 Des: `/text` set `tanpa_suara`, tidak ada sapaan/pesan suara; persetujuan audio-19), jadi "Pesan untukmu" kini tidak dipakai UI. Permintaan di luar curhat ("bisa bikin landing page?") dibalas singkat tanpa model (`app/luar_curhat.py`). Rekaman balasan sudah lengkap
  (`python -m scripts.buat_suara` bila ada kalimat baru). Belum diuji dengan mikrofon asli; VPS tanpa GPU lebih lambat.
- Teman cerita (5 Des): rem belanja dibuang; kartu menamai perasaan (`reframe.PERASAAN`); Nuvo menyimak, saran hanya
  bila diminta; ingat cerita terakhir dari perangkat (`/ingat`, `sahut.sapa_ingat`, bisa dimatikan).
- GPU 4 GB hanya menahan satu model Ollama: ganti gemma<->qwen ±5–9 dtk. Saat "Aku udah lega", qwen dimuat lebih
  awal (`main._siapkan_kartu`), kartu ±10 dtk sejak itu (sebelumnya ±12). Qwen untuk obrolan diuji 6 Des: 0,5 dtk
  tapi jawabannya menghakimi/menyarankan ibadah, jadi tidak dipakai; gemma untuk kartu 15–17 dtk, juga tidak.
- Baterai mental (6 Des): qwen memberi label topik per cerita (`reframe.topics`, divalidasi + regex orang), pola
  "3 dari 4 kali cerita soal X kamu capek" dihitung di browser (`KeluhHasil.pola`), bukan oleh model. Persetujuan audio-17.
- Nav bawah 3 halaman (6 Des, `ruang/nav.js`): Beranda | Curhat (tombol tengah menonjol; di ruang curhat langsung
  mulai bicara) | Statistik (`statistik.html`: keadaan, grafik 7 hari, perasaan, jam cerita, pola).
- Beranda = baterai mental (6 Des, `ruang/beranda.html` + `baterai.js`, kartu di sidebar): persen dari cerita 7 hari
  di perangkat (awal 70; +cerita, −berat, −lewat jam 00–05, ±perasaan; cerita lama berbobot kecil), angkanya tidak dirinci di UI
  (terlalu teknis); kalimat keadaan + satu saran sehat dari aturan tetap; 40 kata penyemangat tulisan sendiri, ganti tiap hari.
  Tidak ada yang dikirim ke server (persetujuan tidak berubah).
- STT (6 Des): Groq whisper-large-v3-turbo bila `GROQ_API_KEY` ada (`transcribe.AwanGroq`, jatah 18/menit dibagi,
  429/401 → jeda, gagal → Whisper lokal); persetujuan audio-18. Potongan cicil di tengah bicara tidak disalin
  kecuali server mendeteksi jeda. Sebelumnya: faster-whisper di server saja, langsung dianalisis tanpa tombol koreksi; selagi menunggu diputar sapaan
  tetap dari `frontend/public/suara/` (docs/TEKNIS.md).
- Python 3.11+; `scikit-learn==1.9.1` dikunci agar `emotion.joblib` bisa dimuat.
- Pesan suara disusun tanpa LLM kedua (model + kalimat tulisan tangan, sengaja panjang ±40 dtk audio);
  di laptop (GPU) teks tampil ±3–9 dtk, suara menyusul ±12 dtk.
- Latensi simulasi VPS lama (2 thread, tanpa GPU): reframe 42–52 dtk, total ±60–75 dtk untuk klip 45 dtk.
- Model emosi: MLP, CV per pembicara acc 43,3% / macro-F1 42,1%; suara Indonesia 24,5% (acak 14,3%).
- Belum diuji: mikrofon asli di HP, ElevenLabs sungguhan, VPS, konfigurasi Nginx.
- Kelemahan LLM 3B: reframe/empati kadang mengulang pikiran berat memakai "aku" (mis. "Aku nggak bisa ngatur
  waktu sama sekali, pasti bikin kesal").
- Jalankan: `.\dev.ps1` (frontend :3000, backend :8000). `.\dev.ps1 pwa` untuk build statis.
