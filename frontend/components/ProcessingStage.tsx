"use client";

import Contours from "./landing/Contours";

const STEPS = [
  "Membaca ketegangan di nada suaramu",
  "Mengubah suaramu jadi teks",
  "Mencari pola pikir yang menjebak",
];

export default function ProcessingStage() {
  return (
    <div className="py-4 md:py-6">
      <section className="malam rounded-[2rem] md:rounded-[2.5rem]" aria-busy="true">
        <Contours className="contour-drift pointer-events-none absolute inset-0 -z-10 h-full w-full text-[#a8ece2]/15" rings={38} cx={200} cy={200} />
        <div className="mx-auto flex max-w-md flex-col items-center px-6 py-14 text-center">
          <img src="/maskot/berpikir.webp" alt="" width={200} height={200} className="awan-float h-48 w-48" />
          <h2 className="mt-4 font-display text-3xl">Sebentar, Awan lagi dengerin ulang.</h2>
          <p className="mt-2 text-white/70">Semua diproses di server Keluh. Nggak ada pihak lain yang ikut dengar.</p>
          <ol className="mt-9 w-full space-y-3 text-left">
            {STEPS.map((s, i) => (
              <li key={s} className={`flex items-center gap-3 rounded-2xl px-4 py-3 ${i < 2 ? "bg-white/10" : "bg-white/5 text-white/50"}`}>
                <span className={`flex h-7 w-7 flex-none items-center justify-center rounded-full text-sm font-semibold ${i < 2 ? "bg-sea text-night" : "bg-white/10"}`}>
                  {i + 1}
                </span>
                <span>{s}</span>
                {i < 2 && <span className="dot-pulse ml-auto" style={{ background: "var(--color-sea)" }} aria-hidden="true" />}
              </li>
            ))}
          </ol>
        </div>
      </section>
    </div>
  );
}
