# EchoMirror — konteks proyek

Hackathon Techcomfest 2027 (Web Application, sub-tema Smart Lifestyle & Digital Wellbeing, SDG 3).
Deadline pengumpulan: **18 Desember 2026, 23.59 WIB**. Tim 3 orang.
Fokus sekarang: proyek LOKAL sampai beres. Deploy VPS nanti saja.

Dokumen lain: `README.md` (arsitektur, API, atribusi dataset), `backend/ml/README.md` (training),
`docs/RENCANA.md` (jadwal per anggota, ide poles visual, naskah video).

## Apa itu EchoMirror
Web app refleksi diri berbasis suara. Pengguna bercerita 30–45 detik, lalu aplikasi:
1. membaca ketegangan nada suara (model emosi yang dilatih sendiri),
2. mentranskripsi (faster-whisper lokal),
3. mendeteksi distorsi kognitif CBT dan membuat kartu reframing (LLM lokal Ollama qwen2.5:3b),
4. membandingkan "tekanan suara" vs "beban kata-kata" di dashboard.

Semua analisis AI jalan lokal. Pengecualian: suara "Pesan untukmu" di VPS memakai ElevenLabs
(`ECHO_TTS_PROVIDER=elevenlabs`), hanya teks balasan yang dikirim. Data hanya di RAM dan dihapus saat sesi diakhiri.

## Lingkungan
- Windows (PowerShell), path ada spasi: `C:\Users\NITRO 5\...` (selalu beri tanda kutip).
- Python 3.14, venv di `backend\.venv` (pakai `backend\.venv\Scripts\python.exe`).
- Node 22, ffmpeg terpasang, Ollama jalan dengan qwen2.5:3b.
- `python -m scripts.doctor --full` (dari `backend\`): 0 masalah. Whisper OK, LLM ~10 dtk/curhatan.
- Jalankan app: `.\dev.ps1` (backend :8000 + frontend :3000). `dev.sh` hanya untuk Linux/macOS.

## Struktur
- `backend/app/`: `main.py` (FastAPI), `audio.py` (ffmpeg via pipe, fallback temp file), `features.py`
  (MFCC+prosodi NumPy/SciPy, `FEATURE_VERSION`), `emotion.py`, `transcribe.py`, `reframe.py`
  (prompt + few-shot + validasi JSON), `distortions.py` (10 distorsi, pola regex Bahasa Indonesia + slang),
  `safety.py` (sinyal krisis → Healing119), `scoring.py`, `sessions.py` (RAM + TTL).
- `backend/ml/train_emotion.py`: training RAVDESS/TESS/CREMA-D (+ IndoWaveSentiment, aktor Indonesia via
  `--indowave`/`--indo-actor`/`--test-indo`), CV per pembicara, simpan `models/emotion.joblib`. Tahapnya
  (`parse_args` → `collect` → `build_matrix` → `train`) dipakai juga oleh `backend/ml/train_emotion.ipynb`
  (kernel `.venv`, butuh `requirements-notebook.txt`). Dataset di `backend/data/` (gitignored).
- `backend/scripts/`: `doctor.py`, `eval_reframe.py` (kualitas LLM), `bench.py` (latensi).
- `backend/tests/`: pytest.
- `frontend/`: Next.js 15 static export + Tailwind 4 (`@theme` di `app/globals.css`), `app/page.tsx`
  (state machine), `app/tentang/page.tsx` (metrik model untuk juri), `components/` (Pond = visual riak,
  Dashboard, ReframeCard, dll.).
- `deploy/`: nginx, systemd, `setup_vps.sh` (BELUM dipakai).

## Aturan yang jangan dilanggar
- Training dan serving harus memakai fungsi decode + fitur yang sama. Kalau `features.py` berubah, naikkan
  `FEATURE_VERSION` dan latih ulang.
- Uvicorn 1 worker saja (sesi & model ada di memori proses).
- Privasi: audio tidak ditulis ke disk kecuali fallback temp file yang langsung dihapus, tidak ada database,
  tidak ada log berisi isi curhatan.
- Tidak boleh mengirim suara/transkrip pengguna ke API AI pihak ketiga. Satu-satunya API luar: ElevenLabs untuk TTS.
- Output LLM selalu divalidasi: id distorsi harus ada di katalog, kutipan harus ada persis di transkrip.
  Detektor pola adalah cadangan kalau Ollama mati.
- Semua teks UI dalam Bahasa Indonesia, kalimat biasa (bukan HURUF KAPITAL), hangat, tidak menghakimi.
- Desain: palet mist `#EEF1F6`, ink `#1D2340`, dusk `#7B5EA7`, lagoon `#2B7A80`, amber `#E8B04B`;
  font Bricolage Grotesque (judul) + Atkinson Hyperlegible (isi). Kode harus orisinal, tanpa template.
- Jangan jalankan `npm audit fix --force`.
- Tanya dulu sebelum git push, menghapus file, atau mengubah dependensi besar.

## Git
- Repo PUBLIK: https://github.com/gilngns/KeluhApp, branch `main`, commit awal `4838ac7` (30 Nov 2026).
- `.gitattributes` mengunci LF untuk skrip deploy (`*.sh`, systemd, nginx). Dataset/`.env`/cache tidak ikut.
- `models/emotion.joblib` + `emotion.metrics.json` ikut di-commit (kecil, agar juri bisa langsung menjalankan).
- Tetap tanya dulu sebelum setiap push.

## Status (per 30 Nov 2026)
- Sudah: seluruh pipeline, UI, alur rekam → dashboard → hapus sesi teruji di browser.
- Langkah 1–3 selesai: kode versi terbaru dipasang (dari `echomirror (1).zip`), `pytest` 41 lulus,
  `npm run typecheck` dan `npm run build` lulus (Next.js 15.5).
- Eval LLM (`scripts.eval_reframe`, seed tetap, qwen2.5:3b di RTX 3050 Ti): label tepat 19/21 (90%) gabungan,
  set tuning 13/13, set tertahan 6/8; temuan palsu di teks netral 0; latensi ±3,5 dtk (GPU, BUKAN angka VPS).
- Mekanisme di `reframe.py`: 2 contoh few-shot, `explanation` sebelum `distortion` di schema, pengingat
  `<ingat>` di akhir pesan, `num_ctx` 4096 (`ECHO_OLLAMA_NUM_CTX`), petunjuk pola yang ditolak LLM tidak
  ditambahkan lagi, temuan diabaikan bila skor beban kata < 35 (kecuali discounting_positive), kata ganti
  reframe disamakan dengan pengguna (aku/gue), kutipan gabungan dua kalimat dipecah saat dijangkarkan.
- Kelemahan yang diketahui: reframe kadang mengulang/membenarkan pikiran aslinya ("Gue beban keluarga, tapi…"),
  kadang memakai "kamu"/"-mu", kadang menandai kalimat fakta di sebelah kalimat distorsi.
- Sesuai proposal (1 Des): Skor Stres Akhir `0,20 × suara + 0,80 × kata` (proposal: 0,40/0,60; diturunkan 4 Des, lihat docs/RISET.md) (`scoring.final_score`) dan
  Stress-Spend Shield (`scoring.spend_shield` + `frontend/components/SpendShield.tsx`): aktif bila skor akhir
  ≥ 40, jeda 5/10 menit, 3 pertanyaan, saran dari LLM (`spend_shield` di schema). Disembunyikan saat krisis.
  Tidak ada data keuangan. Kamus negativitas kini paham kata ingkar ("nggak suka" = negatif).
  Eval setelahnya: 19/21 (90%), temuan palsu 0, latensi ±3,9 dtk (GPU). `num_predict` 500.
- UX "rem cepat" (1 Des): dashboard dibuka dengan `QuickRead` (1 inti reframe + 1 aksi utama: Mulai jeda /
  Dengarkan), rincian (skor, grafik, transkrip) di `<details>`. Tanpa checklist/isian wajib. `lib/moments.ts`
  menyimpan HANYA {waktu, skor akhir, jeda selesai} di localStorage (bukan streak), ditampilkan `MomentsNote` di
  halaman awal, bisa dihapus. Backend kini mengirim `vocal.offset/recorded/window`; grafik & waktu segmen
  transkrip relatif ke rekaman asli. Teks privasi di footer, /tentang/, dan layar "Sesi selesai" menyebut catatan lokal.
- PWA (1 Des): `public/manifest.webmanifest`, ikon dari `frontend/scripts/make_icons.py`, `public/sw.js` (cache
  cangkang saja; `/api/`, non-GET, origin lain TIDAK disentuh), `components/PwaRegister.tsx` (SW hanya di build
  produksi; di dev SW lama dicabut), `lib/install.ts` + halaman `/pasang/` + `InstallHint`. API memberi
  `Cache-Control: no-store` (middleware). Uji lokal: `.\dev.ps1 pwa`. Terverifikasi di Chrome: installable,
  0 entri /api di cache. Nginx: `sw.js` & manifest `expires epoch`.
- Beda dengan proposal yang disengaja: Next.js static export (bukan Vite), dataset RAVDESS + CREMA-D + 2 dataset
  Indonesia (bukan TESS), Whisper `small` di dev. Fitur "tempo" belum ada (perlu FEATURE_VERSION baru).
- Model emosi SUDAH dilatih (30 Nov, via notebook, mode gabungan): MLP, 10.022 file, 127 pembicara,
  CV per pembicara acc 43,3% / macro-F1 42,1% (7 kelas). Lintas bahasa: latih Inggris → uji Indonesia 16,6%
  (acak 14,3%); Indonesia ikut dilatih 24,5%. Tegang vs tenang 68,3% (mayoritas 64,2%). Detail dan cara
  menyampaikannya di `backend/ml/README.md` §3. Model dimuat sekali saat server start: restart `.\dev.ps1`.
- `backend/.env` kini benar-benar dibaca (`--env-file` di dev.ps1/dev.sh). Lokal: Whisper `small`, 6 thread.
  Whisper `base` salah tangkap kata gaul (capek→cari, bodoh→bike); `small` belum diukur (`scripts/stt_compare.py`
  butuh rekaman + `data/stt/naskah.txt`).

## Tugas berikutnya (berurutan, laporkan hasil tiap langkah)
1. Pastikan kode versi terbaru: `backend/app/reframe.py` berisi `EXAMPLE_TRANSCRIPT`, dan `dev.ps1` memakai
   `taskkill`.
2. `pytest -q` (backend), lalu `npm run typecheck` dan `npm run build` (frontend). Perbaiki semua error.
3. `python -m scripts.eval_reframe --show`. Perbaiki prompt/pola sampai akurasi label ≥ 85% tanpa temuan
   palsu di teks netral. Jaga latensi tetap wajar (catat angkanya).
4. Uji end-to-end lewat `.\dev.ps1`: rekam curhatan Bahasa Indonesia, cek transkrip Whisper (kata gaul
   seperti "gue", "nggak") dan kartu reframing.
5. Training: RAVDESS di `backend\data\ravdess`, CREMA-D di `backend\data\crema`, jalankan
   `python -m ml.train_emotion --ravdess data/ravdess --crema data/crema --augment`, tampilkan metrik,
   cek halaman `/tentang/`.
6. Siapkan repo git (git init, commit awal yang rapi). Tanya dulu sebelum push ke GitHub.
