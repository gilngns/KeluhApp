"use client";

import { useEffect, useRef } from "react";
import Maskot from "@/components/Maskot";

const PITA = ["Curhat lewat suara", "Atau ketik aja", "Baca nada suara", "Cek pola pikir", "Cara pandang baru", "Rem belanja impulsif", "Napas 4-4-6", "Tanpa akun", "Bisa dipasang di HP"];

// angka contoh mengikuti rumus asli: 0,40 × 48 + 0,60 × 71 = 61,8 → 62
const SUARA = 48, KATA = 71, AKHIR = Math.round(0.4 * SUARA + 0.6 * KATA);

/** Hero: aurora yang mengikuti kursor, judul besar di kiri, Nuvo dikelilingi kartu kaca contoh hasil Keluh di kanan. */
export default function HeroAurora() {
  const aurora = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = aurora.current!;
    const gerak = (e: PointerEvent) => {
      el.style.setProperty("--mx", `${(e.clientX / innerWidth) * 100}%`);
      el.style.setProperty("--my", `${(e.clientY / innerHeight) * 100}%`);
    };
    window.addEventListener("pointermove", gerak, { passive: true });
    return () => window.removeEventListener("pointermove", gerak);
  }, []);

  return (
    <section id="beranda" className="relative isolate overflow-hidden bg-[#f6f8fc]">
      <div ref={aurora} className="aurora" aria-hidden="true">
        <i /><i /><i /><i />
      </div>

      <div className="mx-auto grid min-h-svh w-full max-w-[90rem] items-center gap-10 px-5 pb-16 pt-28 md:px-10 lg:grid-cols-[1.1fr_1fr] lg:pt-32">
        <div>
          <p className="kaca inline-flex items-center gap-2 rounded-full py-1.5 pl-1.5 pr-4 text-sm font-medium text-ink-soft">
            <span className="grid h-6 w-6 place-items-center rounded-full bg-[linear-gradient(135deg,#e8b04b,#e8878c)] text-white">
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="currentColor" aria-hidden="true"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z" /></svg>
            </span>
            Buat pikiran jam 2 pagi yang susah dijelasin
          </p>

          <h1 className="mt-6 font-tebal text-[clamp(2.9rem,6.2vw,5.4rem)] font-extrabold leading-[0.95] tracking-[-0.045em] text-ink">
            Kepala penuh?
            <br />
            <span className="kilau">Keluarin aja.</span>
            <br />
            <span className="font-semibold text-ink/55">
              Nuvo <span className="sapuan text-ink">dengerin.</span>
            </span>
          </h1>

          <p className="mt-6 max-w-xl text-lg leading-relaxed text-ink-soft">
            Keluh itu ruang curhat lewat suara. Ngomong 30–45 detik ke Nuvo, lalu Keluh balikin satu cara lain melihat pikiranmu dan satu langkah kecil yang bisa kamu lakuin sekarang.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <a href="/ruang/index.html" className="btn-primary px-7 py-3.5 text-lg">
              Mulai cerita
              <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
            </a>
            <a href="#coba" className="kaca rounded-full px-6 py-3.5 font-bold text-ink transition hover:-translate-y-0.5">
              Coba dulu di sini
            </a>
          </div>

          <ul className="mt-8 flex flex-wrap gap-x-5 gap-y-2 text-sm text-ink-soft">
            {["Tanpa akun", "Dihapus saat sesi diakhiri", "AI di server sendiri"].map((t) => (
              <li key={t} className="flex items-center gap-2">
                <svg viewBox="0 0 24 24" className="h-4 w-4 text-lagoon" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
                {t}
              </li>
            ))}
          </ul>
        </div>

        {/* Nuvo + kartu kaca: contoh hasil yang benar-benar diberikan Keluh */}
        {/* HP: kartu di atas, Nuvo di bawah supaya tidak tertutup; layar lebar: Nuvo di tengah */}
        <div className="relative mx-auto aspect-[5/6] w-full max-w-[34rem] sm:aspect-square">
          <div className="absolute inset-x-[18%] bottom-[4%] aspect-square sm:inset-[22%] sm:aspect-auto">
            <span aria-hidden="true" className="absolute -inset-[18%] rounded-full border border-white/80 bg-white/30" />
            <span aria-hidden="true" className="absolute inset-0 rounded-full bg-[radial-gradient(circle,rgba(114,217,204,0.35),transparent_70%)]" />
            <Maskot className="relative h-full w-full" />
          </div>

          <div aria-hidden="true" className="kaca mengambang-a absolute left-0 top-0 w-44 p-3 sm:top-[6%] sm:w-60 sm:p-4">
            <p className="label-titik !text-[0.68rem]">Nuvo nangkep</p>
            <p className="mt-2 text-[0.85rem] font-semibold leading-snug text-ink sm:text-[0.92rem]">“Kamu bukan gagal. Kamu cuma lagi capek banget.”</p>
          </div>

          <div aria-hidden="true" className="kaca mengambang-b absolute right-0 top-[10%] w-32 p-3 text-center sm:top-[14%] sm:w-40 sm:p-4">
            <p className="label-titik !text-[0.68rem]" style={{ ["--titik" as string]: "#e8b04b" }}>Skor stres</p>
            <svg viewBox="0 0 100 100" className="mx-auto mt-2 h-16 w-16 sm:h-20 sm:w-20">
              <defs>
                <linearGradient id="cincin-skor" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#2b7a80" /><stop offset="100%" stopColor="#e8b04b" />
                </linearGradient>
              </defs>
              <circle cx="50" cy="50" r="40" fill="none" stroke="rgba(15,45,92,0.08)" strokeWidth="9" />
              <circle cx="50" cy="50" r="40" fill="none" stroke="url(#cincin-skor)" strokeWidth="9" strokeLinecap="round" strokeDasharray={`${AKHIR * 2.513} 999`} transform="rotate(-90 50 50)" />
              <text x="50" y="58" textAnchor="middle" className="fill-ink font-tebal text-[26px] font-bold">{AKHIR}</text>
            </svg>
            <p className="mt-1 text-xs text-ink-soft">suara {SUARA} · kata {KATA}</p>
          </div>

          <div aria-hidden="true" className="kaca mengambang-b absolute bottom-[8%] left-[2%] hidden w-60 p-4 sm:block">
            <p className="label-titik !text-[0.68rem]" style={{ ["--titik" as string]: "#e8878c" }}>Pola pikir · Katastrofisasi</p>
            <p className="mt-2 text-sm leading-snug text-ink-soft line-through decoration-[#e8878c]/60">“Semuanya bakal gagal.”</p>
            <p className="mt-1 text-sm font-semibold leading-snug text-ink">“Satu hal meleset, bukan semuanya.”</p>
          </div>

          <div aria-hidden="true" className="kaca mengambang-a absolute bottom-[14%] right-0 hidden w-48 p-4 sm:block">
            <p className="label-titik !text-[0.68rem]" style={{ ["--titik" as string]: "#2d508e" }}>Pesan suara 0:38</p>
            <div className="mt-2 flex h-6 items-center gap-[3px] text-dusk">
              {Array.from({ length: 22 }, (_, i) => (
                <span key={i} className="bar-kecil" style={{ height: `${30 + ((i * 37) % 70)}%`, animationDelay: `${i * 0.06}s` }} />
              ))}
            </div>
            <p className="mt-2 text-xs text-ink-soft">“…aku cuma pengen tenang dulu.”</p>
          </div>
        </div>
      </div>

      {/* pita fitur berjalan */}
      <div className="relative border-y border-white/70 bg-white/40 py-3 text-sm font-semibold text-ink-soft backdrop-blur-sm" aria-hidden="true">
        <div className="overflow-hidden">
          <div className="pita">
            {[...PITA, ...PITA].map((t, i) => (
              <span key={i} className="flex items-center gap-2.5 whitespace-nowrap pr-10">
                <span className="h-1.5 w-1.5 rounded-full bg-lagoon" />
                {t}
              </span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
