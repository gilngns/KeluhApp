import Coba from "@/components/landing/Coba";
import HeroLangit from "@/components/landing/HeroLangit";

// Desain lama ada di backup/desain-v1/. Halaman ini satu langit: pagi di atas, malam di bawah.
const judul2 = "font-display text-[clamp(2.2rem,4.4vw,3.8rem)] leading-[1.04] tracking-[-0.025em]";

export default function Landing() {
  return (
    <main className="langit overflow-x-clip">
      <HeroLangit />
      <Coba />

  );
}
