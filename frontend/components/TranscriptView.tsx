import type { ReactNode } from "react";
import type { Finding } from "@/lib/types";

interface Props {
  text: string;
  findings: Finding[];
  activeIndex: number | null;
  onSelect: (i: number) => void;
}

/** Transkrip dengan kalimat ber-distorsi ditandai stabilo bernomor yang terhubung ke kartu reframing. */
export default function TranscriptView({ text, findings, activeIndex, onSelect }: Props) {
  if (!text.trim()) {
    return (
      <p className="text-ink-soft">
        Tidak ada kata yang tertangkap. Mungkin suaranya terlalu pelan atau ada banyak bising. Coba rekam ulang lebih dekat ke mikrofon.
      </p>
    );
  }
  const parts: ReactNode[] = [];
  let pos = 0;
  findings.forEach((f, i) => {
    if (f.start < pos) return;
    if (f.start > pos) parts.push(text.slice(pos, f.start));
    parts.push(
      <mark
        key={i}
        className={`cursor-pointer rounded-[3px] px-0.5 text-ink transition-colors ${
          activeIndex === i ? "bg-amber/70" : "bg-amber/35 hover:bg-amber/55"
        }`}
        role="button"
        tabIndex={0}
        aria-label={`Pola pikir ${i + 1}: ${f.name}`}
        onClick={() => onSelect(i)}
        onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), onSelect(i))}
      >
        <sup className="mr-0.5 font-display text-[0.7em] font-semibold text-ink">{i + 1}</sup>
        {text.slice(f.start, f.end)}
      </mark>,
    );
    pos = f.end;
  });
  if (pos < text.length) parts.push(text.slice(pos));
  return <p className="font-body text-[1.12rem] leading-[1.85] text-ink">{parts}</p>;
}
