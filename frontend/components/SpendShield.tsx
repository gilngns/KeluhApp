"use client";

import { forwardRef, useEffect, useRef, useState } from "react";
import SpeakButton from "./SpeakButton";
import type { SpendShield as Shield } from "@/lib/types";

const INTRO: Record<Shield["level"], string> = {
  tinggi:
    "Stresmu sedang tinggi. Di kondisi seperti ini, belanja atau jajan dadakan sering terasa melegakan sebentar, lalu meninggalkan rasa menyesal dan uang yang menipis. Kalau ada keranjang belanja yang sedang menunggu, beri jeda dulu.",
  sedang: "Ada tekanan yang cukup terasa. Kalau muncul keinginan checkout mendadak, beri jeda singkat sebelum memutuskan.",
  rendah: "Stresmu sedang rendah, jadi rem belanja tidak terlalu dibutuhkan hari ini.",
};

function mmss(ms: number) {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

interface Props {
  shield: Shield;
  /** epoch ms saat jeda selesai; null = belum dimulai (dikendalikan Dashboard agar bisa dimulai dari kartu ringkas) */
  endAt: number | null;
  onStart: () => void;
  onStop: () => void;
  onDone: () => void;
  /** jumlah jeda yang sudah berhasil diambil di browser ini (catatan lokal) */
  pauses: number;
}

/** Rem jeda belanja impulsif. Tidak ada isian wajib; timer hanya ada di layar, tidak ada data keuangan yang dikirim. */
const SpendShield = forwardRef<HTMLElement, Props>(function SpendShield({ shield, endAt, onStart, onStop, onDone, pauses }, ref) {
  const [now, setNow] = useState(() => Date.now());
  const reported = useRef(false);

  useEffect(() => {
    if (endAt === null) return;
    setNow(Date.now());
    const id = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(id);
  }, [endAt]);

  const total = shield.pause_minutes * 60_000;
  const left = endAt === null ? total : Math.max(0, endAt - now);
  const done = endAt !== null && left === 0;
  const running = endAt !== null && !done;
  const minute = Math.floor((total - left) / 60_000);
  // Selama jeda, satu pertanyaan ditampilkan bergantian (bukan daftar centang).
  const question = shield.questions[minute % shield.questions.length];

  useEffect(() => {
    if (done && !reported.current) {
      reported.current = true;
      onDone();
    }
  }, [done, onDone]);

  const spoken = [
    INTRO[shield.level],
    shield.trigger ? `Yang mungkin memicu: ${shield.trigger}` : "",
    `Selama jeda, tanyakan pelan-pelan: ${shield.questions.join(" ")}`,
    `Coba ini dulu: ${shield.alternative}`,
  ].join(" ");

  return (
    <section ref={ref} tabIndex={-1} aria-labelledby="h-shield"
      className="scroll-mt-24 rounded-2xl border-2 border-amber/60 bg-amber/10 p-6 outline-none md:p-8">
      <div className="flex flex-wrap items-start justify-between gap-6">
        <div className="max-w-2xl flex-1">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="h-shield" className="font-display text-2xl font-semibold text-ink">
              Rem jeda belanja
            </h2>
            <SpeakButton text={spoken} label="Dengarkan rem ini" />
          </div>
          <p className="mt-2 leading-relaxed text-ink">{INTRO[shield.level]}</p>
          {shield.trigger && (
            <p className="mt-3 leading-relaxed text-ink-soft">
              <span className="font-semibold text-ink">Yang mungkin memicu:</span> {shield.trigger}
            </p>
          )}
        </div>

        <div className="flex min-w-[12rem] flex-col items-center gap-2 rounded-2xl bg-white px-6 py-4 print:hidden" aria-live="polite">
          <span className="font-display text-4xl font-semibold tabular-nums text-ink">{mmss(left)}</span>
          {!running && !done && (
            <button type="button" className="btn-primary" onClick={onStart}>
              Mulai jeda {shield.pause_minutes} menit
            </button>
          )}
          {running && (
            <button type="button" className="btn-ghost" onClick={onStop}>
              Hentikan jeda
            </button>
          )}
          {done && <span className="text-sm font-semibold text-lagoon">Jeda selesai</span>}
        </div>
      </div>

      {running && (
        <p className="mt-5 rounded-xl bg-white p-4 text-[1.1rem] leading-relaxed text-ink" aria-live="polite">
          {question}
        </p>
      )}
      {done && (
        <p className="mt-5 rounded-xl bg-white p-4 leading-relaxed text-ink" role="status">
          Jeda selesai{pauses > 1 ? `, dan ini jeda ke-${pauses} yang kamu ambil di browser ini` : ""}. Kalau kamu masih ingin
          membelinya, tidak apa-apa. Yang penting keputusan itu datang darimu, bukan dari stres yang sedang memuncak.
        </p>
      )}

      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <div>
          <p className="font-semibold text-ink">Selama jeda, tanyakan pelan-pelan</p>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 leading-relaxed text-ink">
            {shield.questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </div>
        <div className="rounded-xl bg-white p-5">
          <div className="flex items-start justify-between gap-3">
            <p className="font-semibold text-ink">Coba ini dulu</p>
            <SpeakButton text={shield.alternative} />
          </div>
          <p className="mt-2 leading-relaxed text-ink">{shield.alternative}</p>
        </div>
      </div>

      <p className="mt-5 text-xs text-ink-soft">
        EchoMirror tidak meminta dan tidak menyimpan data keuangan apa pun. Timer ini hanya berjalan di layarmu.
      </p>
    </section>
  );
});

export default SpendShield;
