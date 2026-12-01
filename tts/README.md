# Layanan suara "Pesan untukmu"

F5-TTS Bahasa Indonesia yang membacakan pesan teman setelah curhat. Jalan sebagai proses terpisah di
`127.0.0.1:8100`; backend memanggilnya lewat HTTP. Bila layanan ini tidak jalan, pesan tetap tampil sebagai teks.

Butuh GPU NVIDIA (diuji di RTX 3050 Ti 4 GB: ±5–8 dtk per kalimat). Di CPU bisa jalan, tapi sangat lambat.

## Pasang (sekali)

Python **3.12** (torch belum mendukung 3.14). Dari folder `tts/`:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip.exe install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\pip.exe install -r requirements.txt
.venv\Scripts\python.exe unduh_model.py      # ±1,9 GB: model F5 Indonesia, vocoder, Whisper pemeriksa
```

Setelah itu `.\dev.ps1` (dari folder proyek) otomatis menyalakan layanan ini bersama backend dan frontend.

Coba suara tanpa aplikasi: `.venv\Scripts\python.exe engine.py demo` → `contoh/emosi_*.wav`.

## Cara kerja singkat

- `engine.py`: naskah bertag (`[sedih] … [netral] … [hangat] …`) → kalimat. Tiap emosi punya rekaman referensi,
  kecepatan, dan jeda sendiri (setel di `EMOSI`). Tiap kalimat didengar ulang Whisper; kalimat yang salah ucap,
  kehilangan kata "nggak", atau kebocoran kata dari referensi dibuat ulang (maks. 4 kali).
- `server.py`: `/speak` (satu kalimat bertag → WAV) dan `/parse` (melihat pemotongan). Satu kalimat pada satu
  waktu di GPU. Kalimat baku aplikasi (`tetap: true`) disimpan di memori, isi curhatan tidak pernah.
- GPU 4 GB tidak muat model LLM (Ollama) dan F5 sekaligus: backend melepas model LLM dari VRAM sebelum
  menyuarakan pesan (diukur: 303 dtk per kalimat bila tidak dilepas, ±6 dtk bila dilepas).
- Tanda khusus dari penulis pesan: `…` = jeda sejenak (±0,6 dtk), `~` di akhir = diucapkan pelan & menggantung.

## Privasi

Hanya mendengar di 127.0.0.1. Tidak ada log isi teks (access log mati, cetakan teks F5 dibungkam). Audio dibuat di
memori dan langsung dikirim ke backend, tidak ditulis ke disk.

## Lisensi

Model `Eempostor/F5-TTS-INDO-FINETUNE-V2` berlisensi **CC BY-NC 4.0 (non-komersial)**. Rekaman referensi di `suara/`
berlisensi CC BY 4.0, lihat `suara/SUMBER.md`.
