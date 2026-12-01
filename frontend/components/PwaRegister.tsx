"use client";

import { useEffect } from "react";
import { captureInstallEvents } from "@/lib/install";

/**
 * Daftarkan service worker (hanya build produksi) dan tangkap event pemasangan PWA.
 * Di `next dev` SW sengaja tidak dipakai, dan SW lama dari build produksi di origin yang sama
 * dicabut, supaya development tidak tertipu file lama dari cache.
 */
export default function PwaRegister() {
  useEffect(() => {
    captureInstallEvents();
    if (!("serviceWorker" in navigator)) return;
    if (process.env.NODE_ENV === "production") {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => undefined);
    } else {
      navigator.serviceWorker.getRegistrations().then((regs) => regs.forEach((r) => r.unregister()));
    }
  }, []);
  return null;
}
