<p align="center">
  <img src="frontend/public/logo-keluh.svg" alt="Logo Keluh App" width="88"/>
</p>

<h1 align="center">Keluh App</h1>

<p align="center">
  <strong>Cerita aja, Awan dengerin.</strong><br/>
  <sub>Aplikasi refleksi diri berbasis suara. Tanpa akun, tanpa dihakimi.</sub>
</p>

<p align="center">
  <img src="docs/images/keluh-banner.png" alt="Keluh App di tiga layar HP" width="100%"/>
</p>

## Tentang

Ceritakan isi pikiranmu 30–45 detik ke Awan. Keluh membaca ketegangan nada suara dan pola pikir di kata-katamu,
lalu memberi satu cara lain untuk melihatnya. Semua AI berjalan di server sendiri, dan ceritamu bisa dihapus kapan saja.

<p align="center">
  <img src="docs/images/hp-hero.png" width="31%" alt="Landing"/>
  <img src="docs/images/hp-chat.png" width="31%" alt="Ruang curhat"/>
  <img src="docs/images/hp-stat.png" width="31%" alt="Statistik mood"/>
</p>

## Menjalankan

```bash
git clone https://github.com/gilngns/KeluhApp.git && cd KeluhApp
ollama pull qwen2.5:3b
./dev.sh setup && ./dev.sh      # Windows: .\dev.ps1 setup  lalu  .\dev.ps1
```

Buka **http://localhost:3000**. Butuh Python 3.10+, Node.js 20+, FFmpeg, dan Ollama.

## Tim

<table>
  <tr>
    <td align="center" width="200">
      <a href="https://github.com/gilngns"><img src="https://github.com/gilngns.png" width="72" alt="gilngns"/><br/><b>gilngns</b></a><br/>
      <sub>AI Engineer</sub>
    </td>
    <td align="center" width="200">
      <a href="https://github.com/azbytex"><img src="https://github.com/azbytex.png" width="72" alt="azbytex"/><br/><b>azbytex</b></a><br/>
      <sub>Frontend Engineer, UI/UX Desainer</sub>
    </td>
  </tr>
</table>

---

<p align="center">
  <a href="docs/TEKNIS.md">Detail teknis</a> ·
  <a href="docs/ATRIBUSI.md">Atribusi</a> ·
  <a href="SECURITY.md">Keamanan</a> ·
  <a href="LICENSE">Lisensi MIT</a>
</p>

<p align="center">
  <sub>Bukan alat diagnosis. Butuh bantuan sekarang? <a href="https://www.healing119.id/">Healing119</a>, 119 ext 8 (24 jam).<br/>
  Techcomfest 2027 · SDG 3</sub>
</p>
