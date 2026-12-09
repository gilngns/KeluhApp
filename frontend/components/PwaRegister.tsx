"use client";

import { useEffect } from "react";
import { captureInstallEvents } from "@/lib/install";

export default function PwaRegister() {
  useEffect(() => {
    captureInstallEvents();
    if (!("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => undefined);
  }, []);
  return null;
}
