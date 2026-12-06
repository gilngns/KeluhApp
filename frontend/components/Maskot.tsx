"use client";

import { memo, useEffect, useRef, useState } from "react";

/** Nuvo, maskot nuvo Keluh yang hidup: bernapas, berkedip, melambai, matanya mengikuti kursor, dan memantul saat diketuk. */
// memo: induknya (HeroLangit) render ulang tiap huruf sapaan diketik; SVG ini tidak perlu ikut
export default memo(function Maskot({ className = "" }: { className?: string }) {
  const svg = useRef<SVGSVGElement>(null);
  const [pupil, setPupil] = useState({ dx: 0, dy: 0 });
  const [happy, setHappy] = useState(false);

  useEffect(() => {
    const onMove = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return; // jari yang menggulir di HP tidak perlu diikuti mata
      const r = svg.current?.getBoundingClientRect();
      if (!r) return;
      // arah ke kursor, dibatasi beberapa piksel agar pupil tetap di dalam mata
      const ax = e.clientX - (r.left + r.width / 2), ay = e.clientY - (r.top + r.height / 2);
      const len = Math.hypot(ax, ay) || 1;
      setPupil({ dx: (ax / len) * 3, dy: (ay / len) * 2.5 });
    };
    window.addEventListener("pointermove", onMove);
    return () => window.removeEventListener("pointermove", onMove);
  }, []);

  const bounce = () => {
    if (happy) return;
    setHappy(true);
    setTimeout(() => setHappy(false), 900);
  };

  return (
    <button type="button" onClick={bounce} aria-label="Nuvo, maskot Keluh. Ketuk untuk menyapa" className={`maskot ${happy ? "is-happy" : ""} ${className}`}>
      <svg ref={svg} viewBox="0 0 260 260" aria-hidden="true">
        <defs>
          <linearGradient id="maskot-body" x1="15%" y1="0%" x2="85%" y2="100%">
            <stop offset="0%" stopColor="#F3F9FF" />
            <stop offset="58%" stopColor="#D4E8FC" />
            <stop offset="100%" stopColor="#B6D4F5" />
          </linearGradient>
        </defs>
        <ellipse className="maskot-shadow" cx="130" cy="226" rx="54" ry="9" fill="#153263" opacity="0.2" />
        <g className="maskot-body">
          <path d="M98 184 C 96 196, 108 198, 114 188 Z" fill="#9EC0EA" stroke="#153263" strokeWidth="4" strokeLinejoin="round" />
          <path d="M144 188 C 150 198, 162 196, 160 184 Z" fill="#9EC0EA" stroke="#153263" strokeWidth="4" strokeLinejoin="round" />
          <g className="maskot-arm">
            <path d="M198 136 C 218 128, 232 108, 222 98 C 212 90, 200 106, 196 124" fill="#CFE4FA" stroke="#153263" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
          </g>
          <g className="maskot-arcs" fill="none" stroke="#22A89C" strokeWidth="3.6" strokeLinecap="round">
            <path d="M226 84 C 234 89, 237 97, 236 106" />
            <path d="M234 76 C 245 83, 249 95, 247 108" opacity="0.85" />
          </g>
          <path
            d="M72 182 C 44 180, 34 150, 52 130 C 46 106, 68 84, 94 90 C 106 64, 148 60, 168 84 C 192 78, 216 98, 208 124 C 224 136, 218 168, 194 178 C 182 184, 160 184, 142 184 C 120 184, 92 184, 72 182 Z"
            fill="url(#maskot-body)"
            stroke="#153263"
            strokeWidth="4.2"
            strokeLinejoin="round"
          />
          <path d="M54 148 C 52 168, 70 179, 98 179 C 80 174, 65 164, 58 148 Z" fill="#99BCE6" opacity="0.7" />
          <path d="M64 148 C 56 156, 66 168, 76 160" fill="none" stroke="#153263" strokeWidth="4" strokeLinecap="round" />
          <ellipse cx="94" cy="146" rx="9" ry="5.5" fill="#8BB6E8" opacity="0.65" />
          <ellipse cx="166" cy="146" rx="9" ry="5.5" fill="#8BB6E8" opacity="0.65" />
          {happy ? (
            <g fill="none" stroke="#153263" strokeWidth="4" strokeLinecap="round">
              <path d="M97 132 Q 106 121 115 132" />
              <path d="M145 132 Q 154 121 163 132" />
            </g>
          ) : (
            <g>
              <g className="maskot-eye">
                <circle cx="106" cy="130" r="8.5" fill="#153263" />
                <circle cx={108.5 + pupil.dx} cy={127.5 + pupil.dy} r="3.2" fill="#fff" />
              </g>
              <g className="maskot-eye">
                <circle cx="154" cy="130" r="8.5" fill="#153263" />
                <circle cx={156.5 + pupil.dx} cy={127.5 + pupil.dy} r="3.2" fill="#fff" />
              </g>
            </g>
          )}
          <path d="M122 145 Q 130 154 138 145" fill="none" stroke="#153263" strokeWidth="3.8" strokeLinecap="round" />
        </g>
      </svg>
    </button>
  );
});
