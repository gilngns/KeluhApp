import { useLayoutEffect, useRef, useState } from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  continueRender,
  delayRender,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont as loadGelasio } from "@remotion/google-fonts/Gelasio";
import { loadFont as loadLato } from "@remotion/google-fonts/Lato";

const { fontFamily: headline } = loadGelasio("normal", { weights: ["600"], subsets: ["latin"] });
const { fontFamily: body } = loadLato("normal", { weights: ["400"], subsets: ["latin"] });

const NAVY = "#0F3875";
const TEAL = "#2BBFAA";
const INK = "#0B1C30";

const SIZE = 1080;
const LOGO = 600; // logo box in px
const CX = SIZE / 2;
const CY = SIZE / 2 - 40;
const OX = CX - LOGO / 2;
const OY = CY - LOGO / 2;
const STEP = 9; // sampling grid -> particle spacing
const LOGO_A = "logo-a.svg";
const LOGO_B = "logo-b.svg";

// Timeline in frames @30fps: particles gather -> detailed logo solid -> breaks into particles -> simple logo.
const ASSEMBLE = 30;
const ASSEMBLE_JITTER = 14;
const OLD_SOLID_AT = 40;
const SWAP = 6;
const MORPH_AT = 66;
const MORPH = 34;
const MORPH_WAVE = 14;
const RESOLVE_AT = 120;
const TITLE_AT = 128;

type Pt = { x: number; y: number; r: number; g: number; b: number };
type Particle = {
  a: Pt; b: Pt; sx: number; sy: number; d1: number; d2: number; swirl: number; tw: number; size: number; inAng: number; outAng: number;
};
type State = { x: number; y: number; r: number; g: number; b: number; alpha: number; rest: number };

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);
const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

// Seeded RNG so every render produces the same particles.
const mulberry32 = (seed: number) => () => {
  seed |= 0;
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

const loadImage = (src: string) =>
  new Promise<HTMLImageElement>((ok, fail) => {
    const i = new Image();
    i.onload = () => ok(i);
    i.onerror = fail;
    i.src = src;
  });

const sample = (img: HTMLImageElement): Pt[] => {
  const c = document.createElement("canvas");
  c.width = c.height = LOGO;
  const g = c.getContext("2d")!;
  g.drawImage(img, 0, 0, LOGO, LOGO);
  const d = g.getImageData(0, 0, LOGO, LOGO).data;
  const pts: Pt[] = [];
  for (let y = 0; y < LOGO; y += STEP)
    for (let x = 0; x < LOGO; x += STEP) {
      const i = (y * LOGO + x) * 4;
      if (d[i + 3] > 140) pts.push({ x: OX + x, y: OY + y, r: d[i], g: d[i + 1], b: d[i + 2] });
    }
  return pts;
};

const buildParticles = (A: Pt[], B: Pt[]): Particle[] => {
  const rand = mulberry32(7);
  const n = Math.max(A.length, B.length);
  const pad = (l: Pt[]) => {
    while (l.length < n) l.push(l[Math.floor(rand() * l.length)]);
    return l;
  };
  // Pair by angle around the centre so particles sweep around rather than crossing randomly.
  const angle = (p: Pt) => Math.atan2(p.y - CY, p.x - CX);
  const a = pad(A).sort((p, q) => angle(p) - angle(q));
  const b = pad(B).sort((p, q) => angle(p) - angle(q));
  const R = SIZE * 0.75;
  return a.map((pa, i) => {
    const ang = rand() * Math.PI * 2;
    const rad = R * (0.55 + rand() * 0.6);
    const sx = CX + Math.cos(ang) * rad;
    const sy = CY + Math.sin(ang) * rad;
    return {
      a: pa,
      b: b[i],
      sx,
      sy,
      inAng: Math.atan2(pa.y - sy, pa.x - sx),
      outAng: Math.atan2(b[i].y - pa.y, b[i].x - pa.x),
      d1: rand() * ASSEMBLE_JITTER,
      d2: (Math.hypot(pa.x - CX, pa.y - CY) / (LOGO / 2)) * MORPH_WAVE + rand() * 4,
      swirl: (rand() - 0.5) * LOGO * 0.9,
      tw: rand() * 6.28,
      size: 0.8 + rand() * 0.45,
    };
  });
};

const R_START = SIZE * 0.75;

// Where particle p is at frame f.
const posAt = (p: Particle, f: number): State => {
  const { a, b } = p;
  if (f < MORPH_AT) {
    const e = easeOut(clamp01((f - p.d1) / ASSEMBLE));
    const k = Math.sin(Math.PI * e) * 0.5;
    return {
      x: p.sx + (a.x - p.sx) * e - ((a.y - p.sy) / R_START) * p.swirl * k,
      y: p.sy + (a.y - p.sy) * e + ((a.x - p.sx) / R_START) * p.swirl * k,
      r: a.r, g: a.g, b: a.b,
      alpha: e,
      rest: p.inAng,
    };
  }
  const e = easeInOut(clamp01((f - MORPH_AT - p.d2) / MORPH));
  const k = Math.sin(Math.PI * e);
  const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1;
  let x = a.x + dx * e - (dy / len) * p.swirl * k * 0.6;
  let y = a.y + dy * e + (dx / len) * p.swirl * k * 0.6;
  // burst outward mid-flight, then pull back in
  x += (x - CX) * 0.35 * k;
  y += (y - CY) * 0.35 * k;
  return {
    x, y,
    r: a.r + (b.r - a.r) * e, g: a.g + (b.g - a.g) * e, b: a.b + (b.b - a.b) * e,
    alpha: 1,
    rest: e > 0 ? p.outAng : p.inAng,
  };
};

// Tadpole particle shape (unit size: head radius 1 at 0,0 facing +x, tail tip at x=-3.4). Same paths as splash.js.
const TAIL = new Path2D("M-0.77 0.64C-1.6 0.55-2.4 0.5-3.4 0.25C-2.4 0.05-1.6-0.4-0.77-0.64Z");
const HEAD = new Path2D("M-0.77-0.64A1 1 0 1 1-0.77 0.64Z");
const SHINE = new Path2D("M0.62-0.42A0.32 0.2 0 1 0-0.02-0.42A0.32 0.2 0 1 0 0.62-0.42Z");

// Draw one tadpole facing its movement (vx, vy); when still it keeps facing s.rest.
const drawTadpole = (c: CanvasRenderingContext2D, s: State, vx: number, vy: number, r: number, phase: number) => {
  const moving = Math.hypot(vx, vy) > 0.3;
  const ang = moving ? Math.atan2(vy, vx) + Math.sin(phase) * 0.25 : s.rest;
  const cos = Math.cos(ang) * r, sin = Math.sin(ang) * r;
  c.setTransform(cos, sin, -sin, cos, s.x, s.y);
  const a = c.globalAlpha;
  c.fillStyle = `rgb(${s.r | 0},${s.g | 0},${s.b | 0})`;
  c.globalAlpha = a * 0.55;
  c.fill(TAIL);
  c.globalAlpha = a;
  c.fill(HEAD);
  c.globalAlpha = a * 0.7;
  c.fillStyle = "#fff";
  c.fill(SHINE);
  c.globalAlpha = a;
};

export const LogoMorph = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const canvas = useRef<HTMLCanvasElement>(null);
  const [handle] = useState(() => delayRender("Sampling logo pixels"));
  const [particles, setParticles] = useState<Particle[] | null>(null);

  useLayoutEffect(() => {
    Promise.all([loadImage(staticFile(LOGO_A)), loadImage(staticFile(LOGO_B))])
      .then(([a, b]) => {
        setParticles(buildParticles(sample(a), sample(b)));
        continueRender(handle);
      })
      .catch((e) => {
        throw e;
      });
  }, [handle]);

  // Particles hide while the solid detailed logo is on screen, then take over again to transform.
  const vis =
    f < MORPH_AT
      ? 1 - clamp01((f - OLD_SOLID_AT) / SWAP)
      : clamp01((f - MORPH_AT) / SWAP) * (1 - clamp01((f - RESOLVE_AT - 4) / 12));

  useLayoutEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx || !particles) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, SIZE, SIZE);
    if (vis <= 0) return;
    const head = STEP * 0.42;
    for (const p of particles) {
      const prev = posAt(p, f - 1);
      const s = posAt(p, f);
      ctx.globalAlpha = s.alpha * vis;
      drawTadpole(ctx, s, s.x - prev.x, s.y - prev.y, head * p.size, f / 2.7 + p.tw);
    }
  }, [f, particles, vis]);

  const oldSolid =
    interpolate(f, [OLD_SOLID_AT, OLD_SOLID_AT + SWAP], [0, 1], clamp) * interpolate(f, [MORPH_AT, MORPH_AT + SWAP], [1, 0], clamp);
  const oldPop = spring({ frame: f - OLD_SOLID_AT, fps, config: { damping: 12, stiffness: 160 } });
  // Crisp final logo resolves over the particles, then the whole lockup lifts for the wordmark.
  const resolve = interpolate(f, [RESOLVE_AT, RESOLVE_AT + 14], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const settle = spring({ frame: f - RESOLVE_AT, fps, config: { damping: 10, stiffness: 150 } });
  const lift = spring({ frame: f - (TITLE_AT - 6), fps, config: { damping: 200 } });
  const logoY = interpolate(lift, [0, 1], [0, -70]);
  const box = { position: "absolute", left: OX, top: OY, width: LOGO, height: LOGO } as const;

  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 45%, #FFFFFF 0%, #F8F9FF 45%, #E5EEFF 100%)", overflow: "hidden" }}>
      <Blobs f={f} />
      <AbsoluteFill style={{ transform: `translateY(${logoY}px)` }}>
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", top: CY - SIZE / 2, bottom: -(CY - SIZE / 2) }}>
          <Ripple f={f} start={MORPH_AT} color={TEAL} />
          <Ripple f={f} start={MORPH_AT + 10} color={NAVY} />
          <Ripple f={f} start={RESOLVE_AT} color={TEAL} />
        </AbsoluteFill>
        <Img src={staticFile(LOGO_A)} style={{ ...box, opacity: oldSolid, transform: `scale(${interpolate(oldPop, [0, 1], [0.96, 1])})` }} />
        <canvas ref={canvas} width={SIZE} height={SIZE} style={{ position: "absolute", inset: 0 }} />
        <Img src={staticFile(LOGO_B)} style={{ ...box, opacity: resolve, transform: `scale(${interpolate(settle, [0, 1], [0.95, 1])})` }} />
      </AbsoluteFill>
      <Title f={f} fps={fps} />
    </AbsoluteFill>
  );
};

// Two soft colour blobs drifting slowly behind everything.
const Blobs = ({ f }: { f: number }) => (
  <>
    {[
      { c: NAVY, x: 260, y: 300, s: 0 },
      { c: TEAL, x: 820, y: 780, s: 2 },
    ].map((b) => (
      <div
        key={b.c}
        style={{
          position: "absolute",
          width: 520,
          height: 520,
          borderRadius: "50%",
          background: b.c,
          opacity: 0.08,
          filter: "blur(90px)",
          left: b.x - 260 + Math.sin(f / 30 + b.s) * 40,
          top: b.y - 260 + Math.cos(f / 36 + b.s) * 40,
        }}
      />
    ))}
  </>
);

const Ripple = ({ f, start, color }: { f: number; start: number; color: string }) => {
  const q = interpolate(f, [start, start + 40], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  if (q <= 0 || q >= 1) return null;
  const size = 320 + q * 760;
  return (
    <div
      style={{
        position: "absolute",
        width: size,
        height: size,
        borderRadius: "50%",
        border: `${interpolate(q, [0, 1], [8, 2])}px solid ${color}`,
        opacity: (1 - q) * 0.4,
      }}
    />
  );
};

const Title = ({ f, fps }: { f: number; fps: number }) => {
  const tagIn = spring({ frame: f - (TITLE_AT + 20), fps, config: { damping: 200 } });
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-end", paddingBottom: 120 }}>
      <div style={{ display: "flex", fontFamily: headline, fontWeight: 600, fontSize: 120, color: INK, letterSpacing: -2 }}>
        {"Keluh".split("").map((ch, i) => {
          const s = spring({ frame: f - TITLE_AT - i * 3, fps, config: { damping: 14, stiffness: 140 } });
          return (
            <span key={i} style={{ display: "inline-block", opacity: s, transform: `translateY(${interpolate(s, [0, 1], [40, 0])}px)` }}>
              {ch}
            </span>
          );
        })}
      </div>
      <div
        style={{
          fontFamily: body,
          fontSize: 36,
          color: "#434750",
          letterSpacing: 1,
          marginTop: 4,
          opacity: tagIn,
          transform: `translateY(${interpolate(tagIn, [0, 1], [16, 0])}px)`,
        }}
      >
        Ruang curhat yang mendengar
      </div>
    </AbsoluteFill>
  );
};
