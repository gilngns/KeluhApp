# Prosedur anotasi buta (v1.1, draf)

Untuk **pengelola data**. Anotator tidak perlu dan tidak boleh melihat dokumen kerja di folder rahasia. Hanya memakai PowerShell dan ffmpeg yang sudah ada; tidak ada aplikasi tambahan.

## 1. Yang boleh dilihat siapa

| Berkas | Pengelola data | Anotator | Peserta |
|---|---|---|---|
| `raw/` (berkas blok asli) | ya | **tidak** | hanya rekamannya bila diminta |
| `metadata/manifest_rahasia.csv`, `potong.csv`, `metadata.csv`, `participants.csv` | ya | **tidak** | tidak |
| `processed/<recording_id>.wav` | ya | hanya salinan dalam paketnya | tidak |
| `paket_<anotator>/audio/` dan lembarnya | ya | paketnya sendiri | tidak |
| Lembar anotator lain | ya | **tidak** | tidak |

## 2. Identitas rekaman

- `recording_id` = `R` + 8 karakter acak (tanpa 0, 1, I, L, O). Tidak memuat peserta, kalimat, emosi, perangkat, atau urutan.
- Hubungan `recording_id` → `participant_id`, `sentence_id`, `emotion_prompt` hanya ada di `manifest_rahasia.csv` ([template](manifest_rahasia_template.csv)).
- Dua rekaman perangkat dari ucapan yang sama mendapat `recording_id` berbeda; keterkaitannya hanya di manifest.

## 3. Sumber bocoran yang harus ditutup

| Bocoran | Penutup |
|---|---|
| Nama berkas atau folder memuat emosi | nama acak; paket hanya berisi folder `audio/` |
| Stempel waktu berkas mengikuti urutan blok | diseragamkan oleh skrip paket |
| Tag di dalam WAV (judul, tanggal, perekam) | dibuang saat memotong |
| Fasilitator menyebut emosi di rekaman | sebut nomor blok saja; potongan tidak memuat suara fasilitator |
| Anotator hadir saat sesi, atau melihat lembar urutan peserta itu | dilarang |
| Anotator membuka folder data atau repositori kerja berisi manifest | folder data di luar repositori; anotator hanya menerima paket |
| Suara emosi lain yang sama dikenali lewat urutan | urutan lembar diacak per anotator |

Yang tidak bisa ditutup: anotator tahu rancangan (empat emosi, 16 kalimat) dan mungkin mengenali suara rekan. Catat sebagai keterbatasan.

## 4. Langkah

1. Isi `metadata/potong.csv` dari catatan sesi. Kolom: `raw_file,start_s,end_s,participant_id,sentence_id,emotion_prompt,device_type,take_number,session_id,block_order`. Angka detik memakai **titik** (mis. `12.50`) dan berkas disimpan dengan pemisah **koma** (Excel berbahasa Indonesia bisa memakai titik koma; pakai penyunting teks).
2. Simpan skrip A sebagai `potong_buta.ps1` di luar repositori, jalankan **sekali** per `potong.csv`: `.\potong_buta.ps1 -Data <folder-data>`. Menjalankan ulang membuat ID baru dan baris ganda.
3. Jalankan QC ([checklist](CHECKLIST_PEREKAMAN.md) bagian D) pada `processed/`.
4. Untuk tiap anotator: `.\paket_anotator.ps1 -Data <folder-data> -Anotator A1 -Tujuan <folder-paket_A1> -Perangkat hp`. `-Perangkat` = perangkat yang dianotasi.
5. Serahkan paket lewat media terenkripsi, atau anotator bekerja di laptop pengelola data sementara folder rahasia tidak ter-mount atau tertutup. **Jangan** lewat chat, email, atau cloud.
6. Anotator mengisi lembar sendiri-sendiri, tanpa berdiskusi sampai kedua lembar diserahkan.
7. Setelah kedua lembar diserahkan: salin ke `annotations/` sebagai hanya-baca dan catat SHA-256. **Baru** boleh digabung dengan manifest.
8. Konflik diselesaikan menurut bagian 5. Setelah label akhir dikunci, pengelola data mengisi `metadata.csv` (`emotion_prompt`, `perceived_emotion`, dst.).
9. Minta anotator menyerahkan atau menghapus paketnya; catat tanggalnya.

## 5. Adjudikasi

- Item konflik (lihat [pedoman](PEDOMAN_ANOTASI.md) bagian 7) dikirim ke **adjudikator** sebagai paket baru yang berisi item itu saja, dibuat dengan cara yang sama.
- Adjudikator tidak melihat label sebelumnya maupun manifest.
- **Pengelola data tidak boleh menjadi anotator atau adjudikator** karena mengetahui instruksi emosi.
- Bila belum ada adjudikator, item tetap berstatus `konflik` dan tidak diberi label akhir.

## 6. Skrip

Diuji 3 Desember 2026 pada salinan sementara satu berkas dataset publik (bukan rekaman peserta): ID acak, tag judul terbuang, stempel waktu seragam, lembar tanpa emosi atau kode peserta. **Belum diuji dengan manusia.** `Get-Random` cukup untuk pengacakan ini, bukan untuk keperluan kriptografi.

### A. `potong_buta.ps1`
```powershell
# Dijalankan pengelola data saja, di dalam volume terenkripsi.
param([Parameter(Mandatory)][string]$Data)
$ErrorActionPreference = 'Stop'
$huruf = '23456789ABCDEFGHJKMNPQRSTUVWXYZ'
$manifest = "$Data\metadata\manifest_rahasia.csv"
$dipakai = @{}
if (Test-Path $manifest) { Import-Csv $manifest | ForEach-Object { $dipakai[$_.recording_id] = 1 } }
New-Item -ItemType Directory -Force "$Data\processed" | Out-Null
foreach ($b in Import-Csv "$Data\metadata\potong.csv") {
    do { $id = 'R' + -join (1..8 | ForEach-Object { $huruf[(Get-Random -Maximum $huruf.Length)] }) } while ($dipakai[$id])
    $dipakai[$id] = 1
    $masuk = Join-Path $Data $b.raw_file
    $codec = (ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 $masuk).Trim()
    if ($codec -notlike 'pcm_*') { throw "Bukan PCM: $masuk ($codec)" }
    $keluar = "$Data\processed\$id.wav"
    ffmpeg -v error -n -i $masuk -ss $b.start_s -to $b.end_s -map_metadata -1 -fflags +bitexact -flags:a +bitexact -c:a $codec $keluar
    if ($LASTEXITCODE -ne 0) { throw "ffmpeg gagal: $masuk" }
    [pscustomobject]@{
        recording_id = $id; participant_id = $b.participant_id; sentence_id = $b.sentence_id
        emotion_prompt = $b.emotion_prompt; device_type = $b.device_type; take_number = $b.take_number
        session_id = $b.session_id; block_order = $b.block_order; raw_file = $b.raw_file
        start_s = $b.start_s; end_s = $b.end_s; sha256 = (Get-FileHash $keluar -Algorithm SHA256).Hash
    } | Export-Csv $manifest -Append -NoTypeInformation -Encoding UTF8
}
```

### B. `paket_anotator.ps1`
```powershell
# Membuat paket untuk satu anotator: hanya audio bernama recording_id dan lembar kosong.
param([Parameter(Mandatory)][string]$Data, [Parameter(Mandatory)][string]$Anotator,
      [Parameter(Mandatory)][string]$Tujuan, [string]$Perangkat = 'hp')
$ErrorActionPreference = 'Stop'
if (Test-Path $Tujuan) { throw "Folder tujuan sudah ada: $Tujuan" }
New-Item -ItemType Directory "$Tujuan\audio" | Out-Null
$ids = Import-Csv "$Data\metadata\manifest_rahasia.csv" | Where-Object device_type -eq $Perangkat |
       ForEach-Object recording_id
$acak = $ids | Get-Random -Count @($ids).Count
$tetap = Get-Date '2000-01-01'
$no = 0
$lembar = foreach ($id in $acak) {
    Copy-Item "$Data\processed\$id.wav" "$Tujuan\audio\$id.wav"
    $f = Get-Item "$Tujuan\audio\$id.wav"; $f.CreationTime = $tetap; $f.LastWriteTime = $tetap; $f.LastAccessTime = $tetap
    $no++
    [pscustomobject]@{ annotation_id = "$Anotator-$no"; recording_id = $id; annotator_id = $Anotator
        label = ''; confidence = ''; valence = ''; arousal = ''; reason_if_unclear = ''
        replay_count = ''; annotation_date = ''; notes = '' }
}
$lembar | Export-Csv "$Tujuan\lembar_$Anotator.csv" -NoTypeInformation -Encoding UTF8
```
