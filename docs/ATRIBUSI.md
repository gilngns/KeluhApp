# Atribusi Dataset & Model

Kode Keluh App berlisensi [MIT](../LICENSE). Dataset, bobot model, dan rekaman suara di bawah ini mengikuti lisensinya
masing-masing. Sebagian non-komersial; Keluh App dibuat untuk kompetisi dan riset, bukan produk komersial.
Dataset tidak didistribusikan ulang di repo ini.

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

## Model

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT, bobot Whisper dari OpenAI).
- [Qwen2.5](https://huggingface.co/Qwen) via [Ollama](https://ollama.com).
- Whisper di perangkat lewat [transformers.js](https://github.com/huggingface/transformers.js) (Apache-2.0).

## Suara "Pesan untukmu"

- **F5-TTS**: Chen, Y., dkk. (2024). *F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching*.
  https://github.com/SWivid/F5-TTS (kode MIT). Bobot Bahasa Indonesia:
  [Eempostor/F5-TTS-INDO-FINETUNE-V2](https://huggingface.co/Eempostor/F5-TTS-INDO-FINETUNE-V2) (**CC BY-NC 4.0**,
  non-komersial). Vocoder [Vocos](https://huggingface.co/charactr/vocos-mel-24khz) (MIT).
- **Rekaman referensi suara** (`tts/suara/`): aktris "f" dari *Indonesian Emotional Speech* (Amalia dkk., 2026,
  CC BY 4.0), dipotong dan dibersihkan dari derau. Detail per file di `tts/suara/SUMBER.md`.
