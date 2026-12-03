"use client";

import { useEffect, useState } from "react";
import ConsentCard from "./ConsentCard";
import InstallHint from "./InstallHint";
import MomentsNote from "./MomentsNote";
import Pond from "./Pond";
import Contours from "./landing/Contours";
import { withdrawConsent } from "@/lib/api";
import { grantConsent, hasConsent } from "@/lib/consent";
import { MAX_SECONDS, MIN_SECONDS, TARGET_SECONDS, WARN_SECONDS, useRecorder } from "@/lib/useRecorder";

const PROMPTS = [
  "Lagi pengen checkout sesuatu? Ceritain kenapa.",
  "Apa yang bikin kepalamu penuh barusan?",
  "Ada kejadian yang terus keulang di pikiran?",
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
  // Rekaman yang dihentikan otomatis tidak langsung dikirim: pengguna diberi tahu dulu, lalu memilih
  const [held, setHeld] = useState<{ blob: Blob; seconds: number } | null>(null);
  const [revokeNote, setRevokeNote] = useState<string | null>(null);
  const { state, elapsed, levelRef, start, stop } = useRecorder((blob, seconds, autoStopped) => {
    if (autoStopped) setHeld({ blob, seconds });
    else onRecorded(blob, seconds);
  });
  const recording = state === "recording";
  const nearLimit = recording && elapsed >= WARN_SECONDS;
  const [consent, setConsent] = useState(false); // dibaca sesudah mount: halaman diekspor statis
  useEffect(() => setConsent(hasConsent()), []);

  let status: string;
  if (held) {
    status = "Waktunya habis. Rekamanmu belum dikirim.";
  } else if (nearLimit) {
    status = "Hampir sampai batas 1 menit. Rampungkan kalimatmu, ya.";
  } else if (recording) {
    status = elapsed < MIN_SECONDS ? "Nuvo dengerin…" : elapsed < 30 ? "Lanjutin, Nuvo masih dengerin." : "Udah cukup. Tekan tombol buat selesai, atau terusin.";
  } else if (state === "requesting") {
    status = "Izinkan akses mikrofon di browsermu.";
  } else {
    status = consent ? "Tekan tombol dan mulai bicara." : "Baca ini dulu, ya.";
  }

  // Ekspresi Nuvo mengikuti keadaan perekaman
  const nuvo = recording ? "headphone" : state === "requesting" ? "mengintip" : state === "denied" || state === "unsupported" ? "sedih" : "menyapa";
  const masalah =
    state === "denied"
      ? "Akses mikrofon ditolak. Izinkan lewat ikon gembok di bilah alamat, lalu tekan tombol lagi."
      : state === "unsupported"
        ? "Browser ini belum bisa merekam suara. Pakai Chrome, Edge, Firefox, atau Safari versi terbaru."
        : notice && state === "idle"
          ? notice
          : null;

  return (
    <div className="py-4 md:py-6">
      <section className="malam rounded-[2rem] md:rounded-[2.5rem]">
        <Contours className="contour-drift pointer-events-none absolute inset-0 -z-10 h-full w-full text-[#a8ece2]/15" rings={38} cx={300} cy={220} />
        <div className="grid items-center gap-10 px-6 py-10 md:grid-cols-[1.05fr_1fr] md:px-12 md:py-14">
          <div>
            <div className="flex items-end gap-3">
              <img key={nuvo} src={`/maskot/${nuvo}.webp`} alt="" width={112} height={112} className={`maskot-pop h-24 w-24 flex-none md:h-28 md:w-28 ${recording ? "nuvo-float" : ""}`} />
              <p className="bubble-say mb-6 text-sm" aria-live="polite">
                {status}
              </p>
            </div>
            <h1 className="mt-6 font-display text-[clamp(2.1rem,4.6vw,3.4rem)] leading-[1.06] tracking-[-0.02em]">
              Kepala penuh? <span className="text-sea">Ambil jeda</span> 30 detik dulu.
            </h1>
            <p className="mt-5 max-w-md leading-relaxed text-white/75">
              Ceritain yang lagi terjadi, 30–45 detik. Keluh membaca ketegangan di suaramu dan pola pikir yang mungkin menjebak, lalu kasih rem kecil
              sebelum kamu memutuskan sesuatu.
            </p>
            <div className="mt-7">
              <p className="text-sm text-white/60">Bingung mulai dari mana? Coba jawab salah satu:</p>
              <ul className="mt-3 flex flex-col gap-2">
                {PROMPTS.map((p) => (
                  <li key={p} className="w-fit rounded-full border border-white/20 bg-white/5 px-4 py-1.5 text-[0.95rem] text-white/90">
                    {p}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="text-center">
            {!consent && (
              <ConsentCard
                onAgree={() => {
                  grantConsent();
                  setConsent(true);
                }}
              />
            )}
            {consent && held && (
              <div role="alert" className="rounded-3xl bg-white p-6 text-left text-ink">
                <h2 className="font-display text-2xl leading-snug">Rekaman berhenti di batas {MAX_SECONDS} detik</h2>
                <p className="mt-3 text-sm leading-relaxed text-ink-soft">
                  Yang kamu ucapkan sesudah itu tidak ikut terekam. Belum ada yang dikirim.
                </p>
                <div className="mt-5 flex flex-wrap items-center gap-4">
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={() => {
                      setHeld(null);
                      onRecorded(held.blob, held.seconds);
                    }}
                  >
                    Kirim rekaman ini
                  </button>
                  <button type="button" className="btn-secondary" onClick={() => setHeld(null)}>
                    Buang dan rekam ulang
                  </button>
                </div>
              </div>
            )}
            {consent && !held && (
              <>
                <Pond
                  levelRef={levelRef}
                  active={recording}
                  progress={elapsed / TARGET_SECONDS}
                  onPress={recording ? stop : start}
                  disabled={state === "requesting"}
                  label={recording ? "Selesai merekam" : "Mulai merekam"}
                />
                <p className="mt-2 font-display text-4xl tabular-nums" aria-live="off">
                  {clock(recording ? elapsed : 0)}
                  <span className="text-white/40"> / {clock(TARGET_SECONDS)}</span>
                </p>
                <p className={`mt-1 text-sm ${nearLimit ? "font-semibold text-amber" : "text-white/60"}`}>
                  {nearLimit ? `Berhenti otomatis ${Math.max(0, Math.ceil(MAX_SECONDS - elapsed))} detik lagi` : `Paling lama ${clock(MAX_SECONDS)}`}
                </p>
                {masalah && (
                  <p role="alert" className="mx-auto mt-5 max-w-sm rounded-2xl bg-white px-4 py-3 text-sm text-ink">
                    {masalah}
                  </p>
                )}
                {state === "idle" && (
                  <button
                    type="button"
                    className="mt-4 text-sm text-white/60 underline underline-offset-4 hover:text-white"
                    onClick={() => {
                      setConsent(false);
                      setRevokeNote(null);
                      void withdrawConsent().then((ok) => {
                        if (!ok) setRevokeNote("Server belum bisa dihubungi. Teks sesi sebelumnya akan terhapus otomatis sesudah 30 menit.");
                      });
                    }}
                  >
                    Batalkan persetujuan
                  </button>
                )}
              </>
            )}
          </div>
        </div>
      </section>

      <div className="mt-6 grid gap-4 md:grid-cols-[1.2fr_1fr]">
        <p className="flex items-start gap-3 rounded-3xl bg-white px-6 py-5 text-sm leading-relaxed text-ink-soft">
          <svg viewBox="0 0 24 24" className="mt-0.5 h-5 w-5 flex-none text-lagoon" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M12 3 5 6v5c0 4.4 3 8.3 7 10 4-1.7 7-5.6 7-10V6l-7-3Z" />
            <path d="m9 12 2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>
            Tanpa akun. Suaramu diproses di server Keluh sendiri, nggak dikirim ke layanan AI pihak ketiga, dan rekamannya tidak disimpan sesudah dianalisis. Teks dan hasilnya dihapus saat kamu mengakhiri sesi, atau otomatis sesudah 30 menit tanpa aktivitas.
          </span>
        </p>
        <div className="space-y-4">
          <MomentsNote />
          <InstallHint />
        </div>
      </div>
    </div>
  );
}
