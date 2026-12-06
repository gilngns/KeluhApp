import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Bricolage_Grotesque, Caprasimo, DynaPuff, Gluten, Newsreader, Plus_Jakarta_Sans, Shrikhand, Syne } from "next/font/google";
import NavBagian from "@/components/NavBagian";
import InstallToast from "@/components/InstallToast";
import PwaRegister from "@/components/PwaRegister";
import "./globals.css";

// next/font meng-hosting font di server kita sendiri saat build — browser pengguna
// tidak pernah menghubungi Google Fonts (sejalan dengan prinsip zero-cloud).
const display = Newsreader({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-newsreader", display: "swap" });
const body = Plus_Jakarta_Sans({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-jakarta", display: "swap" });
// judul dan cerita di landing (lihat globals.css: main.langit)
const tebal = Bricolage_Grotesque({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-bricolage", display: "swap" });
// judul lain di landing + tulisan "Scroll"
const syne = Syne({ subsets: ["latin"], weight: ["500", "600", "700"], variable: "--font-syne", display: "swap" });
// judul hero: "Kepala penuh?" tiap huruf beda font (isi kepala berdesakan), "Keluh dengerin." DynaPuff; lihat HeroLangit.tsx
const puff = DynaPuff({ subsets: ["latin"], weight: "600", variable: "--font-dynapuff", display: "swap" });
const shri = Shrikhand({ subsets: ["latin"], weight: "400", variable: "--font-shrikhand", display: "swap" });
const glu = Gluten({ subsets: ["latin"], weight: "700", variable: "--font-gluten", display: "swap" });
const capr = Caprasimo({ subsets: ["latin"], weight: "400", variable: "--font-caprasimo", display: "swap" });

export const metadata: Metadata = {
  title: "KeluhApp: refleksi suara yang menjaga privasimu",
  description: "Rekam curhatan 30–45 detik. Keluh membaca ketegangan nada suara dan membantu meninjau ulang pola pikir, dianalisis di server mandiri.",
  applicationName: "KeluhApp",
  icons: {
    icon: [{ url: "/favicon.svg", type: "image/svg+xml" }, { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" }],
    apple: "/icons/apple-touch-icon.png",
  },
  // iOS: buka layar penuh tanpa bilah Safari saat dijalankan dari layar utama
  appleWebApp: { capable: true, title: "KeluhApp", statusBarStyle: "default" },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = { themeColor: "#F3F6FB", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="id" className={`${display.variable} ${body.variable} ${tebal.variable} ${syne.variable} ${puff.variable} ${shri.variable} ${glu.variable} ${capr.variable}`} suppressHydrationWarning>
      <head>
        {/* transisi nuvo masuk/keluar ruang curhat + tirai pembuka tanpa logo saat pertama masuk situs (menggantikan
            splash partikel; dipakai juga oleh public/ruang/index.html). Sengaja <script> sinkron di
            <head>, bukan next/script: beforeInteractive di App Router baru jalan setelah halaman tampil, jadi halaman
            sempat terlihat utuh sebelum tirai nuvo muncul. */}
        {/* eslint-disable-next-line @next/next/no-sync-scripts */}
        <script src="/nuvo-transisi.js" />
        {/* manifest ditulis langsung di <head>, bukan lewat `metadata`: `next dev` mengalirkan metadata ke <body>, dan
            Chrome hanya membaca manifest dari <head>, sehingga situs tidak bisa dipasang sebagai aplikasi saat dev. */}
        <link rel="manifest" href="/manifest.webmanifest" />
      </head>
      <body className="min-h-screen bg-mist font-body text-ink antialiased">
        <PwaRegister />
        <InstallToast />
        {/* header berbentuk pil melayang; di landing jadi fixed lewat globals.css (main.langit) */}
        <header className="pointer-events-none sticky top-0 z-40 px-3 pt-3 print:hidden">
          <div className="pointer-events-auto mx-auto flex w-full max-w-6xl items-center justify-between gap-4 rounded-full border border-white/70 bg-white/95 py-2 pl-4 pr-2 shadow-[0_12px_32px_-20px_rgba(11,33,73,0.55)] md:bg-white/75 md:backdrop-blur-md">
            <a href="/" className="flex items-center gap-2 rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lagoon/40">
              <img src="/logo-keluh.svg" alt="" className="h-7 w-7" />
              <span className="font-display text-lg text-ink">Keluh</span>
            </a>
            {/* 8 tautan bagian baru muat mulai layar lg; garis aktif ikut bagian yang sedang dibaca */}
            <NavBagian />
            <a href="/ruang/index.html" className="rounded-full bg-ink px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-dusk">
              Mulai cerita
            </a>
          </div>
        </header>
        {children}
        <footer id="lainnya" className="bg-night text-white print:hidden">
          <div className="bintang relative isolate">
            <div className="mx-auto flex w-full max-w-[90rem] flex-col items-center px-5 pb-20 pt-24 text-center md:px-10 md:pt-28">
              <img src="/maskot/menyemangati.webp" alt="" width={128} height={128} className="nuvo-float h-28 w-28" loading="lazy" />
              <p className="mt-6 font-display text-[clamp(2.6rem,6vw,5rem)] leading-none tracking-[-0.03em]">
                Siap untuk <span className="text-sea">curhat?</span>
              </p>
              <p className="mt-4 text-lg text-white/70">Keluh siap dengerin. Kamu tinggal mulai.</p>
              <a href="/ruang/index.html" className="btn-glow mt-8 px-8 py-4 text-lg">
                Ayo cerita
              </a>
            </div>
          </div>
          <div className="mx-auto grid w-full max-w-[90rem] grid-cols-3 gap-x-6 gap-y-10 border-t border-white/10 px-5 py-12 md:grid-cols-[1.6fr_1fr_1fr_1fr] md:px-10 md:py-14">
            <div className="col-span-3 max-w-sm md:col-span-1">
              <a href="/" className="flex items-center gap-2">
                <img src="/logo-keluh.svg" alt="" className="h-9 w-9" />
                <span className="font-display text-2xl">Keluh</span>
              </a>
              <p className="mt-3 leading-relaxed text-white/65">Ruang curhat lewat suara. Cerita aja, Keluh dengerin, tanpa dihakimi.</p>
              <p className="mt-5 rounded-2xl bg-white/[0.07] px-4 py-3 text-sm leading-relaxed text-white/85">
                Keluh bukan pengganti psikolog. Kalau beban terasa terlalu berat, hubungi{" "}
                <a href="https://www.healing119.id/" target="_blank" rel="noopener noreferrer" className="font-semibold text-sea underline underline-offset-4">Healing119 di <span className="whitespace-nowrap">119 ext 8</span></a> (24 jam).
              </p>
            </div>
            {[
              ["Jelajahi", [["Coba", "/#coba"], ["Cara kerja", "/#cara-kerja"], ["Ruang napas", "/#ruang-napas"], ["FAQ", "/#faq"], ["Pasang di HP", "/#pasang"]]],
              ["Aplikasi", [["Mulai cerita", "/ruang/index.html"], ["Panduan pasang", "/pasang/"], ["Tentang model", "/tentang/"]]],
              ["Privasi", [["Tanpa akun", "/#faq"], ["Server sendiri", "/tentang/"], ["Data dihapus", "/#faq"]]],
            ].map(([judul, links]) => (
              <nav key={judul as string} aria-label={judul as string}>
                <p className="font-display text-lg text-white">{judul as string}</p>
                <ul className="mt-3 space-y-2 text-[0.95rem] text-white/65">
                  {(links as string[][]).map(([t, href]) => (
                    <li key={t}>
                      <a href={href} className="underline-offset-4 hover:text-white hover:underline">{t}</a>
                    </li>
                  ))}
                </ul>
              </nav>
            ))}
          </div>
          <div className="border-t border-white/10">
            <div className="mx-auto flex w-full max-w-[90rem] flex-col gap-2 px-5 py-5 text-sm text-white/50 sm:flex-row sm:items-center sm:justify-between md:px-10">
              <span>© 2026 Keluh. Dibuat untuk Techcomfest 2027.</span>
              <span>Ceritamu dianalisis di server mandiri.</span>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
