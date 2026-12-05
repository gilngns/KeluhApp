# Atribusi Dataset & Model

Kode Keluh App berlisensi [MIT](../LICENSE). Dataset, bobot model, dan layanan di bawah ini mengikuti lisensinya
masing-masing. Sebagian non-komersial; Keluh App dibuat untuk kompetisi dan riset, bukan produk komersial.
Dataset tidak disertakan di repo ini. Versi lama repo (sebelum perapian 4 Desember 2026) sempat memuat cuplikan
rekaman aktris dari *Indonesian Emotional Speech* dan hasil olahan INESCO; keduanya masih ada di histori git.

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
  Lisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Ringkasan hasilnya di `docs/RISET.md`.

## Model

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT, bobot Whisper dari OpenAI).
- [Qwen2.5](https://huggingface.co/Qwen) via [Ollama](https://ollama.com).
- [Gemma 3 4B](https://ollama.com/library/gemma3) untuk jawaban obrolan, tunduk pada
  [Gemma Terms of Use](https://ai.google.dev/gemma/terms).

## Suara "Pesan untukmu"

- **ElevenLabs** (https://elevenlabs.io), model Eleven v3 (suara bawaan Jessica), dipakai di versi online. Hanya teks pesan balasan yang
  dikirim. Rekaman sapaan di
  `frontend/public/suara/` juga dibuat dengan layanan ini. Paket gratis ElevenLabs mewajibkan atribusi dan tidak untuk penggunaan komersial.
