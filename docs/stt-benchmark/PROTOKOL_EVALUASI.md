# Protokol evaluasi STT Bahasa Indonesia (KeluhApp)

Versi 0.1 (draf), 4 Desember 2026. Belum dijalankan. Latar belakang: [STT_TASK21_AUDIT.md](../STT_TASK21_AUDIT.md).

Bagian bertanda **(usulan)** perlu disetujui tim sebelum pengujian pertama. Sesudah data uji dibuka, aturan tidak diubah; bila terpaksa, naikkan versi protokol dan hitung ulang semua model.

## 1. Pertanyaan yang dijawab

1. Seberapa akurat STT produksi pada curhat Bahasa Indonesia sehari-hari?
2. Di kondisi dan jenis kata apa kesalahannya terkumpul?
3. Apakah setelan atau model lain terbukti lebih baik, dengan latensi dan memori yang masih bisa diterima?

## 2. Gerbang sebelum merekam

Tidak ada rekaman sebelum semua butir terpenuhi:

- [ ] Persetujuan tertulis tiap peserta: tujuan (evaluasi STT), siapa yang mendengar, lama simpan, cara menarik diri. Peserta di bawah umur tidak diikutkan **(usulan)**.
- [ ] Tempat simpan terenkripsi **di luar repositori** (repositori publik), dengan akses terbatas. Audit TASK 16 menemukan drive D: belum terenkripsi.
- [ ] Satu orang pengelola data yang memegang daftar nama dan ID.
- [ ] Peserta diminta tidak menyebut nama, alamat, kontak, atau nama institusi yang mengenali orang lain.
- [ ] Tidak meminta peserta menceritakan krisis, menyakiti diri, atau trauma. Topik sehari-hari saja.

## 3. Dataset

### 3.1 Ukuran dan pembagian **(usulan)**

| | Minimum (indikatif) | Pilot yang disarankan |
|---|---|---|
| Penutur | 6 (2 dev, 4 uji) | 12 (4 dev, 8 uji) |
| Rekaman per penutur | 6 × 30–45 dtk | 6 × 30–45 dtk |
| Total audio | ±23 menit | ±45 menit |
| Perkiraan kata (±120–140 kata/menit, perkiraan) | ±3.000 | ±6.000 |

- Pembagian dilakukan **per penutur**, ditetapkan sebelum ada transkripsi otomatis.
- **Dev** boleh dipakai memilih prompt, beam, VAD, dan model. **Uji** hanya untuk angka akhir; transkrip dan hasilnya tidak dipakai menyetel apa pun.
- Data evaluasi tidak pernah dipakai melatih atau menjadi contoh di prompt. Prompt tidak boleh memuat frasa dari rekaman atau naskah uji.

### 3.2 Isi tiap penutur **(usulan)**

| Rekaman | Gaya | Perangkat | Kondisi |
|---|---|---|---|
| 1–3 | cerita spontan (topik: kuliah/kerja, belanja, hari yang biasa) | HP | tenang |
| 4 | cerita spontan | HP | derau ringan (kipas, TV pelan, jalan) |
| 5 | cerita spontan | laptop | tenang |
| 6 | bacaan naskah pendek berisi angka, nama merek, kata gaul, dan kata ingkar | HP | tenang |

Upayakan variasi jenis kelamin, daerah asal atau bahasa ibu, tempo, dan volume bicara (sebagian cerita diucapkan pelan, secara wajar). Perangkat dan kondisi yang tidak tersedia dicatat, bukan dipalsukan.

Rekam lewat jalur yang sama dengan aplikasi (perekam browser dengan setelan produksi), dan simpan berkas asli yang dikirim ke server. Bila alat rekam belum ada, perekam bawaan ponsel boleh dipakai, tetapi hasilnya diberi label `jalur=perekam_ponsel` dan dilaporkan terpisah.

### 3.3 Manifest (`manifest.csv`, disimpan bersama data, di luar repo)

| Kolom | Contoh / nilai |
|---|---|
| `rekaman_id` | acak, mis. `R7KQ2M9XA` |
| `penutur_id` | anonim, mis. `P03` |
| `split` | `dev` / `uji` |
| `berkas`, `sha256` | |
| `durasi_dtk`, `format`, `sample_rate` | dari `ffprobe` |
| `perangkat`, `browser_atau_aplikasi`, `jalur` | |
| `kondisi` | `tenang` / `derau_ringan` + keterangan sumber derau |
| `gaya` | `spontan` / `bacaan`; `baku` / `informal` / `campur` |
| `bahasa_ibu_atau_daerah` | diisi sukarela, kategori umum |
| `transkrip_ref` | nama berkas transkrip |
| `penyalin`, `pemeriksa`, `status_ref` | `draf` / `diverifikasi` |
| `izin` | rujukan formulir (tanpa nama) |

## 4. Transkrip referensi

1. Ditulis manusia **dari audio**, tanpa melihat keluaran model mana pun. Jangan mengoreksi keluaran Whisper menjadi referensi.
2. Orang kedua memeriksa seluruh transkrip sambil mendengarkan. Perbedaan diputuskan bersama; hanya `status_ref=diverifikasi` yang dihitung.
3. Naskah bacaan bukan referensi otomatis: sesuaikan dengan apa yang benar-benar terucap.

Pedoman penulisan:

| Hal | Aturan |
|---|---|
| Kata informal | ditulis seperti terucap: `gue`, `nggak`, `gak`, `udah`, `aja`, `banget` |
| Pengisi ucapan | ditulis: `eee`, `eh`, `em`, `hmm`. `anu` sebagai pengisi ditulis `anu_` |
| Pengulangan dan salah mulai | ditulis semua (`aku aku tuh`) |
| Kata terpotong | tulis bagian yang terucap dengan tanda `~` (`presen~`) |
| Angka | ditulis dengan kata seperti terucap (`dua ratus ribu`, `jam setengah tujuh`) |
| Kata serapan dan asing | ejaan lazim bahasa asalnya (`checkout`, `deadline`, `meeting`) |
| Singkatan | seperti dieja (`ka pe er`) dicatat di tabel padanan sebagai `kpr` |
| Tidak jelas | `[tidak_jelas]` |
| Bukan ucapan (tawa, batuk) | tidak ditulis; catat di kolom keterangan |
| Nama pribadi yang lolos | ganti `[nama]` dan perlakukan seperti `[tidak_jelas]` |

## 5. Normalisasi teks

Diterapkan sama pada referensi dan hipotesis, lewat satu fungsi, dengan urutan:

1. Unicode NFKC, huruf kecil.
2. Hapus tag bunyi pada hipotesis (`[musik]`, `(tertawa)`).
3. Tanda hubung menjadi spasi (`bisa-bisa` → `bisa bisa`). Bentuk `temen2` menjadi `temen temen`.
4. Angka digit menjadi kata Bahasa Indonesia dengan pengubah deterministik (`200.000` → `dua ratus ribu`, `Rp50rb` → `lima puluh ribu rupiah`, `19.30` → `sembilan belas tiga puluh`). Setiap kasus yang tidak tercakup dicatat, bukan diperbaiki tangan.
5. Hapus tanda baca; rapikan spasi.
6. `[tidak_jelas]` dan `[nama]` pada referensi menjadi posisi bebas: kata hipotesis yang disejajarkan di sana tidak dihitung. Laporkan jumlahnya; rekaman dengan lebih dari 5% posisi bebas ditandai.

Dua tingkat hasil:

| Tingkat | Tambahan di atas langkah 1–6 | Kegunaan |
|---|---|---|
| **Ketat (angka utama)** | tidak ada; informal dan pengisi dihitung apa adanya | akurasi verbatim |
| **Longgar** | hapus pengisi (`eee`, `eh`, `em`, `hmm`, `anu_`) dari keduanya; samakan padanan dalam tabel beku | apakah maknanya tertangkap |

Tabel padanan awal **(usulan)**: `ngga=nggak=enggak=gak=ga`, `kalo=kalau`, `udah=sudah`, `aja=saja`, `tau=tahu`, `temen=teman`, `abis=habis`. Tabel ini dibekukan sebelum data uji dibuka. `gue`, `aku`, dan `saya` **tidak** disamakan.

Catatan: [stt_bench.py](../../backend/scripts/stt_bench.py) saat ini selalu memakai padanan semacam ini, sehingga angkanya setara tingkat longgar tanpa penghapusan pengisi.

## 6. Metrik

- **WER** = (S + D + I) / jumlah kata referensi.
- **CER** = (S + D + I tingkat karakter) / jumlah karakter referensi, dihitung pada teks ternormalisasi **termasuk spasi tunggal**.
- Gabungan = total kesalahan / total panjang referensi (bukan rata-rata persentase). Nilai bisa melebihi 100%.

Wajib dilaporkan, untuk kedua tingkat:

| Pengelompokan | Isi |
|---|---|
| Keseluruhan | WER, CER, S, D, I, jumlah kata, selang kepercayaan 95% (bootstrap **per penutur**, 10.000 ulangan, seed dicatat) |
| Distribusi per rekaman | median, kuartil, persentil 90, maksimum, histogram |
| Per penutur | satu baris per ID |
| Per kondisi, perangkat, gaya | dengan jumlah penutur dan kata tiap kelompok |
| Per kategori kesalahan | lihat bagian 7 |
| Item kritis | lihat di bawah |
| Sumber daya | waktu proses per rekaman, RTF (median dan p90), memori puncak, waktu muat model |

Item kritis (dihitung dari penyejajaran terhadap daftar beku):

- **Kata ingkar** (`nggak`, `gak`, `tidak`, `bukan`, `belum`, `jangan` dan padanannya): berapa yang hilang atau muncul tanpa ada. Satu kata ini membalik makna.
- **Kata beban pikiran** (`selalu`, `pasti`, `harus`, `gagal`, `semua`, `nggak pernah`): dipakai detektor distorsi.
- **Angka**: proporsi frasa angka yang benar utuh.
- **Halusinasi**: rekaman berisi kalimat yang sama sekali tidak diucapkan (diperiksa manual pada semua rekaman dengan insersi berurutan 5 kata atau lebih).
- **Kata dari prompt** yang muncul di hipotesis tetapi tidak di referensi.

Kalimat krisis tidak direkam dari peserta. Pengaruh kesalahan STT pada deteksi krisis diuji terpisah dengan teks buatan.

Jangan menyimpulkan dari kelompok dengan kurang dari 3 penutur.

## 7. Analisis kesalahan

Tiap kesalahan pada sampel yang ditinjau diberi kategori (boleh lebih dari satu): kata hilang, berubah, tambahan, nama/istilah, informal, angka, kalimat terpotong, pengisi hilang, terkait derau, terkait aksen/tempo. S, D, I dihitung otomatis; kategori lain ditandai manusia pada 20 rekaman dengan WER tertinggi dan 10 rekaman acak.

Penyebab hanya boleh disebut sesudah **uji ablasi** pada data dev, satu faktor per kali:

| Dugaan | Ubah |
|---|---|
| VAD membuang ucapan | `vad_filter` mati; `threshold` 0,3; `speech_pad_ms` |
| Pemangkasan energi memotong awal/akhir | lewati `voiced_bounds` |
| Prompt memengaruhi hasil | tanpa prompt; `baku`; `lisan` |
| Prompt hanya berlaku di jendela pertama | bandingkan WER sebelum dan sesudah detik ke-30 |
| Pencarian terlalu sempit | `beam_size` 1, 2, 5 |
| Fallback suhu | catat `temperature` tiap segmen |
| Pemrosesan browser | rekaman sama dengan `echoCancellation` hidup dan mati (perlu rekaman berpasangan) |
| Ukuran model | `base` vs `small` |

Penyebab "derau" atau "aksen" butuh pasangan terkontrol (penutur atau naskah sama), bukan perbandingan antarkelompok saja.

## 8. Menjalankan secara berulang

1. Jalankan lewat fungsi produksi: `audio.decode_bytes` → `voiced_bounds` → `peak_normalize` → potong `max_seconds` → `transcriber.transcribe`. Jalur ini sama dengan [main.py](../../backend/app/main.py#L139). `stt_bench.py` saat ini hanya memakai `decode_bytes`, jadi belum sama.
2. Catat: commit git, versi `faster-whisper`, `ctranslate2`, `ffmpeg`, nama dan SHA-256 `model.bin`, semua setelan, jumlah thread, perangkat keras.
3. `HF_HUB_OFFLINE=1`; model harus sudah ada di cache.
4. Jalankan 3 kali. Fallback suhu dapat mengambil sampel acak; laporkan selisih antarjalan.
5. Ukur latensi tanpa layanan lain (Ollama, TTS) aktif, dan sekali lagi dengan beban demo. Ulangi pada perangkat server bila sudah ada.
6. Simpan per rekaman: hipotesis mentah, teks ternormalisasi, S/D/I, waktu. Hasil yang memuat isi ucapan disimpan di luar repo; yang boleh masuk repo hanya angka agregat.
7. STT di browser (`/ruang/`, `whisper-base` ONNX) diuji terpisah dengan audio yang sama lewat harness di browser. Angka faster-whisper `base` **tidak** mewakilinya.

## 9. Aturan memilih model **(usulan)**

Kandidat menggantikan baseline hanya bila semua terpenuhi pada data uji:

1. Selisih WER ketat berpasangan (bootstrap per penutur) menunjukkan perbaikan, dan selang 95% tidak melewati nol.
2. CER dan WER longgar tidak memburuk.
3. Kesalahan kata ingkar dan halusinasi tidak bertambah.
4. Tidak ada kelompok kondisi yang memburuk lebih dari 5 poin WER.
5. p90 waktu proses rekaman 45 detik ≤ 20 detik dan memori puncak muat di batas server (batas layanan saat ini 2.500 MB untuk seluruh API).
6. Lisensi mengizinkan pemakaian di lomba dan publikasi yang direncanakan.

Data uji dipakai sekali per kandidat yang sudah lolos di data dev.
