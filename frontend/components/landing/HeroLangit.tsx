"use client";

import { useEffect, useRef, useState } from "react";
import Maskot from "@/components/Maskot";

const SAPA = ["Hai, hari ini gimana?", "Capek? Sini cerita.", "Aku dengerin, beneran.", "Di sini nggak ada yang nge-judge."];
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

/**
 * Hero "langit pagi". Nuvo melayang mengikuti kursor dari jauh, bisa ditarik lalu memantul pulang,
 * dan memiringkan badan sesuai arah geraknya. Tepian awan di bawah bergeser pelan (paralaks).
 * Semua gerak lewat transform di satu loop rAF yang berhenti sendiri saat diam.
 */
export default function HeroLangit() {
  const awan = useRef<HTMLDivElement>(null);
  const bank = useRef<HTMLImageElement>(null);
  const [pegang, setPegang] = useState(false);
  const [lepas, setLepas] = useState(false);
  const [i, setI] = useState(0);
  const [n, setN] = useState(0);

  // sapaan diketik huruf demi huruf, berganti tiap beberapa detik
  useEffect(() => {
    if (pegang || lepas) return;
    const full = SAPA[i];
    const t = setTimeout(
      () => (n < full.length ? setN(n + 1) : (setI((i + 1) % SAPA.length), setN(0))),
      n < full.length ? 45 : 2600,
    );
    return () => clearTimeout(t);
  }, [i, n, pegang, lepas]);

  useEffect(() => {
    const el = awan.current!;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const s = { x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0, gx: 0, gy: 0, grab: false, mx: 0, bx: 0 };
    let raf = 0, jalan = false, timer: ReturnType<typeof setTimeout> | undefined;

    const step = () => {
      // pegas: kaku saat dipegang, lembut dan memantul saat dilepas
      const k = s.grab ? 0.3 : 0.07, d = s.grab ? 0.6 : 0.84;
      s.vx = (s.vx + (s.tx - s.x) * k) * d;
      s.vy = (s.vy + (s.ty - s.y) * k) * d;
      s.x += s.vx; s.y += s.vy;
      const sp = Math.min(1, Math.hypot(s.vx, s.vy) / 28);
      el.style.transform = `translate3d(${s.x}px,${s.y}px,0) rotate(${clamp(s.vx * 1.3, -16, 16)}deg) scale(${1 + sp * 0.07},${1 - sp * 0.07})`;
      s.bx += (s.mx - s.bx) * 0.05;
      if (bank.current) bank.current.style.transform = `translate3d(${s.bx * -36}px,0,0)`;
      const diam = Math.abs(s.vx) + Math.abs(s.vy) < 0.02 && Math.abs(s.tx - s.x) + Math.abs(s.ty - s.y) < 0.2 && Math.abs(s.mx - s.bx) < 0.002;
      if (!s.grab && diam) { jalan = false; return; }
      raf = requestAnimationFrame(step);
    };
    const go = () => { if (!jalan) { jalan = true; raf = requestAnimationFrame(step); } };

    const gerak = (e: PointerEvent) => {
      s.mx = e.clientX / innerWidth - 0.5;
      if (s.grab) { s.tx = e.clientX - s.gx; s.ty = e.clientY - s.gy; }
      else if (e.pointerType === "mouse") {
        // ikut kursor dari jauh, paling jauh 40 px dari rumahnya
        const r = el.parentElement!.getBoundingClientRect();
        s.tx = clamp((e.clientX - (r.left + r.width / 2)) * 0.05, -40, 40);
        s.ty = clamp((e.clientY - (r.top + r.height / 2)) * 0.05, -28, 28);
      }
      go();
    };
    const pegangAwan = (e: PointerEvent) => {
      s.grab = true; s.gx = e.clientX - s.x; s.gy = e.clientY - s.y;
      el.setPointerCapture(e.pointerId);
      clearTimeout(timer);
      setPegang(true); setLepas(false);
      go();
    };
    const lepasAwan = () => {
      if (!s.grab) return;
      s.grab = false; s.tx = 0; s.ty = 0;
      setPegang(false); setLepas(true);
      timer = setTimeout(() => setLepas(false), 1800);
      go();
    };
    el.addEventListener("pointerdown", pegangAwan);
    window.addEventListener("pointermove", gerak, { passive: true });
    window.addEventListener("pointerup", lepasAwan);
    window.addEventListener("pointercancel", lepasAwan);
    return () => {
      cancelAnimationFrame(raf); clearTimeout(timer);
      el.removeEventListener("pointerdown", pegangAwan);
      window.removeEventListener("pointermove", gerak);
      window.removeEventListener("pointerup", lepasAwan);
      window.removeEventListener("pointercancel", lepasAwan);
    };
  }, []);

  const bubble = pegang ? "Eh, mau dibawa ke mana?" : lepas ? "Hehe, aku pulang lagi." : SAPA[i].slice(0, n);
  const judul = "font-display text-[clamp(3.2rem,10vw,9rem)] leading-[0.92] tracking-[-0.035em] text-ink";

  return (
    <section id="beranda" className="relative isolate flex min-h-svh flex-col overflow-hidden bg-[linear-gradient(180deg,#c9e0f8_0%,#dfeefb_45%,#f4f8fc_100%)]">
      <div className="relative z-10 mx-auto flex w-full max-w-[90rem] flex-1 flex-col justify-center px-5 pb-[22vw] pt-28 md:px-10 md:pb-[13vw] md:pt-32">
        {/* judul bertangga: baris kedua menjorok, Nuvo melayang di kanan atas (HP: di antara dua baris) */}
        <div className="relative">
          <h1 className={judul}>
            Cerita aja,<span className="sr-only"> Nuvo dengerin.</span>
          </h1>
          <div className="flex justify-center pb-2 pt-16 md:absolute md:-top-6 md:right-0 md:block md:p-0">
            <div ref={awan} className="relative cursor-grab touch-none select-none will-change-transform active:cursor-grabbing">
              <p aria-hidden="true" className="bubble-say absolute left-1/2 top-[16%] w-max max-w-[14rem] -translate-x-[70%] -translate-y-full text-[0.95rem]">
                {bubble}
                <span className="ml-0.5 inline-block h-[1.05em] w-[2px] translate-y-[3px] animate-pulse bg-ink/50" />
              </p>
              <Maskot className="h-40 w-40 sm:h-48 sm:w-48 md:h-40 md:w-40 lg:h-56 lg:w-56 xl:h-64 xl:w-64" />
            </div>
          </div>
          <p aria-hidden="true" className={`${judul} text-right md:pl-[8vw] md:text-left`}>
            <span className="text-lagoon">Nuvo</span> dengerin.
          </p>
        </div>

        <div className="mt-10 flex flex-col gap-6 md:mt-14 md:flex-row md:items-end md:justify-between">
          <p className="max-w-md text-lg leading-relaxed text-ink-soft">
            Kepala lagi penuh tapi nggak enak cerita ke orang? Ngomong 30 detik ke Nuvo, terima satu cara lain melihatnya. Tanpa akun.
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <a href="/ruang/index.html" className="btn-primary px-7 py-3.5 text-lg">
              Mulai cerita
            </a>
            <a href="#coba" className="btn-secondary bg-white/70 backdrop-blur-sm">
              Coba dulu di sini
            </a>
          </div>
        </div>
        <p className="mt-6 hidden text-sm text-ink-soft md:block">Psst, Nuvo-nya bisa kamu tarik.</p>
      </div>

      {/* tepian awan yang sama dengan transisi masuk ruang curhat */}
      <img
        ref={bank}
        src="/awan/bawah.webp"
        alt=""
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-[36vw] -left-[60vw] w-[220vw] max-w-none select-none md:-bottom-[19.6vw] md:-left-[10vw] md:w-[120vw]"
      />
    </section>
  );
}
