# Checklist hasil TASK 15

Keterangan: ✅ berhasil · ❌ gagal · ⏳ belum diuji (butuh manusia atau rekaman)

| Butir | Status | Catatan |
|---|---|---|
| Audit konsistensi dokumen TASK 14 | ✅ | 23 temuan (T1–T23) |
| Checklist dan lembar persiapan simulasi | ✅ | `CHECKLIST_SIMULASI.md`, `PERSETUJUAN_SIMULASI.md`, lembar urutan KSIM1/KSIM2 |
| Persetujuan internal ditandatangani | ⏳ | belum ada |
| Penanggung jawab data dan tanggal hapus | ⏳ | belum diputuskan |
| `ffmpeg` / `ffprobe` tersedia | ✅ | versi 9.1 |
| Mikrofon laptop terdeteksi dan mendukung 48 kHz 16-bit | ✅ | daftar perangkat saja; **tidak merekam** |
| Rekaman WAV PCM dari laptop | ⏳ | belum direkam |
| Perekam bawaan laptop menyimpan WAV | ⏳ | Windows Sound Recorder 11.2607 terpasang; kemampuan WAV belum diverifikasi |
| Rekaman WAV PCM dari ponsel | ⏳ | ponsel dan aplikasinya belum diketahui |
| Perintah pemeriksaan `ffprobe`/`astats` | ✅ | dicoba pada satu berkas dataset publik (bukan rekaman pilot) |
| Pemotongan akurat tanpa kehilangan | ✅ (dengan koreksi) | `-c copy` meleset 36 ms; enkode PCM identik per sampel |
| Naskah dilaksanakan manusia | ⏳ | |
| Kartu situasi dan urutan diuji | ⏳ | urutan KSIM1/2 sudah dibuat |
| Metadata diisi dari rekaman nyata | ⏳ | `metadata_simulasi.csv` **sengaja tidak dibuat** karena tidak ada rekaman |
| Template metadata mencukupi | ❌ | kolom kurang (T6–T8) |
| Anotasi buta | ❌ | nama berkas membocorkan emosi (T1) |
| Alur anotasi diuji manusia | ⏳ | |
| Folder data aman (enkripsi, akses) | ❌ | enkripsi mati; akses grup lain (T2) |
| Pencegahan unggah ke GitHub | ❌ | `.gitignore` tidak cukup (T3) |
| Cadangan terenkripsi | ❌ | tidak ada |
| Prosedur penghapusan jelas | ❌ sebagian | konflik take dan berkas asli (T9) |
| Pengukuran waktu dan ukuran nyata | ⏳ | belum ada angka aktual |
| Tidak ada perubahan produksi, data lama, atau EMSE-1 | ✅ | diperiksa dengan hash |
| Tidak ada audio direkam, dibuat, atau diunggah | ✅ | berkas potongan uji alat (dari dataset publik) hanya di folder sementara dan sudah dihapus |
