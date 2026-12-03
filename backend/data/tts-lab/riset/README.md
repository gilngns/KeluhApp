# Riset suara "Pesan untukmu" (lab TTS)

Bahan audit untuk fitur suara EchoMirror: dari pemilihan rekaman referensi sampai integrasi ke aplikasi
(1 Des 2026). Kode produksi ada di `tts/` (layanan suara) dan `backend/app/voice.py` (penulisan pesan + pagar).
Folder ini berisi **eksperimen**, bukan kode yang dijalankan aplikasi.

## Isi folder `tts-lab/`

| Path | Isi |
|---|---|
| `personality_engine.py` | Versi lab engine (sumber `tts/engine.py`). Demo: `.venv\Scripts\python.exe personality_engine.py demo` |
| `requirements-lab.txt` | `pip freeze` venv lab (Python 3.12, torch 2.11 cu128, f5-tts 1.2.0) |
| `suara/` | Rekaman referensi yang dipakai (aktris "f", CC BY 4.0) + `SUMBER.md`. `_bersih/` = hasil pembersihan derau |
| `ref/` | Referensi lama (dipakai versi A/v3), disimpan untuk perbandingan |
| `contoh/banding/` | Hasil 4 versi untuk 4 naskah yang sama (lihat riwayat di bawah) |
| `contoh/emosi_*.wav` | Hasil engine saat ini (= versi D) |
| `riset/skrip/` | Skrip pengukuran & uji (di bawah) |
| `riset/log/` | Log generate per versi dan log server uji end-to-end |
| `riset/audio/` | Audio hasil uji end-to-end lewat API |
| `model/` (tidak di repo) | F5-TTS-INDO-FINETUNE-V2, 1,3 GB. Unduh: `tts/unduh_model.py` |

## Riwayat versi (`contoh/banding/`)

Naskah demo: `keluarga`, `presentasi`, `kerjaan_belanja`, `kabar_baik` (lihat `DEMO` di engine).

| Versi | Perubahan | Penilaian pengguna |
|---|---|---|
| **A** `A_v3_disetujui_*` | Emosi per kalimat dengan referensi berbeda (sedih/netral/hangat/senang) | "yang emosi udah oke" |
| v4–v5 (log `v5*.log`) | Noise gate 10 ms + jeda dalam kalimat dipangkas ke 0,18 dtk + gabung kalimat sampai 105 karakter | "kek orang gagu": gate memotong konsonan lirih (s, h, f) |
| **B** `B_v6_baru_*` | Kembali ke cara v3 + perbaikan minimal: detektor kata bocor dari referensi, cek kata ingkar hilang ("pasti nggak enak" → "pasti enak"), referensi sedih diganti f_14 (tempo lebih pelan), kalimat sangat pendek digabung ke tetangga bersuara sama, setelan senang 0,80/cfg 2,5 untuk "sidang" | Dipilih ("B lebih enak"), "sidang" sempat salah lalu diperbaiki |
| **C** `C_v7_poles_*` | Paksa nada akhir pernyataan TURUN (kalimat dibuat ulang bila naik > 2 semiton) | Ditolak: "kaya orang presentasi", empatinya hilang. Dimatikan lewat `CEK_NADA_TANYA = False` |
| **D** `D_v8_*` | B + perbaikan tanda baca: tanpa koma sebelum "kok/sih" ("wajar kok"), komanya ikut dibuang saat "ya" dihapus ("Makasih udah mau cerita"), "…" = jeda ±0,6 dtk sesudah seruan, "~" = ujung kalimat pelan, "perasaan kamu" bukan "perasaanmu" | Disetujui ("D fix semua") |

## Skrip (`riset/skrip/`)

| Skrip | Untuk apa | Temuan utama |
|---|---|---|
| `ukur_klip.py` | Laju bicara (huruf/dtk) semua klip aktris f | Klip sedih lama 19 huruf/dtk (terlalu cepat untuk suara lirih) |
| `pilih_ref.py` | Pilih referensi dari data: laju, rentang nada (pyin prob > 0,5, persentil 10–90), kejelasan Whisper | Hasil di `log/ref_01..03.txt` (01 netral, 02 senang, 03 sedih) |
| `ukur_prosodi.py` | Bandingkan prosodi file TTS dengan rekaman manusia (rentang semiton, patahan nada, segmen bersuara) | Sempat salah ukur 16,7 semiton karena lompatan oktaf; diperbaiki dengan filter prob + persentil |
| `engine_disetujui.py`, `engine_v3.py` | Rekonstruksi engine versi A (v3) untuk membuat ulang `A_v3_*` | Patokan saat v4–v5 memburuk |
| `uji_sidang.py` | 6 seed × setelan speed/cfg untuk "lulus sidang" | 0,70/2,0 → 1/6 benar; 0,80/2,5 → 4/6 (dipakai) |
| `uji_ekor.py` | Ide "ruang ekor" (durasi + margin agar suku kata akhir tidak terpotong) | Ditolak: F5 memperlambat seluruh kalimat, hasil tidak konsisten |
| `uji_wajar.py` | "Perasaanmu wajar kok" vs "Perasaan kamu wajar kok" vs "Wajar kok kamu ngerasa gitu" | "wajar" terdengar 2/6 vs 6/6 vs 6/6 → aturan "-mu" ditulis "kamu" |
| `cek_parse.py` | Cek pemotongan naskah tanpa GPU (mock torch/f5) | |
| `kata_waktu.py` | Transkrip Whisper + waktu per kata untuk menemukan jeda/kata yang salah | Dasar perbaikan versi D |
| `puncak.py` | Kerasnya tiap kalimat hasil F5 | RMS −19…−23 dB → tanpa normalisasi per kalimat, cukup pembatas puncak 0,95 |
| `uji_pesan.py` | Kualitas pesan yang ditulis qwen2.5:3b untuk 5 curhatan | Lihat "Penulisan pesan" di bawah |
| `e2e_suara.py` | Uji end-to-end lewat API (curhatan dibuat TTS → analyze → reframe → pesan suara → hapus sesi) | Lihat "Kecepatan" di bawah |

## Penulisan pesan (LLM) — kenapa LLM hanya mengisi 2 kalimat

Uji `uji_pesan.py`, qwen2.5:3b, pesan 4–5 kalimat ditulis bebas. Temuan yang tidak aman:
- curhat stres + belanja → "coba nge-checkout barang itu dulu" (bertentangan dengan rem belanja);
- curhat telat tugas → "Dosennya pasti males, dan kamu juga merasa nggak cocok kuliah di sini" (membenarkan distorsi);
- curhat putus → "Tapi kamu udah putus, itu sudah bagus";
- kabar baik dibacakan dengan suara sedih.

Desain akhir (`backend/app/voice.py`): LLM hanya menulis `empati` + `saran`. Sisanya disusun kode: pembuka/penutup
tetap, "sudut pandang lain" dari reframe yang sudah tervalidasi, dan rem belanja. Pagar isian: dorongan belanja,
pengulangan anak kalimat tafsiran (yang terdeteksi pola distorsi), kata krisis, panjang > 120 karakter. Bila tidak
lolos → kalimat cadangan. Kelemahan yang diketahui: isian empati cukup sering tertolak karena qwen 3B mengulang
pikiran negatif, sehingga kalimat cadangan (umum) yang muncul.

## Kecepatan (RTX 3050 Ti 4 GB)

| Kondisi | Waktu |
|---|---|
| Versi pertama: diputar kalimat demi kalimat | bagian pertama ±14 dtk, semua ±35 dtk sesudah reframe |
| Menyuarakan "sudut lain" SAMBIL LLM menulis | 326 dtk per kalimat (VRAM penuh, Windows memakai RAM biasa) → dibatalkan |
| Berurutan, model LLM tetap di VRAM | 303 dtk per kalimat |
| Model LLM dilepas (`keep_alive: 0`) sebelum F5 | ±6 dtk per kalimat |
| Akhir: + kalimat baku di-cache saat server menyala | skeleton 9,2 dtk (curhat tugas), 2,0 dtk (curhat belanja) sesudah reframe |

Biaya melepas model: curhatan berikutnya memuat ulang qwen (reframe ±9–11 dtk).

## Log (`riset/log/`)

- `v5*.log`, `v6*.log`, `v7*.log`: tiap percobaan per kalimat: skor cocok Whisper, kata bocor, ingkar hilang,
  tempo (huruf/dtk), nada ujung (semiton), terpotong, dan teks yang didengar Whisper.
- `tts_server.log`, `api_server.log`: log uji end-to-end. Isinya tidak memuat teks curhatan (access log layanan
  suara dimatikan, stdout F5 dibungkam). Curhatan pada uji ini buatan sendiri, bukan milik pengguna.

## Lisensi

Model `Eempostor/F5-TTS-INDO-FINETUNE-V2`: CC BY-NC 4.0 (non-komersial). Rekaman aktris "f": Amalia dkk. (2026),
Indonesian Emotional Speech, CC BY 4.0. Audio di `tts-lab/`
terdiri dari tiga kelompok:

| Jenis | Folder | Berkas |
|---|---|---:|
| Rekaman **asli** aktris (cuplikan dataset, diolah) | `suara/`, `suara/_bersih/`, `ref/` | 9 |
| Audio **sintetis** F5-TTS (contoh dan perbandingan versi) | `contoh/`, `contoh/banding/`, `contoh/banding/E/` | 59 |
| Keluaran uji | `riset/audio/` (`e2e_pesan*` dari uji lewat API; **asal `duh.wav` belum terverifikasi**) | 4 |

Audio sintetis menirukan suara orang nyata. Izin sang aktris untuk peniruan suara **belum terverifikasi**; lisensi
dataset dan model tidak dengan sendirinya memberikannya. Atribusi lengkap: `docs/ATRIBUSI.md`.
