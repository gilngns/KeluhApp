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
      </body>
    </html>
  );
}
