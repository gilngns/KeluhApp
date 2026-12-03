# Laporan TASK 14: protokol pengumpulan dataset SER Indonesia

Dokumen saja. Tidak ada rekaman, training, unduhan, instalasi, atau perubahan sistem. Berkas eksperimen lama dan `docs/ser-dataset/` tidak diubah.

## 1. Berkas yang dibuat (`docs/ser-pilot-v1/`)

| Berkas | Isi |
|---|---|
| `PROTOKOL_PENGUMPULAN_DATA.md` | tujuan, partisipan, jumlah dan waktu, emosi, perangkat, anotasi, privasi, QC, struktur data, skema metadata, split, kriteria kelayakan D1–D8, hubungan dengan EMSE-1 |
| `NASKAH_REKAMAN.md` + `naskah.csv` | 16 kalimat (4 kelompok, 4 disisihkan), kartu situasi, urutan Latin square, cara rekam dua perangkat |
| `PEDOMAN_ANOTASI.md` | label, confidence, valence/arousal, contoh kasus, kalibrasi, penyelesaian konflik, kesepakatan |
| `FORM_PERSETUJUAN.md` | informasi, hak, dua izin, penghapusan |
| `CHECKLIST_PEREKAMAN.md` | persiapan, sesi, QC dengan aturan terima/tolak, penarikan |
| `RENCANA_EVALUASI_SER.md` | A (Whisper) vs B (prosodi), pembanding, split, metrik, kriteria S1–S6 |
| `metadata_template.csv`, `annotations_template.csv`, `participants_template.csv` | template kosong |
| `LAPORAN_TASK14.md` | dokumen ini |

## 2. Dasar dari inspeksi

| Temuan | Sumber | Dampak pada protokol |
|---|---|---|
| Positif Indonesia di latih hanya 18 rekaman, satu kalimat (IndoWave), 3 penutur; recall positif 0–6% pada korpus lain | TASK 12 | banyak penutur, banyak kalimat, emosi seimbang |
| Menambah 720 rekaman dua aktor menaikkan recall positif INESCO 0,06 → 0,34, tetapi AUC turun 0,65 → 0,59 dan BA turun; keputusan: tidak ada sinyal | TASK 13 (`data/eksperimen/ser_kandidat_whisper_v1/TASK13/`) | keragaman penutur; AUC dan precision wajib dilaporkan |
| IndoWave satu kalimat menurut ASR; naskah aktor perempuan dan laki-laki mirip | TASK 10A-L3, 13 | tiap kalimat di semua emosi; sebagian kalimat disisihkan untuk uji |
| Skema label proyek "empat": netral, positif, negatif_aktif, negatif_pasif | `ml/eval_ser.py` | label dipakai apa adanya |
| Aplikasi merekam webm/Opus mono, echo cancellation aktif; `/analyze` menolak < 3 detik | `frontend/lib/useRecorder.ts`, `app/config.py` | kalimat ≥ ±3,7 detik; perbedaan jalur WAV vs Opus dicatat |
| Preprocessing SER: decode 16 kHz mono → buang hening tepi → normalisasi puncak → potongan 3 detik | `app/audio.py`, `ml/train_emotion.py` | master disimpan mentah; preprocessing tidak diubah |
| `docs/ser-dataset/` berisi rancangan EMSE-1 yang belum dipakai | repo | tidak diubah; perbedaan didokumentasikan |
| `backend/data/*` diabaikan git; repo publik | `.gitignore` | data peserta di `backend/data/ser_indonesia_collection/` |
| openSMILE, Praat, librosa tidak terpasang | `.venv` | pendekatan B direncanakan dengan NumPy/SciPy |

## 3. Ringkasan jumlah

| | Pilot (10) | 20 | 30 |
|---|---|---|---|
| Ucapan unik skrip | 640 | 1.280 | 1.920 |
| Berkas skrip (2 perangkat) | 1.280 | 2.560 | 3.840 |
| Cerita bebas (berkas) | 40 | 80 | 120 |
| **Total berkas** | **1.320** | **2.640** | **3.960** |
| Waktu peserta | ±55–65 menit per orang | | |
| Anotasi | ±4,5–5 jam per anotator + ajudikasi | ×2 | ×3 |
| Penyimpanan | ±2–3 GB | ±4–6 GB | ±6–9 GB |

Semua angka waktu dan penyimpanan adalah perkiraan; percobaan tim harus mengukurnya.

## 4. Asumsi

- Kecepatan baca ±2,7 kata/detik (belum diukur pada penutur kita).
- Peserta dapat memerankan empat gaya dari kartu situasi ringan.
- Rekaman bersamaan dua perangkat praktis dan pemotongan manual sanggup dilakukan.
- Dua anotator dan satu ajudikator tersedia secara sukarela.
- Aplikasi perekam gratis yang menyimpan WAV PCM tersedia di perangkat peserta/tim.
- Ambang D1–D8 dan S1–S6 masuk akal; belum ada data yang mengujinya.

## 5. Risiko metodologis

1. **Akting, bukan emosi spontan.** Hasil tidak menggambarkan curhat nyata; cerita bebas hanya sedikit dan tidak seimbang.
2. **10 penutur terlalu sedikit** untuk klaim generalisasi; satu atau dua penutur bisa mendominasi hasil.
3. **Sampel relawan** kemungkinan teman atau mahasiswa tim: usia, daerah, dan gaya bicara sempit.
4. **Hanya dua anotator** sering sebelum ajudikasi; persepsi anotator bisa bias budaya atau daerah.
5. **Kartu situasi** tetap bisa membentuk akting yang seragam atau berlebihan.
6. **Perbedaan jalur audio**: WAV master vs webm/Opus aplikasi dengan echo cancellation.
7. **Efek urutan dan kelelahan** hanya dikurangi, tidak dihilangkan.
8. **Naskah terbatas** (16 kalimat); uji "kalimat baru" hanya 4 kalimat.
9. **Pemotongan manual** rawan salah label; QC harus memeriksa urutan.
10. **Privasi**: suara dapat mengidentifikasi orang; kebocoran perangkat atau berbagi tak sengaja adalah risiko nyata, apalagi repo publik.
11. **Whisper peka isi**; walau isi sama di semua emosi, embedding bisa tetap lebih menangkap kalimat dan penutur daripada emosi.
12. Kegiatan membaca ulang dalam berbagai emosi bisa terasa tidak nyaman bagi sebagian orang.

## 6. Keputusan yang harus diambil sebelum mengundang peserta

1. **EMSE-1 vs pilot v1:** pilot v1 menggantikan, atau keduanya terpisah?
2. **Penanggung jawab data**, kontak, lokasi penyimpanan, dan **tanggal hapus** di formulir.
3. **Persetujuan/etik**: apakah perlu izin pembimbing, kampus, atau komite etik; tinjauan UU PDP.
4. Pengecualian tertulis terhadap aturan "audio tidak ditulis ke disk" untuk kegiatan koleksi ini.
5. **Aplikasi perekam** WAV di ponsel (Android dan iPhone) dan laptop; uji `ffprobe`.
6. Apakah juga merekam **subset lewat browser** agar setara aplikasi (butuh alat tambahan).
7. Anotator: siapa, berapa, apakah ada yang bisa menjadi ajudikator.
8. Setuju atau ubah **ambang D1–D8 dan S1–S6** serta daftar kalimat.
9. Apakah rekaman "cerita bebas" tetap dipakai (menambah realisme, juga menambah risiko privasi isi).
10. Jadwal: tenggat hackathon 18 Desember 2026. Pilot penuh (rekrut, rekam, potong, anotasi) kemungkinan **tidak selesai sebelum tenggat**; jangan menjanjikan hasil model dari data ini untuk pengumpulan.

## 7. Status

**Protokol siap untuk percobaan internal tim, belum siap mengundang peserta luar.** Sebelum itu: keputusan bagian 6, formulir diisi dan ditinjau, aplikasi perekam diverifikasi, dan satu percobaan penuh dengan anggota tim untuk mengukur waktu, memperbaiki kalimat dan kartu, serta melatih pemotongan dan anotasi.
