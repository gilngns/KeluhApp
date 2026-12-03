# Sumber suara referensi

Semua dari aktris perempuan **"f"** pada dataset:

> Amalia, A., Tanaka, V. A., Lydia, M. S., & Rangkuti, R. P. (2026). *Indonesian Emotional Speech from Counseling
> Sessions, University Students, and Theater Actors* (Version 1). Mendeley Data. https://doi.org/10.17632/d65tc8fwcg.1
> Lisensi: CC BY 4.0. Universitas Sumatera Utara.

| File | Emosi suara | Klip asli (subset Actor) |
|---|---|---|
| `netral.wav` | netral & hangat | `f/01/f_50_neutral.wav` + `f/01/f_05_neutral.wav` |
| `senang.wav` | senang (kalem, ikut senang untuk orang lain) | `f/02/f_48_happiness.wav` + `f/02/f_14_happiness.wav` |
| `sedih.wav` | sedih (lirih) | `f/03/f_14_sadness.wav` saja (dipotong di batas kata Whisper, 7,0 dtk) |
| `seru.wav` | seruan senang | `f/02/f_35_happiness.wav` + `f/02/f_45_happiness.wav` |

`sedih.wav` sempat dari f_37 + f_58, diganti 1 Des 2026: tempo bicaranya 19 huruf/dtk, terlalu cepat; saat
diperlambat F5 "membocorkan" kata referensi ("sia-sia aja") ke hasil.

Diolah: hening awal/akhir dipotong, digabung dengan jeda 0,3–0,4 dtk, diubah ke mono 24 kHz.
`seru.wav` dibuat oleh `backend/data/tts-lab/riset/skrip/buat_ref_seru.py`: tiap klip di-mono-kan, diubah ke 24 kHz,
hening tepinya dipotong, digabung dengan jeda 0,35 dtk, lalu puncaknya disetel ke 0,95.

Saat layanan suara dijalankan, `tts/engine.py` membuat versi yang dikurangi deraunya di `_bersih/` (tidak di-commit).

Teks di `.txt` adalah transkrip Whisper yang dikoreksi manual (F5-TTS butuh teks referensi yang cocok).

Catatan etika: aktris merekam untuk riset emosi suara, bukan khusus TTS. Lisensi CC BY 4.0 mengizinkan adaptasi
dengan atribusi; atribusi ini wajib ikut di README dan halaman `/tentang/` bila suaranya dipakai di aplikasi.

Model TTS: Eempostor/F5-TTS-INDO-FINETUNE-V2 (CC BY-NC 4.0, non-komersial) di atas SWivid/F5-TTS.

## Verifikasi dan lisensi (3 Desember 2026)

Potongan gelombang berkas di folder ini dicocokkan dengan klip sumber pada salinan dataset lokal (SHA-256 klip sumber
sama dengan `file_list.csv` rilis); hasilnya sesuai tabel di atas. Lisensi rekaman:
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Izin sang aktris untuk peniruan suara (kloning/TTS):
**belum terverifikasi**; lisensi dataset tidak dengan sendirinya memberikannya.
