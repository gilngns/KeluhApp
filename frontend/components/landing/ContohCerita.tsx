import HpTiga from "./HpTiga";

// Satu contoh cerita (remaja sampai 25 tahun, tidak harus anak sekolah) dan balasan Keluh, di sebelah dua HP
// ruang curhat (tampilan awal + obrolan). Kalimat berat distabilo saat digulir (.tandai).

export default function ContohCerita() {
  return (
    <section id="contoh" className="huruf-bricolage bg-[linear-gradient(180deg,#f4f8fc_0%,#fbfcfd_100%)]">
      <div className="mx-auto grid w-full max-w-[90rem] items-center gap-14 px-5 py-24 md:px-10 md:py-32 lg:grid-cols-[minmax(0,34rem)_27rem] lg:justify-center lg:gap-20">
        <figure>
          <figcaption className="reveal font-display text-[clamp(1.25rem,1.9vw,1.6rem)] leading-tight text-ink-soft">Contoh satu cerita 38 detik, setelah dibaca Keluh.</figcaption>
          <blockquote className="mt-6 font-display text-[clamp(1.35rem,2.1vw,1.85rem)] leading-[1.4] tracking-[-0.01em] text-ink">
            “Akhir-akhir ini tidur cuma empat jam. Buka story, semua temanku kayaknya udah pada jalan.{" "}
            <mark className="tandai text-ink">Kayaknya cuma aku yang nggak pernah berhasil apa-apa.</mark> Capek banget.”
          </blockquote>
          <div className="reveal mt-8">
            <p className="text-sm text-ink-soft">Keluh balikin:</p>
            <p className="mt-1.5 font-display text-[clamp(1.2rem,1.7vw,1.5rem)] leading-snug text-lagoon">Story itu potongan terbaik orang lain, bukan ukuran hidupmu.</p>
            <p className="mt-2 max-w-xl leading-relaxed text-ink-soft">
              Langkah kecil: malam ini taruh HP lebih awal, lalu tulis satu hal kecil yang berhasil kamu lakuin minggu ini.
            </p>
          </div>
        </figure>

        <div className="mx-auto w-full max-w-[17.5rem] sm:max-w-[24rem] lg:max-w-none">
          <HpTiga />
        </div>
      </div>
    </section>
  );
}
