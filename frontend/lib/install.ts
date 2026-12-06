"use client";

import { useEffect, useState } from "react";

/** Event beforeinstallprompt (Chrome/Edge/Android). Tidak ada di tipe DOM standar. */
interface InstallEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

type EarlyWindow = Window & { __keluhPasang?: InstallEvent };

export type InstallStatus = "installed" | "available" | "ios" | "manual" | "unknown";
/** hanyaHp: dibuka di laptop/PC. Ruang curhat hanya untuk HP, jadi yang tampil ajakan membukanya di HP. */
export type PromptRequest = { fromMulaiCerita?: boolean; hanyaHp?: boolean };

let deferred: InstallEvent | null = null;
let installedNow = false;
let captured = false;
const listeners = new Set<() => void>();
const promptListeners = new Set<(req: PromptRequest) => void>();
const notify = () => listeners.forEach((f) => f());

function peekEarlyPrompt(): InstallEvent | null {
  if (typeof window === "undefined") return null;
  return (window as EarlyWindow).__keluhPasang ?? null;
}

function clearEarlyPrompt() {
  if (typeof window !== "undefined") {
    (window as EarlyWindow).__keluhPasang = undefined;
  }
}

export function hasInstallPrompt(): boolean {
  return Boolean(deferred || peekEarlyPrompt());
}

export function isMobileDevice(): boolean {
  if (typeof window === "undefined") return false;
  // sama dengan penjaga di kepala public/ruang/*.html
  const ua = navigator.userAgent;
  return (
    window.matchMedia("(hover: none) and (pointer: coarse)").matches ||
    /android|iphone|ipad|ipod/i.test(ua) ||
    (/macintosh/i.test(ua) && navigator.maxTouchPoints > 1)
  );
}

/** Dijalankan lokal (juri/pengembang): ruang curhat boleh dibuka dari laptop. Sama dengan public/ruang/*.html. */
export function isLocalHost(): boolean {
  return typeof window !== "undefined" && /^(localhost|127\.0\.0\.1|\[::1\])$/.test(window.location.hostname);
}

/** Buka notifikasi ajakan install PWA di bagian bawah layar. */
export function openInstallAlert(req: PromptRequest = {}) {
  promptListeners.forEach((fn) => fn(req));
}

export function onInstallAlert(fn: (req: PromptRequest) => void) {
  promptListeners.add(fn);
  return () => {
    promptListeners.delete(fn);
  };
}

/** Dipanggil sekali dari PwaRegister (di layout) supaya event tidak terlewat sebelum halaman /pasang/ dibuka. */
export function captureInstallEvents() {
  if (captured) return;
  captured = true;
  // event yang sudah ditangkap lebih dulu oleh public/nuvo-transisi.js (sebelum hidrasi)
  const awal = peekEarlyPrompt();
  if (awal) {
    deferred = awal;
    notify();
  }
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault(); // tahan mini-infobar bawaan browser; tombol kita sendiri yang memicu dialog pasang
    deferred = e as InstallEvent;
    notify();
  });
  window.addEventListener("appinstalled", () => {
    deferred = null;
    clearEarlyPrompt();
    installedNow = true;
    notify();
  });
  // Tombol "Mulai cerita" (semua tautan ke ruang curhat): minta pasang dulu. Fase capture di window supaya jalan
  // sebelum transisi nuvo (public/nuvo-transisi.js, listener di document).
  window.addEventListener(
    "click",
    (e) => {
      const a = (e.target as Element | null)?.closest?.('a[href^="/ruang/"]');
      if (!a) return;
      if (!isMobileDevice() && !isLocalHost()) {
        // laptop/PC: ruang curhat hanya untuk HP (public/ruang/*.html juga menolaknya)
        e.preventDefault();
        e.stopImmediatePropagation();
        openInstallAlert({ hanyaHp: true });
        return;
      }
      if (!isMobileDevice() || a.getAttribute("href") !== "/ruang/index.html" || a.hasAttribute("data-bypass-install") || installedNow || isStandalone() || e.ctrlKey || e.metaKey || e.shiftKey) {
        return;
      }
      e.preventDefault();
      e.stopImmediatePropagation();
      const ev = deferred || peekEarlyPrompt();
      if (!ev) {
        openInstallAlert({ fromMulaiCerita: true });
        return;
      }
      deferred = null;
      clearEarlyPrompt();
      notify();
      ev.prompt()
        .then(() => ev.userChoice)
        .then(({ outcome }) => {
          if (outcome === "accepted") {
            installedNow = true;
            notify();
            location.href = "/ruang/index.html";
          } else {
            openInstallAlert({ fromMulaiCerita: true });
          }
        })
        .catch(() => {
          openInstallAlert({ fromMulaiCerita: true });
        });
    },
    true,
  );
}

function isStandalone() {
  return (
    window.matchMedia("(display-mode: standalone), (display-mode: fullscreen)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  );
}

function isIos() {
  const ua = navigator.userAgent;
  // iPadOS modern mengaku "Macintosh" tetapi punya layar sentuh
  return /iphone|ipad|ipod/i.test(ua) || (/macintosh/i.test(ua) && navigator.maxTouchPoints > 1);
}

function status(): InstallStatus {
  if (installedNow || isStandalone()) return "installed";
  if (deferred || peekEarlyPrompt()) return "available";
  if (isIos()) return "ios";
  return "manual";
}

export function useInstall() {
  const [s, setS] = useState<InstallStatus>("unknown");
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const update = () => setS(status());
    update();
    setIsMobile(isMobileDevice());
    listeners.add(update);
    return () => {
      listeners.delete(update);
    };
  }, []);

  const install = async () => {
    const ev = deferred || peekEarlyPrompt();
    if (!ev) return false;
    deferred = null;
    clearEarlyPrompt();
    await ev.prompt();
    const { outcome } = await ev.userChoice;
    if (outcome === "accepted") installedNow = true;
    notify();
    return outcome === "accepted";
  };

  return { status: s, install, isMobile };
}
