import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Atkinson_Hyperlegible, Bricolage_Grotesque } from "next/font/google";
import PwaRegister from "@/components/PwaRegister";
import "./globals.css";

// next/font meng-hosting font di server kita sendiri saat build — browser pengguna
// tidak pernah menghubungi Google Fonts (sejalan dengan prinsip zero-cloud).
const display = Bricolage_Grotesque({ subsets: ["latin"], variable: "--font-bricolage", display: "swap" });
const body = Atkinson_Hyperlegible({ subsets: ["latin"], weight: ["400", "700"], style: ["normal", "italic"], variable: "--font-atkinson", display: "swap" });

export const metadata: Metadata = {
  title: "EchoMirror — refleksi suara yang menjaga privasimu",
  description: "Rekam curhatan 30–45 detik. EchoMirror membaca ketegangan nada suara dan membantu meninjau ulang pola pikir, sepenuhnya di server mandiri.",
  applicationName: "EchoMirror",
  manifest: "/manifest.webmanifest",
  icons: {
    icon: [{ url: "/favicon.svg", type: "image/svg+xml" }, { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" }],
    apple: "/icons/apple-touch-icon.png",
  },
  // iOS: buka layar penuh tanpa bilah Safari saat dijalankan dari layar utama
  appleWebApp: { capable: true, title: "EchoMirror", statusBarStyle: "default" },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = { themeColor: "#EEF1F6", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="id" className={`${display.variable} ${body.variable}`}>
      <body className="min-h-screen bg-mist font-body text-ink antialiased">
        <PwaRegister />
        <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-5 md:px-8 print:hidden">
          <a href="/" className="flex items-center gap-2.5 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lagoon/40">
            <svg viewBox="0 0 32 32" className="h-8 w-8" aria-hidden="true">
              <circle cx="16" cy="16" r="4" fill="var(--color-dusk)" />
              <path d="M9 9a10 10 0 0 0 0 14M23 9a10 10 0 0 1 0 14" fill="none" stroke="var(--color-dusk)" strokeWidth="2" strokeLinecap="round" />
              <path d="M5 5a15.5 15.5 0 0 0 0 22M27 5a15.5 15.5 0 0 1 0 22" fill="none" stroke="var(--color-lagoon)" strokeWidth="2" strokeLinecap="round" />
            </svg>
            <span className="font-display text-xl font-semibold tracking-[-0.01em]">EchoMirror</span>
          </a>
          <nav className="flex items-center gap-5 text-sm text-ink-soft">
            <a href="/pasang/" className="underline-offset-4 hover:text-ink hover:underline">
              Pasang di HP
            </a>
            <a href="/tentang/" className="underline-offset-4 hover:text-ink hover:underline">
              Tentang model
            </a>
            <a href="#cara-kerja" className="hidden underline-offset-4 hover:text-ink hover:underline sm:inline">
              Cara kerja &amp; privasi
            </a>
          </nav>
        </header>
        {children}
        <footer id="cara-kerja" className="border-t border-line bg-white/60 print:hidden">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 py-12 md:grid-cols-[1fr_2fr] md:px-8">
            <div>
              <h2 className="font-display text-2xl font-semibold">Cara kerja &amp; privasi</h2>
              <p className="mt-3 max-w-sm text-sm leading-relaxed text-ink-soft">
                Semua model AI berjalan di server EchoMirror sendiri. Tidak ada API AI berbayar, tidak ada akun, dan server
                tidak menyimpan apa pun secara permanen.
              </p>
              <p className="mt-3 max-w-sm text-sm leading-relaxed text-ink-soft">
                Browser-mu hanya mencatat waktu dan skor tiap sesi (tanpa isi cerita) untuk menghitung jeda yang kamu ambil.
                Catatan itu tidak dikirim ke server dan bisa kamu hapus dari halaman awal.
              </p>
            </div>
            <ol className="grid gap-6 text-sm leading-relaxed sm:grid-cols-3">
              <li>
                <p className="font-display text-base font-semibold">1. Kamu bicara</p>
                <p className="mt-1 text-ink-soft">Browser merekam suaramu dan mengirimnya lewat koneksi terenkripsi (HTTPS).</p>
              </li>
              <li>
                <p className="font-display text-base font-semibold">2. Dua AI lokal menganalisis</p>
                <p className="mt-1 text-ink-soft">
                  Model emosi suara yang kami latih sendiri membaca nada. Whisper dan LLM lokal membaca kata-kata dan pola pikirmu.
                </p>
              </li>
              <li>
                <p className="font-display text-base font-semibold">3. Data dihapus</p>
                <p className="mt-1 text-ink-soft">
                  Audio dibuang segera setelah dianalisis. Transkrip hanya hidup di memori server dan terhapus saat kamu mengakhiri sesi atau setelah 30 menit.
                </p>
              </li>
            </ol>
          </div>
        </footer>
      </body>
    </html>
  );
}
