"use client";

import { useEffect, useState } from "react";
import { canSpeak, speak, stopSpeaking } from "@/lib/speech";

export default function SpeakButton({ text, label = "Bacakan" }: { text: string; label?: string }) {
  const [supported, setSupported] = useState(false);
  const [speaking, setSpeaking] = useState(false);

  useEffect(() => {
    setSupported(canSpeak());
    return () => stopSpeaking();
  }, []);

  if (!supported) return null;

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
      className="print:hidden inline-flex flex-none items-center gap-1.5 rounded-full border border-line px-3 py-1.5 text-sm text-ink-soft transition-colors hover:border-lagoon hover:text-lagoon focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lagoon/40"
    >
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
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
