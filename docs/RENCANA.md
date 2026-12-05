# Rencana kerja sampai pengumpulan (18 Desember 2026, 23.59 WIB)

Kode inti sudah ada di repo ini. Training sudah selesai dan tidak diulang. Sisa pekerjaan: deploy, uji pengguna, dan video.

| Tanggal | Anggota 1 (Frontend & UI/UX) | Anggota 2 (AI & Prompt) | Anggota 3 (Backend & DevOps) |
|---|---|---|---|
| 4–7 Des | Poles visual (lihat daftar di bawah), uji rekam di Chrome/Safari/HP Android | Uji 20–30 transkrip curhat Indonesia ke LLM, perbaiki prompt & pola distorsi | Siapkan VPS, jalankan `setup_vps.sh`, `scripts/bench.py`, pilih model (3b vs 1.5b) |
| 8–11 Des | Uji aksesibilitas (keyboard, kontras, screen reader) | Rekam 10–20 klip sukarelawan (dengan izin) untuk cek kewajaran skor | Monitoring RAM saat 2–3 pengguna bersamaan, set swap/limit |
| 12–14 Des | Uji 5 pengguna, catat kebingungan | Siapkan angka metrik & latensi untuk slide | Freeze fitur, rapikan repo, CI hijau |
| 15–17 Des | Bantu video | Bantu video | Rekam & edit video demo |
| 18 Des | Kumpulkan: link hosting, link GitHub, video Google Drive (cek akses publik!) | | |

## Ide poles visual (Best Visual Aesthetics)

- Nuvo adalah identitas visual: pastikan ekspresinya di kartu hasil terasa menanggapi cerita.
- Rapikan kartu hasil di ruang curhat (hierarki, jarak, mode biru tua) di layar HP.

## Naskah video demo (± 3 menit)

1. **Masalah (20 dtk):** burnout anak muda, curhat ke chatbot publik = risiko privasi.
2. **Demo rekam (40 dtk):** buka situs di HP, tekan mikrofon, bercerita (siapkan naskah yang memuat
   "selalu gagal", "pasti dosen mikir aku bodoh", "seharusnya aku…").
3. **Kartu hasil (60 dtk):** sudut pandang lain, langkah kecil, "Pesan untukmu" bersuara, perasaan yang terdengar,
   rincian skor suara vs kata. Hasil butuh ±1 menit di server tanpa GPU: potong di video, katakan apa adanya.
4. **Privasi (30 dtk):** tunjukkan dialog persetujuan, tombol "Hapus cerita ini dari server", dan buktikan `GET`
   sesi mengembalikan 404. Tunjukkan Nginx `access_log off`.
5. **Teknis (30 dtk):** diagram arsitektur dari README, metrik CV per pembicara, angka latensi dari bench.
