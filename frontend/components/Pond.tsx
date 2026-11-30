"use client";

import { useEffect, useRef, type MutableRefObject } from "react";

const RINGS = 6;
const SIZE = 360;
const C = SIZE / 2;
const BASE_R = 62;
const PROGRESS_R = 170;
const CIRC = 2 * Math.PI * PROGRESS_R;

interface Props {
  levelRef: MutableRefObject<number>;
  active: boolean;
  busy?: boolean;
  progress: number; // 0–1 menuju target durasi
  onPress: () => void;
  label: string;
  disabled?: boolean;
}

/**
 * Riak air: tiap lingkaran memantulkan energi suara dengan jeda waktu,
 * seperti gelombang yang menjalar keluar dari titik bicara.
 */
export default function Pond({ levelRef, active, busy, progress, onPress, label, disabled }: Props) {
  const ringRefs = useRef<(SVGCircleElement | null)[]>([]);
  const history = useRef<number[]>(new Array(RINGS * 8).fill(0));

  useEffect(() => {
    if (!active) {
      ringRefs.current.forEach((el, i) => {
        if (!el) return;
        el.setAttribute("r", String(BASE_R + 16 + i * 17));
        el.style.opacity = String(0.5 - i * 0.07);
      });
      return;
    }
    let raf = 0;
    const tick = () => {
      const h = history.current;
      h.pop();
      h.unshift(levelRef.current);
      ringRefs.current.forEach((el, i) => {
        if (!el) return;
        const lvl = h[i * 8] ?? 0;
        el.setAttribute("r", String(BASE_R + 16 + i * 17 + lvl * (18 + i * 6)));
        el.style.opacity = String(Math.max(0.06, 0.55 - i * 0.08 + lvl * 0.3));
      });
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [active, levelRef]);

  return (
    <div className="relative mx-auto aspect-square w-full max-w-[22rem]">
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} className="absolute inset-0 h-full w-full" aria-hidden="true">
        <defs>
          <radialGradient id="pond-water" cx="50%" cy="45%" r="55%">
            <stop offset="0%" stopColor="var(--color-lagoon)" stopOpacity="0.16" />
            <stop offset="100%" stopColor="var(--color-lagoon)" stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx={C} cy={C} r={C - 4} fill="url(#pond-water)" />
        <g className={!active && !busy ? "pond-breathe" : busy ? "pond-busy" : undefined} style={{ transformOrigin: "center" }}>
          {Array.from({ length: RINGS }).map((_, i) => (
            <circle
              key={i}
              ref={(el) => {
                ringRefs.current[i] = el;
              }}
              cx={C}
              cy={C}
              r={BASE_R + 16 + i * 17}
              fill="none"
              stroke="var(--color-dusk)"
              strokeWidth={i === 0 ? 2 : 1.25}
            />
          ))}
        </g>
        {active && (
          <circle
            cx={C}
            cy={C}
            r={PROGRESS_R}
            fill="none"
            stroke="var(--color-lagoon)"
            strokeWidth="3"
            strokeLinecap="round"
            strokeDasharray={CIRC}
            strokeDashoffset={CIRC * (1 - Math.min(1, progress))}
            transform={`rotate(-90 ${C} ${C})`}
            style={{ transition: "stroke-dashoffset 200ms linear" }}
          />
        )}
      </svg>
      <button
        type="button"
        onClick={onPress}
        disabled={disabled}
        aria-label={label}
        className={`absolute left-1/2 top-1/2 flex h-[34%] w-[34%] -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full text-white shadow-[0_10px_30px_-10px_rgba(29,35,64,0.6)] transition-colors focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-lagoon/40 disabled:cursor-not-allowed disabled:opacity-60 ${
          active ? "bg-ink hover:bg-ink-soft" : "bg-dusk hover:bg-[#6a4f93]"
        }`}
      >
        {active ? (
          <svg viewBox="0 0 24 24" className="h-9 w-9" fill="currentColor" aria-hidden="true">
            <rect x="6" y="6" width="12" height="12" rx="2.5" />
          </svg>
        ) : (
          <svg viewBox="0 0 24 24" className="h-10 w-10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
            <rect x="9" y="3" width="6" height="11" rx="3" />
            <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" />
          </svg>
        )}
      </button>
    </div>
  );
}
