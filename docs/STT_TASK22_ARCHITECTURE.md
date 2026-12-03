# TASK 22: evaluasi arsitektur dan rencana integrasi STT KeluhApp

Tanggal: 4 Desember 2026. Kode: commit `cef6718`. Dasar: [STT_TASK21_AUDIT.md](STT_TASK21_AUDIT.md), [PROTOKOL_EVALUASI.md](stt-benchmark/PROTOKOL_EVALUASI.md). Status: **menunggu tinjauan tim**.

Label bukti: **[F]** fakta dari kode, berkas, atau metadata publik · **[U]** hasil pengujian · **[A]** asumsi atau perkiraan · **[R]** rekomendasi · **BELUM DIKETAHUI** bila tidak ditemukan.

## 1. Ringkasan eksekutif

| Pertanyaan | Jawaban |
|---|---|
| Arsitektur **[R]** | **Server STT** untuk transkrip akhir |
| Model awal **[R]** | **faster-whisper `small`**, int8, CPU, setelan sekarang sebagai baseline |
| Syarat keputusan | berlaku selama analisis ketegangan nada tetap fitur inti, karena fitur itu sendiri mengharuskan audio dikirim ke server |
| Sebelum mengundang pengguna | tutup penulisan audio ke disk, tambah persetujuan, betulkan klaim privasi |
| Yang tidak diklaim | server **belum terbukti** lebih akurat daripada browser |

**Temuan baru yang penting [U]:** rekaman lebih dari 1 MiB yang diunggah ke backend **ditulis ke berkas sementara di disk** oleh pustaka unggah, sebelum kode aplikasi membacanya. Ini bertentangan dengan aturan privasi proyek (lihat bagian 5).

## 2. Kondisi implementasi aktual

### 2.1 Jalur yang dipakai pengguna: `/ruang/` **[F]**

| Langkah | File dan fungsi |
|---|---|
| Tombol mikrofon | `app.js` `startVoice` → `useLocal = true` → `startLocal` |
| Rekam | [stt-local.js](../frontend/public/ruang/stt-local.js) `start`: `getUserMedia`, `ScriptProcessor`, turun ke 16 kHz |
| Transkripsi | [stt-worker.js](../frontend/public/ruang/stt-worker.js): `whisper-base`, transformers.js 4.3.2 dari jsdelivr |
| Loading | teks sementara di bawah bar suara (`caption.js`); tidak ada persentase unduhan |
| Error | gagal muat atau lewat 45 dtk → "Pengenal suara gagal dimuat. Cek internet lalu coba lagi."; izin ditolak → ajakan mengetik |
| Pemakaian hasil | `app.js` `send` → `appendMessage` → `record` (localStorage `keluh-sessions`, maks 50, juga jadi judul) → `getReply` |
| Balasan | empat kalimat siap pakai bergiliran atau balasan krisis dari satu regex; **tidak ada panggilan backend** |

Kode Web Speech API masih ada di `app.js`, tetapi tidak dipakai karena `useLocal` selalu `true`.

### 2.2 Jalur server (ada, tidak terjangkau) **[F]**

| Langkah | File dan fungsi |
|---|---|
| Rekam | [useRecorder.ts](../frontend/lib/useRecorder.ts) (dipakai `RecordStage`, yang tidak diimpor halaman mana pun) |
| Kirim | [api.ts](../frontend/lib/api.ts) `createSession`, `analyze` (multipart) |
| Terima | [main.py](../backend/app/main.py#L139) `analyze`: batas ukuran → `audio.decode_bytes` → `voiced_bounds` → `peak_normalize` → `emotion_model.analyze` dan `transcriber.transcribe` paralel |
| STT | [transcribe.py](../backend/app/transcribe.py#L61): Silero VAD, `id`, beam 2, prompt `gaul` |
| Respons | `{vocal, transcript: {text, segments[{start,end,text}], language}, crisis, support}` |
| Pemakaian hasil | `safety.crisis_signal` → `/reframe`: `reframe.analyze` (Ollama, cadangan pola) → `scoring.mirror` → `voice` (pesan suara) |
| Tampilan | `Dashboard`, `TranscriptView`, ekspor markdown (tidak terpasang) |
| Loading | `ProcessingStage`; tanpa kemajuan, tombol batal, atau batas waktu di klien |
| Error | `api.ts`: server tak terhubung dan `detail` dari API; alur lama (sebelum commit `9f9faf8`) mengulang sekali pada 404 |

Celah **[F]**: error dari Whisper tidak ditangkap (menjadi 500 umum); transkrip kosong dikembalikan sebagai sukses; `/reframe` hanya menerima transkrip hasil `/analyze`, jadi **tidak ada endpoint untuk teks yang diketik**.

### 2.3 Konfigurasi **[F]**

| | Model | Thread | Sumber |
|---|---|---|---|
| Lokal | `small` | 6 | `backend/.env` |
| Bawaan kode | `base` | 2 | `config.py` |
| Contoh dan deploy | `base` | 2 | `.env.example`, `setup_vps.sh` |
| Browser | `whisper-base` ONNX | perangkat pengguna | `stt-worker.js` |

## 3. Perbandingan arsitektur

### 3.1 Pilihan

- **A. Browser STT:** seperti `/ruang/` sekarang.
- **B. Server STT:** audio dikirim, diproses faster-whisper.
- **C. Hibrida:** teks sementara dari browser, transkrip akhir dari server.

Fakta yang menentukan **[F]**: model emosi suara berjalan di Python di server. Selama KeluhApp menjanjikan analisis ketegangan nada, audio harus dikirim, apa pun tempat STT-nya.

### 3.2 Per kriteria

| Kriteria | A. Browser | B. Server |
|---|---|---|
| Akurasi | **BELUM DIKETAHUI**. `base`, tanpa VAD dan prompt | **BELUM DIKETAHUI** pada manusia. `small`, VAD, prompt |
| Konsistensi | **[A]** berbeda menurut perangkat (WebGPU atau wasm, tingkat presisi berbeda) | **[A]** sama untuk semua perangkat (kecuali mikrofon dan kodek) |
| Latensi | **BELUM DIKETAHUI**; ada batas 45 dtk | **[U]** lama, sintetis: RTF ±0,17 di i5-11400H 6 thread (**[A]** ±8 dtk untuk 45 dtk), belum termasuk unggah dan antre. Server 2 core: **BELUM DIKETAHUI** |
| Beban perangkat | unduh ±77–95 MB; CPU/GPU dan RAM pengguna **BELUM DIKETAHUI** | ringan: rekam dan unggah |
| Beban server | tidak ada untuk STT | `small` 484 MB di disk; RAM terpakai **BELUM DIKETAHUI** (batas layanan 2.500 MB) |
| Privasi | audio tetap di perangkat; teks tersimpan permanen di localStorage | audio dikirim; perlu pengamanan (bagian 5) |
| Koneksi | internet untuk unduhan pertama (jsdelivr dan model); sesudahnya STT bisa lokal | internet atau jaringan ke server setiap kali |
| Skalabilitas | bertambah mengikuti perangkat | **[F]** satu analisis pada satu waktu (`_audio_gate`); antrean linear |
| Biaya | tanpa tambahan | server dengan CPU cukup; server yang sama sudah dibutuhkan untuk reframe |
| Pemeliharaan | ganti model berarti pengguna mengunduh ulang; uji perlu harness browser | ganti `.env`; bisa diuji dengan skrip Python |

**C. Hibrida** memberi teks sementara, tetapi mewarisi biaya keduanya: unduhan model, audio tetap dikirim, dua model yang hasilnya bisa berbeda di layar.

**Kapasitas server [A]:** bila satu analisis ±8 dtk (laptop), sepuluh orang bersamaan berarti yang terakhir menunggu ±80 dtk, di luar reframe. **[F]** Nginx membatasi `analyze` dan `reframe` 6 permintaan per menit per IP (burst 3): juri di satu jaringan Wi-Fi berbagi jatah, sekitar 3 cerita per menit.

### 3.3 Matriks keputusan

Skor 1 (lemah) sampai 3 (kuat). Skor dan bobot adalah **penilaian [R]**, bukan pengukuran. Akurasi **tidak diberi skor** karena belum diuji setara.

| Kriteria | Bobot | A | B | C |
|---|---:|---:|---:|---:|
| Mendukung fitur inti (nada, reframe, krisis server) | 25 | 1 | 3 | 3 |
| Privasi | 20 | 3 | 1 | 1 |
| Keterukuran dan pemeliharaan | 15 | 1 | 3 | 2 |
| Konsistensi antarperangkat | 15 | 1 | 3 | 2 |
| Beban server dan biaya | 10 | 3 | 1 | 1 |
| Usaha integrasi (3 = paling kecil) | 10 | 3 | 2 | 1 |
| Ketergantungan koneksi | 5 | 2 | 1 | 1 |
| **Total (maks 300)** | **100** | **185** | **220** | **180** |

**Kepekaan:** bila privasi diberi bobot 35 dan fitur inti 10, hasilnya A = 215, B = 190. Jadi keputusan ini bergantung pada apakah tim mempertahankan analisis nada. Bila fitur itu dilepas, **A menjadi pilihan yang lebih baik**, dengan tambahan endpoint teks untuk reframe.

## 4. Perbandingan model

### 4.1 Hasil uji yang tersedia **[U]**

Hasil lama (1 Desember), suara **sintetis**, setelan sama persis kecuali ukuran model (beam 5, VAD 0,3, prompt lisan), CPU 6 thread, rata-rata WER per berkas:

| Varian | `base` | `small` |
|---|---:|---:|
| Normal | 7,0% | 3,3% |
| Pelan (−20 dB + derau) | 18,7% | 7,7% |
| Dipercepat digital | 67,5% | 30,7% |

Ini mendukung `small` sebagai titik awal, **bukan** bukti akurasi pada manusia: hanya 4 berkas per varian, praproses tidak persis sama dengan produksi, dan ejaan informal disamakan. Perbandingan "rekaman manusia" pada hasil lama memakai keluaran `small` sebagai acuan, sehingga bias terhadap `base` dan tidak dipakai. Angka ini juga tidak mewakili `base` versi browser.

### 4.2 Kandidat

Lisensi dan jumlah parameter dibaca dari metadata publik Hugging Face pada 4 Desember (tanpa mengunduh model) **[F]**. RAM dan latensi kandidat yang belum diukur adalah **[A]**.

| Model | Parameter | Berkas | RAM int8 CPU [A] | Latensi | Bahasa Indonesia, informal, suara pelan | Lisensi (kartu model) | Integrasi |
|---|---:|---|---|---|---|---|---|
| `Systran/faster-whisper-base` | 73 jt (induk) | 145 MB, ada | ±0,5 GB | lebih cepat dari `small` | multibahasa; sintetis lebih lemah; manusia **BELUM DIKETAHUI** | MIT | siap |
| `Systran/faster-whisper-small` | 242 jt (induk) | 484 MB, ada | ±1 GB | **[U]** RTF ±0,17 (laptop) | idem; manusia **BELUM DIKETAHUI** | MIT | siap |
| `onnx-community/whisper-base` | 73 jt (induk) | ±77–95 MB di browser | perangkat pengguna | **BELUM DIKETAHUI** | **BELUM DIKETAHUI** | Apache-2.0 | terpasang di `/ruang/` |
| `Systran/faster-whisper-medium` | 764 jt (induk) | ±1,5 GB | ±2 GB | **BELUM DIKETAHUI** | **BELUM DIKETAHUI** | MIT | ganti `.env`, perlu unduh |
| `openai/whisper-large-v3-turbo` | 809 jt | ±1,6 GB | ±2 GB | **BELUM DIKETAHUI** | **BELUM DIKETAHUI** | MIT | perlu versi CTranslate2 (cek lisensi konversi) |
| `cahya/whisper-medium-id` | dasar `medium` | **BELUM DIKETAHUI** | ±2 GB | **BELUM DIKETAHUI** | dilatih untuk `id` (Common Voice 11, MagicData, TITML); informal **BELUM DIKETAHUI** | Apache-2.0; syarat data latih perlu dicek | konversi diperlukan |
| `cahya/whisper-small-id` | dasar `small` | **BELUM DIKETAHUI** | ±1 GB | **BELUM DIKETAHUI** | dilatih untuk `id` | tertulis hanya "cc": **tidak jelas** | jangan dipakai sebelum jelas |
| `indonesian-nlp/wav2vec2-large-xlsr-indonesian` | **BELUM DIKETAHUI** | **BELUM DIKETAHUI** | **BELUM DIKETAHUI** | **BELUM DIKETAHUI** | dilatih pada Common Voice (bacaan) | Apache-2.0 | mesin baru; tanpa tanda baca dan VAD bawaan |
| `facebook/mms-1b-all` | 965 jt | **BELUM DIKETAHUI** | besar | **BELUM DIKETAHUI** | multibahasa | **CC BY-NC 4.0** (non-komersial) | mesin baru |

Kartu `openai/whisper-base`, `small`, dan `medium` di Hugging Face mencantumkan Apache-2.0, sedangkan konversi Systran mencantumkan MIT. Tabel TASK 21 menulis MIT untuk model browser; yang benar menurut kartunya Apache-2.0.

## 5. Audit privasi dan keamanan (bila audio dikirim ke server)

| Pertanyaan | Temuan |
|---|---|
| Disimpan permanen? | **[F]** tidak ada database atau penyimpanan sengaja; hasil ada di RAM (TTL 30 menit, maks 50 sesi), audio tidak disimpan di sesi |
| Menyentuh disk? | **ya, dalam tiga keadaan**, lihat di bawah |
| Bisa diakses pengguna lain? | **[F]** audio rekaman tidak punya endpoint unduh. Transkrip dan hasil bisa dibaca siapa pun yang tahu ID sesi (`secrets.token_urlsafe(18)`, sulit ditebak); tidak ada autentikasi lain |
| Penghapusan | **[F]** audio dilepas sesudah analisis; `DELETE /api/sessions/{sid}` dan TTL menghapus hasil. Penghapusan di RAM atau disk bukan penghapusan forensik |
| Risiko masuk Git | **[F]** aplikasi tidak menulis audio ke repo secara bawaan. `.gitignore` mengabaikan `backend/data/*` **kecuali** `tts-lab/`, dan tidak mengabaikan `*.wav` atau `*.webm` di tempat lain. Rekaman uji yang diletakkan sembarangan bisa ikut ke repo publik |
| Enkripsi simpan | server: **BELUM DIKETAHUI** (belum ada server). Drive D: laptop tidak terenkripsi (TASK 16). Drive sistem: **BELUM DIKETAHUI** |
| Enkripsi kirim | **[F]** pengembangan HTTP di localhost; konfigurasi Nginx port 80, `setup_vps.sh` menjalankan certbot dengan pengalihan HTTPS. Belum pernah dideploy |
| Log | **[F]** produksi: access log Nginx dan Uvicorn mati. `dev.ps1` tidak mematikan access log, sehingga ID sesi tampil di konsol. Isi error log Nginx **BELUM DIKETAHUI** |
| Persetujuan | **[F]** alur lama hanya menampilkan keterangan ([RecordStage.tsx](../frontend/components/RecordStage.tsx#L109)), tanpa tindakan setuju |
| Layanan lain | **[F]** transkrip diteruskan ke Ollama dan layanan suara lokal. Jalur browser menghubungi jsdelivr dan Hugging Face untuk unduhan |

### Audio menyentuh disk

1. **Pustaka unggah [U].** Starlette 1.10.0 menampung berkas unggahan di `SpooledTemporaryFile` dengan ambang 1 MiB. Diuji dengan byte nol buatan pada parsernya: 500.000 dan 1.000.000 byte tetap di memori; 1.100.000 dan 3.000.000 byte **pindah ke disk**. Berkas ditutup sesudah dibaca, tetapi sempat berada di folder temp sistem (bukan `ECHO_TMP_DIR`/`/dev/shm`). Seberapa sering rekaman 60 detik melewati 1 MiB bergantung bitrate browser: **BELUM DIKETAHUI** (ambangnya setara ±140 kbps).
2. **Nginx [F konfigurasi, A perilaku].** `proxy_request_buffering on` tanpa pengaturan `client_body_buffer_size`: menurut perilaku bawaan Nginx, badan permintaan yang melebihi penyangga kecil (belasan KB) ditulis ke berkas sementara. Artinya hampir semua rekaman. Belum diuji karena belum ada server.
3. **Cadangan decode [F].** `_decode_via_tempfile` menulis berkas sementara bila ffmpeg gagal membaca dari pipa, lalu menghapusnya (sudah didokumentasikan).

Klaim di `sessions.py`, `CLAUDE.md`, dan teks antarmuka tentang audio yang tidak ditulis ke disk perlu dibetulkan atau perilakunya yang diperbaiki.

### Perlu persetujuan pengguna?

**[R] Ya, sebelum unggahan pertama:** satu layar singkat yang menyebut audio dikirim ke server Keluh, untuk transkripsi dan analisis nada, kapan dihapus, bahwa teks diolah model lokal, dan cara memakai tanpa mikrofon. Rekaman curhat dapat memuat data sensitif tentang pengguna dan orang lain; kewajiban hukumnya **perlu ditinjau pembimbing**, bukan disimpulkan di sini.

## 6. Rekomendasi final

1. **Arsitektur:** B, server STT, satu sumber transkrip. Tanpa teks sementara dari browser pada tahap pertama; ganti dengan indikator suara dan status proses. Tidak ada perpindahan otomatis ke STT browser, karena hasilnya akan berbeda dan analisis nada tetap butuh server.
2. **Model awal:** faster-whisper `small` int8. Beam, VAD, dan prompt tidak diubah sebelum diukur. `base` hanya dipakai bila `small` terbukti terlalu lambat atau tidak muat di server, dan penurunan akurasinya sudah diukur.
3. **Alasan:** fitur inti sudah membutuhkan audio di server; hasil lebih seragam; model bisa diukur dan diganti tanpa unduhan pengguna; kodenya sudah ada; `small` lebih baik daripada `base` pada satu-satunya uji terkontrol (sintetis).
4. **Kekurangan dan risiko:** privasi lebih berat daripada STT browser; antrean pada banyak pengguna; bergantung pada koneksi dan server; akurasi pada manusia belum diketahui; `small` di server tanpa GPU mungkin lambat.
5. **Infrastruktur [R]:**
   - Demo: laptop tim (i5-11400H, ±16 GB RAM, RTX 3050 Ti), semua lokal. Akses dari ponsel butuh HTTPS karena mikrofon.
   - Hosting: minimal sesuai asumsi skrip (2 core, 8 GB). Kelayakannya **BELUM DIKETAHUI**; ukur RAM dan latensi sebelum memutuskan.
6. **Perubahan kode nanti (belum dikerjakan):**

| Area | Perubahan |
|---|---|
| Unggah | audio tidak pindah ke disk (naikkan ambang spool di atas batas unggah, atau baca badan mentah), dengan tes |
| Nginx | penyangga badan permintaan di memori, atau `proxy_request_buffering off`, lalu diuji |
| Antarmuka | rute rekam yang memakai `useRecorder` + `api.analyze`; status proses, batas waktu, batal, pesan error |
| Persetujuan dan teks privasi | layar setuju; selaraskan FAQ, footer, `/tentang/`; localStorage dijelaskan |
| `analyze` | tangkap error STT; tangani transkrip kosong |
| Konfigurasi | `small` sebagai bawaan di `config.py`, `.env.example`, `setup_vps.sh` |
| Teks diketik | endpoint teks untuk reframe, bila ruang ketik dipertahankan |

7. **Urutan aman:** pengamanan unggah → rute baru berdampingan dengan `/ruang/` → verifikasi di mesin demo → ukur baseline → baru arahkan tombol "Mulai cerita". `/ruang/` tidak dihapus; tombol bisa dikembalikan.
8. **Kriteria sebelum dinyatakan siap produksi [R, usulan]:**

| Kriteria | Ambang |
|---|---|
| WER dan CER pada data uji manusia | terukur dan dipublikasikan beserta selang; **target angka ditetapkan sesudah baseline** |
| Kata ingkar | tingkat kesalahannya dilaporkan dan diterima tim secara tertulis |
| Halusinasi pada rekaman hening atau derau | 0 pada minimal 20 rekaman uji |
| Latensi `analyze`, rekaman 45 dtk, perangkat target | p90 ≤ 20 dtk |
| Beban | 5 permintaan bersamaan selesai tanpa error |
| Keandalan | 20 dari 20 alur penuh berhasil di Chrome Android dan desktop; Safari iOS diuji atau dinyatakan tidak didukung |
| Privasi | tes membuktikan tidak ada audio pengguna tertulis ke disk di jalur normal; persetujuan wajib; hapus sesi terverifikasi |
| Error | server mati, Ollama mati, sesi kedaluwarsa, audio rusak: pesan Indonesia yang jelas |

Bila data uji tidak terkumpul sebelum 18 Desember, aplikasi boleh didemonstrasikan, tetapi **tidak boleh** diklaim siap produksi atau akurat.

## 7. Rencana implementasi bertahap

Semua **[R]**, belum dimulai, dan tiap task menunggu persetujuan. Jendela waktu adalah usulan untuk 3 orang; sisa waktu 14 hari.

| Task | Judul | Jendela | Bergantung pada |
|---|---|---|---|
| 23 | Pengamanan jalur unggah dan persetujuan | 5–6 Des | tinjauan laporan ini |
| 24 | Alat benchmark WER/CER | 5–7 Des | — |
| 25 | Dataset pilot dan ground truth | 6–11 Des | gerbang persetujuan dan penyimpanan |
| 26 | Integrasi server STT | 6–9 Des | 23 |
| 27 | Base vs Small pada manusia | 11–12 Des | 24, 25 |
| 28 | Suara pelan, informal, spontan | 12–13 Des | 27 |
| 29 | Evaluasi performa dan privasi | 12–13 Des | 26 |
| 30 | Validasi sebelum produksi | 14–15 Des | 26–29 |

### TASK 23: pengamanan jalur unggah dan persetujuan
- **Tujuan:** audio tidak tertulis ke disk di jalur normal; pengguna menyetujui sebelum mengirim.
- **Ruang lingkup:** penanganan unggah di backend dan tesnya, konfigurasi Nginx di repo, teks persetujuan dan privasi.
- **Risiko:** audio besar menambah pemakaian RAM; perubahan Nginx belum bisa diuji tanpa server.
- **Selesai bila:** tes dengan berkas 3–8 MB membuktikan tidak ada pemindahan ke disk; teks disetujui tim; klaim lama dibetulkan.

### TASK 24: alat benchmark WER/CER
- **Tujuan:** angka yang bisa diulang sesuai protokol.
- **Ruang lingkup:** normalisasi, WER, CER, S/D/I, distribusi, per penutur dan kondisi, bootstrap, lewat fungsi produksi; tanpa dependensi baru.
- **Risiko:** kesalahan normalisasi angka mengubah hasil.
- **Selesai bila:** tes dengan contoh hitungan tangan lulus; berjalan pada audio sintetis; tidak ada angka yang diklaim sebagai akurasi.

### TASK 25: dataset pilot dan ground truth
- **Tujuan:** referensi manusia yang sah.
- **Ruang lingkup:** persetujuan, penyimpanan terenkripsi di luar repo, rekam minimal 6 penutur (disarankan 12), salin, periksa orang kedua, pisahkan dev dan uji.
- **Risiko:** gerbang penyimpanan belum siap; peserta kurang; penyalinan memakan 2,5–8 jam.
- **Selesai bila:** manifest lengkap, semua referensi `diverifikasi`, pembagian dibekukan, tidak ada berkas di repo.

### TASK 26: integrasi server STT
- **Tujuan:** pengguna mendapat transkrip, analisis nada, dan reframe dari server.
- **Ruang lingkup:** rute rekam baru (disarankan menghidupkan komponen React lama), status dan error, `small` sebagai bawaan. `/ruang/` tetap ada. Beririsan dengan P0 di [audit kesiapan](HACKATHON_READINESS_AUDIT.md); kerjakan sebagai satu pekerjaan.
- **Risiko:** komponen lama tidak cocok dengan tampilan baru; konflik dengan pekerjaan anggota lain di frontend.
- **Selesai bila:** satu cerita nyata berjalan penuh di desktop dan ponsel; kegagalan memberi pesan jelas; tes dan build lulus.

### TASK 27: Base vs Small pada manusia
- **Tujuan:** membuktikan atau membantah pilihan model.
- **Ruang lingkup:** data dev untuk ablasi (beam, VAD, prompt), data uji sekali untuk `base` dan `small`. STT browser diuji terpisah bila ada harness. Model lain butuh izin unduh.
- **Risiko:** selang kepercayaan lebar; menyetel pada data uji.
- **Selesai bila:** laporan WER/CER dengan selang, distribusi, dan item kritis; keputusan mengikuti aturan protokol bagian 9.

### TASK 28: suara pelan, informal, dan spontan
- **Tujuan:** mengetahui kapan STT gagal bagi pengguna KeluhApp.
- **Ruang lingkup:** irisan per volume, gaya, perangkat, derau; peninjauan kesalahan; dampak pada deteksi distorsi dan krisis (teks buatan untuk krisis).
- **Risiko:** kelompok terlalu kecil untuk disimpulkan.
- **Selesai bila:** daftar kegagalan dengan contoh dan frekuensi; usulan perbaikan yang dibuktikan di data dev.

### TASK 29: evaluasi performa dan privasi
- **Tujuan:** memastikan sanggup dan aman dipakai.
- **Ruang lingkup:** latensi, RAM, antrean 1/5/10 permintaan; pemeriksaan berkas temp, log, penghapusan sesi; batas laju untuk skenario satu Wi-Fi.
- **Risiko:** server target belum ada sehingga hasil hanya berlaku untuk laptop.
- **Selesai bila:** tabel hasil terhadap ambang bagian 6; temuan privasi tertutup atau diterima tertulis.

### TASK 30: validasi sebelum produksi
- **Tujuan:** keputusan lanjut atau tidak.
- **Ruang lingkup:** daftar periksa kriteria, uji ujung ke ujung berulang, rencana kembali ke `/ruang/`.
- **Risiko:** tenggat menekan untuk melewati kriteria.
- **Selesai bila:** tiap kriteria ditandai lulus, gagal, atau belum diuji; klaim publik sesuai hasil.

**Bila waktu tidak cukup:** dahulukan 23 dan 26 (aplikasi bisa dipakai dengan jujur), lalu 24 dan 25 versi minimum. Tunda 28 dan model lain.

## 8. Risiko dan hal yang belum diketahui

| Belum diketahui | Dampak | Cara mengetahui |
|---|---|---|
| WER/CER pada manusia, kedua jalur | pilihan model belum terbukti | TASK 25 dan 27 |
| Latensi dan RAM di server 2 core | server mungkin tidak sanggup | TASK 29 pada server nyata |
| Bitrate rekaman per browser | seberapa sering audio ke disk | TASK 23 |
| Perilaku Nginx pada konfigurasi ini | audio ke disk di produksi | uji saat server ada |
| Hosting yang dipakai | enkripsi, kapasitas, biaya | keputusan tim |
| Syarat resmi lomba soal hosting dan privasi | kelengkapan pengumpulan | panduan lomba |
| Apakah analisis nada tetap fitur inti | dapat membalik keputusan arsitektur | keputusan tim |

Risiko lain: akurasi model emosi suara rendah (angka di `backend/ml/README.md`), sehingga manfaat mengirim audio perlu disampaikan secara jujur kepada pengguna dan juri; jadwal padat dengan satu titik ketergantungan pada pengumpulan data.

Pada tugas ini tidak ada kode produksi, konfigurasi, model, atau data yang diubah; tidak ada unduhan model atau dataset, instalasi, rekaman, benchmark, deployment, commit, atau push. Satu-satunya percobaan adalah pemeriksaan parser unggah dengan byte buatan (bagian 5).
