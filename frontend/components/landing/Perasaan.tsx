"use client";

import { useState } from "react";

// Tiap perasaan: ekspresi maskot (file di /maskot/) + balasan singkat.
const PERASAAN = [
  { label: "Sedih", maskot: "sedih", balas: "Sedih itu boleh. Kamu nggak harus langsung baikan hari ini." },
  { label: "Kewalahan", maskot: "kewalahan", balas: "Satu-satu aja. Ceritain bagian yang paling berat dulu." },
  { label: "Pengen nangis", maskot: "menangis", balas: "Nangis aja dulu. Nuvo tungguin sampai kamu siap cerita." },
  { label: "Lelah", maskot: "berselimut", balas: "Rebahan sebentar. Ceritanya bisa nunggu kamu." },
  { label: "Kaget", maskot: "terkejut", balas: "Ada yang bikin kaget, ya? Ceritain kejadiannya pelan-pelan." },
  { label: "Mulai lega", maskot: "lega", balas: "Napasmu mulai longgar. Pelan-pelan aja terusnya." },
  { label: "Bahagia", maskot: "bahagia", balas: "Ikut senang! Kabar baik juga enak diceritain." },
];

/** Chip perasaan di landing: pilih satu, Nuvo ikut berubah ekspresi dan membalas. */
export default function Perasaan() {
  const [pilih, setPilih] = useState<number | null>(null);
  const aktif = pilih === null ? null : PERASAAN[pilih];

  return (
    <div className="mt-10 grid items-center gap-10 md:grid-cols-[1.3fr_1fr]">
      <div className="reveal">
        <p className="text-ink-soft">Hari ini rasanya gimana? Pilih satu.</p>
        <ul className="mt-4 flex max-w-xl flex-wrap gap-2.5">
          {PERASAAN.map((p, i) => (
            <li key={p.label}>
              <button
                type="button"
                aria-pressed={pilih === i}
                onClick={() => setPilih(pilih === i ? null : i)}
                className={`rounded-full border px-4 py-2 font-semibold transition-all duration-200 hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-lagoon/30 ${
                  pilih === i ? "border-ink bg-ink text-white" : "border-ink/20 bg-white text-ink hover:border-ink"
                }`}
              >
                {p.label}
              </button>
            </li>
          ))}
        </ul>
      </div>
      <div className="flex flex-col items-center">
        <p aria-live="polite" className="bubble-say min-h-[3.2rem] max-w-xs text-center font-display text-lg leading-snug">
          {aktif?.balas ?? "Pilih satu perasaan di sebelah, Nuvo ikut nemenin."}
        </p>
        <img
          key={aktif?.maskot ?? "mengintip"}
          src={`/maskot/${aktif?.maskot ?? "mengintip"}.webp`}
          alt=""
          width={240}
          height={240}
          className="maskot-pop mt-4 h-52 w-52 drop-shadow-[0_20px_30px_rgba(11,33,73,0.25)] md:h-60 md:w-60"
        />
      </div>
    </div>
  );
}
