"use client";

import { useEffect, useRef, useState } from "react";

// Pola napas 4-4-6: tarik, tahan, hembuskan. Tiga putaran cukup buat menurunkan tempo.
const FASE = [
  { id: "tarik", teks: "Tarik napas", detik: 4, skala: 1 },
  { id: "tahan", teks: "Tahan", detik: 4, skala: 1 },
  { id: "hembus", teks: "Hembuskan pelan", detik: 6, skala: 0.62 },
] as const;
const PUTARAN = 3;

/** Latihan napas bareng Nuvo: lingkaran mengembang dan mengempis mengikuti fase, Nuvo ikut di tengahnya. */
export default function Napas() {
  const [jalan, setJalan] = useState(false);
  const [f, setF] = useState(0);
  const [putaran, setPutaran] = useState(0);
  const [sisa, setSisa] = useState(0);
  const [selesai, setSelesai] = useState(false);
  const timer = useRef<ReturnType<typeof setInterval>>(undefined);

  useEffect(() => {
    if (!jalan) return;
    setSisa(FASE[f].detik);
    timer.current = setInterval(() => setSisa((s) => s - 1), 1000);
    const pindah = setTimeout(() => {
      if (f < FASE.length - 1) return setF(f + 1);
      if (putaran + 1 < PUTARAN) {
        setPutaran(putaran + 1);
        return setF(0);
      }
      setJalan(false);
      setSelesai(true);
    }, FASE[f].detik * 1000);
    return () => {
      clearInterval(timer.current);
      clearTimeout(pindah);
    };
  }, [jalan, f, putaran]);

  const mulai = () => {
    setSelesai(false);
    setPutaran(0);
    setF(0);
    setJalan(true);
  };

  const fase = FASE[f];
  const skala = jalan ? fase.skala : 0.62;
  const nuvo = selesai ? "bahagia" : jalan ? "lega" : "memeluk";

  return (
    <div className="flex flex-col items-center text-center">
      <div className="relative flex h-[17rem] w-[17rem] items-center justify-center sm:h-[20rem] sm:w-[20rem]" aria-hidden="true">
        {[1, 0.8, 0.6].map((k, i) => (
          <span
            key={k}
            className="absolute rounded-full border border-white/50 bg-white/10"
            style={{
              inset: `${(1 - k) * 50}%`,
              transform: `scale(${skala})`,
              transition: `transform ${jalan ? fase.detik : 0.8}s cubic-bezier(0.45, 0, 0.35, 1) ${i * 0.12}s`,
            }}
          />
        ))}
        <img key={nuvo} src={`/maskot/${nuvo}.webp`} alt="" width={176} height={176} className="maskot-pop relative h-36 w-36 sm:h-44 sm:w-44" />
      </div>

      <p aria-live="polite" className="mt-6 min-h-[2.6rem] font-tebal text-[clamp(1.5rem,2.8vw,2rem)] font-bold tracking-[-0.02em] text-ink">
        {jalan ? `${fase.teks} · ${Math.max(sisa, 1)}` : selesai ? "Nah. Gimana rasanya sekarang?" : "Ikuti lingkarannya, tiga putaran."}
      </p>
      {jalan && <p className="mt-1 text-sm text-ink/70">Putaran {putaran + 1} dari {PUTARAN}</p>}
      <div className="mt-6 flex flex-wrap justify-center gap-3">
        {jalan ? (
          <button type="button" onClick={() => setJalan(false)} className="btn-secondary">
            Berhenti
          </button>
        ) : (
          <button type="button" onClick={mulai} className="btn-primary">
            {selesai ? "Ulangi" : "Mulai napas bareng Nuvo"}
          </button>
        )}
        {selesai && (
          <a href="/ruang/index.html" className="btn-secondary">
            Sekarang cerita
          </a>
        )}
      </div>
    </div>
  );
}
