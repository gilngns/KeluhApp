<p align="center">
  <img src="frontend/public/logo-keluh.svg" alt="Logo Keluh App" width="96"/>
</p>

<h1 align="center">Keluh App</h1>

<p align="center">
  <strong>Cerita aja, Awan dengerin.</strong><br/>
  Aplikasi refleksi diri berbasis suara. Tanpa akun, tanpa dihakimi.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/lisensi-MIT-2b7a80" alt="Lisensi MIT"/></a>
  <a href="https://github.com/gilngns/KeluhApp/actions/workflows/ci.yml"><img src="https://github.com/gilngns/KeluhApp/actions/workflows/ci.yml/badge.svg" alt="CI"/></a>
  <img src="https://img.shields.io/badge/PWA-siap%20dipasang-72d9cc" alt="PWA"/>
  <img src="https://img.shields.io/badge/SDG-3%20Good%20Health-4C9F38" alt="SDG 3"/>
</p>

<p align="center">
  <img src="docs/images/keluh-banner.png" alt="Keluh App di tiga layar HP" width="100%"/>
</p>

## Tentang

Kadang kita cuma butuh tempat untuk bercerita. Di Keluh, kamu bercerita 30–45 detik ke Awan.
Keluh membaca ketegangan di nada suaramu dan pola pikir di kata-katamu, lalu memberi satu cara lain untuk melihatnya.

## Tampilan

<table>
  <tr>
    <td align="center"><img src="docs/images/hp-hero.png" width="220" alt="Landing"/><br/><sub>Landing</sub></td>
    <td align="center"><img src="docs/images/hp-coba.png" width="220" alt="Coba satu kalimat"/><br/><sub>Coba satu kalimat</sub></td>
    <td align="center"><img src="docs/images/hp-napas.png" width="220" alt="Latihan napas"/><br/><sub>Napas bareng Awan</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/hp-ruang.png" width="220" alt="Ruang curhat"/><br/><sub>Ruang curhat</sub></td>
    <td align="center"><img src="docs/images/hp-chat.png" width="220" alt="Percakapan"/><br/><sub>Percakapan</sub></td>
    <td align="center"><img src="docs/images/hp-stat.png" width="220" alt="Statistik mood"/><br/><sub>Statistik mood</sub></td>
  </tr>
</table>

## Fitur

<table>
  <tr>
    <td width="33%"><b>🎙️ Cerita lewat suara</b><br/><sub>Atau tulisan. Live caption ditranskripsi di perangkat.</sub></td>
    <td width="33%"><b>🧠 Analisis suara & kata</b><br/><sub>Ketegangan nada suara plus 10 pola distorsi kognitif.</sub></td>
    <td width="33%"><b>💬 Kartu reframing</b><br/><sub>Sudut pandang baru, bisa dibaca atau didengarkan.</sub></td>
  </tr>
  <tr>
    <td><b>📊 Statistik mood</b><br/><sub>Perjalanan 7 hari dan rem jeda sebelum belanja impulsif.</sub></td>
    <td><b>🌬️ Napas bareng Awan</b><br/><sub>Latihan 4-4-6 untuk yang belum siap bercerita.</sub></td>
    <td><b>🔒 Privasi dulu</b><br/><sub>AI di server sendiri, sesi hanya di RAM, bisa dipasang di HP.</sub></td>
  </tr>
</table>

## Cara Pakai

1. Buka Keluh App, tekan **Mulai cerita**.
2. Ketuk bar suara dan bercerita 30–45 detik, atau ketik di kolom bawah.
3. Baca atau dengarkan balasan Awan.
4. Pasang di HP lewat menu browser → *Tambahkan ke layar utama*.

<sub>Di versi ini, balasan di ruang curhat masih contoh. Analisis lengkap berjalan di backend.</sub>

## Menjalankan

Butuh Python 3.10+, Node.js 20+, FFmpeg, dan Ollama.

```bash
git clone https://github.com/gilngns/KeluhApp.git && cd KeluhApp
ollama pull qwen2.5:3b
./dev.sh setup && ./dev.sh      # Windows: .\dev.ps1 setup  lalu  .\dev.ps1
```

Lalu buka **http://localhost:3000**.

<p>
  📄 <a href="docs/TEKNIS.md">Detail teknis</a> ·
  📚 <a href="docs/ATRIBUSI.md">Atribusi dataset & model</a> ·
  🧪 <a href="backend/ml/README.md">Model emosi</a> ·
  🛡️ <a href="SECURITY.md">Keamanan</a>
</p>

## Tim

<table>
  <tr>
    <td align="center" width="200">
      <a href="https://github.com/gilngns"><img src="https://github.com/gilngns.png" width="80" alt="gilngns"/><br/><b>gilngns</b></a><br/>
      <sub>AI Engineer</sub>
    </td>
    <td align="center" width="200">
      <a href="https://github.com/azbytex"><img src="https://github.com/azbytex.png" width="80" alt="azbytex"/><br/><b>azbytex</b></a><br/>
      <sub>Frontend Engineer, UI/UX Desainer</sub>
    </td>
  </tr>
</table>

## Lisensi

[MIT](LICENSE) untuk kode. Dataset dan model mengikuti lisensinya masing-masing ([atribusi](docs/ATRIBUSI.md)).

---

<p align="center">
  <sub>Keluh adalah alat refleksi diri, bukan diagnosis. Butuh bantuan sekarang?
  <a href="https://www.healing119.id/">Healing119</a>, <b>119 ext 8</b> (24 jam).</sub>
</p>

<p align="center">
  <strong>Tidak semua hal harus dipendam sendiri.</strong><br/>
  <sub>Techcomfest 2027 · Smart Lifestyle & Digital Wellbeing · SDG 3</sub>
</p>
