"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import MirrorScores from "./MirrorScores";
import QuickRead from "./QuickRead";
import ReframeCard from "./ReframeCard";
import SpeakButton from "./SpeakButton";
import SpendShield from "./SpendShield";
import StressTimeline from "./StressTimeline";
import SupportBanner from "./SupportBanner";
import TranscriptView from "./TranscriptView";
import VoiceMessage from "./VoiceMessage";
import VoicePicker from "./VoicePicker";
import { downloadText, fileStamp, toMarkdown } from "@/lib/export";
import { loadMoments, markPaused, recordSession, summarize } from "@/lib/moments";
import type { Mirror, Reframe, Support, Transcript, VocalResult } from "@/lib/types";

interface Props {
  sessionId: string;
  reframeRun: number;
  createdAt: Date;
  vocal: VocalResult;
  transcript: Transcript;
  reframe: Reframe | null;
  mirror: Mirror | null;
  reframeError: string | null;
  crisis: boolean;
  support: Support | null;
  onRetryReframe: () => void;
  onRecordAgain: () => void;
  onEnd: () => void;
  ending: boolean;
}

export default function Dashboard(p: Props) {
  const [active, setActive] = useState<number | null>(null);
  const [own, setOwn] = useState<Record<number, string>>({});
  const [pauseEnd, setPauseEnd] = useState<number | null>(null);
  const [pauses, setPauses] = useState(0);
  const [pauseFinished, setPauseFinished] = useState(false);
  const cardRefs = useRef<(HTMLElement | null)[]>([]);
  const shieldRef = useRef<HTMLElement | null>(null);
  const detailsRef = useRef<HTMLDetailsElement | null>(null);
  const findings = p.reframe?.findings ?? [];
  const sessionKey = p.createdAt.getTime();
  const shieldOn = !!p.mirror?.shield.active && !p.crisis;
  const pauseState = pauseFinished ? "done" : pauseEnd !== null ? "running" : "idle";

  // Catatan ringan di browser: hanya waktu + skor akhir (lihat lib/moments.ts)
  useEffect(() => {
    if (p.mirror) recordSession(sessionKey, p.mirror.final);
    setPauses(summarize(loadMoments()).pauses);
  }, [p.mirror, sessionKey]);

  const reduceMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const scrollTo = (el: HTMLElement | null) => {
    if (!el) return;
    el.scrollIntoView({ behavior: reduceMotion() ? "auto" : "smooth", block: "start" });
    el.focus({ preventScroll: true });
  };

  const select = (i: number) => {
    setActive(i);
    scrollTo(cardRefs.current[i]);
  };

  const startPause = () => {
    if (!p.mirror) return;
    setPauseEnd(Date.now() + p.mirror.shield.pause_minutes * 60_000);
    scrollTo(shieldRef.current);
  };

  const pauseDone = useCallback(() => {
    setPauseFinished(true);
    markPaused(sessionKey);
    setPauses(summarize(loadMoments()).pauses);
  }, [sessionKey]);

  const exportMd = () =>
    downloadText(
      `echomirror-${fileStamp(p.createdAt)}.md`,
      toMarkdown({ date: p.createdAt, vocal: p.vocal, transcript: p.transcript, reframe: p.reframe, mirror: p.mirror, ownReframes: own }),
    );

  const printPdf = () => {
    if (detailsRef.current) detailsRef.current.open = true; // rincian ikut tercetak
    window.print();
  };

  return (
    <div className="space-y-12 py-6 md:py-10">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-[clamp(1.8rem,3.4vw,2.6rem)] font-semibold leading-tight tracking-[-0.02em] text-ink">
            Cermin refleksimu
          </h1>
          <p className="mt-1 text-ink-soft">{Math.round(p.vocal.recorded || p.vocal.duration)} detik rekamanmu sudah didengarkan.</p>
        </div>
        <p className="text-sm text-ink-soft print:hidden">
          {new Intl.DateTimeFormat("id-ID", { dateStyle: "long", timeStyle: "short" }).format(p.createdAt)}
        </p>
      </header>

      {p.crisis && <SupportBanner support={p.support} />}

      {/* Saat krisis tidak ada pesan suara: fokus pada kartu dukungan profesional */}
      {p.reframe && !p.crisis && <VoiceMessage key={`${p.sessionId}-${p.reframeRun}`} sessionId={p.sessionId} />}

      <QuickRead
        vocal={p.vocal}
        reframe={p.reframe}
        mirror={p.mirror}
        reframeError={p.reframeError}
        crisis={p.crisis}
        pauseState={pauseState}
        onStartPause={startPause}
        onShowPause={() => scrollTo(shieldRef.current)}
      />

      {/* Saat ada sinyal krisis, fokus tetap pada dukungan (SupportBanner), bukan urusan belanja */}
      {shieldOn && p.mirror && (
        <SpendShield
          ref={shieldRef}
          shield={p.mirror.shield}
          endAt={pauseEnd}
          onStart={() => setPauseEnd(Date.now() + p.mirror!.shield.pause_minutes * 60_000)}
          onStop={() => setPauseEnd(null)}
          onDone={pauseDone}
          pauses={pauses}
        />
      )}

      <section aria-labelledby="h-reframe" aria-busy={!p.reframe && !p.reframeError}>
        <h2 id="h-reframe" className="font-display text-2xl font-semibold text-ink">
          Pola pikir yang bisa ditinjau ulang
        </h2>
        {!p.reframe && !p.reframeError && (
          <p className="mt-3 flex items-center gap-3 text-ink-soft" aria-live="polite">
            <span className="dot-pulse" aria-hidden="true" />
            Model bahasa lokal sedang membaca ceritamu.
          </p>
        )}
        {p.reframeError && (
          <div className="mt-4 flex flex-wrap items-center gap-4 rounded-xl bg-white p-4 text-ink" role="alert">
            <span>{p.reframeError}</span>
            <button type="button" onClick={p.onRetryReframe} className="btn-secondary">
              Coba analisis lagi
            </button>
          </div>
        )}
        {p.reframe && findings.length === 0 && (
          <p className="mt-3 max-w-2xl text-ink-soft">
            Tidak ada pola pikir menjebak yang jelas di ceritamu kali ini. Perasaan beratmu tetap valid, dan kamu tampaknya melihat
            situasinya dengan cukup seimbang.
          </p>
        )}
        {findings.length > 0 && (
          <div className="mt-5 grid gap-5 lg:grid-cols-2">
            {findings.map((f, i) => (
              <ReframeCard
                key={`${f.start}-${f.distortion}`}
                ref={(el) => {
                  cardRefs.current[i] = el;
                }}
                index={i}
                finding={f}
                active={active === i}
                own={own[i] ?? ""}
                onOwnChange={(v) => setOwn((o) => ({ ...o, [i]: v }))}
                onFocus={() => setActive(i)}
              />
            ))}
          </div>
        )}
        {p.reframe?.source === "fallback" && (
          <p className="mt-4 text-xs text-ink-soft">
            Model bahasa sedang tidak tersedia, jadi pola dideteksi dari kata kunci. Gunakan pertanyaan pemandu untuk menulis sudut
            pandangmu sendiri.
          </p>
        )}
      </section>

      {p.reframe && (
        <section className="grid gap-5 md:grid-cols-2" aria-label="Penutup refleksi">
          <div className="rounded-2xl bg-dusk/10 p-6 md:p-7">
            <div className="flex items-start justify-between gap-4">
              <h2 className="font-display text-xl font-semibold text-ink">Untuk direnungkan</h2>
              <SpeakButton text={p.reframe.reflection_question} />
            </div>
            <p className="mt-3 text-[1.15rem] leading-relaxed text-ink">{p.reframe.reflection_question}</p>
          </div>
          <div className="rounded-2xl bg-lagoon/10 p-6 md:p-7">
            <div className="flex items-start justify-between gap-4">
              <h2 className="font-display text-xl font-semibold text-ink">Satu langkah kecil hari ini</h2>
              <SpeakButton text={p.reframe.small_step} />
            </div>
            <p className="mt-3 text-[1.15rem] leading-relaxed text-ink">{p.reframe.small_step}</p>
          </div>
        </section>
      )}

      <details ref={detailsRef} className="group rounded-2xl border border-line bg-white/50 p-5 md:p-7">
        <summary className="flex cursor-pointer select-none items-center justify-between gap-4 font-display text-xl font-semibold text-ink">
          Lihat rincian analisis
          <span className="text-sm font-normal text-ink-soft group-open:hidden">skor, grafik suara, transkrip</span>
        </summary>

        <div className="mt-8 space-y-12">
          {p.reframe?.summary && <p className="max-w-3xl text-lg leading-relaxed text-ink">{p.reframe.summary}</p>}

          <div className="grid gap-10 md:grid-cols-2 md:gap-14">
            <section aria-labelledby="h-mirror">
              <h3 id="h-mirror" className="font-display text-xl font-semibold text-ink">
                Suara dan kata
              </h3>
              <p className="mt-1 text-sm text-ink-soft">Skor 0–100. Makin besar lingkaran, makin besar tekanannya.</p>
              <div className="mt-4">
                <MirrorScores vocal={p.vocal} mirror={p.mirror} />
              </div>
            </section>
            <section aria-labelledby="h-timeline">
              <h3 id="h-timeline" className="font-display text-xl font-semibold text-ink">
                Naik-turun tekanan suaramu
              </h3>
              <div className="mt-4">
                <StressTimeline vocal={p.vocal} />
              </div>
            </section>
          </div>

          <section aria-labelledby="h-transcript" className="max-w-3xl">
            <div className="flex items-center justify-between gap-4">
              <h3 id="h-transcript" className="font-display text-xl font-semibold text-ink">
                Yang kamu ceritakan
              </h3>
              {findings.length > 0 && <p className="text-sm text-ink-soft print:hidden">Ketuk kalimat yang ditandai</p>}
            </div>
            <div className="mt-4">
              <TranscriptView text={p.transcript.text} findings={findings} activeIndex={active} onSelect={select} />
            </div>
          </section>

          {p.mirror && !shieldOn && !p.crisis && (
            <p className="text-ink-soft">
              Rem jeda belanja tidak ditampilkan karena skor stres akhirmu {Math.round(p.mirror.final)} (rendah).
            </p>
          )}
        </div>
      </details>

      <VoicePicker />

      <section className="flex flex-col gap-6 border-t border-line pt-8 md:flex-row md:items-center md:justify-between print:hidden" aria-label="Simpan dan akhiri">
        <div className="flex flex-wrap gap-3">
          <button type="button" onClick={exportMd} className="btn-secondary">
            Unduh ringkasan (.md)
          </button>
          <button type="button" onClick={printPdf} className="btn-secondary">
            Simpan sebagai PDF
          </button>
          <button type="button" onClick={p.onRecordAgain} className="btn-ghost">
            Rekam ulang
          </button>
        </div>
        <div className="flex flex-col items-start gap-2 md:items-end">
          <button type="button" onClick={p.onEnd} disabled={p.ending} className="btn-primary">
            {p.ending ? "Menghapus…" : "Akhiri sesi dan hapus data"}
          </button>
          <p className="text-sm text-ink-soft">Rekaman dan transkrip dihapus permanen dari server.</p>
        </div>
      </section>

      <p className="text-xs leading-relaxed text-ink-soft">
        EchoMirror adalah alat refleksi diri, bukan diagnosis medis atau pengganti psikolog. Skor suara adalah perkiraan model dan
        bisa keliru. Jika beban terasa terlalu berat, hubungi Healing119 di 119 ext 8.
      </p>
    </div>
  );
}
