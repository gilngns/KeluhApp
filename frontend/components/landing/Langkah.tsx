"use client";

import { useEffect, useRef, useState } from "react";

const LANGKAH = [
  { maskot: "headphone", judul: "Cerita", isi: "Tekan rekam, ngomong 30–45 detik. Nggak perlu rapi atau runtut. Lagi nggak bisa ngomong? Ketik aja." },
  { maskot: "berpikir", judul: "Keluh membaca", isi: "Nada suaramu dibaca model emosi yang kami latih sendiri. Kata-katamu ditranskrip, lalu dicek dengan 10 pola distorsi kognitif dari CBT." },
  { maskot: "memeluk", judul: "Keluh membalas", isi: "Kalimat yang berat ditandai di transkrip. Kamu dapat satu cara pandang yang lebih seimbang dan satu langkah kecil, bisa dibaca atau didengarkan." },
  { maskot: "lega", judul: "Hapus, lalu lega", isi: "Rekaman dibuang setelah dianalisis. Hapus ceritamu dari server kapan saja. Riwayat obrolan tinggal di perangkatmu sampai kamu hapus." },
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
            <span key={`n${aktif}`} aria-hidden="true" className="rise-in absolute -top-24 left-1/2 -translate-x-1/2 font-display text-[13rem] leading-none text-ink/[0.07]">
              0{aktif + 1}
            </span>
            <img key={l.maskot} src={`/maskot/${l.maskot}.webp`} alt="" width={320} height={320} loading="lazy" decoding="async" className="maskot-pop relative h-72 w-72 lg:h-80 lg:w-80" />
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
            <p className="font-display text-xl text-lagoon">0{i + 1}</p>
            <h3 className="mt-2 font-display text-[clamp(2rem,4vw,3.4rem)] leading-[1.05] tracking-[-0.02em] text-ink">{x.judul}</h3>
            <p className="mt-4 max-w-md text-lg leading-relaxed text-ink-soft">{x.isi}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
