import Coba from "@/components/landing/Coba";
import HeroLangit from "@/components/landing/HeroLangit";
import InstallTabs from "@/components/landing/InstallTabs";
import Langkah from "@/components/landing/Langkah";
import Napas from "@/components/landing/Napas";

// Halaman ini satu langit: pagi di atas, malam di bawah.

const FAQ = [
  ["Apa Keluh pengganti psikolog?", "Bukan. Keluh alat refleksi diri, bukan diagnosis. Kalau beban terasa terlalu berat, hubungi Healing119 di 119 ext 8 (24 jam)."],
  ["Suaraku disimpan di mana?", "Rekaman dikirim lewat koneksi terenkripsi ke server Keluh, dianalisis, lalu dibuang. Supaya Nuvo cepat menjawab, potongan rekaman tiap giliran diubah jadi tulisan oleh Groq, yang menurut kebijakannya tidak menyimpan rekaman itu. Teks dan hasilnya di server hilang saat kamu menghapusnya, atau otomatis setelah 30 menit tidak aktif. Riwayat obrolan tersimpan di perangkatmu sendiri dan bisa kamu hapus. Jawaban Nuvo di obrolan suara dibacakan lewat ElevenLabs: hanya teks jawaban itu yang dikirim ke sana. Curhat lewat tulisan tidak dibacakan."],
  ["Harus bikin akun?", "Nggak. Buka, tekan rekam, cerita. Keluh nggak minta nama, email, atau nomor HP."],
  ["Berapa lama aku harus cerita?", "Idealnya 30–45 detik, minimal 5 detik, paling lama 60 detik. Cukup buat satu hal yang lagi bikin penuh."],
  ["Nuvo bakal ingat ceritaku?", "Kalau kamu mau. Ringkasan satu kalimat dari cerita terakhirmu disimpan di perangkatmu sendiri, jadi Nuvo bisa nanya kabarnya besok. Bisa dimatikan di Pengaturan."],
  ["Bisa dipakai tanpa internet?", "Tampilan aplikasi bisa terbuka offline kalau sudah dipasang. Analisis ceritanya tetap butuh internet karena berjalan di server Keluh."],
];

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
            Belum siap cerita? <span className="text-dusk">Napas dulu</span> bareng Nuvo.
          </h2>
          <div className="mt-8">
            <Napas />
          </div>
        </div>
      </section>

      {/* Malam: FAQ */}
      <section id="faq" className="layar-penuh bg-[linear-gradient(180deg,#2f437f_0%,#1a2e66_100%)] text-white">
        <div className="mx-auto grid w-full max-w-[90rem] content-center gap-12 px-5 py-24 md:grid-cols-[1fr_1.6fr] md:gap-16 md:px-10 md:py-32">
          <div className="reveal md:sticky md:top-28 md:self-start">
            <h2 className={judul2}>Yang sering ditanyain.</h2>
            <p className="mt-4 max-w-sm leading-relaxed text-white/70">Masih ragu? Lihat juga cara modelnya bekerja.</p>
            <a href="/tentang/" className="mt-5 inline-block font-semibold text-sea underline-offset-4 hover:underline">
              Tentang model
            </a>
            <img src="/maskot/mengantuk.webp" alt="" width={180} height={180} className="nuvo-float mt-8 hidden h-44 w-44 md:block" loading="lazy" />
          </div>
          <div className="divide-y divide-white/15 border-y border-white/15">
            {FAQ.map(([q, a]) => (
              <details key={q} name="faq" className="faq group">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-6 py-6 font-display text-xl text-white focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-sea/40 md:text-2xl">
                  {q}
                  <span className="flex h-9 w-9 flex-none items-center justify-center rounded-full border border-white/25 text-lg text-sea transition-transform duration-300 group-open:rotate-45" aria-hidden="true">
                    +
                  </span>
                </summary>
                <p className="faq-a pb-6 pr-12 text-lg leading-relaxed text-white/75">{a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      {/* Larut: pasang di HP, langit berbintang */}
      <section id="pasang" className="bintang layar-penuh relative isolate flex flex-col justify-center bg-[linear-gradient(180deg,#1a2e66_0%,#0b2149_100%)] text-white">
        <span aria-hidden="true" className="bulan absolute right-[8%] top-[14%] -z-10 hidden h-28 w-28 rounded-full md:block" />
        <div className="mx-auto grid w-full max-w-[90rem] items-center gap-12 px-5 py-24 md:grid-cols-[1fr_1fr] md:px-10">
          <div className="reveal">
            <h2 className={judul2}>Simpan Keluh di layar utama.</h2>
            <p className="mt-4 max-w-md text-lg leading-relaxed text-white/70">Tanpa toko aplikasi. Sekali ketuk dari layar HP, langsung ke tombol rekam.</p>
            <div className="mt-8 max-w-md rounded-[1.75rem] bg-white p-6 text-ink md:p-7">
              <InstallTabs />
            </div>
          </div>
          <div className="reveal flex justify-center">
            <img src="/maskot/berselimut.webp" alt="" width={360} height={360} className="nuvo-float h-60 w-60 lg:h-80 lg:w-80" loading="lazy" />
          </div>
        </div>
      </section>
    </main>
  );
}
