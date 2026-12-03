"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "@/lib/api";
import { stopSpeaking } from "@/lib/speech";
import type { VoiceState } from "@/lib/types";

interface Props {
  sessionId: string;
}

const POLL_MS = 700;
const POLL_MAX = 400; // ±4,5 menit
const FINAL = new Set(["ready", "text_only", "failed", "off"]);

type Play = "idle" | "playing" | "done" | "blocked";

/**
 * "Pesan untukmu": balasan singkat dari teman setelah curhat. Selama disiapkan hanya kerangka (skeleton) yang tampil;
 * begitu suaranya selesai dibuat, teks dan suara muncul BERSAMAAN dan langsung diputar sebagai satu audio utuh.
 * Suara dibuat lewat ElevenLabs atau F5-TTS lokal (lihat ECHO_TTS_PROVIDER) dan diputar dari memori, tidak disimpan di perangkat.
 */
export default function VoiceMessage({ sessionId }: Props) {
  const [state, setState] = useState<VoiceState | null>(null);
  const [src, setSrc] = useState<string | null>(null);
  const [play, setPlay] = useState<Play>("idle");
  const audio = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    let alive = true;
    let polls = 0;
    let url: string | null = null;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const v = await api.voice(sessionId);
        if (!alive) return;
        if (v.status === "ready") {
          const blob = await api.voiceAudio(sessionId); // ambil audio DULU, baru tampilkan teks & suara bersamaan
          if (!alive) return;
          url = URL.createObjectURL(blob);
          setSrc(url);
          setState(v);
          return;
        }
        setState(v);
        if (FINAL.has(v.status)) return;
      } catch (e) {
        if (e instanceof api.ApiError && e.status === 404) return; // sesi sudah berakhir
      }
      if (alive && ++polls < POLL_MAX) timer = setTimeout(tick, POLL_MS);
    };
    timer = setTimeout(tick, 200);
    const el = audio.current;
    return () => {
      alive = false;
      clearTimeout(timer);
      el?.pause();
      if (url) URL.revokeObjectURL(url);
    };
  }, [sessionId]);

  const start = useCallback(() => {
    const el = audio.current;
    if (!el) return;
    stopSpeaking(); // jangan bertumpuk dengan pembaca suara browser
    el.currentTime = 0;
    el.play()
      .then(() => setPlay("playing"))
      .catch((err: unknown) =>
        // Browser menahan suara otomatis sebelum pengguna mengetuk sesuatu: tampilkan tombol saja
        setPlay(err instanceof DOMException && err.name === "NotAllowedError" ? "blocked" : "idle"),
      );
  }, []);

  // Putar otomatis begitu audio siap (teks muncul di render yang sama)
  useEffect(() => {
    if (src) start();
  }, [src, start]);

  if (!state || state.status === "none" || state.status === "failed" || state.status === "off") {
    return state ? null : <Skeleton />;
  }
  if (state.status === "writing" || state.status === "speaking" || (state.status === "ready" && !src)) {
    return <Skeleton />;
  }

  const text = state.sentences.map((s) => s.text).join(" ");
  const playing = play === "playing";

  return (
    <section aria-labelledby="h-voice" className="rise-in rounded-3xl bg-dusk/10 p-6 md:p-9">
      <h2 id="h-voice" className="text-sm font-semibold text-dusk">
        Pesan untukmu
      </h2>
      <p className="mt-3 max-w-3xl font-display text-[clamp(1.2rem,2.1vw,1.55rem)] font-medium leading-snug text-ink">{text}</p>

      <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-3 print:hidden" aria-live="polite">
        {src && (
          <button
            type="button"
            className={playing ? "btn-secondary" : "btn-primary"}
            onClick={() => {
              if (playing) {
                audio.current?.pause();
                setPlay("idle");
              } else start();
            }}
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
              {playing ? (
                <rect x="7" y="7" width="10" height="10" rx="1.5" />
              ) : (
                <>
                  <path d="M4 10v4h3l4 3.5v-11L7 10H4Z" strokeLinejoin="round" />
                  <path d="M15 9.5a3.5 3.5 0 0 1 0 5M17.5 7a7 7 0 0 1 0 10" />
                </>
              )}
            </svg>
            {playing ? "Berhenti" : play === "done" ? "Dengarkan lagi" : "Dengarkan pesan"}
          </button>
        )}
        {play === "blocked" && (
          <span className="text-sm text-ink-soft">Browser menahan suara otomatis. Ketuk tombol untuk mendengarkan.</span>
        )}
        {state.status === "text_only" && (
          <span className="text-sm text-ink-soft">Suaranya sedang tidak tersedia, jadi pesannya dalam bentuk tulisan dulu.</span>
        )}
      </div>

      {/* tanpa track teks: isi pesan lengkap sudah tampil sebagai teks di atas */}
      {src && <audio ref={audio} src={src} preload="auto" onEnded={() => setPlay("done")} className="hidden" />}
    </section>
  );
}

/** Kerangka kartu selama pesan ditulis & disuarakan. Bentuknya sama dengan kartu aslinya agar tidak "melompat". */
function Skeleton() {
  return (
    <section aria-busy="true" aria-labelledby="h-voice-wait" className="rounded-3xl bg-dusk/10 p-6 md:p-9">
      <h2 id="h-voice-wait" className="text-sm font-semibold text-dusk">
        Pesan untukmu
      </h2>
      <div className="mt-4 max-w-3xl space-y-3" aria-hidden="true">
        <div className="skeleton h-5 w-[92%]" />
        <div className="skeleton h-5 w-[85%]" />
        <div className="skeleton h-5 w-[60%]" />
      </div>
      <div className="mt-6 flex items-center gap-4">
        <div className="skeleton h-11 w-44" aria-hidden="true" />
        <span className="text-sm text-ink-soft" role="status">
          Aku lagi nyiapin pesan suara buat kamu.
        </span>
      </div>
    </section>
  );
}
