# Keluh App: Detail Teknis

Ringkasan ada di [README](../README.md). Halaman ini untuk yang ingin tahu isi mesinnya.

## Arsitektur

```mermaid
flowchart TB
    A["User"]
    B["Keluh Web App<br/>Next.js 15"]

    subgraph SERVER["Self-hosted VPS"]
        C["Nginx"]
        D["FastAPI"]

        subgraph PIPELINE["Audio Analysis"]
            E["FFmpeg"]
            F["MFCC + Prosody"]
            G["Emotion Model"]
            H["faster-whisper"]
        end

        I["Cognitive Distortion Detector"]
        J["Ollama · Qwen2.5"]
        K["Session Storage · RAM"]
    end

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    E --> H
    G --> D
    H --> D
    D --> I
    I --> J
    J --> D
    D <--> K
    D --> B
```

### Dua tahap analisis

1. **`/analyze`** (suara) menjalankan analisis nada suara dan transkripsi secara paralel. **`/text`** menerima curhat
   lewat tulisan, tanpa analisis suara. Keduanya mewajibkan persetujuan yang dicatat di server.
2. **`/reframe`** menjalankan model bahasa untuk membuat kartu. Hasilnya divalidasi dengan JSON Schema dan pemeriksaan
   kutipan terhadap transkrip asli. Bila LLM tidak tersedia, detektor pola Bahasa Indonesia dipakai sebagai cadangan.
   **Pilihan model (`app/llm.py`):** bila `ECHO_CLOUD_KEY` diisi, obrolan dan kartu memakai model cloud (endpoint
   ala-OpenAI, mis. Sumopod) agar cepat tanpa GPU; bila gagal/kuota habis/timeout, otomatis jatuh ke Ollama lokal
   (Qwen2.5 kartu, Gemma 3 obrolan). Tanpa kunci, 100% lokal. **Catatan privasi:** saat cloud aktif, isi cerita
   (transkrip & tulisan) dikirim ke layanan AI pihak ketiga — teks persetujuan (audio-21) dan halaman Tentang
   menyebutkan ini; saat cloud mati, model lokal tidak dipanaskan agar hemat RAM.
   Sesudahnya pesan pendek disusun dari hasil itu (tanpa panggilan model kedua): kartu hasil menampilkan ringkasan
   saja, suaranya dari ElevenLabs menyusul. Pesannya sengaja panjang (±40 dtk audio) agar pengguna merasa didengarkan: ringkasan,
   sudut pandang lain, dan langkah dari model, ditambah kalimat tulisan tangan menurut perasaan dan topik.

### Saat ada yang gagal

| Gangguan | Yang dialami pengguna |
|---|---|
| Mikrofon ditolak | Diminta mengetik; kotak tulis langsung aktif |
| Salinan suara salah dengar | Salinannya tampil di obrolan; pengguna bisa bercerita ulang atau mengetik |
| Ollama mati | Pola pikir dibaca dengan pencocokan pola, diberi keterangan |
| ElevenLabs gagal atau kuota habis | Pesan tampil sebagai tulisan |
| Server tidak bisa dihubungi | Penjelasan dan tombol "Coba lagi"; kartu bantuan tetap muncul bila ada kata krisis |

### Analisis suara

Fitur akustik: MFCC dan delta, pitch (F0), energi, karakteristik spektral, jitter dan dinamika vokal.
Validasi dilakukan per pembicara untuk menghindari *speaker leakage*, termasuk uji lintas bahasa
(latih Inggris, uji Indonesia). Detail di `backend/ml/README.md`.

### 10 distorsi kognitif yang dideteksi

All-or-Nothing Thinking · Overgeneralization · Mental Filtering · Disqualifying the Positive ·
Jumping to Conclusions · Catastrophizing · Emotional Reasoning · Should Statements · Labeling · Personalization

Kalimat yang terdeteksi ditandai langsung di transkrip. Kartu reframing berisi pikiran yang ditemukan, penjelasan
polanya, alternatif yang lebih seimbang, dan satu langkah kecil.

### Teman cerita, bukan penasihat

- Nuvo lebih banyak menyimak: perintah gemma melarang saran kecuali diminta, dan bila pengguna bilang tidak punya
  siapa-siapa, Nuvo mengajak memikirkan satu orang yang dipercaya (bukan "cukup ke aku aja").
- Ingat cerita terakhir: browser mengambil ringkasan kartu terbaru (maks. 3 hari, bukan krisis) dari riwayat di
  perangkat, mengirimnya ke `/ingat` saat obrolan dimulai, dan bila sapaan pertama berupa "hai", Nuvo menjawab
  "Hai, ketemu lagi! Kemarin kamu ... Sekarang gimana rasanya?". Kalimatnya disusun tetap (`sahut.sapa_ingat`):
  gemma 4B sering merusaknya. Bisa dimatikan di Pengaturan; ada di teks persetujuan (sejak audio-16).
- Tanpa streak, poin, atau pengingat yang membuat bersalah. Langkah kecil di kartu sesekali berupa menghubungi satu
  orang yang dipercaya. Bila skor ≥ 67, kartu menyebut Healing119 dengan tenang.

### Kartu hasil: perasaan dulu, bukan skor

Qwen memilih 1–2 kata perasaan dari daftar tetap (`reframe.PERASAAN`; kata di luar daftar dibuang), lalu kartu
membuka dengan "Kedengarannya kamu lagi capek dan cemas." Menamai perasaan (affect labeling) membantu meredakannya.
Skor suara vs kata tetap dihitung, tapi angkanya tidak ditampilkan sejak 6 Desember 2026 (terasa seperti vonis, dan
model suara lemah untuk suara Indonesia); dipakai untuk maskot, saran Healing119 (≥ 67), dan statistik. Rem jeda belanja dibuang 5 Desember 2026: hanya muncul bila
pengguna kebetulan menyebut belanja, dan datang sesudah cerita, bukan saat checkout. Pengaman di `voice.py` yang
membuang kalimat AI yang mendorong belanja tetap ada.

### Baterai mental: pola topik x perasaan, dihitung di perangkat (6 Des 2026)

Contoh: "Kamu sadar nggak, 3 dari 4 kali kamu cerita soal temen kos, kamu ngerasa capek. Mungkin energimu sering
kesedot di situ?" Model TIDAK diminta membandingkan cerita lama (model 3B akan mengarang orang dan angka). Pembagiannya:
- Per cerita, qwen memberi 0–2 label `topics`. `reframe.topics()` membuang label yang tidak tertulis di transkrip
  (boleh berakhiran -ku/-mu/-nya), kata waktu, kata ganti, dan kata perasaan, lalu menyamakan bentuk ("temen kosku",
  "teman kosan" -> "temen kos"). Orang yang disebut dicari dulu dengan regex `_ORANG` tanpa model, karena qwen kadang
  memberi kata sifat ("berisik") alih-alih orangnya; tanpa Ollama pun label orang tetap ada. Krisis: tanpa label.
- Browser menyimpan label + perasaan di catatan statistik `keluh-app.momen.v1` (tidak pernah dikirim ke server).
- `KeluhHasil.pola()` menghitung dengan aturan tetap: topik yang sama ≥ 3 kali dalam 14 hari, dan satu perasaan
  muncul di ≥ 60% cerita itu (minimal 2). Kalimatnya template; perasaan lega/senang/bangga jadi "pengisi energimu".
- Tampil di kartu hasil baru hanya bila cerita itu ikut membentuk polanya, di pulau statistik (menggantikan pola jam),
  dan di Pengaturan ("Baterai mental"). Label yang meleset membuat pola tidak muncul, bukan pola yang salah.
- Butuh ≥ 3 cerita, jadi juri yang mencoba sekali tidak melihatnya: video demo perlu riwayat contoh.
- Teks persetujuan menyebut label ini (audio-17).

### Transkripsi: hanya di server

Diputuskan 4 Desember 2026 dari pengukuran di laptop pengembang (CPU, tanpa GPU). Bahan: 4 klip ucapan akting
Bahasa Indonesia, 30 detik, 72 kata (*Indonesian Emotional Speech*, lihat atribusi).

| Mesin | Salah kata (WER) | Waktu untuk 30 detik audio |
|---|---|---|
| faster-whisper `small` int8 di server, 2 thread | 9,7% | 10,3 dtk |
| faster-whisper `base` int8 di server, 2 thread | 30,6% | 3,5 dtk |
| Whisper `base` q8 di browser (WASM, tanpa WebGPU) | 25,0% | ±15 dtk, lebih lama lagi di HP |

- **Diputuskan:** transkripsi hanya di server. Whisper di browser (teks berjalan selagi merekam) dilepas pada
  4 Desember: teksnya tersendat dan sering salah, serta mengharuskan unduhan ±80–100 MB di perangkat pengguna.
- **Obrolan bergiliran (5 Desember):** browser merekam sampai pengguna diam sebentar (1 detik sesudah ucapan pendek, 1,7 detik sesudah cerita; tanpa tombol),
  mengirim ucapan itu ke `/sahut`, lalu berhenti merekam selagi balasan Nuvo diputar, jadi tidak saling potong. Server
  Selagi pengguna masih bicara, potongan sejauh ini dikirim ke `/sahut/cicil` (salinannya tidak ditampilkan; tulisan balasan muncul bersamaan dengan suaranya); pada jeda
  0,35 detik server sudah menyiapkan jawaban, yang baru dipakai lewat `/sahut/pakai` bila diamnya berlanjut. Pendeteksi bicara Silero di server ikut mengakhiri giliran,
  supaya ruangan bising tidak menahannya. Server
  menyalinnya dengan Whisper `large-v3-turbo` di GPU (tanpa GPU: `small` di CPU) dan menyimpan teks + audio giliran cerita di RAM, lalu dijawab
  bebas oleh `gemma3:4b` lokal dengan ingatan 8 giliran. Suara jawaban dibuat ElevenLabs `eleven_v3` dengan penanda rasa, dialirkan lewat `/sahut/suara` dan diputar selagi dibuat (yang
  dikirim hanya teks jawaban); Flash dicoba dan terdengar datar (`ECHO_SAHUT_TTS_MODEL` untuk kembali). Sapaan, izin bercerita, penutup obrolan, dan cadangan bila model mati memakai kalimat baku yang sudah direkam
  (hemat kredit); jawaban lain dibatasi sekitar 12 kata. Rekamannya
  (`frontend/public/suara/`, `backend/scripts/buat_suara.py`). Qwen 3B ditolak untuk jawaban bebas: diuji berdampingan,
  sering mengulang dan salah tangkap. Tombol "Aku udah lega" memanggil `/selesai`: seluruh giliran dianalisis nada
  suaranya, transkripnya masuk `/reframe`, dan ringkasan tampil tanpa pesan suara. Total suara per obrolan dibatasi 6 menit.
  Terukur di laptop (RTX 3050 Ti 4 GB): jawaban teks ±2 dtk sesudah ucapan terkirim, suara v3 mulai berbunyi ±0,9 dtk sesudahnya (alirkan, bukan tunggu utuh). GPU hanya memuat satu
  model, jadi sesudah ringkasan (Qwen) gemma3 dimuat ulang di latar ±10 dtk; balasan pertama sesudah server baru jalan
  atau menganggur 30 menit bisa ±15 dtk. Belum diuji dengan mikrofon asli. Di VPS tanpa GPU belum diukur dan
  kemungkinan terlalu lambat untuk mengobrol.
- **Nav bawah (6 Desember):** ruang curhat punya tiga halaman yang disambung `ruang/nav.js`: Beranda, Curhat (tombol
  tengah bulat yang menonjol; di halaman curhat langsung memulai bicara), dan Statistik (`statistik.html`: kalimat
  keadaan, grafik jumlah cerita 7 hari berwarna menurut beratnya, perasaan tersering, jam cerita, pola topik).
- **Beranda dan baterai mental (6 Desember):** `ruang/beranda.html` (sapaan menurut jam, penyemangat, baterai) menghitung persen baterai di browser dari catatan
  cerita 7 hari terakhir (`keluh-app.momen.v1`): mulai 70, tiap cerita +4, terdengar berat −5/−10, cerita jam
  00.00–04.59 −8, ada rasa lega/senang/bangga +5, rasa menguras −3; bobot cerita hari ini 1 dan turun 0,1 per hari.
  Rincian angkanya sengaja tidak ditampilkan ke pengguna (terlalu teknis); rumusnya hanya di sini. Kalimat "keadaanmu minggu ini" dan satu saran
  sehat dipilih dengan aturan tetap (begadang didahulukan), tanpa model. Kata penyemangat: 40 kalimat tulisan
  sendiri, urutan hari ke-n × 7 mod 40 (berganti tiap hari, sama untuk semua orang). Lewat tengah malam halaman
  mengajak tidur. Perkiraan untuk refleksi, bukan alat ukur kesehatan.
- **Curhat tulisan tanpa suara (6 Desember):** `/text` menandai sesi `tanpa_suara`, jadi tidak ada sapaan maupun
  "Pesan untukmu" ElevenLabs untuk tulisan (orang yang mengetik biasanya sedang tidak bisa bersuara; kredit dihemat
  untuk obrolan suara). Tulisan yang hanya sapaan atau kurang dari 5 kata dibalas Nuvo dengan ajakan cerita (sekali),
  bukan kartu. Persetujuan audio-19.
- **Permintaan di luar curhat (6 Desember):** `app/luar_curhat.py` mengenali permintaan/pertanyaan umum ("bisa bikin
  landing page?", "apa itu inflasi?", "buatin caption") dengan aturan tetap sebelum model dipanggil; `/text` membalas
  satu kalimat ajakan cerita tanpa kartu, jadi tidak memakan waktu GPU/token. Aturannya daftar putih: curhat hanya
  bila ada kata perasaan, "aku/gue/-ku", orang dekat, atau urusan hidup (kerjaan, kuliah, utang…); minta dikerjakan
  atau "cara X" tanpa kata perasaan = di luar curhat. Tanda krisis selalu curhat. Tulisan di bawah 5 kata diminta
  cerita lagi oleh server (sekali, `sudah_diajak`), bukan oleh browser, jadi pertanyaan pendek tidak ikut digabung.
  `/selesai` memakai aturan yang sama untuk seluruh obrolan suara; selama mengobrol, prompt Nuvo menyuruh menolak halus.
- **Whisper di Groq (6 Desember):** tanpa GPU, Whisper lokal terlalu lambat untuk mengobrol (diukur dengan 2 thread:
  `small` 2,5 dtk untuk ucapan 5–10 dtk, `large-v3-turbo` 8,5 dtk). Bila `GROQ_API_KEY` terisi, tiap giliran disalin
  `whisper-large-v3-turbo` di Groq (`transcribe.AwanGroq`): audio dikirim sebagai WAV 16 kHz dari memori, tanpa file.
  Jatah gratis 20 permintaan/menit, jadi dipakai paling banyak 18/menit untuk semua pengguna sekaligus; sisanya,
  balasan 429 (jeda sesuai Retry-After), kunci ditolak (jeda 5 menit), atau batas waktu 8 dtk jatuh ke Whisper lokal.
  Potongan `/sahut/cicil` di tengah bicara hanya diukur diamnya dan tidak disalin, kecuali server mendeteksi jeda,
  supaya satu giliran memakai ±1–3 permintaan. Hanya klip suara yang dikirim ke Groq; transkrip diolah model lokal.
  `ECHO_STT_PROVIDER=lokal` mematikannya. Teks persetujuan audio-18 menyebut Groq.
- **Kartu hasil (5 Desember):** sesudah ngobrol hanya kartu yang tampil; salinan obrolan tidak ditampilkan maupun
  disimpan di riwayat. Di depan hanya tiga hal (yang ditangkap, sisi lain, satu langkah kecil), selebihnya di "Lihat
  selengkapnya", skor tidak dipajang di depan. Teks 17 px, renggang 1,7, rata kiri, baris pendek. Rujukan:
  [WCAG 1.4.8](https://www.w3.org/WAI/WCAG22/Understanding/visual-presentation),
  [NHS: cara menulis](https://service-manual.nhs.uk/content/how-we-write) (kalimat dan paragraf pendek, subjudul),
  [Smashing: merancang untuk pengguna yang tertekan](https://smashingmagazine.com/2026/07/designing-distressed-users-mental-health-apps-ui/)
  (kurangi beban pikiran, tanpa dasbor padat atau efek mencolok). Belum diuji dengan pengguna.
- **Tanpa tombol koreksi:** sesudah merekam, proses langsung jalan sampai hasil. Selagi menunggu diputar sapaan
  pendek, ditambah satu lagi bila balasan belum siap (`frontend/public/suara/`, dibuat sekali; tidak ada panggilan ElevenLabs tambahan per curhat).
- **Model:** `small` bawaan (disarankan di VPS). `large-v3-turbo` sedikit lebih akurat (8,3%; pada audio yang
  sengaja diperburuk 22,2% vs 26,4%) tetapi 2–3 kali lebih lambat dan RAM ±1,9 GB.
- **Batas pengukuran ini:** sampelnya kecil, bersih, dan diakting; bukan curhat spontan. VPS 2 vCPU kemungkinan lebih
  lambat daripada laptop. Ulangi `python -m scripts.bench` di VPS; bila terlalu lambat, turunkan ke `base`
  (`ECHO_WHISPER_MODEL=base`) dengan sadar bahwa salah katanya jauh lebih banyak.

## Teknologi

| Komponen | Teknologi |
|:---|:---|
| Frontend | Next.js 15 (static export), React, Tailwind CSS 4 |
| Ruang curhat (PWA) | HTML + JavaScript tanpa framework, Tailwind 4 terkompilasi |
| Animasi logo | Canvas 2D (splash) |
| Backend | Python, FastAPI |
| Audio processing | FFmpeg, NumPy, SciPy |
| Klasifikasi emosi | Random Forest / MLP |
| Transkripsi utama | Groq `whisper-large-v3-turbo`; cadangan faster-whisper di server |
| LLM lokal | Ollama: Gemma 3 4B (obrolan), Qwen2.5 3B (ringkasan & reframe) |
| Suara | ElevenLabs Eleven v3, suara Jessica; tawa hanya untuk kabar baik atau cerita ringan. `ECHO_TTS_PROVIDER=off` untuk teks saja |
| PWA | Web App Manifest, service worker sendiri |
| Server | Nginx, systemd, Let's Encrypt |
| Pengujian | Pytest, TypeScript |

## Privasi

| Mekanisme | Implementasi |
|:---|:---|
| Pemrosesan audio | Pipa FFmpeg di memori (file sementara hanya cadangan, langsung dihapus) |
| Penyimpanan sesi | RAM, TTL 30 menit |
| Penghapusan data | Endpoint DELETE |
| Cache API | `Cache-Control: no-store` |
| Log akses | Dinonaktifkan |
| Inferensi AI | Analisis nada suara & model emosi di infrastruktur sendiri. Model bahasa: lokal (Ollama) bila `ECHO_CLOUD_KEY` kosong; bila diisi, isi cerita (transkrip & tulisan) dikirim ke layanan AI pihak ketiga agar cepat (fallback lokal bila gagal). Hanya teks balasan dikirim ke ElevenLabs untuk dibacakan |
| Riwayat ruang curhat | `localStorage` perangkat, bisa dihapus dari Pengaturan |
| Permintaan ke pihak lain dari browser | Google Fonts (tanpa data cerita) |

Service worker hanya menyimpan cangkang aplikasi, tidak menyimpan hasil analisis maupun request API.

## Struktur project

```text
KeluhApp/
├── backend/
│   ├── app/          # main.py, sahut.py (obrolan), reframe.py (kartu), luar_curhat.py, safety.py, transcribe.py, ...
│   ├── ml/           # training model emosi (sudah selesai; disimpan sebagai bukti)
│   ├── models/
│   ├── scripts/      # doctor, eval_reframe, bench, buat_suara
│   ├── tests/
│   └── Dockerfile
├── frontend/
│   ├── app/          # landing, /pasang, /tentang (Next.js)
│   ├── components/   # landing/: hero langit, coba, cara kerja, napas
│   ├── Dockerfile    # build statis + Nginx untuk docker compose
│   └── public/
│       ├── ruang/    # ruang curhat: app.js, api.js, hasil.js, baterai.js, nav.js, perekam
│       ├── maskot/   # ekspresi Nuvo
│       ├── nuvo/     # tepian nuvo untuk transisi
│       └── sw.js     # satu service worker untuk seluruh situs
├── deploy/           # nginx, systemd, setup_vps.sh (pasang pertama), update.sh (CD), duckdns.sh
├── docs/
├── docker-compose.yml  # ollama + unduh model + api + web
├── dev.sh
└── dev.ps1
```

## Pengujian

```bash
cd backend && pytest -q                                  # backend
cd frontend && npm run typecheck && npm run build        # frontend
cd backend && python -m scripts.eval_reframe --show      # kualitas reframing (juga: --set heldout, --no-llm)
```

## Latensi (simulasi VPS di laptop)

Diukur 4 Desember 2026 dengan klip 45 detik (sebelum jawaban model dipendekkan dan panggilan kedua dilepas): proses API dibatasi 2 core fisik, Whisper `small` 2 thread, Ollama
`qwen2.5:3b` hanya CPU 2 thread. **Bukan angka VPS**; vCPU VPS kemungkinan lebih lambat.

| Tahap | Waktu |
|---|---|
| Decode ffmpeg | 0,1 dtk |
| Model emosi suara | 0,4–0,5 dtk |
| Whisper `small` | 7–10 dtk |
| Ollama reframe (model sudah dimuat) | 42–52 dtk |
| Suara ElevenLabs | belum diukur |
| Reframe pertama sesudah model dimuat ulang | sampai ±2 menit |

Puncak RAM proses API ±0,8 GB; model Ollama ±2,2 GB.

## Deployment

Target: Hostinger KVM 2 (2 vCPU, RAM 8 GB, tanpa GPU), Ubuntu 24.04, swap 4 GB.

```bash
cd frontend && npm ci && npm run build && cd ..
sudo DOMAIN=domainmu.com EMAIL=emailmu@example.com bash deploy/setup_vps.sh
# sesudahnya isi ELEVENLABS_API_KEY dan ELEVENLABS_VOICE_ID di /opt/echomirror/backend/.env, lalu:
sudo systemctl restart echomirror-api
```

Skrip ini memasang Nginx, FFmpeg, Ollama, environment Python, model Whisper, layanan systemd, dan HTTPS.

### Deploy otomatis (GitHub Actions)

Setelah `setup_vps.sh` sekali, setiap push ke `main` yang lolos tes backend + build frontend dikirim ke VPS oleh
job `deploy` di `.github/workflows/ci.yml`: frontend dibangun di GitHub, kode dikirim lewat `rsync` ke
`~/keluh-rilis/`, lalu `sudo bash deploy/update.sh` menyalin backend (tanpa `.env`/`.venv`), memasang ulang
dependensi hanya bila `requirements.txt` berubah, mengganti `/var/www/echomirror`, me-restart API, dan menunggu
`/api/health`. Konfigurasi Nginx di server (berisi blok SSL certbot) tidak ditimpa.

Secret di GitHub (Settings → Secrets and variables → Actions); selama `VPS_HOST` kosong job ini dilewati:

| Secret | Isi |
|---|---|
| `VPS_HOST` | IP atau host VPS |
| `VPS_USER` | user SSH yang boleh `sudo` tanpa password (atau `root`) |
| `VPS_SSH_KEY` | private key KHUSUS deploy (bukan kunci pribadi laptop) |
| `VPS_KNOWN_HOSTS` | keluaran `ssh-keyscan -H <host>` dari jaringan yang dipercaya |
| `VPS_PORT` | opsional, bila SSH bukan port 22 |
