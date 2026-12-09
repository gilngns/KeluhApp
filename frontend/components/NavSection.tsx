"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";

const SECTIONS = [
  ["Beranda", "beranda"],
  ["Contoh", "contoh"],
  ["Coba", "coba"],
  ["Cara kerja", "cara-kerja"],
  ["Kenapa Keluh", "kenapa"],
  ["Ruang napas", "ruang-napas"],
  ["FAQ", "faq"],
  ["Pasang", "pasang"],
] as const;

export default function NavSection() {
  const nav = useRef<HTMLElement>(null);
  const [active, setActive] = useState<string | null>(null);
  const [garis, setGaris] = useState<{ x: number; w: number } | null>(null);

  useEffect(() => {
    const el = SECTIONS.map(([, id]) => document.getElementById(id)).filter((x): x is HTMLElement => !!x);
    if (!el.length) return;
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && setActive(e.target.id)), {
      rootMargin: "-45% 0px -50% 0px",
    });
    el.forEach((x) => io.observe(x));
    return () => io.disconnect();
  }, []);

  useLayoutEffect(() => {
    const measure = () => {
      const a = nav.current?.querySelector<HTMLAnchorElement>(`a[data-id="${active}"]`);
      setGaris(a ? { x: a.offsetLeft, w: a.offsetWidth } : null);
    };
    measure();
    addEventListener("resize", measure);
    return () => removeEventListener("resize", measure);
  }, [active]);

  return (
    <nav ref={nav} aria-label="Bagian halaman" className="relative hidden items-center gap-5 text-sm lg:flex xl:gap-6">
      {SECTIONS.map(([t, id]) => (
        <a
          key={id}
          href={`/#${id}`}
          data-id={id}
          aria-current={active === id ? "location" : undefined}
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
