// Dua iPhone melayang bertumpuk (gaya mockup iPhone 15): bingkai aluminium terang, bezel hitam tipis, Dynamic Island.
// Layarnya HTML tiruan ruang curhat (ukuran ikut lebar HP lewat cqw), jadi bisa bergerak:
// kiri = tampilan awal dengan bar suara bergerak; kanan = pesan terkirim, Keluh mengetik, balasan muncul, lalu pudar dan ulang.

import type { ReactNode } from "react";

const SERIF = { fontFamily: "var(--font-newsreader), Georgia, serif" };
const BAR = [
  [26, "#3f5d99"], [38, "#5b77ab"], [70, "#1d3f7a"], [88, "#0f6e66"], [100, "#0b665e"], [80, "#2b7a73"], [58, "#34508f"], [40, "#2a7a6c"], [20, "#5b77ab"],
] as const;

function Kepala() {
  return (
    <div className="flex items-center gap-[3cqw] px-[5cqw] pb-[3cqw] pt-[2cqw] text-[#1d2a44]">
      <svg viewBox="0 0 24 24" className="w-[5.5cqw]" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
      <img src="/logo-keluh.svg" alt="" className="w-[8cqw]" />
      <span className="text-[5cqw] font-semibold" style={SERIF}>Keluh</span>
      <svg viewBox="0 0 24 24" className="ml-auto w-[5.5cqw]" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-6M17.5 3.5a2.1 2.1 0 0 1 3 3L12 15l-4 1 1-4Z" /></svg>
      <svg viewBox="0 0 24 24" className="ml-[2cqw] w-[5.5cqw]" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-2.9 1.2V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-2.9-1.2l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0-1.2-2.9H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.2-2.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 2.9-1.2V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 2.9 1.2l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0 1.2 2.9H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.2 2.9Z" /></svg>
    </div>
  );
}

function Ketik({ children }: { children?: ReactNode }) {
  return (
    <div className="mx-[4cqw] mb-[4cqw] mt-auto flex items-center gap-[2cqw] rounded-full border border-[#c8cfdc] bg-white py-[1.6cqw] pl-[4cqw] pr-[1.6cqw] text-[3.6cqw] text-[#5d6880]">
      <span className="relative min-w-0 flex-1 truncate">{children ?? "Atau ketik curhatanmu di sini..."}</span>
      <span className="grid h-[8.5cqw] w-[8.5cqw] flex-none place-items-center rounded-full bg-[#163a78] text-white">
        <svg viewBox="0 0 24 24" className="w-[4.5cqw]" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="M12 19V5M5 12l7-7 7 7" /></svg>
      </span>
    </div>
  );
}

function LayarAwal() {
  return (
    <>
      <Kepala />
      <p className="mt-[24cqw] px-[12cqw] text-center text-[7cqw] font-semibold leading-[1.2] text-[#141c2e]" style={SERIF}>
        Ceritain aja apa yang lagi kamu rasain.
      </p>
      <div className="mt-[8cqw] flex h-[44cqw] items-center justify-center gap-[3.2cqw]">
        {BAR.map(([h, warna], i) => (
          <span key={i} className="layar-bar w-[4.4cqw] rounded-full" style={{ height: `${h}%`, background: warna, animationDelay: `${-i * 0.13}s` }} />
        ))}
      </div>
      <Ketik />
    </>
  );
}

function LayarObrolan() {
  return (
    <>
      <Kepala />
      <div className="flex flex-col gap-[3cqw] px-[4cqw] pt-[3cqw]">
        <p className="obrol-kirim ml-auto max-w-[80%] rounded-[4.5cqw] rounded-br-[1.5cqw] bg-[#2f5597] px-[4cqw] py-[3cqw] text-[3.5cqw] leading-[1.45] text-white">
          Akhir-akhir ini tidur cuma empat jam. Buka story, semua temanku kayaknya udah pada jalan. Kayaknya cuma aku yang nggak pernah berhasil apa-apa. Capek banget.
        </p>
        <div className="relative">
          <span className="obrol-ketik absolute left-0 top-0 flex gap-[1.4cqw] rounded-[4.5cqw] border border-[#d6dbe6] bg-white px-[4cqw] py-[3.4cqw]">
            {[0, 1, 2].map((i) => (
              <span key={i} className="dot-pulse !h-[1.8cqw] !w-[1.8cqw]" style={{ animationDelay: `${i * 0.18}s` }} />
            ))}
          </span>
          <div className="obrol-balas mr-auto max-w-[84%] rounded-[4.5cqw] rounded-bl-[1.5cqw] border border-[#d6dbe6] bg-white px-[4cqw] py-[3cqw] text-[3.5cqw] leading-[1.45] text-[#1d2a44]">
            Kedengarannya ini berat banget buat kamu. Wajar kok merasa kewalahan. Mau cerita bagian mana yang paling bikin sesak dulu?
            <span className="mt-[2cqw] flex items-center gap-[1.5cqw] font-semibold text-[#0f6e66]">
              <svg viewBox="0 0 24 24" className="w-[4.2cqw]" fill="currentColor"><path d="M4 9v6h4l5 4V5L8 9H4Zm12.5 3a4.5 4.5 0 0 0-2.5-4v8a4.5 4.5 0 0 0 2.5-4Z" /></svg>
              Dengarkan suara
            </span>
          </div>
        </div>
      </div>
      <Ketik>
        <span className="obrol-draf absolute inset-0 truncate text-[#1d2a44]">Akhir-akhir ini tidur cuma empat jam…</span>
        <span className="obrol-placeholder">Atau ketik curhatanmu di sini...</span>
      </Ketik>
    </>
  );
}

const HP = [
  {
    layar: <LayarAwal />,
    label: "Tampilan awal ruang curhat Keluh: tulisan “Ceritain aja apa yang lagi kamu rasain.”, gelombang suara yang bergerak, dan kolom ketik.",
    posisi: "left-0 top-[26%] z-10 [--tilt:rotateX(14deg)_rotateY(22deg)_rotateZ(-17deg)]",
  },
  {
    layar: <LayarObrolan />,
    label: "Ruang curhat Keluh: pesan pengguna terkirim, lalu balasan Keluh muncul.",
    posisi: "right-0 top-0 [--tilt:rotateX(10deg)_rotateY(-20deg)_rotateZ(13deg)]",
  },
];

export default function HpTiga() {
  return (
    <div className="relative mx-auto aspect-[10/13] w-full">
      {HP.map((h, i) => (
        // mengambang naik-turun, kedua HP tidak seirama
        <div key={i} role="img" aria-label={h.label} className={`hp3d nuvo-float absolute w-[58%] ${h.posisi}`} style={{ animationDuration: `${6 + i}s`, animationDelay: `${-i * 2.4}s` }}>
          <div className="hp3d-badan">
            <span aria-hidden="true" className="hp3d-tombol left-[-3px] top-[17%] h-[5%]" />
            <span aria-hidden="true" className="hp3d-tombol left-[-3px] top-[25%] h-[9%]" />
            <span aria-hidden="true" className="hp3d-tombol left-[-3px] top-[36%] h-[9%]" />
            <span aria-hidden="true" className="hp3d-tombol right-[-3px] top-[28%] h-[13%]" />
            <div aria-hidden="true" className="hp3d-layar flex aspect-[9/19.5] flex-col">
              <div className="relative flex items-center justify-between px-[9%] pb-[1cqw] pt-[3.4cqw] text-[3.6cqw] font-bold text-ink">
                <span>9.41</span>
                <span className="absolute left-1/2 top-[2.2cqw] h-[7.5cqw] w-[33%] -translate-x-1/2 rounded-full bg-black" />
                <svg viewBox="0 0 34 12" className="w-[9cqw]" fill="currentColor">
                  <rect x="0" y="8" width="3" height="4" rx="1" /><rect x="4.5" y="6" width="3" height="6" rx="1" />
                  <rect x="9" y="3.5" width="3" height="8.5" rx="1" /><rect x="13.5" y="1" width="3" height="11" rx="1" />
                  <rect x="20" y="1" width="12" height="10" rx="3" fill="none" stroke="currentColor" strokeWidth="1.5" /><rect x="22" y="3" width="8" height="6" rx="1.5" />
                </svg>
              </div>
              {h.layar}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
