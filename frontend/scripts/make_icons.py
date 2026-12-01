"""Buat ikon PWA dari logo EchoMirror (sama dengan public/favicon.svg) memakai Pillow.

    backend\\.venv\\Scripts\\python.exe frontend\\scripts\\make_icons.py

Menghasilkan public/icons/: icon-192.png, icon-512.png, maskable-512.png, apple-touch-icon.png (180).
Logo digambar dalam satuan 32×32 seperti SVG-nya, lalu diskalakan dengan supersampling 4× agar halus.
"""
from pathlib import Path

from PIL import Image, ImageDraw

MIST, DUSK, LAGOON = "#EEF1F6", "#7B5EA7", "#2B7A80"
OUT = Path(__file__).resolve().parent.parent / "public" / "icons"
SS = 4  # supersampling


def draw_logo(size: int, rounded: bool, scale_content: float = 1.0) -> Image.Image:
    big = size * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = big / 32  # satu satuan SVG
    if rounded:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(8 * u), fill=MIST)
    else:
        d.rectangle([0, 0, big, big], fill=MIST)  # maskable: latar penuh, OS yang memotong bentuknya

    c = big / 2
    k = u * scale_content  # satuan konten (maskable dikecilkan agar masuk zona aman 80%)
    w = max(1, round(2.2 * k))

    def arcs(r: float, color: str):
        box = [c - r * k, c - r * k, c + r * k, c + r * k]
        d.arc(box, start=135, end=225, fill=color, width=w)   # kiri
        d.arc(box, start=-45, end=45, fill=color, width=w)    # kanan
        # ujung garis membulat seperti stroke-linecap="round"
        for ang in (135, 225, -45, 45):
            import math
            x = c + (r * k - w / 2) * math.cos(math.radians(ang))
            y = c + (r * k - w / 2) * math.sin(math.radians(ang))
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=color)

    arcs(8.5, DUSK)
    arcs(14.0, LAGOON)
    d.ellipse([c - 4 * k, c - 4 * k, c + 4 * k, c + 4 * k], fill=DUSK)
    return img.resize((size, size), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    draw_logo(192, rounded=True).save(OUT / "icon-192.png", optimize=True)
    draw_logo(512, rounded=True).save(OUT / "icon-512.png", optimize=True)
    draw_logo(512, rounded=False, scale_content=0.78).save(OUT / "maskable-512.png", optimize=True)
    # iOS memotong sudut sendiri dan tidak mendukung transparansi: latar penuh
    draw_logo(180, rounded=False, scale_content=0.9).convert("RGB").save(OUT / "apple-touch-icon.png", optimize=True)
    for p in sorted(OUT.glob("*.png")):
        print(p.name, Image.open(p).size, f"{p.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
