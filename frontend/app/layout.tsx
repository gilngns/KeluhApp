import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Newsreader, Plus_Jakarta_Sans } from "next/font/google";
import PwaRegister from "@/components/PwaRegister";
import Splash from "@/components/Splash";
import "./globals.css";

// next/font meng-hosting font di server kita sendiri saat build — browser pengguna
// tidak pernah menghubungi Google Fonts (sejalan dengan prinsip zero-cloud).
const display = Newsreader({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-newsreader", display: "swap" });
const body = Plus_Jakarta_Sans({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-jakarta", display: "swap" });

export const metadata: Metadata = {
  title: "Keluh — refleksi suara yang menjaga privasimu",
  description: "Rekam curhatan 30–45 detik. Keluh membaca ketegangan nada suara dan membantu meninjau ulang pola pikir, sepenuhnya di server mandiri.",
  applicationName: "Keluh",
  manifest: "/manifest.webmanifest",
  icons: {
    icon: [{ url: "/favicon.svg", type: "image/svg+xml" }, { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" }],
    apple: "/icons/apple-touch-icon.png",
  },
  // iOS: buka layar penuh tanpa bilah Safari saat dijalankan dari layar utama
  appleWebApp: { capable: true, title: "Keluh", statusBarStyle: "default" },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = { themeColor: "#F3F6FB", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="id" className={`${display.variable} ${body.variable}`} suppressHydrationWarning>
      <head>
        {/* splash sudah tampil di tab ini: sembunyikan sebelum render pertama supaya tidak berkedip */}
        <script dangerouslySetInnerHTML={{ __html: "try{sessionStorage.getItem('keluh-splash')&&document.documentElement.classList.add('no-splash')}catch(e){}" }} />
      </head>
      <body className="min-h-screen bg-mist font-body text-ink antialiased">
        <PwaRegister />
        <Splash />
        {/* header berbentuk pil melayang; di landing jadi fixed lewat globals.css (main.langit) */}
        <header className="pointer-events-none sticky top-0 z-40 px-3 pt-3 print:hidden">
          <div className="pointer-events-auto mx-auto flex w-full max-w-5xl items-center justify-between gap-4 rounded-full border border-white/70 bg-white/75 py-2 pl-4 pr-2 shadow-[0_12px_32px_-20px_rgba(11,33,73,0.55)] backdrop-blur-md">
            <a href="/" className="flex items-center gap-2 rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lagoon/40">
              <img src="/logo-keluh.svg" alt="" className="h-7 w-7" />
              <span className="font-display text-lg text-ink">Keluh</span>
            </a>
            <nav className="hidden items-center gap-7 text-sm text-ink md:flex">
              <a href="/#coba" className="underline-offset-4 hover:underline">Coba</a>
              <a href="/#cara-kerja" className="underline-offset-4 hover:underline">Cara kerja</a>
              <a href="/#ruang-napas" className="underline-offset-4 hover:underline">Ruang napas</a>
              <a href="/#faq" className="underline-offset-4 hover:underline">FAQ</a>
              <a href="/#pasang" className="underline-offset-4 hover:underline">Pasang</a>
            </nav>
            <a href="/ruang/index.html" className="rounded-full bg-ink px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-dusk">
              Mulai cerita
            </a>
          </div>
        </header>
        {children}
      </body>
    </html>
  );
}
