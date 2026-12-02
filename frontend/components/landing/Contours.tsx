/** Garis kontur bergelombang (seperti peta topografi / riak air). Deterministik: tidak memakai Math.random agar hasil build statis sama. */
export default function Contours({ className, rings = 26, cx = 230, cy = 250 }: { className?: string; rings?: number; cx?: number; cy?: number }) {
  const paths = Array.from({ length: rings }, (_, i) => {
    const r = 10 + i * 9;
    let d = "";
    for (let s = 0; s <= 120; s++) {
      const t = (s / 120) * Math.PI * 2;
      const rr = r * (1 + 0.09 * Math.sin(3 * t + i * 0.35) + 0.05 * Math.sin(5 * t - i * 0.22) + 0.03 * Math.sin(7 * t + i * 0.5));
      d += `${s ? "L" : "M"}${(cx + rr * Math.cos(t)).toFixed(1)} ${(cy + rr * 0.86 * Math.sin(t)).toFixed(1)}`;
    }
    return d + "Z";
  });
  return (
    <svg viewBox="0 0 400 400" preserveAspectRatio="xMidYMid slice" className={className} aria-hidden="true">
      {paths.map((d, i) => (
        <path key={i} d={d} fill="none" stroke="currentColor" strokeWidth={i % 4 === 0 ? 1.1 : 0.6} />
      ))}
    </svg>
  );
}
