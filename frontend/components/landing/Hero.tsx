// Hero: satu cerita nyata yang sudah dibaca Keluh. Transkrip besar di kiri, catatan pinggir di kanan
// menjelaskan apa yang dibaca sistem. Satu-satunya gerak: kalimat berat distabilo, lalu catatan muncul berurutan.

const CATATAN = [
  ["#2b7a80", "Nada suaramu tegang: tekanan suara 48 dari 100. Dibaca model emosi yang kami latih sendiri."],
  ["#e8878c", "Katastrofisasi: membayangkan skenario terburuk seolah pasti terjadi. Satu dari 10 pola distorsi kognitif yang Keluh kenali."],
  ["#2d508e", "Beban kata 71. Skor akhir 0,40 × 48 + 0,60 × 71 = 62."],
  ["#e8b04b", "Skor 40 ke atas, jadi Keluh menawarkan jeda 5 atau 10 menit sebelum kamu checkout belanja."],
] as const;

export default function Hero() {
  return (
    <section id="beranda" className="mx-auto w-full max-w-[90rem] px-5 pb-24 pt-32 md:px-10 md:pt-40">
      <div className="grid gap-10 lg:grid-cols-12 lg:items-end">
        <h1 className="font-tebal text-[clamp(3rem,7vw,6.2rem)] font-extrabold leading-[0.92] tracking-[-0.05em] text-ink lg:col-span-7">
          Kepala penuh?
          <br />
          Keluarin aja.
          <br />
          Keluh dengerin.
        </h1>
        <div className="lg:col-span-5 lg:pb-2">
          <p className="max-w-md text-lg leading-relaxed text-ink-soft">
            Ngomong 30–45 detik soal apa aja yang bikin penuh, dari tugas numpuk sampai pikiran jam 2 pagi. Keluh membaca nada suara dan kata-katamu, lalu balikin satu cara lain melihatnya.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-3">
            <a href="/ruang/index.html" className="btn-primary px-7 py-3.5 text-lg">
              Mulai cerita
            </a>
            <a href="#coba" className="font-semibold text-ink underline decoration-ink/30 underline-offset-[6px] transition-colors hover:decoration-ink">
              Coba dulu di sini
            </a>
          </div>
          <p className="mt-6 text-sm text-ink-soft">Tanpa akun. Diproses di server Keluh sendiri, lalu dihapus saat sesi diakhiri.</p>
        </div>
      </div>

      <figure className="mt-20 border-t border-ink/10 pt-10 md:mt-28">
        <figcaption className="text-sm text-ink-soft">Contoh satu cerita 38 detik, setelah dibaca Keluh.</figcaption>
        <div className="mt-6 grid gap-10 lg:grid-cols-12 lg:gap-x-12 lg:gap-y-14">
          <div className="lg:col-span-8">
            <blockquote className="font-tebal text-[clamp(1.6rem,2.9vw,2.6rem)] font-semibold leading-[1.28] tracking-[-0.025em] text-ink">
              “Minggu ini tugas numpuk, tidur cuma empat jam. Tadi presentasiku berantakan.{" "}
              <mark className="tandai text-ink">Kayaknya aku pasti gagal semua semester ini.</mark> Capek banget.”
            </blockquote>
          </div>

          <ol className="grid content-start gap-6 lg:col-span-4 lg:row-span-2">
            {CATATAN.map(([warna, isi], i) => (
              <li key={isi} className="catatan border-l-[3px] pl-4 text-[0.98rem] leading-relaxed text-ink" style={{ borderColor: warna, ["--i" as string]: i }}>
                {isi}
              </li>
            ))}
          </ol>

          <div className="catatan lg:col-span-8" style={{ ["--i" as string]: 4 }}>
            <p className="text-ink-soft">Keluh balikin:</p>
            <p className="mt-2 font-tebal text-[clamp(1.5rem,2.4vw,2.1rem)] font-bold leading-tight tracking-[-0.02em] text-lagoon">
              Satu presentasi meleset, bukan satu semester.
            </p>
            <p className="mt-3 max-w-xl text-lg leading-relaxed text-ink-soft">
              Langkah kecil: malam ini tidur dulu, besok tanya dosen bagian mana yang perlu diperbaiki.
            </p>
          </div>
        </div>
      </figure>
    </section>
  );
}
