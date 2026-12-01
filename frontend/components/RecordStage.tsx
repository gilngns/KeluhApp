"use client";

import InstallHint from "./InstallHint";
import MomentsNote from "./MomentsNote";
import Pond from "./Pond";
import { MIN_SECONDS, TARGET_SECONDS, useRecorder } from "@/lib/useRecorder";

const PROMPTS = [
  "Lagi pengen checkout sesuatu sekarang? Ceritakan kenapa.",
  "Apa yang bikin kepalamu penuh barusan?",
  "Ada kejadian yang terus terulang di pikiranmu?",
];

function clock(s: number) {
  const n = Math.floor(s);
  return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, "0")}`;
}

interface Props {
  onRecorded: (blob: Blob, seconds: number) => void;
  notice?: string | null;
}

export default function RecordStage({ onRecorded, notice }: Props) {
  const { state, elapsed, levelRef, start, stop } = useRecorder(onRecorded);
  const recording = state === "recording";

  let status: string;
  if (recording) {
    status = elapsed < MIN_SECONDS ? "Mendengarkan…" : elapsed < 30 ? "Lanjutkan, aku mendengarkan." : "Sudah cukup. Tekan tombol untuk selesai, atau teruskan.";
  } else if (state === "requesting") {
    status = "Izinkan akses mikrofon di browsermu.";
  } else {
    status = "Tekan tombol dan mulai bicara.";
  }

  return (
    <section className="grid gap-x-16 gap-y-10 py-6 md:grid-cols-[1.1fr_1fr] md:grid-rows-[auto_1fr] md:py-14">
      <div className="max-w-xl md:col-start-1 md:row-start-1 md:self-end">
        <h1 className="font-display text-[clamp(2.4rem,5.4vw,4.1rem)] font-semibold leading-[1.02] tracking-[-0.025em] text-ink">
          Kepala penuh atau mau checkout? Ambil jeda 30 detik dulu.
        </h1>
        <p className="mt-6 text-lg leading-relaxed text-ink-soft">
          Ceritakan apa yang sedang terjadi, 30–45 detik saja. EchoMirror membaca ketegangan di nada suaramu dan pola pikir
          yang mungkin menjebak, lalu memberi rem kecil sebelum kamu memutuskan sesuatu. Tidak perlu dipakai setiap hari,
          cukup saat kamu butuh.
        </p>
      </div>

      <div className="text-center md:col-start-2 md:row-span-2 md:row-start-1 md:self-center">
        <Pond
          levelRef={levelRef}
          active={recording}
          progress={elapsed / TARGET_SECONDS}
          onPress={recording ? stop : start}
          disabled={state === "requesting"}
          label={recording ? "Selesai merekam" : "Mulai merekam"}
        />
        <p className="mt-4 font-display text-3xl font-medium tabular-nums text-ink" aria-live="off">
          {clock(recording ? elapsed : 0)}
          <span className="text-ink-soft/60"> / {clock(TARGET_SECONDS)}</span>
        </p>
        <p className="mt-1 min-h-[1.5rem] text-ink-soft" aria-live="polite">
          {status}
        </p>
        {state === "denied" && (
          <p role="alert" className="mx-auto mt-4 max-w-sm rounded-lg bg-white px-4 py-3 text-sm text-ink">
            Akses mikrofon ditolak. Izinkan mikrofon lewat ikon gembok di bilah alamat browser, lalu tekan tombol lagi.
          </p>
        )}
        {state === "unsupported" && (
          <p role="alert" className="mx-auto mt-4 max-w-sm rounded-lg bg-white px-4 py-3 text-sm text-ink">
            Browser ini belum bisa merekam suara. Gunakan Chrome, Edge, Firefox, atau Safari versi terbaru.
          </p>
        )}
        {notice && state === "idle" && (
          <p role="alert" className="mx-auto mt-4 max-w-sm rounded-lg bg-white px-4 py-3 text-sm text-ink">
            {notice}
          </p>
        )}
      </div>
      <div className="max-w-xl md:col-start-1 md:row-start-2">
        <div className="border-l-2 border-lagoon/50 pl-5">
          <p className="text-sm text-ink-soft">Bingung mulai dari mana? Coba jawab salah satu:</p>
          <ul className="mt-2 space-y-1.5 text-[1.05rem] text-ink">
            {PROMPTS.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </div>

        <p className="mt-8 flex items-start gap-3 text-sm leading-relaxed text-ink-soft">
          <svg viewBox="0 0 24 24" className="mt-0.5 h-5 w-5 flex-none text-lagoon" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M12 3 5 6v5c0 4.4 3 8.3 7 10 4-1.7 7-5.6 7-10V6l-7-3Z" />
            <path d="m9 12 2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>
            Tanpa akun. Suaramu diproses di server kami sendiri, tidak dikirim ke layanan AI pihak ketiga,
            dan dihapus saat kamu mengakhiri sesi.
          </span>
        </p>

        <div className="mt-6 space-y-4">
          <MomentsNote />
          <InstallHint />
        </div>
      </div>

    </section>
  );
}
