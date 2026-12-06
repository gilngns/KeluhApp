import type { Metadata } from "next";
import InstallPanel from "@/components/InstallPanel";
import VoicePicker from "@/components/VoicePicker";

export const metadata: Metadata = {
  title: "Pasang Keluh di HP",
  description: "Buka Keluh dalam satu ketukan saat kepala penuh. Tanpa akun.",
};

const POIN = [
  ["Satu ketukan", "Langsung ke tombol rekam saat kepala penuh atau mau checkout."],
  ["Rekaman tidak disimpan", "Rekaman dibuang setelah dianalisis. Di HP tersimpan tampilan aplikasi dan riwayat obrolanmu, yang bisa dihapus dari Pengaturan."],
  ["Butuh internet saat analisis", "Analisis AI berjalan di server Keluh sendiri; ucapanmu diubah jadi tulisan oleh Groq. Jawaban Nuvo di obrolan suara dibacakan lewat ElevenLabs (yang dikirim hanya teks jawabannya)."],
];

export default function PasangPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-5 pb-20 md:px-8">
      <header className="flex items-center gap-6 py-8 md:py-12">
        <div>
          <p className="eyebrow">Pasang sebagai PWA</p>
          <h1 className="mt-3 font-display text-[clamp(2rem,4.5vw,3.2rem)] leading-tight tracking-[-0.02em] text-ink">
            Pasang Keluh <span className="text-lagoon">di HP</span>
          </h1>
          <p className="mt-3 text-lg leading-relaxed text-ink-soft">Buka dalam satu ketukan saat kamu butuh jeda. Tanpa akun.</p>
        </div>
        <img src="/maskot/mengintip.webp" alt="" width={150} height={150} className="nuvo-float ml-auto hidden h-36 w-36 flex-none sm:block" />
      </header>

      <InstallPanel />

      <ul className="mt-10 grid gap-5 sm:grid-cols-3">
        {POIN.map(([t, d]) => (
          <li key={t} className="border-t-2 border-dusk/40 pt-3">
            <p className="font-display text-lg font-semibold text-ink">{t}</p>
            <p className="mt-1 text-sm leading-relaxed text-ink-soft">{d}</p>
          </li>
        ))}
      </ul>

      <section aria-labelledby="h-suara" className="mt-10">
        <h2 id="h-suara" className="font-display text-xl font-semibold text-ink">
          Suara pembaca
        </h2>
        <p className="mt-1 mb-3 text-sm text-ink-soft">Dipakai kalau suara Nuvo sedang tidak tersedia saat kalian ngobrol.</p>
        <VoicePicker />
      </section>

      <p className="mt-10 text-xs leading-relaxed text-ink-soft">
        Keluh adalah alat refleksi diri, bukan diagnosis medis atau pengganti psikolog. Jika beban terasa terlalu berat,
        hubungi Healing119 di <span className="whitespace-nowrap">119 ext 8</span>.
      </p>
    </main>
  );
}
