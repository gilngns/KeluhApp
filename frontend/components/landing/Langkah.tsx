"use client";

import { useEffect, useRef, useState } from "react";

const LANGKAH = [
  { maskot: "headphone", judul: "Tekan rekam", isi: "Cerita 30–45 detik. Nggak perlu rapi atau runtut. Ngomong aja kayak lagi nelpon teman." },
  { maskot: "berpikir", judul: "Nuvo mendengarkan", isi: "Keluh membaca ketegangan di nada suaramu dan pola pikir di kata-katamu, di server Keluh sendiri." },
  { maskot: "memeluk", judul: "Satu inti buat kamu", isi: "Kamu dapat satu cara lain melihat pikiranmu dan satu langkah kecil. Bisa didengarkan, nggak cuma dibaca." },
  { maskot: "lega", judul: "Akhiri, lalu lega", isi: "Tekan akhiri sesi. Rekaman dan transkrip dihapus dari server. Yang tersisa cuma waktu dan skor di browser-mu." },
];

/**
 * Cara kerja sebagai cerita gulir: di desktop Nuvo menempel di kiri dan berganti ekspresi
 * mengikuti langkah yang sedang dibaca di kanan. Di HP tiap langkah membawa gambarnya sendiri.
 */
export default function Langkah() {
  const [aktif, setAktif] = useState(0);
  const item = useRef<(HTMLLIElement | null)[]>([]);

  useEffect(() => {
    const io = new IntersectionObserver(
      (es) => es.forEach((e) => e.isIntersecting && setAktif(Number((e.target as HTMLElement).dataset.i))),
      { rootMargin: "-45% 0px -45% 0px" },
    );
    item.current.forEach((el) => el && io.observe(el));
    return () => io.disconnect();
  }, []);

  const l = LANGKAH[aktif];
  return (
    <div className="grid gap-10 md:grid-cols-2">
      <div className="hidden md:block">
        <div className="sticky top-0 flex h-svh items-center justify-center">
          <div className="relative flex items-center justify-center">
            <span key={`n${aktif}`} aria-hidden="true" className="rise-in absolute -top-24 left-1/2 -translate-x-1/2 font-tebal text-[13rem] font-extrabold leading-none text-ink/[0.06]">
              0{aktif + 1}
            </span>
            <img key={l.maskot} src={`/maskot/${l.maskot}.webp`} alt="" width={320} height={320} className="maskot-pop relative h-72 w-72 lg:h-80 lg:w-80" />
          </div>
          <div className="absolute left-0 top-1/2 flex -translate-y-1/2 flex-col gap-3" aria-hidden="true">
            {LANGKAH.map((x, i) => (
              <span key={x.judul} className={`w-1.5 rounded-full transition-all duration-500 ${i === aktif ? "h-10 bg-ink" : "h-3 bg-ink/20"}`} />
            ))}
          </div>
        </div>
      </div>

      <ol>
        {LANGKAH.map((x, i) => (
          <li
            key={x.judul}
            ref={(el) => {
              item.current[i] = el;
            }}
            data-i={i}
            className={`flex flex-col justify-center py-10 transition-opacity duration-500 md:min-h-[80svh] md:py-0 ${i === aktif ? "" : "md:opacity-30"}`}
          >
            <img src={`/maskot/${x.maskot}.webp`} alt="" width={160} height={160} className="mb-4 h-32 w-32 md:hidden" loading="lazy" />
            <p className="font-tebal text-xl font-bold text-lagoon">0{i + 1}</p>
            <h3 className="mt-2 font-tebal text-[clamp(2rem,4vw,3.4rem)] font-bold leading-[1.05] tracking-[-0.035em] text-ink">{x.judul}</h3>
            <p className="mt-4 max-w-md text-lg leading-relaxed text-ink-soft">{x.isi}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
