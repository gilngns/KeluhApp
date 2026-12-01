"use client";

import { useInstall } from "@/lib/install";

/** Petunjuk kecil di halaman awal. Tidak muncul bila sudah terpasang atau browser tidak mendukung pemasangan. */
export default function InstallHint() {
  const { status, install } = useInstall();
  if (status !== "available" && status !== "ios") return null;

  return (
    <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ink-soft print:hidden">
      <span>Mau buka lebih cepat lain kali?</span>
      {status === "available" ? (
        <button type="button" onClick={() => void install()} className="font-semibold text-lagoon underline underline-offset-4 hover:text-ink">
          Pasang di perangkat ini
        </button>
      ) : (
        <a href="/pasang/" className="font-semibold text-lagoon underline underline-offset-4 hover:text-ink">
          Cara pasang di iPhone
        </a>
      )}
    </p>
  );
}
