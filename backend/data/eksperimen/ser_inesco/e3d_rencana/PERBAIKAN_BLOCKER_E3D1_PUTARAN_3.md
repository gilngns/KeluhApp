# Perbaikan blocker B1–B3 audit independen E3-D1 putaran 3

| | |
|---|---|
| dasar | `AUDIT_INDEPENDEN_E3D1_PUTARAN_3.md` (commit `2239bde`, atas `b654e01`) |
| dilakukan | B1, B2, B3 ditutup; N1–N6 dikerjakan; 50 uji negatif/positif independen di sandbox; praujian pra-kunci `run/praujian_U_v4/` |
| tidak dilakukan | memuat model asli (hanya di-hash; uji jalur lolos memakai stub `joblib`), inferensi, training, mengunci protokol repo, mengubah ambang/metrik/kriteria/seed/metode statistik/metodologi, menyentuh produksi SER, TTS, atau folder E, commit/push |

## 1. Berkas yang berubah

| berkas | perubahan |
|---|---|
| `e3d1.py` | B1–B3, N1–N3, N5, N6 (rinci di §2–§3); SHA baru `1cb367cf…11a7db` |
| `protokol_e3d1.json` | tambah `input_terpatok.fitur_inesco`, `skrip_terpatok`, `prosedur_penguncian`; teks `gerbang_inferensi` dan `rujukan` diperbarui. **Field lain identik** (diperiksa otomatis: `kriteria`, `rng`, `fitur`, `evaluasi`, `acuan_populasi`, `keputusan_pemilik`, `revisi_definisi`, `model`, dll.). Status tetap BELUM DIKUNCI. SHA baru `04fd9530…992966` |
| `.gitattributes` (root) | N4: `text eol=lf` khusus untuk `e3d1.py` dan `protokol_e3d1.json` |
| baru: `uji_blocker_p3/uji_blocker_e3d1.py` + `hasil_uji_blocker.json` | uji independen B1–B3, N1, N2 |
| baru: `run/praujian_U_v4/` (3 berkas) | praujian pra-kunci untuk kode dan protokol ini |
| baru: laporan ini | |

Tidak ada berkas lama lain yang berubah (§5).

## 2. Perbaikan per blocker

### B1: `e3d1.py` diikat ke protokol

- Protokol memuat `skrip_terpatok.sha256` (byte LF `e3d1.py`).
- Tidak melingkar: protokol mengikat skrip, tetapi skrip tidak memuat SHA protokol. Praujian mencatat keduanya.
- Byte skrip dibaca **sekali saat start** (`SKRIP_BYTES`, setelah penolakan `-O`).
- **GERBANG 3:** protokol **dan** `e3d1.py` terlacak git tanpa perubahan lokal terhadap HEAD.
- **GERBANG 4:** `skrip_terpatok` wajib hex-64 huruf kecil. SHA byte skrip yang berjalan harus = pin, dan SHA berkas skrip di disk harus = pin.
- **GERBANG 5:** `sha256_skrip` di praujian harus = pin, bukan = SHA dirinya sendiri seperti sebelumnya.
- Praujian punya cek baru `sha_skrip_sama_protokol`. Skrip yang berbeda dari pin menghasilkan `lulus: false`, juga saat praujian dibuat ulang.
- AST praujian sekarang diambil dari `SKRIP_BYTES` (tidak membaca berkas lagi).

### B2: fitur INESCO dipatok

- `input_terpatok.fitur_inesco` = `b272f8d6275dacb3e5085f878033d2ef2141382111a2bbf4807946d8fa4aa016`. Nilainya sama persis dengan yang tercatat di praujian v1–v3; berkas fitur tidak berubah.
- `fitur_inesco` masuk `INPUT`, jadi **GERBANG 6** memeriksa 4 input terhadap **protokol**:
  - format pin;
  - catatan praujian = pin;
  - berkas ada;
  - SHA byte = pin.

  Byte yang diverifikasi itulah yang dipakai. GERBANG 5 lama (fitur vs praujian saja) dilebur ke sini.
- Praujian memverifikasi SHA fitur terhadap protokol, lalu memuat fitur **dari byte yang sama**. Ini menutup celah lama "isi divalidasi dari baca 1, SHA dicatat dari baca 2".
- `muat_manifest`, `muat_fitur`, dan `acuan_latih` **hanya menerima byte**. Jalur baca disk (`data=None`) dihapus.
- `--bagian fitur` (N6). Semua penolakan berikut terjadi **sebelum** impor `app` atau ekstraksi:
  - menolak bila protokol dikunci;
  - menolak bila berkas fitur ada;
  - menolak bila SHA manifest ≠ pin;
  - manifest dipakai dari byte terverifikasi.

  Bila ekstraksi ulang pernah terjadi sebelum kunci, skrip mencetak apakah SHA-nya sama dengan pin. Berkas yang berbeda tetap ditolak praujian dan GERBANG 6.

### B3: prosedur pasca-kunci

- Folder praujian **dipilih dari status protokol**, tanpa mengedit skrip:
  - belum dikunci → `run/praujian_U_v4/`;
  - status diawali `dikunci` → `run/praujian_terkunci/`.
- `praujian_U_v3/`, `praujian_U_v2/`, `praujian_U/`, dan `run/praujian_e3d1*.json` tidak pernah ditulis.
- Praujian pasca-kunci **menolak berjalan** bila protokol atau skrip belum ter-commit.
- Praujian mengecek ketiga berkas keluaran sebelum mulai, dan tidak pernah menimpa. Tiap hasil mencatat `tahap` (`pra_kunci`/`pasca_kunci`), `folder`, dan `status_protokol`.
- **GERBANG 5** hanya menerima `run/praujian_terkunci/praujian_e3d1.json` dengan syarat:
  - **ter-commit tanpa perubahan lokal**;
  - JSON valid;
  - `lulus is True`;
  - `tahap == "pasca_kunci"`;
  - SHA protokol (terkunci) dan skrip sama.

  Isi v4 atau v3 yang disalin ke folder itu ditolak.
- Protokol `prosedur_penguncian` menuliskan urutan resmi beserta perintahnya:

| langkah | perintah / tindakan | penegak |
|---|---|---|
| 1 persiapan | `--bagian praujian` (belum dikunci) → `praujian_U_v4/`; audit | cek pin skrip + 4 input |
| 2 kunci | ubah **hanya** `status` menjadi diawali `dikunci` | |
| 3 commit protokol | `git add` + commit | praujian pasca-kunci & G3 menolak bila belum |
| 4 praujian pasca-kunci | `--bagian praujian` → `praujian_terkunci/` | menolak bila sudah ada |
| 5 commit praujian | `git add -f run/praujian_terkunci/` + commit | G5 menolak bila belum |
| 6 inferensi | `--bagian inferensi --konfirmasi-inferensi` (persetujuan terpisah) | G0–G6 |

### Catatan auditor N1–N6

| | perbaikan |
|---|---|
| N1 | `G_integritas` memakai `pu["lulus"] is True` dari objek praujian terverifikasi. Inferensi tidak membaca berkas apa pun setelah gerbang (diuji dinamis: semua berkas dihapus setelah gerbang, analisis tetap berjalan) |
| N2 | Protokol dibaca **sekali** sebagai byte (`PROT_BYTES`); `PROT` diturunkan dari byte itu. GERBANG 4 menolak bila objek `PROT` ≠ `json.loads(PROT_BYTES)` atau berkas di disk ≠ `PROT_BYTES`. G5 membandingkan praujian dengan SHA byte itu |
| N3 | `e3d1_verdict.json` mencatat SHA protokol, skrip, dan 4 input yang **diverifikasi gerbang**, bukan dibaca ulang |
| N4 | `.gitattributes`: `eol=lf` untuk `e3d1.py` dan protokol. JSON praujian kini ditulis LF (`write_bytes`) |
| N5 | Praujian dan verdict mencatat `versi_lingkungan` (python, numpy, pandas, scipy, scikit-learn, joblib) lewat `importlib.metadata`, tanpa mengimpor sklearn/joblib. Dicatat, **tidak** ditegakkan |
| N6 | lihat B2 |

**Penomoran gerbang berubah:** G3 kini mencakup skrip; G4 baru (protokol/skrip terikat); G5 praujian (dulu G4);
G6 empat input (G5 fitur lama dilebur). Uji lama `uji_gerbang/` dan `uji_integritas_input/` ditujukan untuk skrip
sebelumnya. Keduanya dibiarkan utuh sebagai bukti dan tidak dijalankan ulang terhadap skrip baru.

## 3. Hasil pengujian (`uji_blocker_p3/hasil_uji_blocker.json`): **50/50 benar**, 77 dtk

**Metode.** Semua proses berjalan nyata di **sandbox** (folder temp di luar repo):
- isinya salinan skrip, protokol, input, bukti v3, `.gitattributes` repo, dan `core.autocrlf=true` seperti repo asli;
- git yang dipakai adalah git nyata;
- penguncian hanya **disimulasikan** di sandbox;
- stub `joblib.py` mencatat SHA byte yang diterimanya lalu berhenti, sehingga model tidak di-unpickle.

Harness ditulis terpisah dari skrip uji lama. Sandbox dihapus setelah selesai.

**P: alur resmi** (positif + urutan salah)

| # | skenario | hasil |
|---|---|---|
| 1 | praujian pra-kunci | `praujian_U_v4/`, lulus, `pra_kunci` |
| 2 | inferensi sebelum kunci | GERBANG 2 |
| 3a/3b | sudah dikunci, protokol belum di-commit: praujian / inferensi | PRAUJIAN PASCA-KUNCI DITOLAK / GERBANG 3 |
| 4 | sudah commit, hanya v4/v3 yang ada | GERBANG 5 (praujian pasca-kunci tidak ada) |
| 5 | praujian pasca-kunci | `praujian_terkunci/`, lulus, `pasca_kunci`, SHA protokol terkunci, pin skrip, 4 pin input |
| 5b | v3 dan v4 setelah langkah 5 | SHA tidak berubah |
| 6 | praujian terkunci belum di-commit | GERBANG 5 (harus ter-commit) |
| 7 | praujian pasca-kunci diulang | PRAUJIAN DITOLAK (tidak menimpa) |
| 8a/8b | tanpa `--konfirmasi-inferensi` / `-O` | GERBANG 1 / DITOLAK `-O` |
| 9 | semua syarat dipenuhi | G0–G6 lolos; stub `joblib.load` menerima byte = pin model `f5a8c246…` |

**B1: skrip**

| skenario | hasil |
|---|---|
| a. skrip berubah 1 byte, belum di-commit | GERBANG 3 |
| b. skrip berubah 1 byte, di-commit | GERBANG 4 (SHA skrip berjalan ≠ pin) |
| c. b + praujian **dibuat ulang** | praujian `lulus: false` (`sha_skrip_sama_protokol`); inferensi GERBANG 4 |
| d. b + praujian palsu yang mencatat SHA skrip baru (ter-commit) | GERBANG 4 |
| e. `skrip_terpatok` hilang / huruf besar / 63 karakter | GERBANG 4 (×3) |
| f. **batas:** skrip **dan** pin di protokol terkunci sama-sama diubah | praujian lama ditolak (GERBANG 5). Setelah praujian diulang, lolos. Namun protokol terkunci kini punya commit tambahan di riwayat git (3 commit) |

**B2: fitur INESCO**

| skenario | hasil |
|---|---|
| a. fitur berubah 1 byte, belum di-commit | GERBANG 6 (SHA aktual ≠ pin) |
| b. fitur berubah 1 byte, di-commit | GERBANG 6 |
| c. fitur **diekstraksi ulang** (npz valid, 1 nilai berubah 1 ulp) + praujian dibuat ulang | praujian `lulus: false` (`sha_fitur_inesco_sama_protokol`); inferensi GERBANG 5 |
| d. c + praujian palsu "lulus" yang mencatat SHA fitur baru | GERBANG 6 (catatan praujian ≠ protokol) |
| e. fitur hilang | GERBANG 6 |
| f. pin `fitur_inesco` hilang / non-hex + praujian ulang | praujian gagal → GERBANG 5 (×2) |
| g. `--bagian fitur` saat dikunci (berkas ada / dihapus) | FITUR DITOLAK; tidak ada berkas baru |
| h. `--bagian fitur` belum dikunci: berkas ada / berkas dihapus + manifest berubah | FITUR DITOLAK (sudah diekstrak / SHA manifest) |

**B3: praujian pasca-kunci**

| skenario | hasil |
|---|---|
| a. isi `praujian_U_v4` atau `praujian_U_v3` disalin ke `praujian_terkunci` (ter-commit) | GERBANG 5 (bukan `pasca_kunci`) |
| b. `praujian_terkunci` berubah setelah commit | GERBANG 5 (harus ter-commit) |
| c. `lulus` false / `"true"` / `tahap` pra_kunci / SHA protokol lama | GERBANG 5 (×4) |
| d. JSON rusak (ter-commit) | GERBANG 5 |
| e. v3 di semua sandbox | SHA tidak berubah |

**N2 / N1: dalam proses** (salinan sandbox siap-inferensi)

| skenario | hasil |
|---|---|
| a. kontrol | lolos |
| b. objek `PROT` di memori diubah (kriteria) | GERBANG 4 (objek ≠ byte) |
| c. byte skrip yang berjalan ≠ pin | GERBANG 4 |
| d. protokol diganti **dan di-commit** setelah start (git bersih) | GERBANG 4 (disk ≠ byte saat start) |
| e. skrip diganti **dan di-commit** setelah start | GERBANG 4 |
| N1. semua input, praujian, dan protokol **dihapus** dari disk tepat setelah gerbang | analisis berjalan sampai penulisan pertama tanpa membaca satu pun berkas sandbox. Satu-satunya baca adalah metadata paket numpy. Model palsu menerima byte = pin. Ini jalur kode dengan pipeline palsu (probabilitas seragam), **bukan** inferensi model |

**Repo asli**

| | |
|---|---|
| uji tanpa mock | `--bagian inferensi` → GERBANG 1; `--konfirmasi-inferensi` → GERBANG 2; `-O` → DITOLAK; `--bagian fitur` → FITUR DITOLAK |
| praujian pra-kunci `run/praujian_U_v4/` | **lulus, 27/27 cek**, 2,5 dtk; `sha256_protokol` = `04fd9530…`, `sha256_skrip` = `1cb367cf…` = pin, 4 input = pin; 14/14 cek struktur gerbang; versi: Python 3.12.16, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.9.1, joblib 1.6.0 |
| konsistensi metodologi | oracle fcim −6,1842, fyat −4,4744, mbaz +0,3644, mdpa −0,0089 st = v3. Kedua CSV v4 **identik byte demi byte** dengan v3 |

## 4. Bukti artefak audit lama tetap utuh

- SHA seluruh 43 berkas di `e3d_rencana/` dan 3 input dicatat **sebelum** pekerjaan dimulai, lalu dibandingkan sesudahnya.
- Yang berbeda hanya `e3d1.py` dan `protokol_e3d1.json` (disengaja).
- Yang bertambah hanya `run/praujian_U_v4/`, `uji_blocker_p3/`, dan laporan ini.
- Yang identik:
  - `run/praujian_U_v3/`:
    - `praujian_e3d1.json` `938671ee…`
    - `praujian_pergeseran_per_kondisi.csv` `218dc638…`
    - `praujian_ringkas_per_kondisi.csv` `00fb642e…`
  - `praujian_U_v2/`, `praujian_U/`, dan `run/praujian_e3d1*.json`;
  - semua laporan `.md` lama, `uji_gerbang/`, dan `uji_integritas_input/`;
  - `fitur_inesco_em1.npz`, model, manifest, dan fitur_cache.
- Harness memeriksa hal yang sama secara otomatis untuk 31 berkas bukti (kasus REPO: benar).

## 5. Keterbatasan

1. **Kunci ditegakkan git + audit, bukan kriptografi** (uji B1-f). Bila skrip **dan** pin di protokol terkunci diubah bersama, gerbang lolos setelah praujian diulang. Jejaknya terlihat sebagai commit tambahan pada protokol terkunci, dan `prosedur_penguncian.batas` mewajibkan audit ulang. Pemeriksa harus melihat `git log -- protokol_e3d1.json`.
2. Jendela teoretis antara Python mengompilasi skrip dan membaca `SKRIP_BYTES`, yaitu beberapa milidetik saat start. Gerbang juga memeriksa berkas di disk; risikonya teoretis.
3. Kode `app/` hanya dipakai inferensi untuk `stress_from_probs` (sekunder, deskriptif). Kode itu dan paket Python tidak dipatok. Versinya dicatat (N5), tidak ditegakkan.
4. Ekstraksi fitur sungguhan (`--bagian fitur` yang benar-benar mengekstrak) tidak diuji karena membutuhkan audio. Yang diuji hanya keempat penolakannya, dan semuanya terjadi sebelum impor `app`.
5. Penguncian hanya disimulasikan di sandbox. Alur nyata di repo baru bisa diuji setelah persetujuan kunci.
6. Butuh `git` di PATH, sama seperti sebelumnya.
7. Penomoran gerbang berubah, dan uji lama (`uji_gerbang/`, `uji_integritas_input/`) tidak cocok dengan skrip baru (§2).
8. Keterbatasan statistik dari audit putaran 1–3 tetap berlaku dan tidak disentuh:
   - 4 penutur;
   - ujaran akting, subset 3 kelas;
   - kriteria pada estimasi titik;
   - kelemahan K-plasebo;
   - mbaz di luar rentang latih;
   - manfaat rata didominasi fcim/fyat;
   - kontrol non-F0 terbatas;
   - revisi P → U.

## 6. Status: **SIAP AUDIT INDEPENDEN PUTARAN 4**

- B1, B2, dan B3 ditutup dan diuji negatif secara independen (50/50). N1–N6 dikerjakan.
- Protokol **belum dikunci**. Inferensi **belum** dijalankan. Belum ada commit atau push.
- Saat di-commit nanti, folder data di-gitignore, jadi perlu `git add -f` untuk:
  - `uji_blocker_p3/`;
  - `run/praujian_U_v4/`;
  - laporan ini.
- Setelah audit putaran 4 dan persetujuan, ikuti `prosedur_penguncian` langkah 2–6.
