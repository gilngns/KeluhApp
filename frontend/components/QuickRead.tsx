"use client";

import SpeakButton from "./SpeakButton";
import type { Mirror, Reframe, VocalResult } from "@/lib/types";

interface Props {
  vocal: VocalResult;
  reframe: Reframe | null;
  mirror: Mirror | null;
  reframeError: string | null;
  crisis: boolean;
  pauseState: "idle" | "running" | "done";
  onStartPause: () => void;
  onShowPause: () => void;
}

const vocalLevel = (s: number) => (s >= 67 ? "cukup tegang" : s >= 40 ? "agak tegang" : "relatif tenang");

/**
 * "Baca 10 detik": satu inti refleksi yang paling relevan + satu aksi utama, supaya orang yang sedang
 * lelah tidak langsung berhadapan dengan dinding teks. Rincian ada di bawah.
 */
export default function QuickRead(p: Props) {
  const r = p.reframe;
  const finding = r?.findings.find((f) => f.reframe) ?? null;
  const main = finding ? finding.reframe : r ? r.summary || p.mirror?.insight || r.small_step : "";
  const spoken = r
    ? [
        finding ? `Kamu bilang: ${finding.quote}. Coba lihat dari sisi lain: ${finding.reframe}` : main,
        r.small_step ? `Satu langkah kecil: ${r.small_step}` : "",
      ].join(" ")
    : "";
  const shieldOn = !!p.mirror?.shield.active && !p.crisis;
  // Awan menanggapi berat-ringannya cerita: memeluk saat berat, menyemangati saat sedang, lega saat ringan
  const skor = p.mirror?.final ?? p.vocal.stress;
  const awan = !r && !p.reframeError ? "mendengarkan" : p.crisis || skor >= 67 ? "memeluk" : skor >= 40 ? "menyemangati" : "lega";

  return (
    <section
      aria-labelledby="h-quick"
      aria-live="polite"
      className="relative overflow-hidden rounded-[2rem] bg-white p-6 shadow-[0_24px_50px_-30px_rgba(11,33,73,0.45)] md:p-10 md:pr-56"
    >
      <span className="absolute -right-16 -top-16 hidden h-64 w-64 rounded-full bg-cloud md:block" aria-hidden="true" />
      <img key={awan} src={`/maskot/${awan}.webp`} alt="" width={176} height={176} className="maskot-pop float-right -mr-2 -mt-2 h-24 w-24 md:absolute md:right-6 md:top-6 md:float-none md:m-0 md:h-44 md:w-44" />
      <h2 id="h-quick" className="eyebrow">
        Intinya, dalam 10 detik
      </h2>

      {!r && !p.reframeError && (
        <div className="mt-3">
          <p className="font-display text-[clamp(1.4rem,2.6vw,2rem)] font-semibold leading-snug text-ink">
            Suaramu terdengar {vocalLevel(p.vocal.stress)}. Aku masih membaca ceritamu.
          </p>
          <p className="mt-3 flex items-center gap-3 text-ink-soft">
            <span className="dot-pulse" aria-hidden="true" /> Biasanya selesai dalam beberapa detik.
          </p>
        </div>
      )}

      {!r && p.reframeError && (
        <p className="mt-3 font-display text-2xl font-semibold leading-snug text-ink">
          Suaramu terdengar {vocalLevel(p.vocal.stress)}. Analisis kata-kata belum berhasil, coba lagi di bawah.
        </p>
      )}

      {r && (
        <div className="mt-3">
          {finding && <p className="text-ink-soft">Kamu bilang, “{finding.quote}”</p>}
          <p className="mt-2 font-display text-[clamp(1.45rem,2.8vw,2.1rem)] font-semibold leading-snug tracking-[-0.01em] text-ink">
            {main}
          </p>
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-4">
        {r && shieldOn && p.pauseState === "idle" && (
          <button type="button" className="btn-primary" onClick={p.onStartPause}>
            Mulai jeda {p.mirror!.shield.pause_minutes} menit
          </button>
        )}
        {r && shieldOn && p.pauseState === "running" && (
          <button type="button" className="btn-secondary" onClick={p.onShowPause}>
            Lihat jeda yang sedang berjalan
          </button>
        )}
        {r && shieldOn && p.pauseState === "done" && (
          <p className="font-semibold text-lagoon">Jeda sudah kamu ambil. Bagus.</p>
        )}
        {r && <SpeakButton text={spoken} variant={shieldOn && p.pauseState === "idle" ? "quiet" : "primary"} />}
        {p.mirror && (
          <p className="text-sm text-ink-soft">
            Skor stres akhir <strong className="font-display text-lg text-ink">{Math.round(p.mirror.final)}</strong> dari 100
            ({p.mirror.final_level})
          </p>
        )}
      </div>
    </section>
  );
}
