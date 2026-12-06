"use client";

import { useState } from "react";
import { openInstallAlert, useInstall } from "@/lib/install";

const STEPS = {
  android: ["Ketuk menu titik tiga di pojok kanan atas Chrome.", "Pilih Tambahkan ke layar utama, lalu Instal."],
  ios: ["Buka halaman ini di Safari, lalu ketuk tombol Bagikan.", "Pilih Tambahkan ke Layar Utama, lalu Tambah."],
} as const;

/** Panduan pasang singkat di landing. Tombol Pasang memakai dialog browser bila tersedia, selain itu ke halaman /pasang/. */
export default function InstallTabs() {
  const [tab, setTab] = useState<keyof typeof STEPS>("android");
  const { status, install, isMobile } = useInstall();

  return (
    <div>
      <div role="tablist" aria-label="Pilih perangkat" className="mt-5 flex flex-wrap gap-2">
        {(
          [
            ["android", "Android / Chrome"],
            ["ios", "iPhone / Safari"],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={tab === key}
            onClick={() => setTab(key)}
            className={`rounded-full border px-4 py-1.5 text-sm font-semibold transition-colors ${
              tab === key ? "border-ink bg-ink text-white" : "border-line bg-white text-ink hover:border-lagoon"
            }`}
          >
            {label}
          </button>
        ))}
      </div>
      <ol role="tabpanel" className="mt-5 list-decimal space-y-1.5 pl-5 text-[0.95rem] leading-relaxed text-ink">
        {STEPS[tab].map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ol>
      <div className="mt-6 flex items-center justify-between border-t border-line pt-5">
        <span className="flex items-center gap-2.5 font-semibold text-ink">
          <img src="/logo-keluh.svg" alt="" className="h-7 w-7" />
          Keluh PWA
        </span>
        {!isMobile && status !== "unknown" ? (
          // laptop/PC: Keluh hanya dipasang di HP
          <button type="button" onClick={() => openInstallAlert({ hanyaHp: true })} className="rounded-full bg-lagoon px-6 py-1.5 font-semibold text-white hover:bg-ink">
            Buka di HP
          </button>
        ) : status === "installed" ? (
          <span className="text-sm text-ink-soft">Sudah terpasang</span>
        ) : status === "available" ? (
          <button type="button" onClick={() => install()} className="rounded-full bg-lagoon px-6 py-1.5 font-semibold text-white hover:bg-ink">
            Pasang
          </button>
        ) : (
          <a href="/pasang/" className="rounded-full bg-lagoon px-6 py-1.5 font-semibold text-white hover:bg-ink">
            Pasang
          </a>
        )}
      </div>
    </div>
  );
}
