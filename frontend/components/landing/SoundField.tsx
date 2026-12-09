"use client";

import { useEffect, useRef, type MutableRefObject } from "react";

export const PALETTE = {
  netral: ["#2d508e", "#2b7a80"],
  capek: ["#6b7fb0", "#9aa9c9"],
  cemas: ["#7b5ea7", "#2d508e"],
  kesel: ["#c0563f", "#e8b04b"],
  sedih: ["#2d508e", "#5a8fd0"],
  lega: ["#2b7a80", "#72d9cc"],
} as const;
export type Mood = keyof typeof PALETTE;

const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));

export default function SoundField({ mood, energy }: { mood: Mood; energy: MutableRefObject<number> }) {
  const cv = useRef<HTMLCanvasElement>(null);
  const moodRef = useRef(mood);
  const gambarUlang = useRef<() => void>(() => {});
  moodRef.current = mood;

  useEffect(() => {
    const canvas = cv.current!;
    const ctx = canvas.getContext("2d")!;
    const reduce = document.documentElement.classList.contains("hemat") || matchMedia("(prefers-reduced-motion: reduce)").matches;
    let W = 0, H = 0, dpr = 1, raf = 0, running = false, terlihat = true, t = 0, last = 0;
    const ptr = { x: -9999, y: -9999, tx: -9999, ty: -9999 };
    let warna = PALETTE[moodRef.current].map(hex);

    const measure = () => {
      const r = canvas.parentElement!.getBoundingClientRect();
      dpr = Math.min(devicePixelRatio || 1, 1.5);
      W = r.width; H = r.height;
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      canvas.style.width = W + "px"; canvas.style.height = H + "px";
    };

    const lukis = () => {
      const target = PALETTE[moodRef.current].map(hex);
      warna = warna.map((c, k) => c.map((v, j) => v + (target[k][j] - v) * (reduce || !running ? 1 : 0.06)));
      const e = energy.current;
      ptr.x += (ptr.tx - ptr.x) * 0.12; ptr.y += (ptr.ty - ptr.y) * 0.12;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      const phone = W < 640, N = phone ? 7 : 16, step = phone ? 12 : 14, amp = 9 + e * 46, R = Math.max(110, W * 0.1);
      ctx.lineWidth = 1.4;
      for (let i = 0; i < N; i++) {
        const k = i / (N - 1), y0 = H * (0.12 + 0.8 * k);
        const [a, b] = warna;
        ctx.strokeStyle = `rgba(${(a[0] + (b[0] - a[0]) * k) | 0},${(a[1] + (b[1] - a[1]) * k) | 0},${(a[2] + (b[2] - a[2]) * k) | 0},${(0.2 + 0.28 * Math.sin(Math.PI * k)) * (phone ? 0.5 : 1)})`;
        ctx.beginPath();
        for (let x = -step; x <= W + step; x += step) {
          const env = 0.35 + 0.65 * Math.sin(Math.PI * Math.min(1, Math.max(0, x / W)));
          let y = y0 + amp * env * (0.6 * Math.sin(x * 0.006 + t * 0.7 + i * 0.55) + 0.4 * Math.sin(x * 0.013 - t * 1.1 + i * 1.3));
          const dx = x - ptr.x, dy = y0 - ptr.y;
          y += Math.exp(-(dx * dx + dy * dy) / (2 * R * R)) * 46 * (dy >= 0 ? 1 : -1);
          if (x === -step) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
    };

    const frame = (now: number) => {
      const dt = Math.min(0.05, (now - (last || now)) / 1000);
      last = now;
      t += dt * (1 + energy.current * 2.2);
      energy.current *= 0.965;
      lukis();
      raf = requestAnimationFrame(frame);
    };
    const start = () => {
      if (running || reduce || !terlihat || document.hidden) return;
      running = true; last = 0; raf = requestAnimationFrame(frame);
    };
    const henti = () => { running = false; cancelAnimationFrame(raf); };
    gambarUlang.current = () => { if (!running) lukis(); };

    measure(); lukis(); start();
    const ro = new ResizeObserver(() => { measure(); lukis(); });
    ro.observe(canvas.parentElement!);
    const io = new IntersectionObserver(([en]) => { terlihat = en.isIntersecting; if (terlihat) start(); else henti(); });
    io.observe(canvas);
    const vis = () => (document.hidden ? henti() : start());
    document.addEventListener("visibilitychange", vis);
    const gerak = (ev: PointerEvent) => {
      const r = canvas.getBoundingClientRect();
      ptr.tx = ev.clientX - r.left; ptr.ty = ev.clientY - r.top;
      if (ptr.x < -9000) { ptr.x = ptr.tx; ptr.y = ptr.ty; }
    };
    const keluar = () => { ptr.tx = ptr.ty = -9999; };
    window.addEventListener("pointermove", gerak, { passive: true });
    document.documentElement.addEventListener("pointerleave", keluar);
    return () => {
      henti(); ro.disconnect(); io.disconnect();
      document.removeEventListener("visibilitychange", vis);
      window.removeEventListener("pointermove", gerak);
      document.documentElement.removeEventListener("pointerleave", keluar);
    };
  }, [energy]);

  useEffect(() => gambarUlang.current(), [mood]);

  return <canvas ref={cv} aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10" />;
}
