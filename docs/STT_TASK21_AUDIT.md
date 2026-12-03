# TASK 21: audit dan persiapan benchmark STT KeluhApp

Tanggal: 4 Desember 2026. Kode: commit `cef6718`. Protokol: [stt-benchmark/PROTOKOL_EVALUASI.md](stt-benchmark/PROTOKOL_EVALUASI.md).

## 1. Ringkasan kondisi STT

- **Ada dua STT terpisah.** Yang dipakai pengguna sekarang adalah `whisper-base` di browser (halaman `/ruang/`). Pipeline backend dengan Whisper `small` + Silero VAD tidak terjangkau dari antarmuka (lihat [HACKATHON_READINESS_AUDIT.md](HACKATHON_READINESS_AUDIT.md)).
- Backend memakai `small` hanya karena `backend/.env` lokal menyetelnya. Bawaan kode, `.env.example`, dan skrip deploy adalah `base`.
- **Akurasi pada suara manusia dengan referensi terverifikasi belum pernah diukur.** WER/CER yang sah untuk curhat Bahasa Indonesia belum bisa dihitung.
- Pernah ada pengukuran WER pada suara sintetis (1 Desember), berguna untuk membandingkan setelan saja.

Batas audit: membaca kode, pustaka terpasang, data lokal, dan hasil lama. Tidak ada transkripsi, perekaman, unduhan, instalasi, atau perubahan kode pada tugas ini.

## 2. Arsitektur pipeline aktual

### 2.1 Jalur backend (ada, tetapi tidak terjangkau pengguna)

```
Browser          getUserMedia + MediaRecorder        lib/useRecorder.ts
   │             webm/opus (atau ogg, mp4)
Upload           multipart POST /api/sessions/{id}/analyze      lib/api.ts
   │             bytes, maksimal 8 MB
Decode           ffmpeg lewat pipe → float32 mono 16 kHz        audio.decode_bytes
   │             (cadangan: berkas sementara, langsung dihapus)
Pangkas          buang hening awal/akhir (energi, −35 dB)       audio.voiced_bounds
Normalisasi      puncak 0,95                                    audio.peak_normalize
Batas            tolak < 3 dtk; potong > 90 dtk                 main.analyze
   │
   ├──────────► model emosi (paralel)
VAD              Silero di dalam faster-whisper                 transcribe.py
Whisper          CPU int8, bahasa "id", beam 2, prompt gaul     Transcriber.transcribe
   │
Keluaran         {text, segments[start,end,text], language}
   └──► cek krisis → /reframe (deteksi distorsi, LLM)
```

### 2.2 Jalur browser (yang dipakai pengguna)

```
getUserMedia (peredam bising + peredam gema aktif)     public/ruang/stt-local.js
   → ScriptProcessor 4096, rata-rata turun ke 16 kHz
   → ambang RMS seluruh rekaman > 0,008
   → Web Worker: transformers.js 4.3.2, whisper-base ONNX   stt-worker.js
     bahasa "indonesian", potongan 30 dtk / tumpang 5 dtk
   → buang tag "[...]" dan "(...)"
   → teks masuk obrolan; dibalas kalimat siap pakai          app.js
```

Audio tidak meninggalkan perangkat. Tidak ada VAD, prompt, timestamp, atau batas durasi.

### 2.3 Rincian per tahap (jalur backend)

| Tahap | File dan fungsi | Masuk → keluar | Parameter penting | Bisa kehilangan | Sumber kesalahan yang mungkin |
|---|---|---|---|---|---|
| Rekam | [useRecorder.ts](../frontend/lib/useRecorder.ts#L59) `start` | mikrofon → webm/opus | mono; gema **aktif**; peredam bising dan gain otomatis **mati**; 5–60 dtk | kompresi Opus (bitrate tidak disetel) | peredam gema mengubah suara; suara pelan karena tanpa gain; jarak mikrofon |
| Upload | `lib/api.ts` `analyze` | blob → multipart | batas 8 MB | tidak ada | koneksi putus |
| Decode | [audio.py](../backend/app/audio.py#L42) `decode_bytes` | bytes → float32 16 kHz | `-ac 1 -ar 16000 -f f32le`; dipotong ke [−1, 1] | frekuensi di atas 8 kHz; kanal digabung | format tidak terbaca (400) |
| Pangkas | [audio.py](../backend/app/audio.py#L87) `voiced_bounds` | → potongan | frame 25 ms, −35 dB relatif frame **terkeras** | ucapan pelan di awal/akhir | satu bunyi keras (ketukan) menaikkan ambang |
| Normalisasi | `peak_normalize` | → puncak 0,95 | berbasis puncak | tidak ada | satu lonjakan membuat ucapan tetap pelan; derau ikut diperkuat |
| Batas | [main.py](../backend/app/main.py#L139) `analyze` | → ≤ 90 dtk | min 3 dtk setelah dipangkas | sisa di atas 90 dtk dibuang tanpa pemberitahuan | rekaman pendek ditolak (422) |
| VAD | [transcribe.py](../backend/app/transcribe.py#L61) | → potongan ucapan | `threshold` 0,5; `min_silence_duration_ms` 400; bawaan pustaka `speech_pad_ms` 400, `min_speech_duration_ms` 0 | ucapan lirih, pengisi pendek | kata hilang atau kalimat terpotong |
| Whisper | `Transcriber.transcribe` | → segmen | `small`/`base`, int8, beam 2, `condition_on_previous_text=False`, `initial_prompt` | pengisi dan pengulangan cenderung dirapikan | salah kata, halusinasi, bias prompt |
| Gabung | idem | segmen → teks | waktu dibulatkan; `offset` ditambahkan di `main.py` | `avg_logprob`, `no_speech_prob`, waktu per kata dibuang | pengguna tidak tahu bagian yang meragukan |

## 3. Audit preprocessing

- **FFmpeg** dipanggil di `_run_ffmpeg` dengan batas 60 detik; versi lokal 9.1. Tidak ada filter derau atau kenyaringan.
- **Dua pemangkasan berurutan:** energi (`voiced_bounds`) lalu Silero VAD. Efek gabungannya belum diukur.
- Praproses ini **dipakai bersama model emosi**. Mengubah `audio.py` demi STT juga mengubah masukan SER; perubahan STT sebaiknya dibatasi di `transcribe.py`.
- Jalur browser: penurunan sampel dengan rata-rata per blok (tanpa filter anti-alias yang layak); pada 48 kHz sebagian kecil sampel di ujung tiap blok terbuang; `ScriptProcessorNode` sudah usang. Dampaknya pada akurasi belum diukur.
- Jalur browser: bila RMS seluruh rekaman di bawah 0,008, hasilnya kosong. Cerita pelan dengan banyak jeda berisiko dianggap hening.
- Jalur browser: teks sementara dan transkripsi akhir memakai model yang sama; bila bertumpuk bisa memperlambat hasil akhir (batas 45 dtk). Belum diverifikasi.

## 4. Audit Whisper dan VAD

**Setelan backend** ([config.py](../backend/app/config.py#L31), `backend/.env`):

| Setelan | Bawaan kode | `.env` lokal |
|---|---|---|
| Model | `base` | `small` (±484 MB di cache) |
| Komputasi, thread | int8, 2 | int8, 6 |
| Bahasa | `id` | `id` |
| Beam | 2 | tidak disetel |
| Ambang VAD | 0,5 | tidak disetel |
| Prompt | `gaul` | tidak disetel |

Terpasang: faster-whisper 1.2.1, ctranslate2 4.9.1. Model `base` (±145 MB) dan `small` ada di cache.

Temuan:

1. **Prompt awal hanya berlaku pada jendela pertama (±30 dtk ucapan).** Karena `condition_on_previous_text=False`, pustaka mengatur ulang prompt sesudah tiap jendela (`faster_whisper/transcribe.py`, `prompt_reset_since`). Rekaman 45–60 dtk bisa berubah gaya di bagian akhir.
2. **Prompt `gaul` berisi kata topik** ("gue", "kerjaan", "temen-temen", "kayaknya", "emang") yang juga muncul di naskah uji. Ini bisa membuat angka uji sintetis terlalu optimistis dan mendorong model menulis kata tersebut.
3. **Fallback suhu bawaan pustaka tidak diubah** (0,0 sampai 1,0). Pada audio sulit, hasil dapat berbeda antarjalan.
4. Bahasa dikunci `id`; campuran bahasa Inggris belum diukur.
5. Error dari Whisper tidak ditangkap di `analyze`, sehingga menjadi 500 umum. Transkrip kosong dikembalikan sebagai sukses.
6. Satu transkripsi pada satu waktu (`_audio_gate`, `_run_lock`): pengguna bersamaan mengantre.
7. Tes backend mengganti `transcriber` dengan tiruan; tidak ada tes STT sungguhan.

**Setelan browser:** `onnx-community/whisper-base`, q8 (wasm) atau encoder fp16/fp32 (WebGPU), diunduh dari internet saat pertama dipakai. `CLAUDE.md` mencatat `base` pernah menangkap "capek" sebagai "cari" (catatan anekdot, jalur backend).

## 5. Audit ketersediaan dataset

| Data lokal | Audio | Jenis teks | Layak untuk WER/CER curhat? |
|---|---|---|---|
| `data/stt/naskah1–3.txt` | tidak ada rekaman manusia pasangannya | naskah (3, total 89 kata) | belum; bisa jadi bahan bacaan |
| `data/stt/sintetis/` | 12 WAV buatan F5 dari 4 naskah (112 kata, 3 varian) | naskah, tidak diverifikasi dengan telinga | hanya membandingkan setelan |
| `data/stt/hasil_bench*.json`, `hasil_afek.json` | merujuk audio lain | **keluaran Whisper** | tidak; bukan ground truth |
| INESCO | 2.398 WAV manusia valid, 4 penutur, CC BY 4.0 | naskah 600 kalimat; tidak diverifikasi manusia per rekaman | terbatas (lihat bawah) |
| Aktor Indonesia (`indo_actor`) | 840 WAV, 2 penutur, CC BY 4.0 | rilis tidak menyertakan transkrip | tidak, kecuali disalin manual |
| IndoWaveSentiment | 300 WAV, 10 penutur, CC BY 4.0 | panduan penamaan tidak memuat transkrip | tidak, kecuali disalin manual |
| RAVDESS, CREMA-D | ada | bahasa Inggris | tidak relevan |
| `docs/ser-dataset/`, `docs/ser-pilot-v1/` | belum ada rekaman | naskah dan protokol SER | belum |

**INESCO** adalah satu-satunya yang mendekati: audio manusia, teks tersedia, lisensi jelas. Tetapi isinya bacaan berakting, kalimat pendek (median 5 kata), tanpa angka, praktis tanpa kata gaul, dan hanya 4 penutur. Uji petik lama (56 berkas, Whisper `small`, beam 5, tanpa VAD) menemukan hasil transkripsi paling mirip dengan kalimatnya sendiri pada 56/56 berkas; itu membuktikan pasangan audio-teksnya cocok, bukan angka akurasi produksi. Banyak berkasnya di bawah 3 detik dan akan ditolak `/analyze`. Boleh dipakai sebagai **uji tambahan "bacaan baku"** sesudah sampelnya diperiksa manusia, dan dilaporkan terpisah.

| Kebutuhan | Tersedia? |
|---|---|
| Rekaman Bahasa Indonesia | ya (akting dan bacaan) |
| Referensi diverifikasi manusia | **tidak** |
| Beberapa penutur | ada di dataset publik, tanpa referensi percakapan |
| Percakapan informal spontan | **tidak** |
| Variasi aksen terdokumentasi | **tidak** |
| Variasi ruangan dan perangkat | **tidak** |

## 6. Status validasi WER/CER

**WER/CER untuk pemakaian nyata: belum dapat dihitung secara sah.**

Hasil lama yang tersimpan (tidak dijalankan ulang). Suara **sintetis**, 4 berkas per varian, rata-rata WER per berkas, dengan penyamaan ejaan informal, praproses tidak persis sama dengan produksi (tanpa pangkas dan normalisasi):

| Setelan | Normal | Pelan (−20 dB + derau) | Cepat (1,2×) |
|---|---:|---:|---:|
| `small`, beam 2, VAD 0,5, gaul (setara setelan lokal) | 2,2% | 9,4% | 31,1% |
| `small`, beam 5, VAD 0,3, prompt lisan | 3,3% | 7,7% | 30,7% |
| `base`, beam 5, VAD 0,3, prompt lisan | 7,0% | 18,7% | 67,5% |

- Angka ini **bukan akurasi KeluhApp pada manusia**. Varian "cepat" dibuat dengan peregangan waktu digital, sehingga sebagian kesalahannya mungkin berasal dari artefak, bukan dari tempo.
- Dari 112 kata per varian, selisih beberapa persen antarsetelan tidak berarti.
- Uji "rekaman manusia" di berkas yang sama mengukur selisih terhadap transkrip Whisper lain, jadi bukan WER.
- Faster-whisper `base` tidak mewakili `whisper-base` ONNX di browser.

Alat yang ada: [stt_compare.py](../backend/scripts/stt_compare.py) menghitung WER saja. Belum ada CER, rincian S/D/I, distribusi, rincian per penutur, selang kepercayaan, atau aturan angka dan pengisi.

## 7. Kategori kesalahan

Belum ada bukti terukur untuk penyebab apa pun; kolom ketiga adalah dugaan untuk diuji (cara uji di protokol bagian 7).

| Kategori | Cara mengenali | Tahap yang mungkin berkontribusi |
|---|---|---|
| Kata hilang | D | VAD, pangkas energi, gain mati, ambang RMS browser |
| Kata berubah | S | ukuran model, beam, kompresi, derau |
| Kata tambahan | I, kalimat karangan | Whisper pada hening atau derau, prompt, fallback suhu |
| Nama atau istilah salah | S pada daftar istilah | kosakata model |
| Informal salah dikenali | tingkat ketat vs longgar | data latih model, prompt |
| Angka salah | akurasi frasa angka | model dan format penulisan |
| Kalimat terpotong | D berurutan di awal/akhir/jeda | pangkas energi, VAD, batas 90 dtk |
| Pengisi hilang | D pada pengisi | gaya latih Whisper, VAD, prompt |
| Terkait derau | pasangan tenang vs derau | mikrofon, peredam, model |
| Terkait aksen atau tempo | per penutur, pasangan tempo | model |

Dampak hilir yang perlu diawasi: kata ingkar yang hilang membalik makna; kata yang salah dapat membuat deteksi distorsi dan krisis meleset; kutipan pada kartu reframe diambil dari transkrip.

## 8. Rancangan benchmark

Rincian di [protokol](stt-benchmark/PROTOKOL_EVALUASI.md): referensi ditulis manusia tanpa melihat keluaran model; WER dan CER pada dua tingkat (ketat sebagai angka utama, longgar); normalisasi dibekukan; laporan keseluruhan, distribusi, per penutur, per kondisi, per kategori; item kritis (kata ingkar, kata beban pikiran, angka, halusinasi); selang kepercayaan bootstrap per penutur; dijalankan lewat fungsi produksi; versi dan hash model dicatat.

## 9. Rancangan pengumpulan dataset

| | Minimum (indikatif) | Pilot disarankan |
|---|---|---|
| Penutur | 6 | 12 (4 dev, 8 uji) |
| Rekaman | 36 × 30–45 dtk | 72 × 30–45 dtk |
| Audio | ±23 menit | ±45 menit |
| Salin dan periksa manual (perkiraan 6–10× durasi) | ±2,5–4 jam | ±5–8 jam |

Syarat: persetujuan tertulis, penyimpanan terenkripsi di luar repo (belum tersedia, temuan TASK 16), ID anonim, pembagian dev/uji per penutur. Tidak ada yang direkam pada tugas ini.

## 10. Kandidat model pembanding

Tidak ada yang diunduh atau dijalankan. **WER dan CER Bahasa Indonesia semua kandidat pada data kita: belum diketahui.** Ukuran dan kebutuhan memori selain yang diukur adalah perkiraan; lisensi kandidat yang belum diunduh harus dicek di halaman model sebelum dipakai.

| Kandidat | Status lokal | Berkas model | RAM CPU int8 (perkiraan) | VRAM | Integrasi | Lisensi | Kelayakan server 2 core / 8 GB (perkiraan) |
|---|---|---|---|---|---|---|---|
| faster-whisper `small` (baseline) | ada | 484 MB | ±1 GB | 0 (CPU) | sudah | MIT | mungkin; latensi 2 core belum diukur |
| faster-whisper `base` | ada | 145 MB | ±0,5 GB | 0 | ganti `.env` | MIT | ya; akurasi diragukan |
| `whisper-base` ONNX di browser | dipakai `/ruang/` | ±77–95 MB di perangkat pengguna | perangkat pengguna | opsional (WebGPU) | sudah | MIT (cek halaman konversi) | tidak membebani server |
| faster-whisper `medium` | belum | ±1,5 GB | ±2 GB | ±2–3 GB bila GPU | ganti `.env` | MIT | diragukan di CPU dengan batas 2.500 MB |
| faster-whisper `large-v3-turbo` | belum | ±1,6 GB | ±2 GB | ±2–3 GB bila GPU | ganti `.env` | MIT (cek konversi) | diragukan di CPU; bersaing VRAM 4 GB dengan Ollama dan F5 |
| faster-whisper `large-v3` | belum | ±3 GB | > 3 GB | > 3 GB | ganti `.env` | MIT | tidak; hanya batas atas pembanding |
| Whisper hasil fine-tune Bahasa Indonesia (komunitas) | belum dipilih | tergantung ukuran dasar | idem | idem | perlu konversi CTranslate2 | **berbeda tiap model** | tergantung ukuran |
| Model non-Whisper multibahasa (mis. keluarga wav2vec2 atau MMS) | belum | tergantung | tergantung | tergantung | mesin baru; tanda baca dan timestamp berbeda | sebagian non-komersial | belum dinilai |

Urutan uji yang disarankan: `small` (baseline) → ablasi setelan `small` → `base` sebagai pembanding bawah → `large-v3-turbo` dan `medium` → satu fine-tune Indonesia yang lisensi dan data latihnya jelas. Kemampuan informal dan kata gaul hanya dinilai dari data pilot, bukan dari skor bahasa Inggris atau popularitas.

Perangkat lokal: i5-11400H (12 thread), RAM ±16 GB, RTX 3050 Ti 4 GB. Whisper di kode selalu CPU.

## 11. Risiko dan keterbatasan

- Memperbaiki STT backend **tidak berdampak pada pengguna** sebelum alur utama disambungkan, atau sebelum diputuskan bahwa STT browser yang dipertahankan.
- Tinggal 14 hari sampai 18 Desember. Pengumpulan dan penyalinan data adalah bagian paling lama.
- 8 penutur uji hanya memberi selang kepercayaan lebar; perbaikan kecil tidak akan terbukti.
- Peserta yang berasal dari lingkaran tim tidak mewakili semua pengguna.
- Bacaan dan akting meremehkan kesulitan percakapan spontan.
- Server tanpa GPU membatasi model besar; latensi server belum diukur.
- Audit ini tidak menjalankan aplikasi; perilaku saat berjalan belum diverifikasi.

## 12. Rekomendasi tugas berikutnya

1. **Putuskan dan sambungkan jalur STT pengguna** (bagian P0 audit kesiapan): STT server atau browser. Disarankan server, karena model, VAD, dan benchmarknya bisa dikendalikan dan sama di semua perangkat. Konsekuensinya audio dikirim ke server, jadi teks privasi harus sesuai.
2. **Buat alat benchmark** sesuai protokol (WER, CER, S/D/I, distribusi, bootstrap, normalisasi, lewat fungsi produksi) tanpa dependensi baru, dengan tes kecil buatan tangan. Uji alatnya pada audio sintetis; angkanya tidak diklaim.
3. **Kumpulkan pilot dan ukur baseline** sesudah gerbang persetujuan dan penyimpanan terpenuhi: minimal 6 penutur, lalu baseline `small` dan ablasi pada data dev. Perbandingan model lain menyusul, dengan izin unduh terpisah.

Tidak ada pipeline produksi, model, dataset, atau konfigurasi yang diubah. Tidak ada training, unduhan, commit, atau push.
