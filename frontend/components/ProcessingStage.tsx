"use client";

import { useRef } from "react";
import Pond from "./Pond";

const STEPS = [
  "Membaca ketegangan di nada suaramu",
  "Mengubah suaramu menjadi teks",
  "Mencari pola pikir yang menjebak",
];

export default function ProcessingStage() {
  const level = useRef(0);
  return (
    <section className="mx-auto flex max-w-md flex-col items-center py-12 text-center" aria-busy="true">
      <div className="w-64">
        <Pond levelRef={level} active={false} busy progress={0} onPress={() => undefined} label="Sedang memproses" disabled />
      </div>
      <h2 className="mt-6 font-display text-2xl font-semibold text-ink">Sebentar, sedang mendengarkan ulang</h2>
      <p className="mt-2 text-ink-soft">Semua diproses di server EchoMirror, tidak ada pihak lain yang ikut mendengar.</p>
      <ol className="mt-8 w-full space-y-3 text-left">
        {STEPS.map((s, i) => (
          <li key={s} className="flex items-center gap-3 text-ink">
            <span
              className={`flex h-7 w-7 flex-none items-center justify-center rounded-full text-sm font-semibold ${
                i < 2 ? "bg-dusk/15 text-dusk" : "bg-line/60 text-ink-soft"
              }`}
            >
              {i + 1}
            </span>
            <span className={i < 2 ? "" : "text-ink-soft"}>{s}</span>
            {i < 2 && <span className="dot-pulse ml-auto" aria-hidden="true" />}
          </li>
        ))}
      </ol>
    </section>
  );
}
