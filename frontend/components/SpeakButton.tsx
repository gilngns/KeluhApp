"use client";

import { useEffect, useState } from "react";
import { speak, stopSpeaking } from "@/lib/speech";
import { useVoices } from "@/lib/useVoices";

interface Props {
  text: string;
  label?: string;
  /** "primary" = tombol aksi utama (besar); "quiet" = tombol kecil di pojok kartu */
  variant?: "primary" | "quiet";
}

/** Membacakan teks dengan suara Bahasa Indonesia yang diproses di perangkat (tidak dikirim ke server mana pun). */
export default function SpeakButton({ text, label = "Dengarkan", variant = "quiet" }: Props) {
  const { current } = useVoices();
  const [speaking, setSpeaking] = useState(false);

  useEffect(() => () => stopSpeaking(), []);

  // Tanpa suara Indonesia lokal, tombol disembunyikan (lihat VoicePicker untuk cara memasang suara).
  if (!current || !text.trim()) return null;

  const cls =
    variant === "primary"
      ? "btn-primary"
      : "inline-flex flex-none items-center gap-1.5 rounded-full border border-line bg-white px-3.5 py-2 text-sm font-semibold text-ink transition-colors hover:border-lagoon hover:text-lagoon focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lagoon/40";

  return (
    <button
      type="button"
      onClick={() => {
        if (speaking) {
          stopSpeaking();
          setSpeaking(false);
        } else {
          setSpeaking(true);
          speak(text, () => setSpeaking(false));
        }
      }}
      aria-pressed={speaking}
      className={`print:hidden ${cls}`}
    >
      <svg viewBox="0 0 24 24" className={variant === "primary" ? "h-5 w-5" : "h-4 w-4"} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
        {speaking ? (
          <rect x="7" y="7" width="10" height="10" rx="1.5" />
        ) : (
          <>
            <path d="M4 10v4h3l4 3.5v-11L7 10H4Z" strokeLinejoin="round" />
            <path d="M15 9.5a3.5 3.5 0 0 1 0 5M17.5 7a7 7 0 0 1 0 10" />
          </>
        )}
      </svg>
      {speaking ? "Berhenti" : label}
    </button>
  );
}
