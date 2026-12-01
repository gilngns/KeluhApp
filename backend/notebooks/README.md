# Notebook eksperimen SER

## `ser_training_inesco.ipynb` — model SER 3 kelas (marah/senang/sedih) dari INESCO

Eksperimen terpisah dari produksi. Tidak mengubah `models/emotion.joblib`, preprocessing produksi, TTS, atau UI.
Model hasilnya disimpan di `backend/data/eksperimen/ser_inesco/<waktu>/` (diabaikan git).

### Prasyarat

1. Dataset INESCO di `backend/data/inesco/` + `manifest.csv`:
   `python -m scripts.inesco_unduh` lalu `python -m scripts.inesco_validasi` (dari folder `backend`, venv backend).
2. `ffmpeg` di PATH.
3. Kernel: **venv lab** `backend\data\tts-lab\.venv\Scripts\python.exe` (Python 3.12). Sudah berisi PyTorch 2.11,
   scikit-learn, matplotlib, pandas, librosa, soundfile. **Belum berisi `ipykernel`**, yang dibutuhkan Jupyter/VS Code
   untuk memakai venv ini sebagai kernel:
   ```powershell
   backend\data\tts-lab\.venv\Scripts\pip.exe install ipykernel
   ```
   (VS Code biasanya menawarkan memasangnya otomatis saat kernel dipilih.) Tidak ada perubahan pada
   `requirements*.txt` dan tidak ada model pralatih yang diunduh. Venv backend (Python 3.14) tidak dipakai karena
   tidak berisi PyTorch.

### Menjalankan

- **VS Code**: buka `backend/notebooks/ser_training_inesco.ipynb` → *Select Kernel* → *Python Environments* →
  pilih `backend\data\tts-lab\.venv\Scripts\python.exe` → **Run All**.
- **Jupyter** (bila terpasang di venv lab): dari folder `backend`,
  `data\tts-lab\.venv\Scripts\python.exe -m jupyter lab notebooks/ser_training_inesco.ipynb`.

Notebook mencari folder `backend` sendiri dari folder kerja, jadi bisa dibuka dari mana pun di dalam repo.

### Konfigurasi yang bisa diubah (sel bagian 1)

| Nama | Bawaan | Arti |
|---|---|---|
| `EPOCHS` | 40 | batas maksimum epoch |
| `BATCH_SIZE` | 32 | ukuran batch |
| `LEARNING_RATE` | 1e-3 | learning rate AdamW (dibagi 2 bila val macro-F1 stagnan) |
| `WEIGHT_DECAY` | 1e-4 | regularisasi AdamW |
| `DROPOUT` | 0.3 | dropout sebelum lapisan akhir |
| `EARLY_STOP_PATIENCE` | 8 | berhenti bila val macro-F1 tidak naik selama N epoch |
| `EARLY_STOP_MIN_DELTA` | 0.002 | kenaikan minimum yang dihitung |
| `CROP_DETIK` | 1.5 | panjang potongan audio yang dilihat model |
| `N_MELS` | 64 | jumlah bin mel (mengubahnya membuat ulang cache) |
| `SPEC_AUGMENT`, `CMN_PER_UCAPAN`, `BOBOT_KELAS` | True | augmentasi, normalisasi per ucapan, bobot kelas |
| `PENUTUR_TRAIN` / `_VAL` / `_TEST` | fyat+mbaz / mdpa / fcim | pembagian per penutur |
| `RUN_LOSO` | False | tambahan leave-one-speaker-out (4 lipatan) |
| `EVAL_OPUS` | False | uji test juga lewat simulasi Opus 32 kbps |
| `DEVICE`, `N_THREADS` | "cpu", 4 | tetap CPU (GPU dipakai Ollama + F5-TTS) |

Jangan memilih `PENUTUR_TEST` berdasarkan hasil test (itu memakai test untuk tuning); pakai `RUN_LOSO`.

### Perkiraan resource (belum diukur; notebook belum pernah dijalankan)

| | Perkiraan |
|---|---|
| RAM puncak | ± 1,5–2 GB (log-mel ± 250 MB di memori, salinan saat menyimpan cache, PyTorch) |
| Ekstraksi fitur pertama | ± 3–6 menit (2.398 kali decode ffmpeg); berikutnya dari cache, beberapa detik |
| Training | ± 5–12 dtk per epoch di CPU 4 thread; early stopping biasanya 15–30 epoch → ± 2–6 menit |
| `RUN_LOSO = True` | + ± 10–30 menit |
| `EVAL_OPUS = True` | + ± 2–3 menit |
| Penyimpanan | cache log-mel ± 250–300 MB (sekali); per run < 2 MB (model ± 0,3 MB) |

## Baseline model produksi pada INESCO (skrip, bukan notebook)

Dari folder `backend`, dengan venv backend aktif (`.\.venv\Scripts\Activate.ps1`):

```powershell
python -m scripts.inesco_eval                  # kondisi asli  → data\inesco\hasil\baseline_asli.json + prediksi_asli.csv
python -m scripts.inesco_eval --kondisi opus   # kondisi Opus  → data\inesco\hasil\baseline_opus.json + prediksi_opus.csv
python -m scripts.inesco_eval --batas 30       # opsional: uji asap 30 file → *_asli_batas30.* (tidak menimpa hasil penuh)
```

Perkiraan: kondisi asli ± 5–10 menit, Opus ± 8–15 menit (CPU), RAM < 1 GB, hasil < 5 MB.
Setelah `prediksi_asli.csv` ada, notebook (bagian 10b) otomatis membandingkan model produksi dan model baru pada
file test yang sama.
