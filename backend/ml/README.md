# Training Model Emosi Suara

Model dilatih sendiri dari dataset publik, lalu disimpan ke `backend/models/emotion.joblib`.
Tanpa file ini, API tetap jalan memakai heuristik prosodi (ditandai `source: "heuristic"`).

## 1. Unduh dataset

| Dataset | Isi | Lisensi | Sumber |
|---|---|---|---|
| RAVDESS (Audio_Speech_Actors_01-24) | 24 aktor, 1.440 klip, 8 emosi | CC BY-NC-SA 4.0 | zenodo.org/record/1188976 |
| TESS | 2 pembicara, 2.800 klip, 7 emosi | CC BY-NC-ND 4.0 | doi.org/10.5683/SP2/E8H2MF |
| CREMA-D (opsional, sangat disarankan) | 91 aktor, 7.442 klip, 6 emosi | ODbL | github.com/CheyneyComputerScience/CREMA-D |

Taruh di `backend/data/` (folder ini di-`.gitignore`, jangan di-commit):

```
backend/data/ravdess/Actor_01/03-01-01-01-01-01-01.wav ...
backend/data/tess/OAF_angry/OAF_back_angry.wav ...
backend/data/crema/AudioWAV/1001_DFA_ANG_XX.wav ...
```

Sitasi lengkap ada di bagian "Atribusi dataset" pada README utama. Wajib dicantumkan juga di
slide/video jika menampilkan hasil model.

## 2. Latih

```bash
cd backend
python -m ml.train_emotion --ravdess data/ravdess --tess data/tess --augment
# + CREMA-D:  --crema data/crema
```

Skrip akan:
1. Decode semua file lewat ffmpeg → 16 kHz mono (persis sama dengan jalur produksi).
2. Ekstrak 100 fitur (MFCC 20 + delta, energi, ZCR, spektral, pitch/F0, jitter) — `app/features.py`.
3. `--augment`: tambah 2 versi per klip (noise SNR 15–30 dB, gain rendah) agar tahan mikrofon HP/laptop.
4. Bandingkan Random Forest vs MLP dengan **StratifiedGroupKFold per pembicara**
   (aktor di data uji tidak pernah dilihat saat training; augmentasi tidak pernah masuk data uji).
5. Pilih model dengan macro-F1 terbaik, latih ulang di semua data, simpan
   `models/emotion.joblib` + `models/emotion.metrics.json` (akurasi, F1 per kelas, confusion matrix).

Uji cepat: tambahkan `--limit 300`.

## 2b. Data Bahasa Indonesia (uji lintas bahasa)

| Dataset | Isi | Lisensi | Taruh di |
|---|---|---|---|
| IndoWaveSentiment (Mendeley `j9ytfdzy27`) | 10 aktor, 300 WAV, 5 emosi (*disappointed* → *sad*) | CC BY 4.0 | `data/indowave/*.wav` |
| Indonesian Emotional Speech (Mendeley `d65tc8fwcg`), **hanya `Actor.zip`** | 2 aktor, 840 WAV, 7 emosi, 2,7–73 dtk | CC BY 4.0 | `data/indo_actor/` (isi zip) |

Subset Counseling dan University Student hanya dirilis sebagai MFCC-13, bukan audio, jadi tidak dipakai
(fitur EchoMirror harus dihitung dari audio dengan fungsi yang sama seperti saat serving).

```bash
# a) uji lintas bahasa murni: model final dilatih bahasa Inggris saja, data Indonesia hanya untuk diuji
python -m ml.train_emotion --ravdess data/ravdess --crema data/crema \
    --indowave data/indowave --indo-actor data/indo_actor --augment --test-indo
# b) gabungan: data Indonesia ikut dilatih, CV per pembicara seperti biasa
python -m ml.train_emotion --ravdess data/ravdess --crema data/crema \
    --indowave data/indowave --indo-actor data/indo_actor --augment
```

Keduanya menyimpan `cross_lingual_id` di metrics dan ditampilkan di halaman `/tentang/`:
- `en_only`: model berarsitektur sama dilatih data Inggris saja, diuji pada seluruh data Indonesia.
- `combined`: (mode b) skor CV per pembicara, dihitung hanya pada baris Indonesia.
- `chance`: akurasi tebak acak (1 / jumlah emosi) sebagai pembanding.

Klip lebih dari 2 × `ECHO_SEGMENT_SECONDS` (rekaman aktor Indonesia sampai 73 dtk) dipotong per jendela
3 dtk seperti saat serving, maksimal 6 potongan per file. Karena itu angka `n_test` dihitung per potongan.
Catatan: aktor Indonesia hanya 2 orang dan rekamannya sudah di-*noise reduction* dengan mikrofon lavalier,
jadi angka pada subset ini ber-varians tinggi. Sampaikan apa adanya di presentasi.

## 3. Catatan jujur untuk presentasi juri

- RAVDESS/TESS/CREMA-D berisi **ucapan akting berbahasa Inggris**. Curhatan spontan berbahasa
  Indonesia berbeda distribusinya, jadi skor lebih tepat dibaca sebagai *indikator ketegangan vokal*
  (arousal), bukan diagnosis emosi. Itulah sebabnya UI menampilkan "tekanan vokal" + emosi dominan,
  bukan label klinis.
- Anggapan bahwa fitur pitch/energi/MFCC "tidak bergantung bahasa" **tidak didukung data kita**.
  Hasil run 30 Nov 2026 (MLP, RAVDESS + CREMA-D + IndoWave + aktor Indonesia, CV per pembicara):
  | Pengukuran | Akurasi | Macro-F1 |
  |---|---|---|
  | Semua pembicara, 7 emosi (tebak acak 14%) | 43,3% | 42,1% |
  | Pembicara Indonesia, model dilatih bahasa Inggris saja | 16,6% | 15,3% |
  | Pembicara Indonesia, data Indonesia ikut dilatih | 24,5% | 24,8% |
  | Tegang (marah/takut/jijik/sedih) vs tenang, dari confusion matrix | 68,3% (mayoritas 64,2%) | rata-rata recall 65,1% |
  Artinya: tanpa data Indonesia, model hampir setara tebak acak pada suara Indonesia; menambah data
  Indonesia membantu tapi masih lemah (hanya 12 pembicara, 2 di antaranya menyumbang 840 dari 1.140 file).
  Sampaikan ini apa adanya: skor suara adalah sinyal pelengkap, sedangkan isi kata-kata (LLM) yang utama.
- Ide pengembangan: rekam 50–100 klip sukarelawan Indonesia (dengan izin) untuk validasi.
