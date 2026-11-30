"use client";

import { forwardRef } from "react";
import SpeakButton from "./SpeakButton";
import type { Finding } from "@/lib/types";

interface Props {
  index: number;
  finding: Finding;
  active: boolean;
  own: string;
  onOwnChange: (v: string) => void;
  onFocus: () => void;
}

const ReframeCard = forwardRef<HTMLElement, Props>(function ReframeCard(
  { index, finding: f, active, own, onOwnChange, onFocus },
  ref,
) {
  const spoken = [
    `Pola pikir: ${f.name}.`,
    `Kamu berkata: ${f.quote}.`,
    f.explanation,
    f.reframe ? `Sudut pandang lain: ${f.reframe}` : "",
    `Coba renungkan: ${f.question}`,
  ].join(" ");

  return (
    <article
      ref={ref}
      tabIndex={-1}
      onFocus={onFocus}
      className={`scroll-mt-24 rounded-2xl bg-white p-6 outline-none transition-shadow md:p-7 ${
        active ? "shadow-[0_0_0_2px_var(--color-amber)]" : "shadow-[0_1px_0_var(--color-line)]"
      }`}
    >
      <header className="flex items-start gap-4">
        <span className="flex h-9 w-9 flex-none items-center justify-center rounded-full bg-amber/35 font-display text-lg font-semibold text-ink">
          {index + 1}
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="font-display text-xl font-semibold text-ink">{f.name}</h3>
          <p className="text-sm text-ink-soft">{f.short}</p>
        </div>
        <SpeakButton text={spoken} />
      </header>

      <blockquote className="mt-5 border-l-2 border-amber pl-4 text-[1.05rem] italic text-ink">
        “{f.quote}”
      </blockquote>
      <p className="mt-3 leading-relaxed text-ink-soft">{f.explanation}</p>

      {f.reframe && (
        <div className="mt-5 rounded-xl bg-lagoon/10 p-4">
          <p className="text-sm font-semibold text-lagoon">Sudut pandang lain</p>
          <p className="mt-1 text-[1.05rem] leading-relaxed text-ink">{f.reframe}</p>
        </div>
      )}

      <div className="mt-5">
        <label htmlFor={`own-${index}`} className="block text-sm font-semibold text-ink">
          {f.question}
        </label>
        <textarea
          id={`own-${index}`}
          value={own}
          onChange={(e) => onOwnChange(e.target.value)}
          rows={2}
          placeholder="Tulis versimu sendiri. Hanya ada di layarmu, tidak dikirim ke server."
          className="mt-2 w-full resize-y rounded-lg border border-line bg-mist/50 px-3 py-2 text-ink placeholder:text-ink-soft/70 focus:border-lagoon focus:outline-none focus:ring-2 focus:ring-lagoon/30"
        />
      </div>
    </article>
  );
});

export default ReframeCard;
