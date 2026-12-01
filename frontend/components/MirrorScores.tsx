import type { EmotionKey, Mirror, VocalResult } from "@/lib/types";

const EMO_LABEL: Record<EmotionKey, string> = {
  neutral: "Netral",
  happy: "Senang",
  sad: "Sedih",
  angry: "Marah",
  fear: "Cemas",
  disgust: "Jengkel",
  surprise: "Terkejut",
};

const CV = 140;
const CT = 220;

function radius(score: number) {
  // luas lingkaran sebanding skor; minimal tetap terlihat
  return 34 + Math.sqrt(Math.max(0, score) / 100) * 62;
}

export default function MirrorScores({ vocal, mirror }: { vocal: VocalResult; mirror: Mirror | null }) {
  const rv = radius(vocal.stress);
  const rt = mirror ? radius(mirror.text) : 70;
  const top = (Object.entries(vocal.emotions) as [EmotionKey, number][]).sort((a, b) => b[1] - a[1]).slice(0, 3);

  return (
    <div>
      <svg viewBox="0 0 360 220" className="mx-auto w-full max-w-md" role="img"
        aria-label={`Tekanan suara ${Math.round(vocal.stress)} dari 100${mirror ? `, beban kata ${Math.round(mirror.text)} dari 100` : ""}`}>
        <circle cx={CV} cy={110} r={rv} fill="var(--color-dusk)" fillOpacity="0.16" stroke="var(--color-dusk)" strokeWidth="2" />
        <circle
          cx={CT}
          cy={110}
          r={rt}
          fill={mirror ? "var(--color-lagoon)" : "none"}
          fillOpacity="0.16"
          stroke="var(--color-lagoon)"
          strokeWidth="2"
          strokeDasharray={mirror ? undefined : "4 6"}
          className={mirror ? undefined : "pond-breathe"}
          style={{ transformOrigin: `${CT}px 110px` }}
        />
        {/* angka diletakkan di sisi luar masing-masing lingkaran agar tidak bertumpuk di irisan */}
        <text x={CV - rv * 0.42} y={118} textAnchor="middle" className="fill-dusk font-display" fontSize="36" fontWeight="600">
          {Math.round(vocal.stress)}
        </text>
        <text x={CT + rt * 0.42} y={118} textAnchor="middle" className="fill-lagoon font-display" fontSize="36" fontWeight="600">
          {mirror ? Math.round(mirror.text) : "…"}
        </text>
      </svg>

      <div className="flex justify-center gap-8 text-sm text-ink-soft">
        <span className="flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-dusk" aria-hidden="true" />Nada suara</span>
        <span className="flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-lagoon" aria-hidden="true" />Isi kata-kata</span>
      </div>
      <p className="mt-4 text-[1.05rem] leading-relaxed text-ink" aria-live="polite">
        {mirror ? mirror.insight : "Membandingkan nada suaramu dengan isi ceritamu…"}
      </p>

      <div className="mt-5 flex items-center gap-4 rounded-2xl bg-white px-5 py-4">
        <div>
          <p className="text-sm text-ink-soft">Skor stres akhir</p>
          <p className="font-display text-4xl font-semibold leading-none text-ink tabular-nums">
            {mirror ? Math.round(mirror.final) : "…"}
            {mirror && <span className="ml-2 align-middle text-base font-normal text-ink-soft">{mirror.final_level}</span>}
          </p>
        </div>
        <p className="ml-auto max-w-52 text-right text-xs leading-relaxed text-ink-soft">
          {mirror
            ? `${Math.round(mirror.weights.voice * 100)}% nada suara + ${Math.round(mirror.weights.text * 100)}% isi kata. Isi kata lebih berbobot karena lebih bisa diandalkan.`
            : "Menunggu analisis kata-kata…"}
        </p>
      </div>

      <dl className="mt-6 space-y-2">
        {top.map(([k, p]) => (
          <div key={k} className="grid grid-cols-[5.5rem_1fr_2.5rem] items-center gap-3 text-sm">
            <dt className="text-ink-soft">{EMO_LABEL[k] ?? k}</dt>
            <dd className="h-2 overflow-hidden rounded-full bg-line/60">
              <div className="h-full rounded-full bg-dusk/70" style={{ width: `${Math.round(p * 100)}%` }} />
            </dd>
            <dd className="text-right tabular-nums text-ink-soft">{Math.round(p * 100)}%</dd>
          </div>
        ))}
      </dl>
      {vocal.source === "heuristic" && (
        <p className="mt-3 text-xs text-ink-soft">Model emosi belum dimuat; skor suara memakai perkiraan prosodi sederhana.</p>
      )}
    </div>
  );
}
