"use client";

import { useEffect } from "react";
import { captureInstallEvents } from "@/lib/install";

/**
 * Daftarkan service worker dan tangkap event pemasangan PWA agar prompt install
 * tersedia di production maupun saat testing lokal (cache khusus di-skip untuk localhost di sw.js).
 */
export default function PwaRegister() {
  useEffect(() => {
    captureInstallEvents();
    if (!("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => undefined);
  }, []);
  return null;
}
