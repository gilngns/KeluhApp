"use client";

import { useEffect, useState } from "react";

const CUACA = [
  { nuvo: "kewalahan", label: "Kewalahan", warna: "#e8878c", judul: "Pas semuanya kerasa terlalu berisik.", isi: "Nggak harus langsung ketemu jawabannya. Kita turunin volumenya dulu, pelan-pelan." },
  { nuvo: "sedih", label: "Sedih", warna: "#6c9bcf", judul: "Pas kamu nahan semuanya diam-diam.", isi: "Bertahan juga termasuk usaha. Nuvo nangkep beban yang belum sempat kamu ucapin." },
  { nuvo: "mengantuk", label: "Capek", warna: "#9a8fd8", judul: "Pas energi tinggal sisa-sisa.", isi: "Capek bukan tanda kamu lemah. Mungkin kamu cuma udah jalan terlalu jauh hari ini." },
  { nuvo: "lega", label: "Lega", warna: "#3fb8aa", judul: "Pas napas mulai longgar lagi.", isi: "Rasa lega juga layak diceritain, biar kamu inget hari kayak gini pernah ada." },
  { nuvo: "bahagia", label: "Senang", warna: "#e8b04b", judul: "Pas kamu ngerasa jadi diri sendiri lagi.", isi: "Cerita yang bikin senang juga boleh. Nuvo ikut seneng dengernya." },
];

/** Nuvo dalam lima "cuaca hati": berganti otomatis tiap 4,2 detik, bisa dipilih atau dijeda. */
export default function Cuaca() {
  const [i, setI] = useState(0);
  const [jeda, setJeda] = useState(false);

  useEffect(() => {
    if (jeda || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = setTimeout(() => setI((i + 1) % CUACA.length), 4200);
    return () => clearTimeout(t);
  }, [i, jeda]);

  const c = CUACA[i];
  return (
    <section id="nuvo" className="bg-[#f6f8fc] py-24 md:py-32">
      <div className="mx-auto grid w-full max-w-[90rem] items-center gap-12 px-5 md:px-10 lg:grid-cols-[0.8fr_1.2fr] lg:gap-16">
        <div className="reveal">
          <p className="label-titik" style={{ ["--titik" as string]: c.warna }}>Kenalan sama Nuvo</p>
          <h2 className="mt-5 font-tebal text-[clamp(2.3rem,4.6vw,4rem)] font-bold leading-[1.02] tracking-[-0.035em] text-ink">
            Satu teman.
            <br />
            <span className="text-ink/50">Banyak cuaca hati.</span>
          </h2>
          <p className="mt-5 max-w-md text-lg leading-relaxed text-ink-soft">
            Nuvo nggak nyuruh kamu pura-pura baik-baik aja. Ekspresinya ikut berubah sama ceritamu, dari yang paling berat sampai yang paling ringan.
          </p>
          <div className="mt-8 flex flex-wrap gap-2" role="group" aria-label="Pilih cuaca hati">
            {CUACA.map((m, k) => (
              <button
                key={m.nuvo}
                type="button"
                aria-pressed={k === i}
                onClick={() => {
                  setI(k);
                  setJeda(true);
                }}
                className="inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-semibold text-ink transition"
                style={{ borderColor: k === i ? m.warna : "rgba(15,45,92,0.14)", background: k === i ? `${m.warna}24` : "#fff" }}
              >
                <span className="h-2 w-2 rounded-full" style={{ background: m.warna }} />
                {m.label}
              </button>
            ))}
          </div>
        </div>

        <div className="relative overflow-hidden rounded-[2.25rem] border border-white bg-white p-5 shadow-[0_40px_80px_-50px_rgba(11,33,73,0.7)] sm:p-7">
          <div className="flex items-center gap-2">
            <div className="flex flex-1 gap-1.5" aria-hidden="true">
              {CUACA.map((m, k) => (
                <span key={m.nuvo} className="h-1 flex-1 overflow-hidden rounded-full bg-ink/10">
                  <span
                    key={k === i ? `${i}-${jeda}` : k}
                    className={`progres-isi block h-full rounded-full ${k === i && !jeda ? "progres-jalan" : ""}`}
                    style={{ background: m.warna, transform: k < i || (k === i && jeda) ? "scaleX(1)" : undefined }}
                  />
                </span>
              ))}
            </div>
            <button
              type="button"
              onClick={() => setJeda(!jeda)}
              aria-label={jeda ? "Putar lagi" : "Jeda"}
              className="grid h-8 w-8 place-items-center rounded-full bg-ink/5 text-ink transition hover:bg-ink/10"
            >
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="currentColor" aria-hidden="true">
                {jeda ? <path d="M8 5v14l11-7z" /> : <path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z" />}
              </svg>
            </button>
          </div>

          <div className="relative mt-4 grid h-[19rem] place-items-center sm:h-[22rem]">
            <span aria-hidden="true" className="absolute inset-0 transition-[background] duration-700" style={{ background: `radial-gradient(circle at 50% 55%, ${c.warna}40, transparent 62%)` }} />
            {[0.95, 0.75, 0.55].map((k) => (
              <span key={k} aria-hidden="true" className="absolute aspect-square rounded-full border transition-colors duration-700" style={{ height: `${k * 100}%`, borderColor: `${c.warna}30` }} />
            ))}
            <img key={c.nuvo} src={`/maskot/${c.nuvo}.webp`} alt={`Nuvo ${c.label.toLowerCase()}`} width={240} height={240} className="maskot-pop relative h-52 w-52 sm:h-60 sm:w-60" />
          </div>

          <div key={`t${i}`} aria-live="polite" className="rise-in kaca mt-2 p-5">
            <p className="label-titik !text-[0.68rem]" style={{ ["--titik" as string]: c.warna }}>Lagi {c.label.toLowerCase()}</p>
            <p className="mt-2 font-tebal text-xl font-bold tracking-[-0.02em] text-ink">{c.judul}</p>
            <p className="mt-1.5 text-[0.95rem] leading-relaxed text-ink-soft">{c.isi}</p>
          </div>
        </div>
      </div>
    </section>
  );
}
