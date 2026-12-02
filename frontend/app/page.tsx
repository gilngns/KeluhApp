import Coba from "@/components/landing/Coba";
import HeroLangit from "@/components/landing/HeroLangit";
import Langkah from "@/components/landing/Langkah";
import Napas from "@/components/landing/Napas";

// Desain lama ada di backup/desain-v1/. Halaman ini satu langit: pagi di atas, malam di bawah.
const judul2 = "font-display text-[clamp(2.2rem,4.4vw,3.8rem)] leading-[1.04] tracking-[-0.025em]";

export default function Landing() {
  return (
    <main className="langit overflow-x-clip">
      <HeroLangit />
      <Coba />

      {/* Sore: cara kerja sebagai cerita gulir */}
      <section id="cara-kerja" className="bg-[linear-gradient(180deg,#f1f5fb_0%,#f7eee8_60%,#fde7d3_100%)]">
        <div className="mx-auto w-full max-w-[90rem] px-5 pt-24 md:px-10 md:pt-32">
          <h2 className={`${judul2} reveal max-w-2xl text-ink`}>Empat langkah pelan, kurang dari semenit.</h2>
          <Langkah />
        </div>
      </section>

      {/* Senja: ruang napas */}
      <section id="ruang-napas" className="layar-penuh flex flex-col justify-center bg-[linear-gradient(180deg,#fde7d3_0%,#f0cdd0_38%,#a99bd0_78%,#2f437f_100%)]">
        <div className="mx-auto w-full max-w-[90rem] px-5 pb-28 pt-24 md:px-10">
          <h2 className={`${judul2} reveal mx-auto max-w-2xl text-center text-ink`}>
            Belum siap cerita? <span className="text-dusk">Napas dulu</span> bareng Awan.
          </h2>
          <div className="mt-8">
            <Napas />
          </div>
        </div>
      </section>

  );
}
