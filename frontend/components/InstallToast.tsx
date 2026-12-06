"use client";

import { useEffect, useState } from "react";
import { hasInstallPrompt, onInstallAlert, useInstall } from "@/lib/install";

const KUNCI = "keluh-pasang-toast";

/**
 * Custom PWA Install Prompt di bagian bawah layar.
 * Muncul otomatis saat `beforeinstallprompt` tersedia (atau saat pengunjung scroll ke bawah / klik "Mulai cerita"),
 * dan otomatis menghilang begitu aplikasi ter-install (`appinstalled` / standalone).
 */
export default function InstallToast() {
  const { status, install, isMobile } = useInstall();
  const [buka, setBuka] = useState(false);
  const [dariMulai, setDariMulai] = useState(false);

  useEffect(() => {
    return onInstallAlert((req) => {
      if (status === "installed" || location.pathname.startsWith("/pasang")) return;
      setDariMulai(!!req.fromMulaiCerita);
      setBuka(true);
    });
  }, [status]);

  useEffect(() => {
    if (status === "installed" || status === "unknown") return setBuka(false);
    if (location.pathname.startsWith("/pasang")) return setBuka(false);
    const tampilkan = () => {
      try {
        if (sessionStorage.getItem(KUNCI)) return;
        sessionStorage.setItem(KUNCI, "1");
      } catch {}
      setDariMulai(false);
      setBuka(true);
    };
    const timer = status === "available" ? setTimeout(tampilkan, 1200) : undefined;
    const onScroll = () => {
      if (window.scrollY > 260) tampilkan();
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      if (timer) clearTimeout(timer);
      window.removeEventListener("scroll", onScroll);
    };
  }, [status]);

  const tutup = () => {
    setBuka(false);
    try {
      sessionStorage.setItem(KUNCI, "1");
    } catch {}
  };

  if (!buka || status === "installed") return null;

  const canDirectInstall = status === "available" || hasInstallPrompt();
  const subjudul =
    status === "ios"
      ? "Ketuk ikon Bagikan di Safari, lalu pilih Tambahkan ke Layar Utama."
      : canDirectInstall
        ? isMobile
          ? "Pasang di HP biar sekali ketuk langsung cerita."
          : "Pasang sebagai aplikasi di perangkat ini — satu klik langsung install."
        : isMobile
          ? "Tersedia sebagai PWA di HP — ketuk Pasang untuk melihat caranya."
          : "Tersedia sebagai PWA — utamanya untuk HP, bisa juga di laptop.";

  return (
    <div
      role="dialog"
      aria-label="Pasang Keluh"
      className="rise-in fixed inset-x-3 bottom-3 z-50 mx-auto max-w-md rounded-[1.4rem] bg-white p-3.5 shadow-[0_18px_40px_-18px_rgba(11,33,73,0.6)] ring-1 ring-ink/10 print:hidden"
    >
      <div className="flex items-start gap-3">
        <img src="/icons/icon-192.png" alt="" width={44} height={44} className="h-11 w-11 flex-none rounded-xl" />
        <div className="min-w-0 flex-1">
          <p className="font-semibold leading-tight text-ink">Install KeluhApp</p>
          <p className="mt-0.5 text-sm leading-snug text-ink-soft">{subjudul}</p>
        </div>
        <button
          type="button"
          onClick={tutup}
          aria-label="Tutup"
          className="-mr-1 -mt-1 grid h-8 w-8 flex-none place-items-center rounded-full text-ink-soft transition-colors hover:bg-mist hover:text-ink"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" aria-hidden="true">
            <path d="M6 6l12 12M18 6L6 18" />
          </svg>
        </button>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-end gap-2">
        {dariMulai ? (
          <a
            href="/ruang/index.html"
            data-bypass-install
            onClick={tutup}
            className="rounded-full border border-line px-3.5 py-1.5 text-sm font-semibold text-ink transition-colors hover:bg-mist"
          >
            Lanjut web
          </a>
        ) : (
          <button
            type="button"
            onClick={tutup}
            className="rounded-full border border-line px-3.5 py-1.5 text-sm font-semibold text-ink transition-colors hover:bg-mist"
          >
            Lanjut web
          </button>
        )}
        {canDirectInstall ? (
          <button
            type="button"
            onClick={async () => {
              const ok = await install();
              tutup();
              if (ok && dariMulai) location.href = "/ruang/index.html";
            }}
            className="rounded-full bg-ink px-4 py-1.5 text-sm font-semibold text-white transition-colors hover:bg-dusk"
          >
            Pasang
          </button>
        ) : (
          <a href="/pasang/" onClick={tutup} className="rounded-full bg-ink px-4 py-1.5 text-sm font-semibold text-white transition-colors hover:bg-dusk">
            {status === "ios" ? "Cara pasang" : "Pasang"}
          </a>
        )}
      </div>
    </div>
  );
}
