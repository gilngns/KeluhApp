# Atribusi Dataset & Model

Kode Keluh App berlisensi [MIT](../LICENSE). Dataset, bobot model, dan rekaman suara di bawah ini mengikuti lisensinya
masing-masing. Sebagian non-komersial; Keluh App dibuat untuk kompetisi dan riset, bukan produk komersial.
Arsip dataset lengkap tidak disertakan di repo ini, **tetapi sebagian materinya ada**:

- 13 berkas audio yang memuat cuplikan rekaman aktris "f" dari *Indonesian Emotional Speech* (lihat
  [Cuplikan rekaman di repo](#cuplikan-rekaman-di-repo));
- teks kalimat dan hasil olahan dari dataset **INESCO** di `backend/data/eksperimen/` dan `backend/data/inesco/hasil/`.

## Dataset emosi suara

- **RAVDESS**: Livingstone, S. R., & Russo, F. A. (2018). *The Ryerson Audio-Visual Database of Emotional Speech and
  Song (RAVDESS)*. PLoS ONE 13(5): e0196391. https://doi.org/10.1371/journal.pone.0196391.
  Data: https://doi.org/10.5281/zenodo.1188976 (CC BY-NC-SA 4.0).
- **CREMA-D**: Cao, H., Cooper, D. G., Keutmann, M. K., Gur, R. C., Nenkova, A., & Verma, R. (2014).
  *CREMA-D: Crowd-sourced Emotional Multimodal Actors Dataset*. IEEE Transactions on Affective Computing 5(4)
  (Open Database License).
- **IndoWaveSentiment**: Bustamin, A., Rizky, A. M., Warni, E., Areni, I. S., & Indrabayu (2024).
  *IndoWaveSentiment: Indonesian Audio Dataset for Emotion Classification* (Version 1). Mendeley Data.
  https://doi.org/10.17632/j9ytfdzy27.1 (CC BY 4.0). Universitas Hasanuddin. Kelas *disappointed* dipetakan ke *sad*.
- **Indonesian Emotional Speech** (hanya subset *Actor*): Amalia, A., Tanaka, V. A., Lydia, M. S., & Rangkuti, R. P.
  (2026). *Indonesian Emotional Speech from Counseling Sessions, University Students, and Theater Actors*
  (Version 1). Mendeley Data. https://doi.org/10.17632/d65tc8fwcg.1 (CC BY 4.0). Universitas Sumatera Utara.

- **INESCO** (dipakai untuk eksperimen riset): Anggrayni, E., Hatta, A. M., Arifianto, D., Wirawan, W., & Sarwono, J.
  (2026). *INESCO Dataset: Indonesian Expressive Speech Corpus for Emotion Speech Synthesis* (Version 1). Mendeley Data.
  https://doi.org/10.17632/hzrznx3xs5.1. Institut Teknologi Sepuluh Nopember dan Institut Teknologi Bandung.
  Lisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Yang ada di repo ini: teks kalimat dataset beserta
  pengelompokannya, metadata per berkas, fitur, prediksi, hasil transkripsi otomatis, dan laporan. Ini hasil olahan
  Keluh App; audio INESCO tidak disertakan.

## Model

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT, bobot Whisper dari OpenAI).
- [Qwen2.5](https://huggingface.co/Qwen) via [Ollama](https://ollama.com).
- Whisper di perangkat lewat [transformers.js](https://github.com/huggingface/transformers.js) (Apache-2.0).

## Suara "Pesan untukmu"

- **F5-TTS**: Chen, Y., dkk. (2024). *F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching*.
  https://github.com/SWivid/F5-TTS (kode MIT). Bobot Bahasa Indonesia:
  [Eempostor/F5-TTS-INDO-FINETUNE-V2](https://huggingface.co/Eempostor/F5-TTS-INDO-FINETUNE-V2) (**CC BY-NC 4.0**,
  non-komersial). Vocoder [Vocos](https://huggingface.co/charactr/vocos-mel-24khz) (MIT).
- **Rekaman referensi suara**: aktris "f" dari *Indonesian Emotional Speech* (Amalia dkk., 2026, lihat di atas),
  lisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Detail per berkas di `tts/suara/SUMBER.md`.

## Cuplikan rekaman di repo

Semua berasal dari subset *Actor*, aktris "f" (Amalia dkk., 2026, CC BY 4.0). Cuplikan sudah **diubah** dari aslinya:
dipotong, sebagian digabung dua klip, mono 24 kHz.

| Folder | Berkas | Perubahan tambahan | Rincian |
|---|---:|---|---|
| `tts/suara/` | 4 | | `tts/suara/SUMBER.md` |
| `backend/data/tts-lab/suara/` | 3 | salinan identik tiga berkas di `tts/suara/` | `SUMBER.md` di folder itu |
| `backend/data/tts-lab/suara/_bersih/` | 3 | pengurangan derau, penyesuaian puncak, hening di ujung | `../SUMBER.md` |
| `backend/data/tts-lab/ref/` | 3 | referensi versi lama; `ref_D_santai` identik dengan `netral` | `SUMBER.md` di folder itu |

## Audio sintetis

Audio lain di `backend/data/tts-lab/` adalah keluaran uji. Sesuai catatan di `riset/README.md`, audio itu dibuat dengan
F5-TTS memakai suara aktris "f" sebagai referensi, sehingga **menirukan suara orang nyata**; itu bukan ucapan asli sang
aktris. Asal `riset/audio/duh.wav` belum terverifikasi.

Lisensi CC BY 4.0 (rekaman) dan CC BY-NC 4.0 (model) **tidak dengan sendirinya merupakan izin sang aktris untuk
peniruan suaranya**. Izin tersebut **belum terverifikasi**.
