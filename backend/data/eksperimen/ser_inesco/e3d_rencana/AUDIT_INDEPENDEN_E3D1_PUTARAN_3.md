# Audit independen E3-D1, putaran 3 (commit `b654e01`)

| | |
|---|---|
| objek | `b654e0141eda432df127e136887316fc634e7bf7`, working tree bersih |
| dibaca | `AUDIT_INDEPENDEN_E3D1_PUTARAN_2.md`, `PERBAIKAN_INTEGRITAS_INPUT_E3D1.md`, `PERBAIKAN_GERBANG_E3D1.md`, `e3d1.py`, `protokol_e3d1.json`, `run/praujian_U_v3/praujian_e3d1.json`, `uji_integritas_input/hasil_uji_integritas_input.json` |
| diuji sendiri | SHA dihitung ulang, 46 mutasi gerbang pada salinan di luar repo, uji "byte terverifikasi = byte dipakai" dengan disk dirusak setelah gerbang, 7 proses nyata (`-O`, `-OO`, `PYTHONOPTIMIZE`, G1, G2) |
| tidak dilakukan | mengubah berkas repo, commit/push, mengunci protokol, memuat model asli (`emotion.joblib` hanya di-hash; `joblib` diganti stub pencatat byte), inferensi, training, menyentuh TTS/folder E |

Harness audit tidak bergantung pada skrip uji implementer. Lokasinya di scratchpad sesi:
`audit_e3d1/audit_putaran3.py` dan `audit_e3d1/g4_hilang.py`.

Catatan kejujuran: run pertama harness memuat `e3d1.py` lewat `importlib`, dan Python menulis
`e3d_rencana/__pycache__/e3d1.cpython-312.pyc` (gitignored). Berkas itu dan foldernya langsung dihapus. Keduanya
dibuat oleh run audit ini, bukan bagian repo. Run berikutnya memakai `sys.dont_write_bytecode`. Setelahnya
`git status --short --ignored` di folder ini kosong, dan isi `run/` tidak berubah.

## Kesimpulan akhir: **BELUM LAYAK DIKUNCI**

Perbaikan W1 benar dan terverifikasi independen:
- model, manifest, dan fitur_cache dipatok SHA;
- format SHA diperiksa;
- berkas yang hilang atau berubah ditolak;
- model, manifest, dan cache dimuat dari byte yang diverifikasi, tanpa baca ulang disk.

Namun audit ulang atas warning putaran 2 menemukan bahwa **kode analisis (`e3d1.py`) dan fitur INESCO tidak terikat ke
keadaan terkunci**. Keduanya hanya terikat lewat berkas praujian. Masalahnya, praujian *wajib* dibuat ulang secara
lokal setelah penguncian, karena penguncian mengubah SHA protokol. Prosedur pasca-kunci itu juga tidak bisa dijalankan
dengan skrip saat ini.

Jadi, praujian v3 yang diaudit **tidak akan pernah** menjadi praujian yang dipakai gerbang saat inferensi. Yang dipakai
adalah praujian baru yang belum diaudit, dibuat oleh skrip yang tidak dipatok.

Blocker wajib: 3 (§4). Tidak ada perubahan ambang, kriteria, atau metodologi yang diminta.

## 1. Hasil per pemeriksaan (bagian A)

| # | pemeriksaan | hasil | bukti independen |
|---|---|---|---|
| A1 | SHA model, manifest, fitur_cache | **PASS** | dihitung ulang: model `f5a8c246…5f79a60`, manifest `cf15808e…e82cb598`, fitur_cache `95b4cc83…5a5f032794` |
| A2 | kecocokan protokol, praujian, berkas | **PASS** | `input_terpatok` = `sha256_input` praujian = berkas aktual (3/3). Praujian v3 `lulus: true`, 24/24 cek. `sha256_protokol` = `6a4b8b38…`, `sha256_skrip` = `8475dccc…`, `sha256_fitur_npz` = `b272f8d6…`, semuanya = berkas aktual dan = blob HEAD |
| A3 | validasi format SHA | **PASS** | per input ditolak: huruf besar, 63 karakter, non-hex, bukan string, entri hilang (15/15); `input_terpatok` hilang atau berupa list ditolak |
| A4 | dimuat dari byte terverifikasi | **PASS** | dengan stub `joblib.load`, SHA buffer `BytesIO` = pin model. `muat_manifest`, `acuan_latih`, dan `muat_fitur` menerima byte ber-SHA = pin / praujian. Ini tetap benar walau keempat berkas di disk diganti `PALSU-SETELAH-GERBANG` tepat setelah gerbang kembali |
| A5 | penolakan input hilang/berubah | **PASS** | 46 mutasi G1–G6 pada salinan: semua ditolak dengan pesan gerbang yang tepat (kasus "praujian hilang" diuji ulang terpisah karena bug harness). Kontrol utuh: LOLOS |
| A6 | tanpa reload disk setelah verifikasi | **PASS** untuk model/manifest/cache/fitur; **WARNING** untuk praujian | satu-satunya baca disk data setelah gerbang (sebelum prediksi pertama selesai) adalah `PRAUJIAN_JSON.read_text()` di L496 (`G_integritas`), lihat N1. Setelah analisis, verdict mencatat `sha(PROT_PATH)` dan `sha(__file__)` dari disk, lihat N3 |
| A7 | tanpa impor ML / muat model sebelum gerbang | **PASS** | penjaga `meta_path`: impor modul dan seluruh 46 kasus gerbang tidak mengimpor `joblib` atau `sklearn`. `from app.emotion import stress_from_probs` (L515) tidak memuat model (`EmotionModel` lazy) dan terjadi setelah gerbang |
| A8 | proses nyata | **PASS** | `-O` (praujian/fitur) dan `-OO` (inferensi) ditolak, rc = 1. `PYTHONOPTIMIZE=1` tanpa `-I` ditolak (dengan `-I` variabel itu memang diabaikan Python, sehingga aman). Inferensi tanpa flag: GERBANG 1. Dengan flag: GERBANG 2 (status belum dikunci) |
| W1 | integritas commit (skrip, praujian) | **FAIL** | lihat §3.1 dan B1, B3 |
| W2 | `PROT` dibaca saat impor | **WARNING** (teoretis) | lihat §3.2 |
| W3 | jalur non-inferensi | **FAIL** (fitur INESCO) | lihat §3.3 dan B2 |

## 2. Batas pengujian implementer

`hasil_uji_integritas_input.json` (3 tingkat) mencakup gerbang dan pemuatan byte dengan benar. Temuan putaran ini tidak
terdeteksi olehnya. Sebabnya, semua uji itu mengambil **praujian v3 sebagai jangkar tepercaya**. Tidak ada uji yang
menanyakan siapa yang menghasilkan praujian setelah penguncian, atau apa yang mengikat skrip dan fitur bila praujian
dibuat ulang. Kesimpulan audit ini tidak bersandar pada "semua PASS" dari implementer.

## 3. Tiga warning putaran 2

### 3.1 W1: integritas commit

**Fakta kunci yang menentukan:**
- `protokol_e3d1.json` mengikat SHA model, manifest, dan fitur_cache, tetapi **tidak** mengikat SHA `e3d1.py` maupun
  SHA `fitur_inesco_em1.npz`. Diverifikasi: string `8475dccc…` dan `b272f8d6…` tidak ada di protokol.
- Gerbang hanya membandingkan skrip dan fitur dengan **praujian**. Praujian ditulis oleh skrip yang sama
  (`sha256_skrip` = SHA dirinya sendiri), jadi ikatan skrip ↔ praujian bersifat melingkar. Skrip apa pun yang
  menjalankan praujiannya sendiri akan cocok.
- Penguncian mengubah field `status`, sehingga SHA protokol berubah. GERBANG 4 lalu menolak praujian v3. Ini disengaja
  dan tertulis di `PERBAIKAN_GERBANG_E3D1.md` §6 dan `PERBAIKAN_INTEGRITAS_INPUT_E3D1.md` §7 butir 2. Akibatnya, praujian
  yang dipakai inferensi **pasti** dibuat setelah audit.
- G3 hanya memeriksa git untuk protokol. `e3d1.py` dan praujian tidak diperiksa: perubahan lokal yang belum di-commit
  tetap lolos.

**Jawaban pertanyaan:**

| pertanyaan | jawaban |
|---|---|
| Apakah `e3d1.py` harus wajib ter-commit (atau dipatok)? | **Ya, wajib** (B1). Kode menentukan subset evaluasi, undian, bobot, bootstrap, dan cara kriteria dievaluasi. Protokol terkunci yang tidak mengikat kode analisis bukan praregistrasi yang mengikat. Ini **risiko nyata**, bukan teoretis. Prosedur pasca-kunci sendiri memaksa skrip disentuh atau praujian dibuat ulang (B3), dan tidak ada yang mendeteksi bila skrip berubah di antara audit dan inferensi |
| Apakah hasil praujian yang dipakai gerbang harus ter-commit? | **Direkomendasikan, tidak wajib**, *asalkan* B1 dan B2 ditutup. Bila skrip dan semua input sudah dipatok di protokol terkunci, praujian menjadi pemeriksaan ulang deterministik atas hal yang sudah terkunci, sehingga commit-nya berfungsi sebagai jejak audit, bukan sebagai jangkar. Tanpa B1/B2, praujian adalah satu-satunya jangkar, dan tidak ter-commit berarti tidak bisa diaudit |
| Bisakah praujian lokal yang belum disetujui dipakai? | **Ya, saat ini bisa, dan secara desain memang harus.** Gerbang menerima berkas JSON apa pun di `run/praujian_U_v3/` selama `lulus` bernilai `true` dan SHA-nya konsisten dengan disk saat itu. Tidak ada syarat persetujuan, commit, atau kecocokan dengan versi yang diaudit |

### 3.2 W2: `PROT` dibaca saat impor

- Diverifikasi dengan harness: gerbang LOLOS saat objek `PROT` di memori berbeda dari berkas di disk. Contohnya status
  diubah di memori, atau `K_oracle.ba_naik_min` diubah ke 0,0 di memori. G3/G4 hanya memeriksa **berkas**, tidak
  memeriksa objek yang dipakai analisis. Jadi objek protokol yang dipakai inferensi **tidak dibuktikan** sama dengan
  yang diverifikasi.
- Jendela waktunya di proses nyata: antara L46 (`read_text`) dan gerbang hanya ada `Path`/`mkdir` dan argparse yang
  sudah selesai, sekitar milidetik. Eksploitasi butuh berkas diganti lalu dikembalikan persis di jendela itu. Ini
  **risiko teoretis** untuk proyek lokal satu pengguna.
- Perlukah protokol dibaca ulang saat gerbang? **Disarankan** (N2): gerbang membaca byte protokol sekali, memverifikasi
  SHA, lalu `PROT = json.loads(byte itu)` atau menolak bila tidak sama dengan `PROT`. Murah, dan sebaiknya dikerjakan
  bersamaan dengan B1. Bukan blocker tersendiri.

### 3.3 W3: jalur non-inferensi

| jalur | artefak | memengaruhi inferensi? | risiko |
|---|---|---|---|
| `--bagian fitur` | `run/fitur_inesco_em1.npz` | **ya**, ini fitur yang diprediksi | **nyata** (B2): manifest dibaca dari disk tanpa cek SHA (L75 dengan `data=None`). Kode ekstraksi `app.audio`/`app.features` tidak dipatok; yang dicek hanya string `FEATURE_VERSION`. Penolakan timpa (L92) hanya mencegah kecelakaan; menghapus berkas lalu ekstraksi ulang tetap mungkin. Fitur baru lalu "disahkan" oleh praujian pasca-kunci (yang memang harus dibuat ulang). Cek isi fitur di praujian parsial: hanya hitungan, nilai finite, dan `f0_mean` ucapan 1-potongan vs CSV. 99 kolom lain tidak diperiksa isinya |
| `--bagian praujian` | `praujian_e3d1.json` + 2 CSV | **ya**, ini jangkar G4/G5 | nyata selama B1/B2 terbuka (lihat 3.1). Ada juga celah kecil di dalam praujian: isi fitur divalidasi dari satu pembacaan (`muat_fitur(df)` dari disk), tetapi SHA yang dicatat diambil dari pembacaan kedua (L366). Teoretis, dan hilang setelah B2 |
| `--bagian inferensi` (keluaran) | `e3d1_hasil_per_kondisi.csv`, `e3d1_verdict.json` | tidak dikonsumsi kembali | tidak ada; `tulis` menolak timpa |
| berkas acuan praujian | `AUDIT_E3D_NORMALISASI_F0.md`, `r1_…csv`, `f0_produksi_…csv`, `r2_…csv` | tidak langsung (hanya hasil cek praujian) | rendah; keempatnya terlacak git |

## 4. Blocker wajib (sebelum protokol dikunci)

Masing-masing berdiri sendiri. Ketiganya tidak mengubah ambang, kriteria, atau metodologi.

**B1. Kode analisis tidak terikat ke keadaan terkunci.**
- Masalah: SHA `e3d1.py` tidak ada di protokol, dan gerbang tidak mewajibkan `e3d1.py` terlacak git tanpa perubahan
  lokal.
- Akibat: skrip yang berbeda dari yang diaudit dapat menjalankan praujiannya sendiri lalu lolos gerbang tanpa jejak.
- Perbaikan minimum, salah satu atau keduanya:
  - patok SHA `e3d1.py` (byte LF) di protokol, lalu gerbang membandingkan `sha(__file__)` dengan nilai itu; protokol
    tidak memuat SHA dirinya, jadi tidak melingkar;
  - G3 diperluas ke `e3d1.py`.
- Uji: skrip diubah 1 byte, lalu praujian dibuat ulang. Gerbang harus menolak.

**B2. Fitur INESCO tidak dipatok di protokol (W3).**
- Masalah: `b272f8d6275dacb3e5085f878033d2ef2141382111a2bbf4807946d8fa4aa016` hanya ada di praujian.
- Perbaikan minimum: masukkan ke `input_terpatok`. G5 lalu membandingkan SHA aktual dengan protokol (dan dengan
  praujian), seperti G6.
- Uji: fitur diekstraksi ulang atau diubah, lalu praujian dibuat ulang. Gerbang harus menolak.

**B3. Prosedur pasca-kunci tidak dapat dijalankan dengan skrip yang diaudit.**
- Masalah:
  - `PRAUJIAN_DIR` dikodekan tetap ke `run/praujian_U_v3`, dan `tulis` menolak menimpa (L64). Praujian ulang gagal di
    `tulis` pertama (L368), karena ketiga berkas di v3 sudah ada dan terlacak git.
  - Dokumen menyebut praujian ulang "ke folder baru", padahal protokol (`gerbang_inferensi`) menyebut `praujian_U_v3`.
- Akibat: satu-satunya jalan saat ini adalah mengedit skrip (tanpa jejak, lihat B1) atau menghapus bukti audit yang
  terlacak.
- Perbaikan minimum, sebelum audit ulang:
  - tetapkan folder praujian pasca-kunci di skrip dan teks protokol, misalnya `run/praujian_terkunci/`;
  - tuliskan urutan resmi: kunci, commit protokol, praujian, commit hasil praujian (rekomendasi), inferensi.

## 5. Bukan blocker (disarankan)

- **N1.** L496 membaca ulang `PRAUJIAN_JSON` dari disk alih-alih memakai `pu` yang sudah diverifikasi. Arah kegagalannya
  aman: hanya bisa membuat `G_integritas` false atau crash, tidak bisa meloloskan sesuatu. Ganti dengan `pu["lulus"]`.
- **N2.** Ikat `PROT` ke byte yang diverifikasi gerbang (§3.2).
- **N3.** `e3d1_verdict.json` mencatat `sha(PROT_PATH)` dan `sha(__file__)` yang dibaca ulang di akhir. Sebaiknya catat
  SHA yang diverifikasi gerbang, juga SHA input dan fitur.
- **N4.** Akhir baris: `core.autocrlf=true` dengan `* text=auto`. Saat ini `e3d1.py` dan protokol LF di working tree
  (`w/lf`), tetapi clone baru di Windows akan menjadi CRLF. SHA lalu berbeda, dan gerbang menolak. Ini gagal-tertutup
  (aman), tetapi merepotkan. Tambahkan `eol=lf` untuk berkas E3-D1 di `.gitattributes`, atau dokumentasikan.
- **N5.** Versi lingkungan (Python, numpy, scikit-learn, joblib) tidak dicatat di protokol maupun praujian, padahal
  `predict_proba` dan unpickle bergantung padanya. Catat di keluaran verdict.
- **N6.** Setelah B2, `--bagian fitur` sebaiknya menolak berjalan bila protokol sudah dikunci, atau memverifikasi SHA
  manifest.

## 6. Keterbatasan statistik (dipertahankan, tidak diubah)

Tidak ada yang berubah sejak putaran 2. Ambang tidak disentuh.

1. **Hanya 4 penutur.** Kriteria memakai **estimasi titik**; CI bootstrap klaster-kalimat hanya dilaporkan.
   Δ ± 0,03 rentan oleh satu penutur.
2. **Ujaran akting, subset 3 kelas** dari model 7 kelas lintas domain. Penutur ≡ jalur rekaman, dan isi kalimat
   terikat emosi. Hasil bukan akurasi pengguna nyata.
3. **Kelemahan K-plasebo.** e1 menggeser −6,1 sampai +7,6 st, dan 15–31% potongan keluar dukungan latih
   (f0_max > 400 Hz). Bila plasebo merugikan karena itu, "oracle > 2 × e1" mudah terpenuhi.
4. **mbaz di luar rentang latih.** Oracle membuat 15,5% potongan mbaz f0_max > 400 Hz. Perubahan pada mbaz bisa
   berasal dari efek di luar distribusi.
5. **Rata manfaat didominasi fcim/fyat.** Oracle menggeser fcim −6,18 dan fyat −4,47 st, sedangkan mbaz +0,36 dan
   mdpa −0,01. "BA rata ≥ +0,03" praktis ditentukan dua penutur perempuan.
6. **Kontrol non-F0 (f) terbatas.** Hampir identitas untuk penutur laki-laki.
7. Revisi P → U diputuskan setelah melihat statistik F0 penutur uji (bukan hasil model). Sudah terdokumentasi.

## 7. Ringkasan

| kategori | jumlah | butir |
|---|---|---|
| PASS | 8 | A1–A8: W1 putaran 2 tertutup (pin SHA, format, penolakan, byte terverifikasi, tanpa reload, urutan impor, proses nyata) |
| FAIL (blocker) | 3 | B1 skrip tidak terikat ke kunci; B2 fitur INESCO tidak dipatok; B3 prosedur pasca-kunci tidak dapat dijalankan |
| WARNING | 2 | W2 `PROT` saat impor (teoretis); L496 baca ulang praujian (arah aman) |
| Saran | 4 | N3–N6 |

**Perubahan penilaian dibanding putaran 2.** Putaran 2 menilai "skrip/praujian tidak wajib ter-commit" sebagai WARNING,
dan menyatakan status akan layak setelah W1 ditutup. Putaran ini menaikkannya menjadi blocker karena satu fakta yang
belum ditimbang saat itu: penguncian membatalkan praujian v3, sehingga praujian yang dipakai inferensi selalu baru dan
belum diaudit. Selama skrip dan fitur hanya terikat lewat praujian itu, keduanya praktis tidak terikat ke kunci.

**BELUM LAYAK DIKUNCI.** Status ini bisa berubah menjadi layak setelah B1–B3 ditutup dan diaudit ulang. Audit ini tidak
mengubah berkas repo apa pun selain menambahkan laporan ini.
