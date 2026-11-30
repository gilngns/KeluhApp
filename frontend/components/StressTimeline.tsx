import type { TimelinePoint } from "@/lib/types";

const W = 560;
const H = 180;
const PAD = { l: 52, r: 12, t: 12, b: 26 };

export default function StressTimeline({ points, duration }: { points: TimelinePoint[]; duration: number }) {
  if (points.length < 2) {
    return <p className="text-sm text-ink-soft">Rekaman terlalu singkat untuk menampilkan perubahan dari waktu ke waktu.</p>;
  }
  const seg = 3;
  const total = Math.max(duration, points[points.length - 1].t + seg);
  const x = (t: number) => PAD.l + (t / total) * (W - PAD.l - PAD.r);
  const y = (s: number) => PAD.t + (1 - s / 100) * (H - PAD.t - PAD.b);
  // titik ditempatkan di tengah jendela analisis
  const pts = points.map((p) => [x(p.t + seg / 2), y(p.stress)] as const);
  const line = pts.map(([px, py], i) => `${i ? "L" : "M"}${px.toFixed(1)},${py.toFixed(1)}`).join(" ");
  const area = `${line} L${pts[pts.length - 1][0].toFixed(1)},${y(0)} L${pts[0][0].toFixed(1)},${y(0)} Z`;
  const peak = points.reduce((a, b) => (b.stress > a.stress ? b : a));
  const ticks = Array.from({ length: Math.floor(total / 10) + 1 }, (_, i) => i * 10);

  return (
    <figure>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img"
        aria-label={`Grafik tekanan suara selama ${Math.round(total)} detik, tertinggi ${Math.round(peak.stress)} pada detik ke-${Math.round(peak.t)}`}>
        {[
          [67, "tinggi"],
          [40, "sedang"],
          [0, "rendah"],
        ].map(([v, label]) => (
          <g key={label}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(v as number)} y2={y(v as number)} stroke="var(--color-line)" strokeDasharray={v ? "3 5" : undefined} />
            <text x={PAD.l - 8} y={y(v as number) + (v ? 4 : -4)} textAnchor="end" fontSize="11" className="fill-ink-soft">
              {label}
            </text>
          </g>
        ))}
        {ticks.map((t) => (
          <text key={t} x={x(t)} y={H - 6} textAnchor="middle" fontSize="11" className="fill-ink-soft">
            {t}s
          </text>
        ))}
        <path d={area} fill="var(--color-dusk)" fillOpacity="0.12" />
        <path d={line} fill="none" stroke="var(--color-dusk)" strokeWidth="2.25" strokeLinejoin="round" />
        {pts.map(([px, py], i) => (
          <circle key={i} cx={px} cy={py} r={points[i] === peak ? 5 : 2.5}
            fill={points[i].silent ? "var(--color-mist)" : "var(--color-dusk)"} stroke="var(--color-dusk)" strokeWidth="1.5" />
        ))}
      </svg>
      <figcaption className="mt-1 text-sm text-ink-soft">
        Ketegangan tertinggi sekitar detik ke-{Math.round(peak.t + seg / 2)}. Coba ingat, apa yang sedang kamu ceritakan saat itu?
      </figcaption>
    </figure>
  );
}
