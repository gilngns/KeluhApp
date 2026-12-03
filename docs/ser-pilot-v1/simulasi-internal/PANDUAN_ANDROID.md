# Panduan perekaman dengan ponsel Android (v1.1, draf)

Status: **aplikasi perekam BELUM DITENTUKAN**; merek, model, dan versi Android belum diketahui. Belum ada rekaman uji. Panduan ini tidak mengasumsikan kemampuan aplikasi tertentu.

> Rekaman uji pun adalah rekaman suara: lakukan hanya sesudah [gerbang keamanan](../CHECKLIST_PEREKAMAN.md) terpenuhi dan dengan persetujuan orang yang suaranya direkam.

## 1. Kriteria aplikasi (periksa aplikasi yang **sudah terpasang**; jangan memasang yang baru tanpa persetujuan)

| Kriteria | Wajib? | Cara memeriksa |
|---|---|---|
| Menyimpan **WAV PCM** | wajib | menu format di pengaturan aplikasi; buktikan dengan `ffprobe`, jangan percaya ekstensi |
| Sample rate 48000 (atau 44100) bisa dipilih atau menjadi bawaan | wajib hasilnya ≥ 44100 | pengaturan, lalu `ffprobe` |
| Mono | disarankan (protokol: mono) | bila hanya stereo, catat dan putuskan dulu; master tidak diubah |
| Peredam bising, gain otomatis, efek bisa dimatikan | disarankan | pengaturan; bila tidak bisa, catat |
| **Tidak mengunggah otomatis** | wajib | matikan sinkron/cadangan di aplikasi; periksa cadangan Google dan galeri/berkas ponsel; periksa izin aplikasi |
| Berkas disimpan di folder yang bisa disalin lewat kabel dan bisa dihapus | wajib | lihat folder lewat USB |
| Tanpa akun, tanpa transkripsi daring | wajib dimatikan | pengaturan |
| Gratis, tanpa pembelian | wajib | |

Bila tidak ada aplikasi terpasang yang bisa WAV: **berhenti**, catat, dan minta keputusan. Merekam m4a lalu mengubahnya ke WAV **tidak** menghasilkan master yang sah.

## 2. Catat sebelum uji

Merek dan model ponsel · versi Android · nama dan versi aplikasi · format, sample rate, kanal yang dipilih · pemrosesan yang bisa/tidak bisa dimatikan · mikrofon (bawaan/earphone). Isikan ke [sessions_template.csv](../sessions_template.csv).

## 3. Persiapan ponsel

- [ ] Kunci layar aktif; periksa di pengaturan bahwa penyimpanan ponsel terenkripsi (jangan diasumsikan).
- [ ] Mode pesawat aktif selama merekam; sinkron dan cadangan otomatis untuk folder rekaman mati **sebelum** jaringan dinyalakan lagi.
- [ ] Notifikasi dan dering mati; baterai dan ruang cukup (±35 MB per 6 menit WAV 48 kHz 16-bit mono).
- [ ] Jarak ±20–30 cm, mikrofon tidak tertutup, ponsel diletakkan diam.

## 4. Pindahkan dan periksa (di laptop)

1. Sambungkan kabel USB (mode transfer berkas). **Jangan** lewat chat, email, atau cloud.
2. Salin langsung ke `raw/` di volume terenkripsi.
3. Periksa:
```powershell
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,bits_per_sample -show_entries format=duration,size:format_tags -of default=noprint_wrappers=1 "<berkas>"
ffmpeg -hide_banner -nostats -i "<berkas>" -af astats=metadata=0 -f null -
Get-FileHash "<berkas>" -Algorithm SHA256
```

| Hasil | Lolos bila |
|---|---|
| `codec_name` | `pcm_s16le`, `pcm_s24le`, atau `pcm_f32le` |
| `sample_rate` | 48000 atau 44100 |
| `channels` | 1 |
| `size` | kira-kira `durasi × sample_rate × channels × byte per sampel`, dan sama dengan ukuran di ponsel |
| `Peak level dB` | ucapan wajar sekitar −12 sampai −6; tidak 0 |
| Hening | derau latar rendah; peredam agresif biasanya terlihat sebagai hening yang hampir nol sempurna (perlu didengar untuk memastikan) |
| `format_tags` | catat bila memuat lokasi, nama, atau tanggal; tag dibuang pada potongan, master tidak diubah |

Berkas ber-WAV tidak menjamin mikrofon merekam tanpa pemrosesan atau tanpa konversi di dalam ponsel; catat sebagai keterbatasan.

4. Sesudah hash dan ukuran cocok, **hapus rekaman dari ponsel**, termasuk folder sampah aplikasi/galeri. Periksa tidak ada salinan di cadangan awan.
