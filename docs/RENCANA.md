# Rencana kerja sampai pengumpulan (18 Desember 2026, 23.59 WIB)

Kode inti sudah ada di repo ini. Sisa pekerjaan adalah data nyata, deploy, uji pengguna, dan video.

| Tanggal | Anggota 1 (Frontend & UI/UX) | Anggota 2 (AI & Prompt) | Anggota 3 (Backend & DevOps) |
|---|---|---|---|
| 1–3 Des | Jalankan lokal, uji rekam di Chrome/Safari/HP Android | Unduh RAVDESS + TESS (+ CREMA-D), jalankan training, simpan metrik | Siapkan VPS, DuckDNS, jalankan `setup_vps.sh` |
| 4–7 Des | Poles visual (lihat daftar di bawah), uji mobile | Uji 20–30 transkrip curhat Indonesia ke LLM, perbaiki prompt & pola distorsi | `scripts/bench.py` di VPS, pilih model (3b vs 1.5b) berdasarkan angka |
| 8–11 Des | Uji aksesibilitas (keyboard, kontras, screen reader) | Rekam 10–20 klip sukarelawan (dengan izin) untuk cek kewajaran skor | Monitoring RAM saat 2–3 pengguna bersamaan, set swap/limit |
| 12–14 Des | Uji 5 pengguna, catat kebingungan | Finalisasi `emotion.metrics.json` untuk slide | Freeze fitur, rapikan repo, CI hijau |
| 15–17 Des | Bantu video | Bantu video | Rekam & edit video demo |
| 18 Des | Kumpulkan: link hosting, link GitHub, video Google Drive (cek akses publik!) | | |

## Ide poles visual (Best Visual Aesthetics)

- Foto/ilustrasi tidak diperlukan; riak air adalah identitas visual. Pertimbangkan riak di dashboard
  juga merespons saat tombol "Bacakan" aktif.
- Transisi satu kali saat dashboard pertama muncul (lingkaran cermin "mengembang").
- Mode gelap untuk curhat malam hari (palet sudah berbasis variabel CSS di `app/globals.css`).

## Naskah video demo (± 3 menit)

1. **Masalah (20 dtk):** burnout anak muda, curhat ke chatbot publik = risiko privasi.
2. **Demo rekam (40 dtk):** buka situs di HP, tekan mikrofon, bercerita (siapkan naskah yang memuat
   "selalu gagal", "pasti dosen mikir aku bodoh", "seharusnya aku…").
3. **Dashboard (60 dtk):** dua lingkaran suara vs kata, grafik naik-turun, highlight kalimat, kartu
   reframing, tombol Bacakan, tulis versi sendiri.
4. **Privasi (30 dtk):** tunjukkan `/api/health`, lalu tekan "Akhiri sesi" dan buktikan `GET` sesi
   mengembalikan 404. Tunjukkan Nginx `access_log off`.
5. **Teknis (30 dtk):** diagram arsitektur dari README, metrik CV per pembicara, angka latensi dari bench.
