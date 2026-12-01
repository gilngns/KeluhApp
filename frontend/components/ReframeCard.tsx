"use client";

import { forwardRef, useState } from "react";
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
  const [writing, setWriting] = useState(own.length > 0);
  // Versi dengar dibuat ringkas: yang paling penting dulu, penjelasan teknis tidak ikut dibacakan.
  const spoken = [
    `Kamu bilang: ${f.quote}.`,
    f.reframe ? `Coba lihat dari sisi lain: ${f.reframe}` : "",
    `Renungkan: ${f.question}`,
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

      {f.reframe && (
        <div className="mt-4 rounded-xl bg-lagoon/10 p-4">
          <p className="text-sm font-semibold text-lagoon">Sudut pandang lain</p>
          <p className="mt-1 text-[1.1rem] leading-relaxed text-ink">{f.reframe}</p>
        </div>
      )}

      <p className="mt-4 leading-relaxed text-ink">
        <span className="text-ink-soft">Renungkan:</span> {f.question}
      </p>

      <details className="mt-3 text-sm text-ink-soft">
        <summary className="cursor-pointer select-none underline-offset-4 hover:text-ink hover:underline">Kenapa kalimat ini ditandai?</summary>
        <p className="mt-2 leading-relaxed">{f.explanation}</p>
      </details>

      {/* Menulis versi sendiri itu opsional: tidak ada kotak isian yang langsung terbuka */}
      {writing ? (
        <div className="mt-4">
          <label htmlFor={`own-${index}`} className="block text-sm font-semibold text-ink">
            Versiku sendiri
          </label>
          <textarea
            id={`own-${index}`}
            value={own}
            onChange={(e) => onOwnChange(e.target.value)}
            rows={2}
            autoFocus
            placeholder="Hanya ada di layarmu, tidak dikirim ke server."
            className="mt-2 w-full resize-y rounded-lg border border-line bg-mist/50 px-3 py-2 text-ink placeholder:text-ink-soft/70 focus:border-lagoon focus:outline-none focus:ring-2 focus:ring-lagoon/30"
          />
        </div>
      ) : (
        <button type="button" onClick={() => setWriting(true)} className="btn-ghost mt-2 px-0 text-sm print:hidden">
          Tulis versiku sendiri (opsional)
        </button>
      )}
    </article>
  );
});

export default ReframeCard;
