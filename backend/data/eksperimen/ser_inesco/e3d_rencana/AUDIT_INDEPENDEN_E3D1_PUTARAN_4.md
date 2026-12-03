# Audit independen E3-D1, putaran 4 (commit `d81d7d9`)

## 1. Commit dan kondisi repository

| | |
|---|---|
| commit | `d81d7d92f4197e73c76d256cec2d4815711703aa` (branch `main`), working tree bersih sebelum dan sesudah audit |
| dibaca langsung dari commit | `e3d1.py`, `protokol_e3d1.json`, `.gitattributes`, `run/praujian_U_v3/`, `run/praujian_U_v4/`, `PERBAIKAN_BLOCKER_E3D1_PUTARAN_3.md`, `AUDIT_INDEPENDEN_E3D1_PUTARAN_3.md`; pembanding metodologi: `b654e01` |
| harness | `audit_e3d1/audit_putaran4.py` di scratchpad sesi (SHA `31d19137…`), ditulis terpisah dari `uji_blocker_p3/`; hasil `hasil_audit_putaran4.json`, log `audit4_log.txt` |
| perintah | dari scratchpad: `backend/data/tts-lab/.venv/Scripts/python.exe -I audit_putaran4.py kerja4` (132 dtk) |
| sandbox | setiap skenario memakai **`git clone` baru** dari repo utama (`core.autocrlf=true`), bukan salinan folder. Input yang di-gitignore (manifest, fitur_cache) disalin. Stub `joblib.py`/`sklearn/` tak terlacak: `joblib.load` mencatat SHA byte lalu berhenti. Penguncian **hanya disimulasikan** di sandbox |
| tidak dilakukan | mengubah repo utama, commit/push, mengunci protokol, inferensi, training, memuat `emotion.joblib` (hanya di-hash), menyentuh produksi SER, TTS, atau folder E |
| bukti read-only | SHA 53 berkas (seluruh `e3d_rencana/`, 3 input, `.gitattributes`) identik sebelum/sesudah; `git status` bersih; tidak ada `__pycache__` |

**Konflik kepentingan.** Perbaikan yang diaudit ditulis oleh asisten yang sama (Claude) di sesi ini. Untuk mengimbanginya:
- harness disusun terpisah dan berbeda metodenya: clone git baru, penguncian dengan cara lain, serangan yang tidak dicoba
  `uji_blocker_p3`;
- setiap kesimpulan bersandar pada uji, bukan pada laporan perbaikan.

**Kejujuran proses.** Run pertama: 81/84. Ketiga kegagalan ternyata salah harapan di harness, bukan cacat skrip:
- **v3/v4 "berubah" di clone** karena checkout CRLF. Uji diganti dengan dua perbandingan: sebelum vs sesudah alur di
  clone yang sama, dan isi setelah normalisasi akhir baris.
- **`np.savez` ulang dengan isi identik menghasilkan byte identik** (SHA = pin), sehingga diterima, dan itu benar.
  Ditambah varian `savez_compressed` (isi sama, byte beda).
- **Uji batas pin-fitur mengubah f0**, sehingga tertangkap lebih awal oleh cek silang F0 praujian. Uji batas diulang
  memakai kolom MFCC.

Run final: **86/86 kasus sesuai harapan**. Dua di antaranya adalah temuan (§9).

## 2. Ringkasan kesimpulan: **BELUM LAYAK DIKUNCI**

Terhadap semua perubahan **tak sengaja**, B1, B2, dan B3 tertutup dan terverifikasi independen:
- skrip/fitur/manifest/cache/model berubah 1 byte, termasuk saat praujian dibuat ulang;
- fitur diekstraksi ulang;
- urutan penguncian salah;
- praujian pra-kunci/lama dipakai sebagai pengganti, atau praujian belum di-commit.

Metodologi tidak berubah.

Namun pertanyaan B1.6 ("adakah jalur yang memungkinkan skrip berbeda dari versi yang diaudit lolos gerbang?") harus
dijawab **ya**. Pemeriksaan git di gerbang memakai `git diff --quiet HEAD`, dan perintah itu menghormati flag indeks
`assume-unchanged`. Dengan satu perintah `git update-index --assume-unchanged`:
- skrip diubah, pin skrip di protokol terkunci diganti, dan praujian terkunci dibuat ulang;
- **G0–G6 lolos**;
- `git status` bersih dan tidak ada commit apa pun.

Lewat jalur yang sama, pin input di protokol juga bisa diganti diam-diam. Akibatnya, jaminan "perubahan protokol
terkunci terlihat di riwayat git" (`prosedur_penguncian.batas`), yang menjadi dasar diterimanya batas B1-f/B2-n, tidak
berlaku untuk jalur ini.

Jalur ini membutuhkan tindakan **sengaja**, dan perbaikannya kecil. Sesuai aturan keputusan ("tidak ditemukan jalur
bypass integritas"), statusnya belum layak. Satu blocker wajib dan satu blocker kecil ada di §9.

## 3. B1: integritas `e3d1.py`

| # | pertanyaan | hasil | bukti |
|---|---|---|---|
| 1 | SHA dipatok di protokol? | **PASS** | `skrip_terpatok.sha256` = `1cb367cf…11a7db` = SHA berkas di repo dan di clone baru |
| 2 | SHA aktual dibandingkan dengan pin? | **PASS** | G4 (kode) dan praujian `sha_skrip_sama_protokol`; uji B1-b, B1-g |
| 3 | skrip yang berjalan **dan** berkas di disk? | **PASS** | G4 memeriksa `SKRIP_BYTES` (dibaca saat start) dan `sha(SKRIP_PATH)`; uji N2-d (skrip diganti dan di-commit setelah start → GERBANG 4) |
| 4 | skrip dan protokol wajib ter-commit tanpa perubahan lokal? | **PASS (dengan catatan)** | G3 dan praujian pasca-kunci; uji B1-a, B1-e, B3-3a/3b/3c. Catatan: pemeriksaannya berbasis `git diff`, lihat butir 6 |
| 5 | skrip 1 byte berubah tetap ditolak saat praujian dibuat ulang? | **PASS** | B1-c: praujian ulang `lulus: false`, inferensi GERBANG 4. B1-d: CRLF di working tree → GERBANG 4. B1-h: salinan dari luar repo → gagal (ValueError), stub tidak tercapai |
| 6 | ada jalur skrip lain lolos gerbang? | **FAIL** | B1-i: `assume-unchanged` pada skrip, protokol, dan 3 berkas praujian terkunci membuat praujian ulang LULUS dan inferensi mencapai `joblib.load`. `git status` kosong; SHA skrip ≠ blob HEAD. Jalur terbuka sah (tanpa trik git) hanya lewat commit baru pada protokol terkunci, yang terlihat (B1-f/B2-n) |
| 7 | ketergantungan melingkar? | **PASS** | protokol → SHA skrip; skrip tidak memuat SHA protokol; praujian mencatat keduanya. Pin skrip tidak berubah saat status dikunci (alur B3-9 lolos tanpa mengedit skrip) |

## 4. B2: integritas fitur INESCO

| # | pertanyaan | hasil | bukti |
|---|---|---|---|
| 1 | SHA fitur di `input_terpatok`? | **PASS** | `fitur_inesco.sha256` = `b272f8d6…` = berkas = nilai yang tercatat sejak praujian v3; path benar |
| 2 | gerbang memverifikasi terhadap protokol? | **PASS** | G6 membandingkan pin protokol, catatan praujian, dan SHA byte; uji B2-e (praujian palsu mencatat SHA baru → GERBANG 6 "dicatat praujian berbeda dari protokol") |
| 3 | 1 byte berubah ditolak? | **PASS** | B2-a (belum commit), B2-b (ter-commit) → GERBANG 6 |
| 4 | ekstraksi ulang berbeda ditolak? | **PASS** | B2-c': isi sama, format lain → GERBANG 6. B2-d: f0 1 potongan +1% → praujian `lulus: false`, juga gagal cek silang F0. Bila byte identik dengan pin (B2-c), diterima, dan itu benar |
| 5 | praujian ulang tidak bisa mengesahkan fitur berubah? | **PASS** | B2-d (lulus false), B2-e (praujian palsu "lulus" → GERBANG 6) |
| 6 | semua data analisis dari byte terverifikasi? | **PASS** | `muat_manifest`/`muat_fitur`/`acuan_latih` hanya menerima `bytes`. Uji N1: setelah gerbang, **semua** input, praujian, protokol, dan skrip dihapus dari disk. Analisis (pipeline palsu) berjalan sampai penulisan pertama tanpa membaca satu pun berkas sandbox, dan stub menerima byte = pin model |
| 7 | `--bagian fitur` bisa mengganti artefak terkunci? | **PASS** | B2-k: terkunci → FITUR DITOLAK (juga saat berkas dihapus), tidak ada berkas baru. B2-l/m (belum dikunci): berkas ada → ditolak; manifest berubah → ditolak sebelum impor `app` |
| + | manipulasi manifest / penghapusan | **PASS** | B2-f: dua baris manifest ditukar → GERBANG 6. B2-g: manifest dihapus → GERBANG 6. B2-j: fitur dihapus → GERBANG 6. B2-h/i: fitur_cache/model 1 byte → GERBANG 6 (stub tidak tercapai) |

Batas (B2-n, by design): fitur dan pin di protokol terkunci diganti bersama. Praujian lama ditolak (GERBANG 5), tetapi
lolos setelah praujian diulang. Jejaknya terlihat sebagai commit ke-8 pada protokol (sebelumnya 7). Jalur yang sama
tanpa jejak = temuan B1-6.

## 5. B3: prosedur pasca-penguncian

Alur lengkap di clone baru (§8, blok B3):

| langkah | hasil |
|---|---|
| 1 persiapan | praujian pra-kunci di clone ditolak karena `praujian_U_v4/` sudah ada (bukti tidak ditimpa); inferensi → GERBANG 2 |
| 2 kunci (hanya field `status`, diverifikasi otomatis) tanpa commit | praujian → PRAUJIAN PASCA-KUNCI DITOLAK; inferensi → GERBANG 3 |
| 3 commit protokol; skrip sengaja diberi perubahan lokal | praujian → ditolak (`e3d1.py`). Setelah skrip bersih, inferensi → GERBANG 5 (praujian terkunci tidak ada; v3/v4 tidak diterima) |
| 4 praujian pasca-kunci | `praujian_terkunci/`, lulus 27/27, `tahap: pasca_kunci`, SHA protokol **terkunci**, pin skrip, 4 pin input; v3/v4 byte-identik sebelum vs sesudah |
| 5 commit bukti | belum commit → GERBANG 5. `git add` tanpa `-f` ditolak `.gitignore` (prosedur memang menulis `-f`) |
| 6 verifikasi akhir | praujian ulang → ditolak (tidak menimpa); tanpa flag → G1; `-OO` → ditolak |
| 7 siap inferensi | G0–G6 lolos **tanpa mengedit skrip**; `joblib.load` (stub) menerima byte = pin model `f5a8c246…` |
| konsistensi | alur diulang di clone independen kedua: JSON praujian identik (kecuali `detik`); kedua CSV identik satu sama lain **dan** dengan v3 |

Negatif:
- isi v4 atau v3 disalin ke `praujian_terkunci` (ter-commit) → GERBANG 5 (tahap);
- status kunci diubah lalu di-commit setelah praujian → GERBANG 5 (SHA protokol);
- praujian ada tetapi tak terlacak → GERBANG 5;
- praujian diubah lalu di-stage → GERBANG 5;
- hanya CSV yang ada → GERBANG 5.

Hasil: **PASS**, kecuali bergantung pada pemeriksaan git yang sama dengan temuan B1-6.

## 6. N1–N6

| | hasil | bukti |
|---|---|---|
| N1 | **PASS** | `G_integritas` memakai `pu["lulus"]`; uji N1 (berkas dihapus setelah gerbang) |
| N2 | **PASS** | `PROT` dari `PROT_BYTES`; N2-b: PROT di memori diubah (`rng.bootstrap`) → GERBANG 4; N2-b': dipulihkan → lolos; N2-c: protokol diganti dan di-commit setelah start → GERBANG 4 |
| N3 | **PASS** (statis) | verdict mencatat `SHA_PROT`, `SHA_SKRIP`, SHA `data_input`, dan `versi_lingkungan`; tidak ada `sha(PROT_PATH)`. Tidak diuji dinamis karena butuh inferensi |
| N4 | **PASS** | clone baru `autocrlf=true`: `e3d1.py` dan protokol LF, SHA = pin. Catatan: v3/v4 (teks, tidak dipatok) menjadi CRLF di clone; isinya sama setelah normalisasi |
| N5 | **PASS** | v4 mencatat python 3.12.16, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.9.1, joblib 1.6.0. Dicatat, tidak ditegakkan |
| N6 | **PASS** | B2-k/l/m |

## 7. Metodologi dan statistik

**Hasil: PASS.** Tidak ada perubahan metodologi.

- **Protokol `b654e01` → `d81d7d9`:** field yang berbeda **hanya** `gerbang_inferensi`, `input_terpatok`
  (`fitur_inesco` dan `catatan` saja), `prosedur_penguncian`, `rujukan`, dan `skrip_terpatok`. Field berikut identik:
  `kriteria` (semua ambang GO/NO-GO), `rng` (seed), `acuan_populasi`, `fitur`, `evaluasi` (metrik, bootstrap),
  `kondisi`, `keputusan_pemilik`, `revisi_definisi` (definisi U), dan `model`.
- **Skrip (perbandingan AST):**
  - identik: `acuan_penutur` (definisi U), `rencana_kondisi` (kondisi, RNG, pembagian kalibrasi/evaluasi), `terapkan`,
    `ba_berbobot`, `metrik`, `pasang_penjaga_impor`, `git`;
  - berubah: fungsi IO/gerbang/praujian. Diff `bagian_inferensi` hanya 10 baris: panggilan gerbang, sumber byte fitur,
    `G_integritas` (N1), dan catatan SHA verdict (N3). Bootstrap, kriteria, dan aturan verdict tidak tersentuh.
- **Praujian v4 vs v3:**
  - kedua CSV byte-identik;
  - `oracle` (fcim −6,1842; fyat −4,4744; mbaz +0,3644; mdpa −0,0089 st), `bobot_ucapan`, dan `n_kondisi` identik.
- **Bukti lama:** `git diff b654e01 d81d7d9` di `e3d_rencana/` hanya berisi M `e3d1.py`, M protokol, dan berkas baru
  (A). Tidak ada M/D pada bukti lama.

**Keterbatasan statistik (dipertahankan, tidak diubah):**
1. Hanya 4 penutur; kriteria memakai estimasi titik; CI bootstrap klaster-kalimat hanya dilaporkan.
2. Ujaran akting, subset 3 kelas (angry/happy/sad) dari model 7 kelas lintas domain; penutur ≡ jalur rekaman; isi
   kalimat terikat emosi; bukan akurasi pengguna nyata.
3. K-plasebo bisa terlalu mudah lolos: e1 menggeser −6,1 sampai +7,6 st, dan 15–31% potongan keluar dukungan latih.
4. mbaz: oracle membuat 15,5% potongan f0_max > 400 Hz (di luar latih).
5. Manfaat rata didominasi fcim/fyat; mbaz dan mdpa hampir tidak digeser.
6. Kontrol non-F0 (f) hampir identitas untuk penutur laki-laki.
7. Revisi P → U diputuskan setelah melihat statistik F0 penutur uji (terdokumentasi).

## 8. Pengujian independen (86 kasus, semua sesuai harapan)

| blok | jumlah | isi |
|---|---|---|
| R | 2 | HEAD = d81d7d9 dan bersih; repo utama identik sebelum/sesudah (53 berkas) |
| SHA | 7 | skrip dan 4 input = pin; v4 konsisten; pin fitur = catatan v3 |
| MET | 16 | §7 |
| N4 | 3 | clone baru: LF, SHA = pin, biner utuh, v3/v4 sama setelah normalisasi |
| B3 | 23 | alur 1–10 + negatif n1–n6 (n6 = temuan W-P4-1) |
| B1 | 10 | a–i (i = temuan bypass B-P4-1) |
| B2 | 16 | a–n (n = batas by design) |
| N1/N2/N3/N5/INFO | 9 | §6; INFO = pembayangan modul (§9 B-P4-2) |

Daftar lengkap dengan pesan penolakan aktual ada di `hasil_audit_putaran4.json` dan `audit4_log.txt`.

## 9. Blocker, warning, dan rekomendasi

### Blocker (wajib sebelum dikunci)

**B-P4-1. Pemeriksaan git dapat dibutakan tanpa jejak (FAIL B1.6).**
- Masalah: G3, G5, dan praujian pasca-kunci memakai `git ls-files` + `git diff --quiet HEAD`. Keduanya menghormati
  `assume-unchanged`/`skip-worktree` (dan secara teori juga filter `clean` serta variabel `GIT_DIR`/`GIT_WORK_TREE`
  yang diwarisi proses).
- Dibuktikan (B1-i): skrip berbeda dari HEAD, pin skrip diganti, praujian dibuat ulang, lalu G0–G6 lolos dengan
  `git status` bersih.
- Perbaikan minimum:
  - bandingkan **byte mentah** yang sudah dipegang (`PROT_BYTES`, `SKRIP_BYTES`, byte praujian) dengan
    `git cat-file blob HEAD:<path>`;
  - jalankan `git` dengan lingkungan tanpa variabel `GIT_*`;
  - catat hash commit HEAD di praujian dan verdict.
- Uji ulang: B1-i harus ditolak.

**B-P4-2. Modul `joblib`/`sklearn` dapat dibayangi kode tak terpatok (kecil).**
- Masalah: `sys.path.insert(0, BACKEND)` membuat berkas tak terlacak `backend/joblib.py` atau `backend/sklearn/`
  dipakai menggantikan paket asli saat inferensi. Stub audit ini membuktikannya. Pengganti seperti itu bisa mengabaikan
  byte model yang sudah diverifikasi. Jejaknya hanya berupa berkas tak terlacak di `git status`, dan gerbang tidak
  memeriksanya.
- Perbaikan minimum: setelah impor di `bagian_inferensi`, tolak bila `joblib.__file__` atau `sklearn.__file__` berada
  di dalam `BACKEND`. Akibatnya, uji jalur lolos harus memakai stub lewat `sys.modules` (dalam proses), bukan berkas.

Kedua blocker hanya bisa dieksploitasi dengan **sengaja**. Bila pemilik proyek secara eksplisit memilih model ancaman
"hanya kesalahan tak sengaja", keduanya turun menjadi warning. Itu keputusan pemilik, bukan auditor. Pertimbangannya:
pelaku yang sengaja selalu bisa menulis skrip atau verdict sendiri, sehingga kontrol yang sebenarnya adalah
reproduksibilitas dari commit terkunci.

### Warning

- **W-P4-1. Gerbang hanya membaca `lulus`** (B3-n6). Praujian ter-commit dengan satu cek `false` tetapi `lulus: true`
  tetap diterima. Butuh berkas palsu yang di-commit (terlihat). Saran: gerbang memeriksa
  `lulus == all(cek.values())` dan `cek` tidak kosong.
- **W-P4-2. Commit penguncian tidak dibatasi pada field `status`.** Perubahan lain ikut terkunci dan hanya terlihat di
  diff commit kunci. Wajib prosedural: sebelum langkah 4, pastikan
  `git diff <commit diaudit> <commit kunci> -- protokol_e3d1.json` hanya mengubah `status`. Lebih baik lagi:
  praujian pasca-kunci menegakkannya dengan membandingkan JSON tanpa `status` terhadap protokol ber-SHA
  `sha256_protokol` di `praujian_U_v4`, yang diambil dari riwayat git.
- **W-P4-3. Pemulihan belum terdokumentasi.** Praujian pasca-kunci yang gagal, atau inferensi yang perlu diulang, tidak
  punya langkah resmi: `tulis` menolak menimpa, dan inferensi baru gagal di penulisan pertama setelah semua prediksi
  dihitung. Saran: dokumentasikan, dan cek keberadaan berkas keluaran inferensi di awal.

### Rekomendasi

- `eol=lf` untuk berkas praujian (tidak wajib; berkas itu tidak dipatok).
- Versi paket ditegakkan atau dibandingkan dengan v4 saat inferensi (saat ini hanya dicatat).

## 10. Keterbatasan audit

- Penguncian hanya disimulasikan di clone sandbox. Repo utama tidak dikunci.
- Inferensi sungguhan tidak dijalankan. Jalur sesudah `joblib.load` hanya diuji dengan pipeline palsu (N1), sehingga
  N3 diverifikasi secara statis.
- Ekstraksi fitur sungguhan tidak diuji (butuh audio). Hanya penolakannya yang diuji.
- Serangan filter `clean`, `GIT_DIR`, dan modul `.pth`/`sitecustomize` di venv tidak diuji. Ketiganya dinilai satu
  kelas dengan B-P4-1/2 (sengaja).
- Diasumsikan `git` dan interpreter venv lab tidak dimodifikasi.
- Auditor adalah asisten yang juga mengimplementasikan perbaikan (§1).

## 11. Keputusan akhir: **BELUM LAYAK DIKUNCI**

B2: PASS. B3: PASS, dengan ketergantungan pada pemeriksaan git. Metodologi tidak berubah. B1 gagal di butir 6:
ditemukan jalur bypass (B-P4-1) yang lolos gerbang tanpa jejak di git, ditambah B-P4-2.

Keduanya membutuhkan tindakan sengaja dan perbaikannya kecil (perbandingan byte dengan blob HEAD, env git bersih, cek
asal modul). Setelah keduanya ditutup dan diuji ulang (terutama B1-i), atau setelah pemilik proyek secara tertulis
menerima model ancaman "hanya kesalahan tak sengaja", status dapat dinilai ulang. Laporan ini disimpan di scratchpad
dan tidak di-commit.
