# Audit E2-C — kebocoran isi kalimat pada eksperimen SER INESCO (fase 1–3)

Status: **audit dan rancangan selesai, belum ada training.** Folder `e2c_77505a7fea` (sidik = konfigurasi split +
SHA-256 `manifest.csv` + SHA-256 `INESCO_sentences.xls`). Semua angka di bawah berasal dari skrip di `kode_audit/` dan
tersimpan di `audit_split.json`, `manifest_split.csv`, `kalimat_dan_kelompok.csv`, `uji_petik_asr.csv`, `teks_mirip.csv`.

## 1. Kondisi awal

- Git: branch `main`, HEAD `3adfc92`, sinkron dengan `origin/main`, working tree bersih sebelum audit.
- E2-A (`e2a_a58f4dcbd1`, verdict BERHASIL) dan artefak E1/E1-A/E1-B/LOSO hanya dibaca.
- Protokol LOSO lama (`loso_209850ca5e`): uji 1 penutur, latih 3 penutur lain dengan **semua** kalimat; E* dari validasi
  dalam per penutur. Tidak ada pemisahan berdasarkan kalimat.
- Tidak ada file proyek, dataset, atau dependensi yang diubah. Excel COM gagal dipakai dan `xlrd` tidak terpasang, jadi
  `INESCO_sentences.xls` dibaca dengan pembaca OLE2/BIFF8 kecil berbasis pustaka standar (`kode_audit/baca_xls.py`,
  hanya membaca; SHA-256 file sama sebelum dan sesudah).

## 2. Audit dataset dan metadata (tahap A)

Sumber primer: `Guideline of File Naming INESCO Dataset.pdf`, `INESCO Dataset/INESCO_sentences.xls` (kolom NO,
SENTENCES (INDONESIAN), TYPE OF EXPRESSION), nama file, folder, dan `manifest.csv`.

| pemeriksaan | hasil |
|---|---|
| file WAV | 2.399; 2.398 valid (`mbaz_h138.wav` rusak di sumber; `fcim_a332.wav` tidak ada di rilis) |
| file → penutur | 100%: folder = prefiks nama file; fcim, fyat di Female; mbaz, mdpa di Male |
| file → nomor kalimat | 100%: semua file cocok pola `<penutur>_<h/a/s><nnn>.wav`, semua nomor ada di xls |
| file → label | 100%: kode emosi di nama file = TYPE OF EXPRESSION di xls untuk 2.398/2.398 file |
| nomor kalimat di xls | 1–600 lengkap, unik, tanpa celah |
| file per (penutur, kalimat) | tepat 1 untuk semua kombinasi yang ada; 598 kalimat dibaca 4 penutur, 2 kalimat (138, 332) 3 penutur |
| duplikat isi audio (SHA-256) | 0 |

**Nomor kalimat terikat sempurna pada label.** Di xls dan PDF: happiness = 1–211 (211 kalimat), anger = 212–401 (190),
sadness = 402–600 (199), masing-masing rentang kontigu. Setiap nomor kalimat hanya punya satu emosi, dan **tidak ada
satu teks pun yang dibacakan dalam lebih dari satu emosi**. Dugaan di tugas terbukti dari metadata.

**Nomor kalimat yang sama = teks yang sama di keempat penutur** (dibuktikan, bukan diasumsikan):

- Uji petik ASR (Whisper `small` lokal, offline, CPU) pada 56 file (12 kalimat acak, 4 per kelas, × 4 penutur, plus
  kalimat kembar 228/368): transkrip ASR paling mirip dengan teks kalimatnya sendiri dari 600 teks di **56/56** file,
  median rasio kemiripan 1,00 (`uji_petik_asr.csv`).
- Durasi bersuara kalimat yang sama antarpenutur berkorelasi r = 0,82–0,95 (kontrol urutan diacak: −0,06); di dalam
  satu kelas pun tetap 0,83–0,92. Durasi rata-rata per kalimat vs jumlah huruf teks: r = 0,94–0,96.

**Anomali teks:**

- 1 teks identik dengan dua nomor: 228 dan 368, "angkat telepon itu" (keduanya anger).
- 11 pasangan teks mirip (rasio difflib ≥ 0,8), misalnya 467 "jangan pergi" vs 531 "jangan pergi pa"; 2 di antaranya lintas
  emosi (164 vs 377, 213 vs 408). Semua digabung ke satu kelompok kalimat agar tidak terpecah ke latih dan test.

**Isi kalimat berbeda sistematis antarkelas:**

| kelas | kalimat | kata (median) | huruf (median) | durasi bersuara (median) | kata tersering |
|---|---|---|---|---|---|
| anger | 190 | 4 | 24 | 1,9 dtk | "jangan" (80 kalimat), "dilarang" |
| happiness | 211 | 5 | 32 | 2,7 dtk | "tolong", "ayo", "silahkan", "mari" |
| sadness | 199 | 5 | 35 | 3,3 dtk | "jangan" (67), "kami", "aku" |

## 3. Risiko kebocoran pada protokol sebelumnya

Pada LOSO, untuk **setiap** penutur test, **100%** file test berisi kalimat yang juga dibacakan (dengan label yang sama)
oleh penutur latih. Model bisa saja mengenali pola fonetik kalimat tertentu → label, bukan ekspresi emosinya.
Risiko ini **nyata secara desain**; besarnya belum diketahui dan harus diukur. Risiko yang sama berlaku untuk E1, E1-A,
E1-B, dan E2-A karena semuanya memakai LOSO yang sama.

## 4. Apakah split bebas kalimat bisa dibuat secara valid?

**Ya, sebagian.** Karena tiap kelas punya 190–211 kalimat berbeda, kalimat bisa dibagi ke 5 lipatan dengan ketiga kelas
ada di setiap lipatan. Jadi pemisahan kalimat **tidak** menghilangkan kelas dari test (kekhawatiran di tugas bila label
dan kalimat terikat sempurna).

Yang **tidak bisa** dihapus oleh split apa pun di INESCO: karena tidak ada kalimat yang dibacakan dalam dua emosi,
**isi kalimat dan emosi tetap tercampur di tingkat kelas**. Buktinya, baseline teks saja (dihitung saat audit, pada lipatan
kalimat yang sama, kalimat test tidak pernah dilihat):

| baseline (tanpa audio) | BA kalimat belum pernah dilihat |
|---|---|
| TF-IDF n-gram huruf 2–5 + regresi logistik | **0,633** (recall angry 0,68, happy 0,68, sad 0,54) |
| TF-IDF kata 1–2 + regresi logistik | 0,541 |
| jumlah huruf saja | 0,434 |
| acak | 0,333 |

N-gram huruf adalah pendekatan kasar isi fonetik. Artinya, sebagian sinyal kelas bisa diperoleh dari **isi bunyi kalimat**
tanpa ekspresi emosi apa pun, bahkan untuk kalimat baru. Split bebas kalimat menghapus **hafalan kalimat tertentu**, tetapi
tidak menghapus **perbedaan gaya isi antar kelas** (anger pendek dan berisi larangan, happiness berisi ajakan, dst.).
Pertanyaan "apakah model benar-benar mengenali emosi dari suara, terlepas dari isi" **tidak bisa dijawab tuntas dengan
INESCO**; yang bisa dijawab: (a) seberapa besar performa LOSO berasal dari hafalan kalimat, dan (b) berapa performa pada
kalimat yang belum pernah didengar.

Durasi saja (regresi logistik log-durasi): BA 0,50 di semua protokol (LOSO, acak, A, B), jadi durasi bukan penjelasan utama.

## 5. Kelompok dan lipatan (tahap B)

- **Kelompok kalimat** = komponen terhubung dari: teks identik setelah normalisasi **atau** rasio difflib ≥ 0,8. Hasil:
  589 komponen (9 berisi > 1 kalimat, 2 bercampur label).
- **5 lipatan kalimat**: komponen diacak (seed 20261202) lalu dibagi rakus agar jumlah kalimat per kelas seimbang:
  38 angry / 42–43 happy / 39–40 sad kalimat per lipatan (± 480 file). Durasi median per kelas mirip di semua lipatan
  (angry 1,71–2,00; happy 2,58–2,76; sad 3,12–3,46 dtk).
- **Lipatan acak per file** (kontrol diagnostik): 5 lipatan, seed 20261203, distratifikasi label × penutur; 99,8% file test
  berisi kalimat yang ada di latih.
- Semua audio satu kalimat (keempat penutur) selalu berada di lipatan kalimat yang sama.

Pemeriksaan otomatis (`audit_split.json` → `pemeriksaan`), **semua lulus**:

| pemeriksaan | hasil |
|---|---|
| label nama file = label xls; satu label per kalimat | ✔ |
| satu lipatan per kalimat dan per komponen; 228/368 satu lipatan | ✔ |
| file unik; satu file per (penutur, kalimat) | ✔ |
| desain B: tidak ada kalimat, komponen, file, atau penutur test di latih (20 sel) | ✔ |
| desain A: tidak ada komponen test di latih | ✔ |
| lipatan acak: tidak ada file test di latih | ✔ |
| minimal file per kelas di setiap sel test dan latih | 37 (syarat ≥ 20) |
| reproduksi: split dibangun ulang dari seed → sidik isi sama | ✔ `7ed66e1ff60adcec` (2 kali jalan) |

## 6. Rancangan eksperimen (tahap B–C, BELUM dijalankan)

**Pilihan utama: desain B (bebas penutur + bebas kalimat)**, karena menjawab pertanyaan yang sama dengan LOSO (penutur
baru) ditambah kalimat baru. Desain A (bebas kalimat, penutur ikut dilatih) memasukkan keuntungan "mengenal penutur" dan
tidak sebanding dengan LOSO; dipakai hanya sebagai kontrol.

**Ide kunci: satu model, dua jenis test.** Untuk penutur test *s* dan lipatan *g*, model M(*s*, *g*) dilatih pada 3 penutur
lain × kalimat di luar lipatan *g* (± 1.440 file). Model yang **sama** lalu dinilai pada penutur *s*:
- **kalimat_baru**: kalimat di lipatan *g* (tidak pernah ada di latih) → hasil utama;
- **kalimat_terlihat**: kalimat di 4 lipatan lain (dibacakan penutur lain di latih, seperti LOSO).

Ukuran latih, penutur, epoch, dan bobot identik; yang berbeda hanya apakah kalimatnya pernah didengar. Gabungan 5 model,
setiap file penutur *s* dinilai tepat 1 kali sebagai kalimat_baru dan 4 kali sebagai kalimat_terlihat. Selisih
**Δ hafalan = BA(kalimat_terlihat) − BA(kalimat_baru)** mengukur langsung seberapa besar kebocoran isi kalimat.

Matriks 2 × 2 (kontrol tambahan, semua di folder yang sama):

| | kalimat terlihat | kalimat baru |
|---|---|---|
| **penutur terlihat** | lipatan acak per file (5 model) | desain A: 4 penutur × kalimat di luar *g* (5 model) |
| **penutur baru** | desain B, kalimat_terlihat | **desain B, kalimat_baru (utama)** |

Baris atas memakai ± 1.918 file latih, baris bawah ± 1.440: perbandingan antarbaris tidak setara ukuran dan hanya
dilaporkan sebagai indikasi. Perbandingan dalam baris bawah setara sepenuhnya.

**Training** (tidak diubah): fungsi `latih`, `prediksi`, `statistik_normalisasi`, `SERKecil`, preprocessing, cache
`cache_logmel64.npz`, dan hiperparameter dari notebook, tanpa perubahan. Statistik normalisasi dan bobot kelas hanya
dari indeks latih. **Jumlah epoch tetap 20**, ditetapkan sekarang dari median E* LOSO/E1-B (12–25, median 20–21),
sebelum ada hasil E2-C; tidak ada validasi dalam, early stopping, atau pemilihan dari test. Untuk pencatatan saja
(tidak memilih apa pun), prediksi juga disimpan di epoch 10 agar terlihat apakah Δ hafalan membesar seiring training.

**Lengan sekunder E2-A di model B**: `snapshot_bn` (BN dihitung ulang di data latih) dan `adabn_penutur` (BN dari seluruh
audio penutur *s*, tanpa label), dinilai pada kalimat_baru. Ini menjawab apakah kenaikan AdaBN di E2-A bertahan tanpa
kebocoran kalimat.

**Kontrol dan metrik**: kontrol durasi per sel (seperti LOSO), baseline teks-saja (sudah dihitung: 0,633), distribusi
kelas per split (di atas). Metrik: BA, macro-F1, AUC makro, confusion matrix, recall dan porsi prediksi per kelas,
jumlah TIDAK LAYAK / runtuh (aturan `nilai_kelayakan` yang sama). Seed training: 42, 7, 2027 (sama dengan LOSO).

**Analisis yang ditetapkan sebelum run** (ambang tidak diubah setelah melihat hasil):

1. Hasil utama: BA kalimat_baru desain B, per penutur dan rata antarpenutur, 3 seed.
2. Δ hafalan per (seed, penutur), 12 pasang. Tafsiran: |Δ| < 0,02 = tidak ada bukti hafalan berarti; 0,02–0,05 = kecil;
   ≥ 0,05 **dan** bertanda sama di ≥ 10/12 pasang = hafalan berarti.
3. Pemakaian isi: pada kalimat_baru, apakah prediksi CNN lebih sering sama dengan prediksi model teks-saja daripada yang
   diharapkan dari label saja (uji permutasi di dalam tiap kelas benar, 10.000 permutasi). Kesesuaian berlebih = indikasi
   CNN memakai isi kalimat.
4. E2-A: Δ AdaBN = BA(adabn_penutur) − BA(snapshot_bn) pada kalimat_baru, dibanding Δ di E2-A (+0,12). Dianggap bertahan
   bila ≥ +0,03 rata antarpenutur dan fcim serta mbaz sama-sama naik.
5. Angka LOSO lama dilaporkan berdampingan, **bukan** dibandingkan langsung (ukuran latih dan pemilihan epoch berbeda).

**Aturan berhenti**: pemeriksaan validitas diulang di awal run dari `manifest_split.csv`; bila ada yang gagal, berhenti
tanpa training. Setiap sel dicek tidak ada indeks test di indeks latih sebelum training.

## 7. Implementasi dan biaya (usulan)

- Tempat: bagian baru 13h (run) dan 13i (ringkasan) di `ser_training_inesco.ipynb`, flag `E2C_*` dikecualikan dari
  sidik LOSO (folder LOSO tetap `loso_209850ca5e`), mengikuti pola E1-B/E2-A. Bukan notebook baru.
- Keluaran ke folder ini: `konfigurasi.json` (diperbarui dengan sidik kode), `provenans.json`, `hasil.csv`,
  `prob_<desain>_<seed>_<penutur|lipatan>.npz`, `ringkasan.json`, confusion matrix, grafik, `LAPORAN_E2C.md`.
- Perkiraan CPU (dari waktu E2-A: ± 3,5 ms per file-epoch): per seed 20 model B (± 1,7 mnt) + 5 model A + 5 model acak
  (± 2,3 mnt) + evaluasi ≈ 75–85 mnt. **3 seed ≈ 4 jam.** Bisa bertahap: seed 42 dulu (± 1,3 jam), lalu 7 dan 2027.
  Lanjut otomatis bila terputus (sel yang selesai dilewati).

## 8. Keterbatasan yang sudah pasti

- Isi kalimat dan emosi tercampur di tingkat kelas; hasil desain B adalah **batas atas** kemampuan mengenali emosi dari
  ekspresi saja, bukan ukuran murni.
- 4 penutur, ucapan akting, 3 kelas: generalisasi ke curhatan spontan EchoMirror tidak bisa disimpulkan dari INESCO.
- Data latih desain B 20% lebih sedikit dari LOSO; penurunan karena ukuran data diukur terpisah dari kebocoran (lewat
  perbandingan kalimat_terlihat vs kalimat_baru pada model yang sama).
- Epoch tetap 20 tidak dioptimalkan per sel; berlaku sama untuk semua lengan.

## 9. Alternatif yang lebih tepat untuk pertanyaan "emosi dari suara, lepas dari isi"

Dataset dengan **kalimat yang sama dibacakan dalam beberapa emosi** (desain teks tetap), misalnya CREMA-D (12 kalimat ×
6 emosi) atau RAVDESS (2 kalimat × 8 emosi), yang sudah ada di `backend/data/`; atau perekaman Bahasa Indonesia dengan
kalimat netral yang sama dibacakan dalam ketiga emosi. Pada desain itu, isi kalimat tidak bisa memberi petunjuk label.
