"use client";

import { useEffect, useState } from "react";

/** Pil ajakan di bawah layar: muncul setelah hero lewat, hilang lagi menjelang footer (footer punya ajakan sendiri). */
export default function CtaLengket() {
  const [tampil, setTampil] = useState(false);

  useEffect(() => {
    const cek = () => setTampil(scrollY > innerHeight * 0.9 && scrollY < document.documentElement.scrollHeight - innerHeight * 2.2);
    cek();
    addEventListener("scroll", cek, { passive: true });
    return () => removeEventListener("scroll", cek);
  }, []);

  return (
    <div className={`cta-lengket ${tampil ? "tampil" : ""}`} aria-hidden={!tampil}>
      <div className="kaca flex items-center gap-3 rounded-full py-1.5 pl-1.5 pr-1.5 text-sm text-ink">
        <img src="/maskot/menyapa.webp" alt="" width={36} height={36} className="h-9 w-9 rounded-full bg-cloud" />
        <span className="whitespace-nowrap">
          <b>Nuvo lagi nungguin.</b>
          <span className="hidden sm:inline"> Cukup 30 detik.</span>
        </span>
        <a href="/ruang/index.html" tabIndex={tampil ? 0 : -1} className="btn-primary whitespace-nowrap px-4 py-2 text-sm">
          Mulai cerita
        </a>
      </div>
    </div>
  );
}
