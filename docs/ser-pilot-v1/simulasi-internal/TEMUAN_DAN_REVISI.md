# Temuan dan rekomendasi revisi (audit protokol TASK 14)

Dokumen asli **tidak diubah**. Semua revisi di bawah menunggu persetujuan. Temuan berasal dari audit dokumen dan pemeriksaan alat; **belum ada rekaman**, jadi temuan soal pengalaman peserta bersifat dugaan.

Prioritas: **P0** sebelum simulasi · **P1** sebelum pilot · **P2** diuji saat simulasi.

## P0

| # | Temuan | Bukti | Usulan |
|---|---|---|---|
| T1 | **Anotasi tidak buta.** `utterance_id` = `<peserta>_<kalimat>_<emosi>`, dipakai di `annotations_template.csv` dan nama potongan `<recording_id>.wav`; anotator melihat instruksi emosi dari nama berkas, padahal pedoman menjanjikan anotator tidak tahu | protokol §8, template anotasi | ID acak `clip_id` untuk anotasi; nama berkas salinan anotasi = `clip_id`; tabel `clip_id → recording_id` dipegang koordinator saja; `annotations.csv` memakai `clip_id` |
| T2 | **Penyimpanan belum aman.** Proteksi BitLocker C: dan D: = 0 (mati); edisi Windows 11 Home; tidak ada VeraCrypt/7-Zip. Grup `CodexSandboxUsers` punya akses baca atas `backend\data` (diwarisi). Repo publik | `Win32_EncryptableVolume`, `icacls` | data di **luar repo** (mis. drive D:, 168 GB kosong) di folder dengan akses khusus; aktifkan device encryption bila didukung, atau wadah terenkripsi yang disetujui (perlu keputusan bila harus memasang) |
| T3 | **`.gitignore` tidak cukup.** Banyak berkas di `backend/data/` sudah dilacak git (577 di `eksperimen/`, 113 di `tts-lab/` termasuk 72 audio, 4 di `inesco/`) walau folder itu diabaikan; kebiasaan `git add -f` ada. Proyek juga pernah dipindahkan sebagai arsip zip, yang akan ikut membawa data | `git ls-files backend/data` | pindahkan rancangan direktori ke luar repo (revisi protokol §8); bila tetap di repo: hook pre-commit yang menolak audio di folder data peserta |
| T4 | Persetujuan, penanggung jawab data, kontak, lokasi, dan tanggal hapus masih berupa [isian] | `FORM_PERSETUJUAN.md` | isi sebelum rekaman apa pun |
| T5 | **Peran anotator bertabrakan di simulasi.** Pedoman: anotator bukan peserta dan sebaiknya bukan pembuat model; tim 3 orang semuanya pembuat. Dengan 2 peserta hanya 1 anotator | pedoman §1 | simulasi: 1 peserta + 2 anotator, hasil label tidak dilaporkan sebagai reliabilitas; pilot: cari anotator luar tim |

## P1

| # | Temuan | Usulan |
|---|---|---|
| T6 | `recording_id` ambigu: `K3fa9_P01_negatif_aktif_hp_t1` terpecah salah karena `negatif_aktif` memakai garis bawah | ID tanpa emosi (lihat T1), pemisah `-` |
| T7 | Metadata kurang: `clip_id`, `raw_file`, `start_s`, `end_s`, `recorder_app`, `os`, `processing_off`, `protocol_version`; tidak ada template sesi (`sessions.csv`) | tambah kolom dan template sesi |
| T8 | Cerita bebas `S1`/`S2` tidak ada di `naskah.csv`; `emotion_prompt` kosong bertentangan dengan "setiap rekaman punya emotion_prompt" | `emotion_prompt=bebas`, `sentence_group=bebas`, tambahkan S1/S2 sebagai baris khusus |
| T9 | Formulir menjanjikan take bisa dihapus atas permintaan; checklist menyatakan berkas blok asli tidak pernah disunting. Berkas blok juga menangkap obrolan di antara kalimat (bisa berisi info pribadi) | perekam dihentikan saat obrolan; tulis prosedur "hapus segmen atas permintaan": buat ulang berkas asli tanpa segmen, catat hash lama dan baru di log |
| T10 | Cerita bebas bisa memuat nama orang atau tempat; anotator mendengarnya | instruksi eksplisit "jangan sebut nama/alamat"; koordinator memeriksa sebelum anotasi; segmen bermasalah dihapus |
| T11 | Pemotongan: `ffmpeg -c copy` **tidak akurat per sampel** (diminta 1,500 dtk, hasil 1,536 dtk pada berkas uji). Enkode ulang ke PCM yang sama identik per sampel (72.000 dari 72.000) | wajibkan `-c:a pcm_*`; buat skrip potong dari CSV waktu (perlu tugas terpisah); belum ada penyunting audio (Audacity tidak terpasang) |
| T12 | Aturan QC butuh skrip yang belum ada: persen clipping, perkiraan SNR, durasi terhadap perkiraan kalimat (`naskah.csv` tidak punya kolom durasi). `astats` hanya memberi puncak dan RMS | tulis skrip QC sebelum pilot; tambah `est_seconds` di naskah |
| T13 | Tidak ada cara praktis bagi anotator memutar potongan acak dan mengisi lembar | folder salinan bernama `clip_id` + lembar CSV urutan acak per anotator; atau alat lokal sederhana (tugas terpisah) |
| T14 | Kalibrasi 24 rekaman "dari percobaan tim" adalah simulasi ini sendiri, jadi tidak tersedia sebelumnya | jadikan potongan simulasi bahan kalibrasi, dengan persetujuan peserta; atau lewati kalibrasi pada simulasi |
| T15 | Alat acak urutan tidak ditentukan | pakai `random.Random("<kode>\|<emosi>")` (lembar KSIM1/2 dibuat begitu); tulis di protokol |
| T16 | Kriteria codec hanya menyebut `pcm_s16le`; banyak WAV memakai `pcm_s24le`/`pcm_f32le` | terima ketiganya, catat `bit_depth` dan format |
| T17 | D4 butuh Krippendorff α; belum ada implementasi | tulis sebelum pilot |
| T18 | Rencana evaluasi B: cara menghitung energi (sebelum/sesudah normalisasi puncak) belum diputuskan | putuskan sebelum protokol evaluasi dikunci |
| T19 | 10 penutur membuat kelompok urutan U1–U4 tidak seimbang (3,3,2,2) | 12 penutur, atau catat ketidakseimbangan |

## P2 (dugaan; diuji dengan manusia)

| # | Dugaan | Cara uji |
|---|---|---|
| T20 | I01 ("Bukan hari Rabu, ya, …") dan I02 ("Tunggu sebentar. …") bisa terbaca mengoreksi atau tidak sabar, sehingga condong ke emosi tertentu | tanya peserta dan anotator; bandingkan kemudahan memerankan keempat gaya |
| T21 | "pendaftaran" muncul di L02, L03, M04; L03 terasa dibuat-buat | baca keras; catat salah baca |
| T22 | Kartu "acara jadi diadakan" mungkin terasa janggal dengan sebagian kalimat; kartu kesal ("antrean diserobot") dengan kalimat tentang benda | peserta menilai kemudahan 1–5 per blok |
| T23 | Kalimat panjang (±8 dtk) dan 64 ucapan bisa melelahkan | skala lelah sesudah tiap blok; ukur jumlah percobaan |

## Sudah diperiksa dan konsisten
- `naskah.csv` sama dengan tabel di naskah (16 kalimat, ID unik).
- Kolom wajib metadata lengkap; ketiga template kosong.
- Urutan blok U1–U4: setiap emosi sekali di tiap posisi, dan 12 transisi berurutan semuanya unik (seimbang efek urutan).
- Rancangan split 5 pasangan: tidak ada penutur lintas peran; tiap penutur uji sekali dan validation sekali; dua perangkat dan turunan mengikuti penutur.
