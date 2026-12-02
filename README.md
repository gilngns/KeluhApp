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

## Apa itu Keluh?

Kadang kita cuma butuh tempat untuk bercerita. Di Keluh, kamu bercerita 30–45 detik ke Awan, lalu Keluh membaca
ketegangan di nada suaramu dan pola pikir di kata-katamu, kemudian memberi satu cara lain untuk melihatnya.

| Cerita | Dengarkan | Pahami | Lepaskan |
|:---:|:---:|:---:|:---:|
| Lewat suara atau tulisan | Nada suara dan isi cerita dianalisis | Pola pikir yang menjebak ditandai | Dapat sudut pandang baru dan satu langkah kecil |

## Tampilan

<table>
  <tr>
    <td align="center"><img src="docs/images/hp-hero.png" width="220" alt="Landing"/><br/><sub>Landing: Awan bisa ditarik</sub></td>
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

- **Cerita lewat suara atau tulisan**, dengan live caption yang ditranskripsi langsung di perangkat.
- **Analisis suara dan kata**: ketegangan nada suara plus 10 pola distorsi kognitif (pendekatan CBT).
- **Kartu reframing** yang bisa dibaca atau didengarkan.
- **Statistik mood** 7 hari dan **Stress-Spend Shield**, rem jeda sebelum belanja impulsif.
- **Latihan napas** 4-4-6 bareng Awan, untuk yang belum siap bercerita.
- **Bisa dipasang di HP** (PWA), lengkap dengan mode biru tua.
- **Privasi dulu**: semua AI berjalan di server sendiri, sesi hanya di RAM dan bisa dihapus kapan saja.

## Cara Pakai

1. Buka Keluh App dan tekan **Mulai cerita**, atau coba satu kalimat dulu di halaman depan.
2. Ketuk bar suara lalu bercerita 30–45 detik. Lebih nyaman menulis? Ketik di kolom bawah.
3. Baca atau dengarkan balasan Awan. Riwayatmu tersusun per tanggal di sidebar.
4. Buka **Pengaturan → Statistik mood** untuk melihat perjalanan seminggu terakhir.
5. Pasang di HP: Android ⋮ → *Tambahkan ke layar utama*; iPhone tombol Bagikan → *Tambah ke Layar Utama*.

> Di versi ini, ruang curhat memakai balasan contoh dan menyimpan riwayat di perangkat.
> Analisis suara dan reframing lengkap berjalan di backend.

## Menjalankan

Butuh Python 3.10+, Node.js 20+, FFmpeg, dan Ollama.

```bash
git clone https://github.com/gilngns/KeluhApp.git
cd KeluhApp
ollama pull qwen2.5:3b
./dev.sh setup && ./dev.sh      # Windows: .\dev.ps1 setup  lalu  .\dev.ps1
```

Buka **http://localhost:3000**.

## Dokumentasi

| | |
|:---|:---|
| [Detail teknis](docs/TEKNIS.md) | Arsitektur, teknologi, privasi, struktur, pengujian, deployment |
| [Atribusi dataset & model](docs/ATRIBUSI.md) | Sumber dan lisensi dataset, model, dan suara |
| [Training model emosi](backend/ml/README.md) | Cara melatih dan membaca metrik model suara |
| [Keamanan](SECURITY.md) | Cara melaporkan celah keamanan atau privasi |

## Kontributor

| | Kontributor | Peran |
|:---:|:---|:---|
| <img src="https://github.com/gilngns.png" width="48" alt="gilngns"/> | [gilngns](https://github.com/gilngns) | Backend, machine learning, pipeline AI |
| <img src="https://github.com/azbytex.png" width="48" alt="azbytex"/> | [azbytex](https://github.com/azbytex) | Frontend, UI/UX, PWA ruang curhat |

## Lisensi

Kode dirilis dengan [Lisensi MIT](LICENSE). Dataset dan model mengikuti lisensinya masing-masing
([lihat atribusi](docs/ATRIBUSI.md)).

---

> Keluh adalah alat refleksi diri, bukan diagnosis. Butuh bantuan sekarang? Hubungi
> [Healing119](https://www.healing119.id/) di **119 ext 8** (24 jam).

<p align="center">
  <sub>Techcomfest 2027 · Smart Lifestyle & Digital Wellbeing · SDG 3</sub><br/>
  <strong>Tidak semua hal harus dipendam sendiri.</strong>
</p>
