"use client";

import { useEffect, useState, type ReactNode } from "react";
import { hasInstallPrompt, useInstall } from "@/lib/install";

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

/** Satu tombol pasang. Panduan manual hanya muncul kalau browser tidak menyediakan dialog pasang. */
export default function InstallPanel() {
  const { status, install, isMobile } = useInstall();
  const [declined, setDeclined] = useState(false);
  const [panduan, setPanduan] = useState(false);
  const [aman, setAman] = useState(true); // dibaca setelah mount supaya HTML statis sama dengan render pertama
  useEffect(() => setAman(window.isSecureContext), []);

  if (!isMobile && status !== "unknown") {
    // laptop/PC: Keluh hanya dipasang dan dipakai di HP
    return (
      <div className="rounded-2xl bg-white p-6 md:p-7">
        <h2 className="font-display text-xl font-semibold text-ink">Buka halaman ini di HP-mu</h2>
        <p className="mt-2 text-[1.05rem] leading-relaxed text-ink">
          Keluh dibuat untuk HP. Buka alamat ini di browser HP, lalu ikuti langkah pasangnya di sana:
        </p>
        <p className="mt-3 inline-block rounded-lg bg-mist px-3 py-1.5 font-semibold text-ink">{location.host}/pasang/</p>
      </div>
    );
  }

  return (
    <div>
      {status !== "installed" && (
        <button
          type="button"
          className="btn-primary text-lg"
          onClick={async () => {
            // sekali ketuk: dialog pasang bawaan browser
            if (status === "available" || hasInstallPrompt()) {
              try {
                setDeclined(!(await install()));
              } catch {
                setPanduan(true);
              }
            } else setPanduan(true);
            // pastikan hasilnya terlihat, jangan sampai tombol terasa mati
            requestAnimationFrame(() => document.getElementById("panduan-pasang")?.scrollIntoView({ behavior: "smooth", block: "center" }));
          }}
        >
          Install Keluh App
        </button>
      )}

      <div id="panduan-pasang" className="mt-8 rounded-2xl bg-white p-6 md:p-7" aria-live="polite" hidden={status !== "installed" && !declined && !panduan}>
        {status === "installed" && (
          <div>
            <p className="text-[1.05rem] leading-relaxed text-ink">
              <strong>Sudah terpasang.</strong> Buka Keluh dari ikon di layar utama atau daftar aplikasimu.
            </p>
            <a href="/ruang/index.html" data-bypass-install className="btn-primary mt-4 inline-flex">
              Buka Ruang Curhat
            </a>
          </div>
        )}

        {declined && status !== "installed" && (
          <p className="mb-4 rounded-xl bg-mist px-4 py-3 text-sm leading-relaxed text-ink">
            Pemasangan dibatalkan. Tekan <strong>Install Keluh App</strong> lagi kapan saja, atau ikuti panduan manual di bawah.
          </p>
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
            <h2 className="font-display text-xl font-semibold text-ink">
              {declined ? "Cara pasang manual" : "Browser belum menawarkan pemasangan"}
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">
              {!aman
                ? "Halaman ini dibuka lewat alamat HTTP biasa, jadi browser memblokir pemasangan otomatis. Buka lewat HTTPS (atau localhost) atau pasang manual:"
                : "Biasanya karena baru saja dibatalkan, sudah terpasang, atau browser-nya meminta izin lewat menu. Coba lewat cara ini:"}
            </p>
            <Steps
              items={[
                <>
                  <strong>Android (Chrome/Edge):</strong> ketuk menu <strong>⋮</strong>, pilih <strong>Instal aplikasi</strong> atau{" "}
                  <strong>Tambahkan ke layar utama</strong>.
                </>,
                <>
                  <strong>iPhone/iPad (Safari):</strong> ketuk ikon <strong>Bagikan</strong> <ShareIcon />, pilih{" "}
                  <strong>Tambahkan ke Layar Utama</strong>.
                </>,
              ]}
            />
          </>
        )}

        {status !== "installed" && (
          <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-line pt-4">
            <a href="/ruang/index.html" data-bypass-install className="text-sm font-semibold text-lagoon underline underline-offset-4 hover:text-ink">
              Lanjut lewat web
            </a>
          </div>
        )}
      </div>
    </div>
  );
}
