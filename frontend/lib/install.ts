"use client";

import { useEffect, useState } from "react";

/** Event beforeinstallprompt (Chrome/Edge/Android). Tidak ada di tipe DOM standar. */
interface InstallEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export type InstallStatus = "installed" | "available" | "ios" | "manual" | "unknown";

let deferred: InstallEvent | null = null;
let installedNow = false;
let captured = false;
const listeners = new Set<() => void>();
const notify = () => listeners.forEach((f) => f());

/** Dipanggil sekali dari PwaRegister (di layout) supaya event tidak terlewat sebelum halaman /pasang/ dibuka. */
export function captureInstallEvents() {
  if (captured) return;
  captured = true;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault(); // tombol kita sendiri yang memicu dialog pasang
    deferred = e as InstallEvent;
    notify();
  });
  window.addEventListener("appinstalled", () => {
    deferred = null;
    installedNow = true;
    notify();
  });
}

function isStandalone() {
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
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
  if (deferred) return "available";
  if (isIos()) return "ios";
  return "manual";
}

export function useInstall() {
  const [s, setS] = useState<InstallStatus>("unknown");

  useEffect(() => {
    const update = () => setS(status());
    update();
    listeners.add(update);
    return () => {
      listeners.delete(update);
    };
  }, []);

  const install = async () => {
    if (!deferred) return false;
    const ev = deferred;
    deferred = null;
    await ev.prompt();
    const { outcome } = await ev.userChoice;
    if (outcome === "accepted") installedNow = true;
    notify();
    return outcome === "accepted";
  };

  return { status: s, install };
}
