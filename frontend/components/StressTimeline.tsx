import type { VocalResult } from "@/lib/types";

const W = 560;
const H = 180;
const PAD = { l: 58, r: 12, t: 10, b: 26 };

// Sama dengan backend/app/scoring.py: level()
const ZONES = [
  { from: 67, to: 100, label: "tinggi", fill: "var(--color-amber)", opacity: 0.22 },
  { from: 40, to: 67, label: "sedang", fill: "var(--color-amber)", opacity: 0.1 },
  { from: 0, to: 40, label: "rendah", fill: "var(--color-lagoon)", opacity: 0.06 },
];

export default function StressTimeline({ vocal }: { vocal: VocalResult }) {
  const points = vocal.timeline;
  if (points.length < 2) {
    return <p className="text-sm text-ink-soft">Rekaman terlalu singkat untuk menampilkan perubahan dari waktu ke waktu.</p>;
  }
  const win = vocal.window || 3;
  const offset = vocal.offset || 0;
  // Sumbu waktu = rekaman asli. timeline[].t relatif ke audio yang hening awalnya sudah dipotong.
  const total = Math.max(vocal.recorded || 0, offset + points[points.length - 1].t + win);
  const at = (t: number) => offset + t + win / 2; // titik di tengah jendela analisis
  const x = (sec: number) => PAD.l + (sec / total) * (W - PAD.l - PAD.r);
  const y = (s: number) => PAD.t + (1 - s / 100) * (H - PAD.t - PAD.b);
  const pts = points.map((p) => [x(at(p.t)), y(p.stress)] as const);
  const line = pts.map(([px, py], i) => `${i ? "L" : "M"}${px.toFixed(1)},${py.toFixed(1)}`).join(" ");
  const peak = points.reduce((a, b) => (b.stress > a.stress ? b : a));
  const ticks = Array.from({ length: Math.floor(total / 10) + 1 }, (_, i) => i * 10);
  const voicedEnd = offset + vocal.duration;

  return (
    <figure>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img"
        aria-label={`Grafik tekanan suara selama ${Math.round(total)} detik, tertinggi ${Math.round(peak.stress)} sekitar detik ke-${Math.round(at(peak.t))}`}>
        {ZONES.map((z) => (
          <g key={z.label}>
            <rect x={PAD.l} y={y(z.to)} width={W - PAD.l - PAD.r} height={y(z.from) - y(z.to)} fill={z.fill} fillOpacity={z.opacity} />
            <text x={PAD.l - 8} y={(y(z.to) + y(z.from)) / 2 + 4} textAnchor="end" fontSize="11" className="fill-ink-soft">
              {z.label}
            </text>
          </g>
        ))}
        {/* bagian hening yang tidak dianalisis */}
        {offset > 0.3 && <rect x={x(0)} y={PAD.t} width={x(offset) - x(0)} height={H - PAD.t - PAD.b} fill="var(--color-line)" fillOpacity="0.55" />}
        {total - voicedEnd > 0.3 && (
          <rect x={x(voicedEnd)} y={PAD.t} width={x(total) - x(voicedEnd)} height={H - PAD.t - PAD.b} fill="var(--color-line)" fillOpacity="0.55" />
        )}
        {ticks.map((t) => (
          <text key={t} x={x(t)} y={H - 6} textAnchor="middle" fontSize="11" className="fill-ink-soft">
            {t}s
          </text>
        ))}
        <path d={line} fill="none" stroke="var(--color-dusk)" strokeWidth="2.25" strokeLinejoin="round" />
        {pts.map(([px, py], i) => (
          <circle key={i} cx={px} cy={py} r={points[i] === peak ? 5 : 2.75}
            fill={points[i].silent ? "white" : "var(--color-dusk)"} stroke="var(--color-dusk)" strokeWidth="1.5" />
        ))}
      </svg>
      <figcaption className="mt-1 space-y-1 text-sm text-ink-soft">
        <span className="block">
          Ketegangan tertinggi sekitar detik ke-{Math.round(at(peak.t))} rekamanmu. Coba ingat, apa yang sedang kamu ceritakan
          saat itu?
        </span>
        <span className="block text-xs">
          Tiap titik mewakili {win} detik suara. Titik kosong hampir hening dan tidak ikut dihitung; area abu-abu adalah jeda diam
          di awal atau akhir rekaman.
        </span>
      </figcaption>
    </figure>
  );
}
