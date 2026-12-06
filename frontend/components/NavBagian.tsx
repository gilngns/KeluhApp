"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";

// satu tautan per bagian landing, urut sesuai halaman
const BAGIAN = [
  ["Beranda", "beranda"],
  ["Contoh", "contoh"],
  ["Coba", "coba"],
  ["Cara kerja", "cara-kerja"],
  ["Kenapa Keluh", "kenapa"],
  ["Ruang napas", "ruang-napas"],
  ["FAQ", "faq"],
  ["Pasang", "pasang"],
] as const;

/** Menu bagian landing dengan garis aktif yang bergeser halus ke bagian yang sedang ada di tengah layar. */
export default function NavBagian() {
  const nav = useRef<HTMLElement>(null);
  const [aktif, setAktif] = useState<string | null>(null);
  const [garis, setGaris] = useState<{ x: number; w: number } | null>(null);

  useEffect(() => {
    const el = BAGIAN.map(([, id]) => document.getElementById(id)).filter((x): x is HTMLElement => !!x);
    if (!el.length) return; // halaman selain landing: tanpa garis aktif
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && setAktif(e.target.id)), {
      rootMargin: "-45% 0px -50% 0px",
    });
    el.forEach((x) => io.observe(x));
    return () => io.disconnect();
  }, []);

  useLayoutEffect(() => {
    const ukur = () => {
      const a = nav.current?.querySelector<HTMLAnchorElement>(`a[data-id="${aktif}"]`);
      setGaris(a ? { x: a.offsetLeft, w: a.offsetWidth } : null);
    };
    ukur();
    addEventListener("resize", ukur);
    return () => removeEventListener("resize", ukur);
  }, [aktif]);

  return (
    <nav ref={nav} aria-label="Bagian halaman" className="relative hidden items-center gap-5 text-sm lg:flex xl:gap-6">
      {BAGIAN.map(([t, id]) => (
        <a
          key={id}
          href={`/#${id}`}
          data-id={id}
          aria-current={aktif === id ? "location" : undefined}
          className="whitespace-nowrap py-1 text-ink/65 transition-colors duration-300 hover:text-ink aria-[current]:text-ink"
        >
          {t}
        </a>
      ))}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-1 left-0 h-[2px] rounded-full bg-ink transition-[transform,width,opacity] duration-500 ease-[cubic-bezier(0.2,0,0,1)] motion-reduce:transition-none"
        style={{ width: garis?.w ?? 0, transform: `translateX(${garis?.x ?? 0}px)`, opacity: garis ? 1 : 0 }}
      />
    </nav>
  );
}
