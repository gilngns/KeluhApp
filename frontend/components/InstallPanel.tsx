"use client";

import { useState, type ReactNode } from "react";
import { useInstall } from "@/lib/install";

function ShareIcon() {
  return (
    <svg viewBox="0 0 24 24" className="inline h-5 w-5 -translate-y-0.5 text-lagoon" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-label="ikon Bagikan">
      <path d="M12 3v12M8 7l4-4 4 4" />
      <path d="M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1" />
    </svg>
  );
}

function Steps({ items }: { items: ReactNode[] }) {
  return (
    <ol className="mt-4 space-y-3">
      {items.map((it, i) => (
        <li key={i} className="flex items-start gap-3 text-[1.05rem] leading-relaxed text-ink">
          <span className="flex h-7 w-7 flex-none items-center justify-center rounded-full bg-lagoon/15 text-sm font-semibold text-lagoon">
            {i + 1}
          </span>
          <span>{it}</span>
        </li>
      ))}
    </ol>
  );
}

/** Tombol pasang + panduan singkat sesuai perangkat. Tombol "langsung pakai" selalu ada di atas. */
export default function InstallPanel() {
  const { status, install } = useInstall();
  const [declined, setDeclined] = useState(false);

  return (
    <div>
      <div className="flex flex-wrap items-center gap-3">
        <a href="/ruang/index.html" className="btn-primary text-lg">
          Langsung pakai sekarang
        </a>
        {status === "available" && (
          <button
            type="button"
            className="btn-secondary text-lg"
            onClick={async () => setDeclined(!(await install()))}
          >
            Pasang di perangkat ini
          </button>
        )}
      </div>
      <p className="mt-2 text-sm text-ink-soft">Tidak perlu memasang dulu. Pasang nanti saat kamu sedang tenang.</p>

      <div className="mt-8 rounded-2xl bg-white p-6 md:p-7" aria-live="polite">
        {status === "installed" && (
          <p className="text-[1.05rem] leading-relaxed text-ink">
            <strong>Sudah terpasang.</strong> Buka Keluh dari ikon di layar utama atau daftar aplikasimu.
          </p>
        )}

        {status === "available" && (
          <>
            <h2 className="font-display text-xl font-semibold text-ink">Satu ketukan</h2>
            <p className="mt-2 leading-relaxed text-ink">
              Tekan <strong>Pasang di perangkat ini</strong>, lalu setujui dialog dari browser.
              {declined && " Kalau tadi dibatalkan, kamu bisa memasang lewat menu browser kapan saja."}
            </p>
          </>
        )}

        {status === "ios" && (
          <>
            <h2 className="font-display text-xl font-semibold text-ink">Di iPhone atau iPad (Safari)</h2>
            <Steps
              items={[
                <>Ketuk tombol <strong>Bagikan</strong> <ShareIcon /> di bawah layar.</>,
                <>Pilih <strong>Tambahkan ke Layar Utama</strong> (Add to Home Screen).</>,
                <>Ketuk <strong>Tambah</strong>. Ikon Keluh muncul di layar utama.</>,
              ]}
            />
            <p className="mt-4 text-sm text-ink-soft">Kalau tidak ada pilihan itu, buka halaman ini dengan Safari dulu.</p>
          </>
        )}

        {(status === "manual" || status === "unknown") && (
          <>
            <h2 className="font-display text-xl font-semibold text-ink">Pasang lewat menu browser</h2>
            <Steps
              items={[
                <>
                  <strong>Android (Chrome):</strong> ketuk menu <strong>⋮</strong>, lalu <strong>Instal aplikasi</strong> atau{" "}
                  <strong>Tambahkan ke layar utama</strong>.
                </>,
                <>
                  <strong>Laptop (Chrome/Edge):</strong> klik ikon pasang di ujung kanan bilah alamat.
                </>,
              ]}
            />
          </>
        )}
      </div>
    </div>
  );
}
