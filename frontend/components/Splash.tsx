"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Splash pembuka: partikel berudu berkumpul jadi logo lama, logo tampil utuh, pecah lagi jadi partikel,
 * lalu membentuk logo baru. Sekali per tab (sessionStorage) karena tiap tautan memuat ulang halaman.
 * Ketuk untuk melewati. Tidak tampil bila pengguna memilih kurangi animasi.
 */
export default function Splash() {
  const [gone, setGone] = useState(false);
  const [out, setOut] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const oldImg = useRef<HTMLImageElement>(null);
  const newImg = useRef<HTMLImageElement>(null);
  const word = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    let done = false;
    const close = () => {
      if (done) return;
      done = true;
      setOut(true);
      setTimeout(() => setGone(true), 450);
    };
    // datang lewat transisi nuvo: animasi logo sudah diputar di tengah nuvo
    if ((window as { __keluhNuvoDatang?: boolean }).__keluhNuvoDatang || document.documentElement.classList.contains("nuvo-datang")) return setGone(true);
    try {
      if (sessionStorage.getItem("keluh-splash")) return setGone(true);
      sessionStorage.setItem("keluh-splash", "1");
    } catch {}
    // `hemat` = HP lemah, ditandai public/nuvo-transisi.js
    if (document.documentElement.classList.contains("hemat") || matchMedia("(prefers-reduced-motion: reduce)").matches) return setGone(true);

    const el = root.current!, cv = canvas.current!, ctx = cv.getContext("2d")!;
    el.addEventListener("click", close);

    const W = innerWidth, H = innerHeight, dpr = Math.min(devicePixelRatio || 1, 1.5);
    cv.width = W * dpr; cv.height = H * dpr;
    cv.style.width = W + "px"; cv.style.height = H + "px";

    const S = Math.round(Math.min(W * 0.62, 260)); // ukuran kotak logo
    const cx = W / 2, cy = H / 2 - 30, ox = cx - S / 2, oy = cy - S / 2;
    for (const img of [oldImg.current!, newImg.current!]) img.style.cssText = `left:${ox}px;top:${oy}px;width:${S}px;height:${S}px`;
    word.current!.style.top = oy + S + 18 + "px";

    // Linimasa (ms): berkumpul -> logo lama utuh -> pecah jadi partikel -> logo baru.
    const ASSEMBLE = 900, ASSEMBLE_JITTER = 350, OLD_SOLID_AT = 1250, SWAP = 200;
    const MORPH_AT = 2050, MORPH = 1000, MORPH_WAVE = 380, RESOLVE_AT = 3400, END_AT = 4350;

    type Pt = { x: number; y: number; r: number; g: number; b: number };
    const load = (src: string) =>
      new Promise<HTMLImageElement>((ok, fail) => {
        const i = new Image();
        i.onload = () => { if (i.decode) i.decode().then(() => ok(i), () => ok(i)); else ok(i); };
        i.onerror = fail;
        i.src = src;
      });
    const sample = (img: HTMLImageElement, step: number): Pt[] => {
      const c = document.createElement("canvas");
      c.width = c.height = S;
      const g = c.getContext("2d")!;
      g.drawImage(img, 0, 0, S, S);
      const d = g.getImageData(0, 0, S, S).data, pts: Pt[] = [];
      for (let y = 0; y < S; y += step)
        for (let x = 0; x < S; x += step) {
          const i = (y * S + x) * 4;
          if (d[i + 3] > 140) pts.push({ x: ox + x, y: oy + y, r: d[i], g: d[i + 1], b: d[i + 2] });
        }
      return pts;
    };
    // Bentuk berudu (kepala radius 1 di 0,0 menghadap +x).
    const BODY = new Path2D("M-0.77-0.64A1 1 0 1 1-0.77 0.64C-1.6 0.55-2.4 0.5-3.4 0.25C-2.4 0.05-1.6-0.4-0.77-0.64Z");
    const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
    const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);
    const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
    const byAngle = (p: Pt, q: Pt) => Math.atan2(p.y - cy, p.x - cx) - Math.atan2(q.y - cy, q.x - cx);
    const pad = (l: Pt[], n: number) => { while (l.length < n) l.push(l[(Math.random() * l.length) | 0]); return l; };

    Promise.all([load("/logo-keluh.svg"), load("/logo-b.svg")])
      .then(([ia, ib]) => {
        const step = Math.max(6, Math.round(S / 40));
        let A = sample(ia, step), B = sample(ib, step);
        if (!A.length || !B.length) return close();
        const n = Math.max(A.length, B.length);
        // pasangkan berdasarkan sudut terhadap pusat supaya partikel menyapu memutar, bukan saling silang
        A = pad(A, n).sort(byAngle); B = pad(B, n).sort(byAngle);
        const R = Math.max(W, H) * 0.7, half = S / 2;
        const P = A.map((a, i) => {
          const b = B[i], ang = Math.random() * Math.PI * 2, rad = R * (0.5 + Math.random() * 0.6);
          const sx = cx + Math.cos(ang) * rad, sy = cy + Math.sin(ang) * rad;
          return {
            a, b, sx, sy,
            d1: Math.random() * ASSEMBLE_JITTER,
            d2: (Math.hypot(a.x - cx, a.y - cy) / half) * MORPH_WAVE + Math.random() * 120,
            swirl: (Math.random() - 0.5) * S * 0.9,
            tw: Math.random() * 6.28,
            size: 0.8 + Math.random() * 0.45,
            inAng: Math.atan2(a.y - sy, a.x - sx),
            outAng: Math.atan2(b.y - a.y, b.x - a.x),
          };
        });
        const head = step * 0.42;
        let t0 = 0;
        let resolved = false;

        const posAt = (p: (typeof P)[number], t: number) => {
          const { a, b } = p;
          if (t < MORPH_AT) {
            const e = easeOut(clamp01((t - p.d1) / ASSEMBLE)), k = Math.sin(Math.PI * e) * 0.5;
            return {
              x: p.sx + (a.x - p.sx) * e - ((a.y - p.sy) / R) * p.swirl * k,
              y: p.sy + (a.y - p.sy) * e + ((a.x - p.sx) / R) * p.swirl * k,
              r: a.r, g: a.g, bl: a.b, alpha: e, rest: p.inAng,
            };
          }
          const e = easeInOut(clamp01((t - MORPH_AT - p.d2) / MORPH)), k = Math.sin(Math.PI * e);
          const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1;
          let x = a.x + dx * e - (dy / len) * p.swirl * k * 0.6, y = a.y + dy * e + (dx / len) * p.swirl * k * 0.6;
          x += (x - cx) * 0.35 * k; y += (y - cy) * 0.35 * k; // menyebar di tengah perjalanan lalu kembali
          return { x, y, r: a.r + (b.r - a.r) * e, g: a.g + (b.g - a.g) * e, bl: a.b + (b.b - a.b) * e, alpha: 1, rest: e > 0 ? p.outAng : p.inAng };
        };

        const frame = (now: number) => {
          if (done) return;
          if (!t0) t0 = now;
          const t = now - t0;
          ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
          ctx.clearRect(0, 0, W, H);
          // partikel sembunyi selama logo lama tampil utuh, lalu muncul lagi untuk berubah bentuk
          const vis = t < MORPH_AT ? 1 - clamp01((t - OLD_SOLID_AT) / SWAP) : clamp01((t - MORPH_AT) / SWAP) * (1 - clamp01((t - RESOLVE_AT - 150) / 450));
          for (let i = 0; vis > 0 && i < n; i++) {
            const p = P[i], prev = posAt(p, t - 32), o = posAt(p, t);
            const vx = o.x - prev.x, vy = o.y - prev.y, moving = vx * vx + vy * vy > 0.02;
            const ang = moving ? Math.atan2(vy, vx) + Math.sin(t / 90 + p.tw) * 0.25 : o.rest;
            const r = head * p.size, cos = Math.cos(ang) * r * dpr, sin = Math.sin(ang) * r * dpr;
            ctx.globalAlpha = o.alpha * vis;
            ctx.setTransform(cos, sin, -sin, cos, o.x * dpr, o.y * dpr);
            ctx.fillStyle = `rgb(${o.r | 0},${o.g | 0},${o.bl | 0})`;
            ctx.fill(BODY);
          }
          oldImg.current?.classList.toggle("show", t >= OLD_SOLID_AT && t < MORPH_AT);
          if (!resolved && t >= RESOLVE_AT) {
            resolved = true;
            newImg.current?.classList.add("show");
            setTimeout(() => word.current?.classList.add("show"), 150);
          }
          if (t >= END_AT) return close();
          requestAnimationFrame(frame);
        };
        requestAnimationFrame(frame);
      })
      .catch(close);

    return () => { done = true; el.removeEventListener("click", close); };
  }, []);

  if (gone) return null;
  return (
    <div id="splash" ref={root} aria-hidden="true" className={`fixed inset-0 z-50 bg-mist${out ? " out" : ""}`}>
      <canvas ref={canvas} />
      <img ref={oldImg} className="logo-final logo-old" src="/logo-keluh.svg" alt="" />
      <img ref={newImg} className="logo-final" src="/logo-b.svg" alt="" />
      <span ref={word} className="wordmark font-display text-2xl text-ink">Keluh</span>
    </div>
  );
}
