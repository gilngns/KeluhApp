"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import Maskot from "@/components/Maskot";

const SAPA = ["Hai, hari ini gimana?", "Capek? Sini cerita.", "Aku dengerin, beneran.", "Di sini nggak ada yang nge-judge."];
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

// Judul bercerita: "Kepala penuh?" tiap huruf beda font & berdesakan (isi kepala yang sesak), "Keluarin aja." hurufnya
// lepas miring ke atas, "Keluh dengerin." DynaPuff yang bulat & tenang. Hanya "Kepala penuh?" yang bergerak. Font dimuat di app/layout.tsx.
const FONT = {
  puff: ["var(--font-dynapuff)", 600],
  shri: ["var(--font-shrikhand)", 400],
  glu: ["var(--font-gluten)", 700],
  capr: ["var(--font-caprasimo)", 400],
  bric: ["var(--font-bricolage)", 700],
  syne: ["var(--font-syne)", 700],
} as const;
// [huruf, font, putar (deg), geser naik-turun (em), skala] per kata: makin acak makin mumet
const PENUH: [string, keyof typeof FONT, number, number, number][][] = [
  [["K", "shri", -10, 0, 1.1], ["e", "puff", 12, -0.08, 0.9], ["p", "capr", -8, 0.1, 1.05], ["a", "glu", 16, -0.06, 1.15], ["l", "syne", -12, 0.04, 0.95], ["a", "capr", 10, 0.08, 1.1]],
  [["p", "bric", -14, 0.06, 1.05], ["e", "shri", 14, -0.1, 0.92], ["n", "puff", -9, 0.05, 1.15], ["u", "capr", 11, -0.07, 0.9], ["h", "glu", -15, 0.03, 1.1], ["?", "shri", 22, -0.12, 1.25]],
];
// benang kusut di belakang "Kepala penuh?" (pikiran yang ruwet)
const KUSUT =
  "M8 70 C 60 8, 120 112, 170 52 S 262 8, 250 82 S 148 118, 212 40 S 330 2, 362 72 S 298 118, 402 50 S 522 2, 482 82 S 380 112, 452 38 S 584 18, 594 62";
const gaya = (v: Record<string, string | number>) => v as CSSProperties;

/**
 * Hero "langit pagi". Nuvo melayang mengikuti kursor dari jauh, bisa ditarik lalu memantul pulang,
 * dan memiringkan badan sesuai arah geraknya. Tepian nuvo di bawah bergeser pelan (paralaks).
 * Semua gerak lewat transform di satu loop rAF yang berhenti sendiri saat diam.
 */
export default function HeroLangit() {
  const nuvo = useRef<HTMLDivElement>(null);
  const bank = useRef<HTMLImageElement>(null);
  const [pegang, setPegang] = useState(false);
  const [lepas, setLepas] = useState(false);
  const [i, setI] = useState(0);
  const [n, setN] = useState(0);

  // sapaan diketik huruf demi huruf, berganti tiap beberapa detik
  useEffect(() => {
    if (pegang || lepas) return;
    const full = SAPA[i];
    // HP lemah: kalimat langsung utuh, tanpa render ulang tiap huruf
    const langkah = document.documentElement.classList.contains("hemat") ? full.length - n : 1;
    const t = setTimeout(
      () => (n < full.length ? setN(n + langkah) : (setI((i + 1) % SAPA.length), setN(0))),
      n < full.length ? 45 : 2600,
    );
    return () => clearTimeout(t);
  }, [i, n, pegang, lepas]);

  useEffect(() => {
    const el = nuvo.current!;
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
      // jari yang menggulir tidak menggerakkan apa pun (dulu tiap gulir di HP menyalakan loop ini)
      if (!s.grab && e.pointerType !== "mouse") return;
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
    const pegangNuvo = (e: PointerEvent) => {
      s.grab = true; s.gx = e.clientX - s.x; s.gy = e.clientY - s.y;
      el.setPointerCapture(e.pointerId);
      clearTimeout(timer);
      setPegang(true); setLepas(false);
      go();
    };
    const lepasNuvo = () => {
      if (!s.grab) return;
      s.grab = false; s.tx = 0; s.ty = 0;
      setPegang(false); setLepas(true);
      timer = setTimeout(() => setLepas(false), 1800);
      go();
    };
    el.addEventListener("pointerdown", pegangNuvo);
    window.addEventListener("pointermove", gerak, { passive: true });
    window.addEventListener("pointerup", lepasNuvo);
    window.addEventListener("pointercancel", lepasNuvo);
    return () => {
      cancelAnimationFrame(raf); clearTimeout(timer);
      el.removeEventListener("pointerdown", pegangNuvo);
      window.removeEventListener("pointermove", gerak);
      window.removeEventListener("pointerup", lepasNuvo);
      window.removeEventListener("pointercancel", lepasNuvo);
    };
  }, []);

  const bubble = pegang ? "Eh, mau dibawa ke mana?" : lepas ? "Hehe, aku pulang lagi." : SAPA[i].slice(0, n);
  const judul = "font-display text-[clamp(2.8rem,7.4vw,6.8rem)] leading-[0.95] tracking-[-0.035em] text-ink";

  return (
    <section id="beranda" className="relative isolate flex min-h-svh flex-col overflow-hidden bg-[linear-gradient(180deg,#c9e0f8_0%,#dfeefb_45%,#f4f8fc_100%)]">
      <div className="relative z-10 mx-auto flex w-full max-w-[90rem] flex-1 flex-col justify-center px-5 pb-[22vw] pt-28 md:px-10 md:pb-[13vw] md:pt-32">
        {/* judul bertangga: baris kedua menjorok, Nuvo melayang di kanan atas (HP: di antara dua baris) */}
        <div className="relative">
          <h1 className={`${judul} huruf-awan`}>
            <span className="sr-only">Kepala penuh? Keluarin aja. Keluh dengerin.</span>
            <span aria-hidden="true">
              <span className="relative inline-block">
                <svg viewBox="0 0 600 120" preserveAspectRatio="none" className="pointer-events-none absolute -inset-x-[3%] top-[8%] -z-10 h-[90%] w-[106%] overflow-visible">
                  <path d={KUSUT} fill="none" stroke="#2b7a80" strokeOpacity="0.28" strokeWidth="5" strokeLinecap="round" />
                </svg>
                {PENUH.map((kata, k) => (
                  <span key={k} className="whitespace-nowrap">
                    {k > 0 && " "}
                    {kata.map(([c, f, r, y, s], i) => (
                      <span
                        key={i}
                        className="huruf-desak"
                        style={gaya({
                          fontFamily: FONT[f][0],
                          fontWeight: FONT[f][1],
                          "--r": `${r}deg`,
                          "--y": `${y}em`,
                          "--s": s,
                          // tempo tiap huruf beda supaya goyangnya tidak seirama
                          animationDuration: `${1.5 + ((k * 6 + i) % 4) * 0.35}s`,
                          animationDelay: `${-(k * 6 + i) * 0.37}s`,
                        })}
                      >
                        {c}
                      </span>
                    ))}
                  </span>
                ))}
              </span>
              <br />
              <span style={{ fontFamily: FONT.shri[0], fontWeight: 400 }}>
                Keluarin{" "}
                <span className="whitespace-nowrap">
                  {[..."aja."].map((c, i) => (
                    <span key={i} className="huruf-lepas" style={gaya({ "--i": i + 1 })}>
                      {c}
                    </span>
                  ))}
                </span>
              </span>
            </span>
          </h1>
          <div className="flex justify-center pb-6 pt-16 md:absolute md:-top-6 md:right-0 md:block md:p-0">
            <div ref={nuvo} className="relative cursor-grab touch-none select-none will-change-transform active:cursor-grabbing">
              {/* position inline: .bubble-say (globals.css) memberi position: relative yang mengalahkan kelas `absolute`, sehingga
                  gelembung ikut makan tempat dan menggeser Nuvo + seluruh hero tiap teksnya berubah. Ekornya dipaku ke kepala Nuvo. */}
              <p aria-hidden="true" className="bubble-say pointer-events-none bottom-[86%] left-[calc(38%-2.1rem)] md:left-auto md:right-[calc(62%-2.1rem)] md:[--ekor-kiri:auto] md:[--ekor-kanan:1.6rem] w-max max-w-[15rem] text-[0.95rem]"
                style={{ position: "absolute" }}>
                {bubble}
                <span className="ml-0.5 inline-block h-[1.05em] w-[2px] translate-y-[3px] animate-pulse bg-ink/50" />
              </p>
              <Maskot className="h-40 w-40 sm:h-48 sm:w-48 md:h-40 md:w-40 lg:h-56 lg:w-56 xl:h-64 xl:w-64" />
            </div>
          </div>
          <p aria-hidden="true" className={`${judul} huruf-awan whitespace-nowrap text-right max-md:text-[2.35rem] md:pl-[8vw] md:text-left`}>
            <span className="text-lagoon">Keluh</span> dengerin.
          </p>
        </div>

        <div className="mt-10 flex flex-col gap-6 md:mt-14 md:flex-row md:items-end md:justify-between">
          <p className="max-w-md text-lg leading-relaxed text-ink-soft">
            Ngomong 30–45 detik soal apa aja yang bikin penuh, dari tugas numpuk sampai pikiran jam 2 pagi. Keluh membaca nada suara dan kata-katamu, lalu balikin satu cara lain melihatnya.
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <a href="/ruang/index.html" className="btn-primary px-7 py-3.5 text-lg">
              Mulai cerita
            </a>
            <a href="#coba" className="btn-secondary bg-white/90 md:bg-white/70 md:backdrop-blur-sm">
              Coba dulu di sini
            </a>
          </div>
        </div>
        <p className="mt-6 text-sm text-ink-soft">
          Tanpa akun. Rekaman dibuang setelah dianalisis.
          <span className="hidden md:inline"> Psst, Nuvo-nya bisa kamu tarik.</span>
        </p>
      </div>

      <a href="#contoh" className="absolute bottom-5 left-1/2 z-10 flex -translate-x-1/2 flex-col items-center gap-2 rounded-full px-3 py-1 huruf-syne text-sm text-ink/85 transition-colors hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lagoon/40">
        Scroll
        <span aria-hidden="true" className="h-10 w-[2px] overflow-hidden rounded-full bg-ink/25">
          <span className="gulir-isi block h-1/3 w-full rounded-full bg-ink" />
        </span>
      </a>

      {/* tepian nuvo yang sama dengan transisi masuk ruang curhat */}
      <img
        ref={bank}
        src="/nuvo/bawah.webp"
        alt=""
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-[36vw] -left-[60vw] w-[220vw] max-w-none select-none md:-bottom-[19.6vw] md:-left-[10vw] md:w-[120vw]"
      />
    </section>
  );
}
