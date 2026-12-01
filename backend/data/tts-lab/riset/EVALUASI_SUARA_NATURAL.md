# Evaluasi: voice AI yang lebih natural (branch `eksperimen/suara-natural`, 1 Des 2026)

Baseline yang dipertahankan: **versi D** (disetujui pengguna). Tidak ada model, referensi suara, dataset, atau
fitur yang dihapus. Semua perubahan bersifat **opsional** lewat `.env`; tanpa pengaturan apa pun aplikasi
berjalan persis seperti sebelumnya. Tidak ada model baru yang diunduh.

Perangkat uji: laptop RTX 3050 Ti 4 GB, Whisper di CPU (int8, 6 thread), F5-TTS di GPU.

---

## 1. Analisis masalah dari kode

| # | Bagian | Temuan (dari kode aktual) | Dampak |
|---|---|---|---|
| 1 | STT `transcribe.py` | Whisper `small`, beam 2, VAD Silero ambang bawaan 0,5, prompt gaya gaul tanpa contoh filler | Ucapan pelan berisiko terpotong VAD; Whisper "merapikan" filler ("eee", "hmm") |
| 2 | STT data | `data/stt/` hanya berisi naskah, **tanpa rekaman**. Akurasi STT pada pengguna belum pernah diukur | Tidak bisa mengklaim akurasi pada manusia |
| 3 | Emosi `emotion.py` → `voice.py` | Probabilitas 7 emosi dari suara hanya dipakai untuk skor stres. **Penyusun "Pesan untukmu" tidak membacanya sama sekali**; pesan hanya membaca teks | Nada balasan tidak memperhitungkan suara pengguna |
| 4 | Emosi, model suara | 43% (7 kelas) secara umum, **24,5% pada pembicara Indonesia baru** (acak 14,3%) | Suara tidak bisa dijadikan penentu emosi |
| 5 | Penyusun pesan | Hanya 3 jenis cerita (berat / kabar baik / biasa); marah dan cemas diperlakukan sama dengan sedih | Kemarahan dijawab suara lirih-sedih |
| 6 | TTS produksi `/speak` | Sejak optimasi cache, **setiap kalimat dibacakan sebagai panggilan F5 terpisah** (`gabung=False`). Versi D asli (demo) menggabungkan kalimat bersuara sama | Tiap kalimat mulai dari nol; lebih lambat (lebih banyak panggilan) |
| 7 | TTS jeda | Jeda tetap per emosi setelah setiap potongan, tidak peduli apakah emosi berganti | Batas emosi dan lanjutan terdengar sama |
| 8 | TTS seruan | Referensi `senang` (f_48 + f_14) adalah senang yang kalem; "Wah" diucapkan hampir datar | "Wah, selamat!" kurang hidup |
| 9 | TTS kendali | F5 tidak punya kendali penekanan kata/kontur nada. Tuas yang ada: pilihan referensi, tanda baca, speed, pengelompokan | Penekanan kata tidak bisa dijanjikan |

## 2. File yang diubah / ditambah

| File | Perubahan |
|---|---|
| `backend/app/transcribe.py`, `config.py` | `PROMPT_LISAN` (mempertahankan filler) + `ECHO_WHISPER_PROMPT`, `ECHO_WHISPER_VAD_THRESHOLD`. **Bawaan tidak berubah** |
| `backend/app/affect.py` (baru) | Perkiraan emosi pengguna (sedih/senang/marah/cemas/netral) dari kata (0,7) + suara (0,3) + sinyal reframe. `pasti` hanya bila kata-kata pengguna sendiri mendukung label |
| `backend/app/voice.py` | `BINGKAI_AFEK` (pembuka/penutup khusus marah & cemas), `susun(..., afek)`, `tts_speak_ekspresif`. Tanpa afek = persis D |
| `backend/app/main.py` | `ECHO_VOICE_MODE=ekspresif` → afek + satu panggilan ke pengendali ekspresi; `afek` ikut di respons `/voice` |
| `tts/ekspresi.py` (baru) | Pengendali ekspresi: pengelompokan kalimat sejalan, jeda kontekstual, gaya "seru" untuk seruan senang, tempo −5% saat pengguna cemas |
| `tts/engine.py` | Tambahan saja: `EMOSI["seru"]`, `bacakan_segmen()`. Tag & fungsi D tidak berubah |
| `tts/server.py` | Endpoint baru `/speak_ekspresif`. `/speak` (D) tidak berubah |
| `tts/suara/seru.wav/.txt` (baru) | Referensi seruan dari f_35 + f_45 happiness (CC BY 4.0), dibuat `riset/skrip/buat_ref_seru.py` |
| `backend/scripts/stt_bench.py`, `affect_eval.py` (baru) | Uji STT & emosi yang bisa diulang |
| `riset/skrip/buat_audio_stt.py`, `banding_ekspresi.py` (baru) | Audio uji STT; perbandingan suara D / P / E |
| `backend/tests/test_affect.py` (baru), `test_voice.py`, `test_api.py` | 78 tes lulus |

## 3. Hasil pengujian

### 3.1 STT (sampel yang sama untuk semua setelan)

Sintetis: 4 naskah dibacakan F5 (pemeriksa Whisper dimatikan agar tidak bias), tiap naskah 3 varian. WER = word
error rate. **Suara sintetis: angka untuk membandingkan setelan, bukan klaim akurasi pada pengguna.**

| Setelan | normal | pelan (−20 dB + derau) | cepat (1,2×) | rata-rata | filler tertangkap (dari 2) | RTF |
|---|---|---|---|---|---|---|
| C0 sekarang (small, beam 2, VAD 0,5, gaul) | 2,2% | 9,4% | 31,1% | 14,2% | 0,3 | 0,17–0,22 |
| C1 beam 5 | 3,2% | 9,9% | 32,2% | 15,1% | 0,3 | 0,23 |
| C2 beam 5 + VAD 0,3 | 3,2% | 7,6% | 32,2% | 14,3% | 1,0 | 0,24 |
| C3 beam 5 + VAD 0,3 + prompt lisan | 3,3% | 7,7% | 30,7% | 13,9% | 1,7 | 0,25 |
| C4 base + beam 5 + VAD 0,3 + lisan | 7,0% | 18,7% | 67,5% | 31,0% | 2,0 | 0,19 |
| **C5 beam 2 + VAD 0,3 + prompt lisan** | 2,2% | 8,7% | 32,8% | 14,6% | 1,3 | 0,21 |

Rekaman manusia (aktris f, 10 sedih + 10 netral) dikecilkan −24 dB, dibanding transkrip volume normal:
semua setelan `small` 3–6% selisih, 1–2 kata hilang total dari 20 klip; `base` 20–26%.

Kesimpulan jujur: **tidak ada setelan `small` yang jelas lebih akurat secara keseluruhan** (14,2% vs 13,9–14,6%
masih dalam batas kebetulan untuk 16 sampel). Yang terbukti: VAD 0,3 mengurangi kesalahan ucapan pelan
(9,4% → 7,6–8,7%); prompt lisan mempertahankan filler (0,3 → 1,3–1,7 dari 2); beam 5 tidak membantu tetapi ±40%
lebih lambat; `base` jauh lebih buruk. Ucapan cepat/tersambung (~31%) tidak teratasi oleh setelan apa pun.
Catatan: versi pertama `PROMPT_LISAN` sempat berbagi frasa dengan naskah uji; hasil itu dibuang dan diuji ulang.

### 3.2 Pemahaman emosi (120 klip aktor, 5 kelas, acak 20%)

| Sumber | Akurasi | macro-F1 |
|---|---|---|
| Kata saja (kamus, dibuat sebelum melihat data uji) | 34,2% | 0,29 |
| Suara saja | 86,7% ⚠️ | 0,87 ⚠️ |
| Gabungan | 48,3% ⚠️ | 0,49 ⚠️ |

⚠️ **Bocor**: model suara dilatih dengan rekaman aktor yang sama, jadi angka suara & gabungan terlalu optimis.
Angka jujur model suara pada pembicara baru: 24,5% (7 kelas). Kamus kata: menemukan penanda di 26/120 klip, dan
bila menemukan, tepat 65% (cemas 6/6, senang 6/8, sedih 5/12, marah tidak pernah terdeteksi: ucapan marah
aktor jarang memakai kata "marah/kesel"). Karena itu `pasti` mensyaratkan kata-kata pengguna mendukung label, dan
bingkai pesan khusus hanya dipakai saat `pasti`. Konsekuensi: bingkai marah/cemas akan jarang aktif.

### 3.3 Suara: D vs P vs E (teks sama, `contoh/banding/E/<kasus>_<D|P|E>.wav`)

D = baseline disetujui (kalimat bersuara sama digabung), P = jalur produksi saat ini (tiap kalimat terpisah),
E = pengendali ekspresi. Patokan manusia: 24 rekaman multi-kalimat aktris f → jeda rata 0,34 dtk, lompatan nada
melintasi jeda rata +0,68 st (sd 2,27), rentang nada 6,2 st.

| Kasus | cocok Whisper D/P/E | panggilan F5 D/P/E | detik membuat D/P/E | rentang nada D/P/E (st) |
|---|---|---|---|---|
| 1 panjang (sedih) | 1,00 / 1,00 / 1,00 | 3 / 5 / 4 | 21 / 30 / 25 | 5,7 / 5,3 / 5,7 |
| 2 pendek | 1,00 / 1,00 / 1,00 | 1 / 1 / 1 | 11 / 11 / 11 | 1,4 / 1,4 / 1,4 |
| 3 santai | 1,00 / 1,00 / 1,00 | 1 / 4 / 1 | 8 / 37 / 8 | 4,9 / 6,0 / 6,4 |
| 4 sedih | 0,98 / 1,00 / 1,00 | 3 / 4 / 3 | 21 / 27 / 20 | 6,4 / 6,8 / 6,4 |
| 5 senang ("Wah, selamat!") | 1,00 / 1,00 / 0,96 | 3 / 5 / 3 | 45 / 36 / 47 | 8,9 / 7,3 / 9,4 |
| 6 interjeksi (Wah/Oh/Hmm/Iya) | 1,00 / 1,00 / 0,96 | 3 / 5 / 3 | 18 / 32 / 26 | 8,3 / 5,5 / 12,1 |
| 7 ganti emosi | 0,94 / 0,90 / 0,94 | 4 / 4 / 4 | 40 / 41 / 41 | 6,1 / 6,1 / 11,0 |

Seruan saja (3 kalimat × 3 seed): pada 30% awal ucapan ("Wah"), rentang nada **senang 1,4 st vs seru 5,0 st**,
puncak nada +5 st lebih tinggi; kejelasan Whisper 1,00 vs 0,94; suara mulai 0,48 vs 0,29 dtk.

GPU: puncak memori F5 ±780–800 MB untuk semua cara (tidak berubah). CPU: ±2× waktu dinding (pemeriksa Whisper).

Yang terbukti:
- **P (produksi saat ini) paling lambat** saat banyak kalimat (kasus 3: 37 dtk vs 8 dtk) karena tiap kalimat satu
  panggilan F5 + satu pemeriksaan Whisper. E & D setara cepatnya.
- **Seruan di E jelas lebih hidup secara terukur** (rentang nada "Wah" 3,5× lebih lebar), dengan ongkos kejelasan
  kecil (0,96 vs 1,00 pada 2 dari 7 kasus).
- Rentang nada E pada kasus seruan (11–12 st) **melebihi rata-rata manusia (6,2 st)**: bisa terdengar hidup, bisa
  juga berlebihan. Ini harus didengar.

Yang TIDAK terbukti:
- **Kesinambungan antarkalimat**: hipotesis "kalimat terpisah = nada di-reset" tidak didukung metrik. Sebaran
  lompatan nada melintasi jeda paling mirip manusia justru di P (sd 2,1–3,1 vs manusia 2,3), sedangkan D & E
  4–6. Metrik ini kasar (jeda di dalam satu panggilan F5 ikut terhitung), jadi tidak bisa dipakai untuk
  mengklaim mana yang lebih natural. Penilaian kesinambungan & "tidak seperti presenter" **harus lewat telinga**.
- Naturalitas secara umum tidak bisa dibuktikan dengan angka di atas. Bahan dengar disediakan.

## 4. Cara menjalankan

```powershell
# Baseline D (bawaan) — tidak perlu apa-apa: .\dev.ps1

# Eksperimen E: tambahkan ke backend\.env lalu jalankan ulang .\dev.ps1
ECHO_VOICE_MODE=ekspresif
# STT opsional (C5: filler tetap tertulis, ucapan pelan sedikit lebih baik, kecepatan sama)
ECHO_WHISPER_PROMPT=lisan
ECHO_WHISPER_VAD_THRESHOLD=0.3

# Ulangi pengujian
cd backend
python -m scripts.stt_bench            # STT (butuh data/stt/sintetis: lihat riset/skrip/buat_audio_stt.py)
python -m scripts.affect_eval --n 12   # emosi
cd data\tts-lab
.venv\Scripts\python.exe riset\skrip\banding_ekspresi.py          # suara D / P / E
.venv\Scripts\python.exe riset\skrip\banding_ekspresi.py seruan   # seruan saja
```

## 5. Cara mengembalikan bila eksperimen gagal

- Paling cepat: hapus/ubah `ECHO_VOICE_MODE`, `ECHO_WHISPER_PROMPT`, `ECHO_WHISPER_VAD_THRESHOLD` di `backend\.env`
  (atau set `ECHO_VOICE_MODE=d`), lalu jalankan ulang `.\dev.ps1`. Kode D tidak tersentuh.
- Seluruh eksperimen: `git switch main` (semua ada di branch `eksperimen/suara-natural`, belum digabung).

## 6. Langkah lanjutan yang disarankan (butuh keputusan)

1. **Dengar dulu** `contoh/banding/E/` (urutan: 5_senang, 6_interjeksi, 7_ganti_emosi, lalu 3_santai): putuskan
   apakah E lebih natural atau malah berlebihan.
2. **Rekam 3 naskah di `backend/data/stt/`** dengan suaramu sendiri (±2 menit) → `python -m scripts.stt_compare`
   memberi WER pada manusia sungguhan. Tanpa itu, klaim akurasi STT tidak bisa dibuat.
3. Bila STT perlu naik kelas: `faster-whisper large-v3-turbo` (MIT, ±1,6 GB unduhan, di CPU ±3–4× lebih lambat
   dari `small`). **Belum diunduh**, butuh persetujuan.
4. Penekanan kata & kontur nada di dalam kalimat tidak bisa dikendalikan di F5; butuh model TTS lain yang
   mendukung kendali prosodi (lisensi & VRAM harus dicek dulu).
