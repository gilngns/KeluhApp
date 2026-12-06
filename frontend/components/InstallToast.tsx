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
  const [hanyaHp, setHanyaHp] = useState(false); // laptop/PC: ajakan membuka Keluh di HP (terbuka sendiri, lepas dari `buka`)
  const [tersalin, setTersalin] = useState(false);

  useEffect(() => {
    return onInstallAlert((req) => {
      if (req.hanyaHp) {
        setTersalin(false);
        setBuka(false);
        setHanyaHp(true);
        return;
      }
      if (status === "installed" || location.pathname.startsWith("/pasang")) return;
      setHanyaHp(false);
      setDariMulai(!!req.fromMulaiCerita);
      setBuka(true);
    });
  }, [status]);

  // Dialihkan dari ruang curhat yang dibuka di laptop (public/ruang/*.html): langsung tampilkan ajakannya
  useEffect(() => {
    const q = new URLSearchParams(location.search);
    if (!q.has("buka-di-hp")) return;
    q.delete("buka-di-hp");
    const sisa = q.toString();
    history.replaceState(null, "", location.pathname + (sisa ? "?" + sisa : "") + location.hash);
    setHanyaHp(true);
  }, []);

  useEffect(() => {
    if (status === "installed" || status === "unknown") return setBuka(false);
    if (location.pathname.startsWith("/pasang")) return setBuka(false);
    if (!isMobile) return; // PWA hanya untuk HP: di laptop tidak ditawari pasang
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
  }, [status, isMobile]);

  const tutup = () => {
    setBuka(false);
    try {
      sessionStorage.setItem(KUNCI, "1");
    } catch {}
  };

  if (hanyaHp) {
    const alamat = location.origin;
    return (
      <div
        role="dialog"
        aria-label="Buka Keluh di HP"
        className="rise-in fixed inset-x-3 bottom-3 z-50 mx-auto max-w-md rounded-[1.4rem] bg-white p-4 shadow-[0_18px_40px_-18px_rgba(11,33,73,0.6)] ring-1 ring-ink/10 print:hidden"
      >
        <div className="flex items-start gap-3">
          <img src="/icons/icon-192.png" alt="" width={44} height={44} className="h-11 w-11 flex-none rounded-xl" />
          <div className="min-w-0 flex-1">
            <p className="font-semibold leading-tight text-ink">Keluh dipakai di HP</p>
            <p className="mt-1 text-sm leading-snug text-ink-soft">
              Ruang curhat Keluh dibuat untuk HP. Buka alamat ini di browser HP-mu, lalu pasang dari sana.
            </p>
            <p className="mt-2 truncate rounded-lg bg-mist px-3 py-1.5 text-sm font-semibold text-ink">{alamat.replace(/^https?:\/\//, "")}</p>
          </div>
          <button
            type="button"
            onClick={() => setHanyaHp(false)}
            aria-label="Tutup"
            className="-mr-1 -mt-1 grid h-8 w-8 flex-none place-items-center rounded-full text-ink-soft transition-colors hover:bg-mist hover:text-ink"
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" aria-hidden="true">
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>
        </div>
        <div className="mt-3 flex justify-end">
          <button
            type="button"
            onClick={() => {
              navigator.clipboard?.writeText(alamat).then(() => setTersalin(true), () => {});
            }}
            className="rounded-full bg-ink px-4 py-1.5 text-sm font-semibold text-white transition-colors hover:bg-dusk"
          >
            {tersalin ? "Tautan tersalin" : "Salin tautan"}
          </button>
        </div>
      </div>
    );
  }

  if (!buka || status === "installed") return null;

  const canDirectInstall = status === "available" || hasInstallPrompt();
  const subjudul =
    status === "ios"
      ? "Ketuk ikon Bagikan di Safari, lalu pilih Tambahkan ke Layar Utama."
      : canDirectInstall
        ? "Pasang di HP biar sekali ketuk langsung cerita."
        : "Tersedia sebagai PWA di HP — ketuk Pasang untuk melihat caranya.";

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
