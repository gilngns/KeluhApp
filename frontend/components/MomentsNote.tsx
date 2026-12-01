"use client";

import { useEffect, useState } from "react";
import { clearMoments, loadMoments, summarize, type MomentSummary } from "@/lib/moments";

/** Catatan ringan dari browser ini. Bukan streak: tidak ada hitungan hari beruntun yang bisa "putus". */
export default function MomentsNote() {
  const [sum, setSum] = useState<MomentSummary | null>(null);

  useEffect(() => {
    setSum(summarize(loadMoments()));
  }, []);

  if (!sum || sum.sessions === 0) return null;

  return (
    <aside aria-label="Catatan di browser ini" className="rounded-2xl bg-white/70 p-5">
      <p className="leading-relaxed text-ink">
        {sum.pauses > 0 ? (
          <>
            Kamu sudah <strong>{sum.pauses} kali</strong> memilih mengambil jeda sebelum memutuskan sesuatu. Setiap kali itu
            dihitung, kapan pun terjadinya.
          </>
        ) : (
          <>Kamu sudah {sum.sessions} kali berhenti sejenak untuk mendengarkan dirimu di sini.</>
        )}
      </p>
      {sum.pattern && <p className="mt-2 text-ink-soft">{sum.pattern} Mungkin itu waktu yang baik untuk lebih lembut pada dirimu.</p>}
      <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-soft">
        <span>Hanya waktu dan skor yang dicatat, tanpa isi cerita, dan tersimpan di browser ini saja.</span>
        <button
          type="button"
          className="underline underline-offset-4 hover:text-ink"
          onClick={() => {
            clearMoments();
            setSum(null);
          }}
        >
          Hapus catatan
        </button>
      </p>
    </aside>
  );
}
