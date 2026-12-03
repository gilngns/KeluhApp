import Coba from "@/components/landing/Coba";
import Hero from "@/components/landing/Hero";
import InstallTabs from "@/components/landing/InstallTabs";
import Napas from "@/components/landing/Napas";

// Desain lama ada di backup/desain-v1/ dan backup/desain-v2/ (langit pagi→malam).
// Landing ini sengaja tanpa kartu: informasi disusun lewat tipografi, garis, dan kolom.

const LANGKAH = [
  ["Cerita", "Tekan rekam, ngomong 30–45 detik. Nggak perlu rapi atau runtut. Lagi nggak bisa ngomong? Ketik aja."],
  ["Keluh membaca", "Nada suaramu dibaca model emosi yang kami latih sendiri. Kata-katamu ditranskrip, lalu dicek dengan 10 pola distorsi kognitif dari CBT."],
  ["Keluh membalas", "Kalimat yang berat ditandai di transkrip. Kamu dapat satu cara pandang yang lebih seimbang dan satu langkah kecil, bisa dibaca atau didengarkan."],
  ["Akhiri sesi", "Rekaman, transkrip, dan hasilnya dihapus dari server. Yang tersisa cuma waktu dan skor, di browser-mu sendiri."],
];

// sumber sama dengan README ("Kenapa Keluh?")
const DATA = [
  ["9 dari 10", "orang dengan depresi di Indonesia belum terjangkau layanan kesehatan. Paling banyak dialami usia 15–24 tahun.", "Kemenkes, SKI 2023"],
  ["±10%", "dari 7 juta anak yang diskrining menunjukkan gejala depresi atau kecemasan.", "Kemenkes, Cek Kesehatan Gratis 2025–2026"],
  ["1.270", "kasus bunuh diri tercatat Januari–November 2025, lebih dari 100 setiap bulan.", "Pusiknas Polri"],
  ["720.000+", "orang di dunia meninggal karena bunuh diri setiap tahun.", "WHO 2025"],
];

const FAQ = [
  ["Apa Keluh pengganti psikolog?", "Bukan. Keluh alat refleksi diri, bukan diagnosis. Kalau beban terasa terlalu berat, hubungi Healing119 di 119 ext 8 (24 jam)."],
  ["Suaraku disimpan di mana?", "Rekaman dikirim lewat koneksi terenkripsi ke server Keluh, dianalisis, lalu dibuang. Transkrip dan hasilnya hilang saat kamu mengakhiri sesi, atau otomatis setelah sesi lama tidak aktif."],
  ["Harus bikin akun?", "Nggak. Buka, tekan rekam, cerita. Keluh nggak minta nama, email, atau nomor HP."],
  ["Berapa lama aku harus cerita?", "Idealnya 30–45 detik, minimal 5 detik, paling lama 60 detik. Cukup buat satu hal yang lagi bikin penuh."],
  ["Kenapa kadang muncul tawaran jeda?", "Kalau skor stresmu 40 ke atas, Keluh menawarkan jeda 5 atau 10 menit sebelum kamu memutuskan sesuatu, misalnya checkout belanja. Boleh dilewati."],
  ["Bisa dipakai tanpa internet?", "Tampilan aplikasi bisa terbuka offline kalau sudah dipasang. Analisis ceritanya tetap butuh internet karena berjalan di server Keluh."],
];

const judul2 = "font-tebal text-[clamp(2.2rem,4.2vw,3.6rem)] font-bold leading-[1.02] tracking-[-0.035em] text-ink";
const wadah = "mx-auto w-full max-w-[90rem] px-5 md:px-10";

export default function Landing() {
  return (
    <main className="langit overflow-x-clip bg-mist">
      <Hero />

      <section id="cara-kerja" className={`${wadah} py-24 md:py-32`}>
        <h2 className={`${judul2} max-w-2xl`}>Dari cerita sampai hilang, kurang dari semenit.</h2>
        <ol className="mt-14 grid gap-10 sm:grid-cols-2 lg:grid-cols-4 lg:gap-8">
          {LANGKAH.map(([judul, isi], i) => (
            <li key={judul} className="border-t-2 border-ink pt-5">
              <p className="font-tebal text-sm font-bold text-ink-soft">{i + 1}</p>
              <h3 className="mt-3 font-tebal text-2xl font-bold tracking-[-0.02em] text-ink">{judul}</h3>
              <p className="mt-3 leading-relaxed text-ink-soft">{isi}</p>
            </li>
          ))}
        </ol>
      </section>

      <Coba />

      <section id="kenapa" className={`${wadah} py-24 md:py-32`}>
        <div className="grid gap-6 lg:grid-cols-12 lg:items-end">
          <h2 className={`${judul2} lg:col-span-7`}>Banyak yang memendam sendirian.</h2>
          <p className="max-w-md text-lg leading-relaxed text-ink-soft lg:col-span-5">
            Keluh hadir di titik paling awal: saat kamu cuma butuh didengar, sebelum bebannya numpuk.
          </p>
        </div>
        <dl className="mt-14 grid gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-4">
          {DATA.map(([angka, isi, sumber]) => (
            <div key={angka} className="border-l border-ink/15 pl-5">
              <dt className="font-tebal text-[clamp(2.4rem,3.6vw,3.2rem)] font-extrabold leading-none tracking-[-0.045em] text-ink">{angka}</dt>
              <dd className="mt-3 leading-relaxed text-ink-soft">{isi}</dd>
              <dd className="mt-3 text-sm text-lagoon">{sumber}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-14 max-w-2xl text-lg leading-relaxed text-ink">
          Kalau kamu lagi di titik itu, kamu nggak sendirian. Hubungi{" "}
          <a href="https://www.healing119.id/" target="_blank" rel="noopener noreferrer" className="font-semibold text-lagoon underline underline-offset-4">
            Healing119 di 119 ext 8
          </a>
          , 24 jam.
        </p>
      </section>

      <section id="ruang-napas" className="bg-[#d6e5f7] py-20 md:py-28">
        <div className={wadah}>
          <h2 className={`${judul2} mx-auto max-w-3xl text-balance text-center`}>Belum siap cerita? Napas dulu.</h2>
          <p className="mx-auto mt-4 max-w-md text-center text-lg text-ink-soft">Tarik 4 detik, tahan 4, hembuskan 6. Tiga putaran cukup buat menurunkan tempo.</p>
          <div className="mt-8">
            <Napas />
          </div>
        </div>
      </section>

      <section id="faq" className={`${wadah} grid gap-12 py-24 md:grid-cols-[1fr_1.6fr] md:gap-16 md:py-32`}>
        <div className="md:sticky md:top-28 md:self-start">
          <h2 className={judul2}>Yang sering ditanyain.</h2>
          <p className="mt-4 max-w-sm leading-relaxed text-ink-soft">
            Mau tahu cara modelnya dilatih?{" "}
            <a href="/tentang/" className="font-semibold text-lagoon underline underline-offset-4">
              Baca tentang model
            </a>
            .
          </p>
        </div>
        <div className="divide-y divide-ink/10 border-y border-ink/10">
          {FAQ.map(([q, a]) => (
            <details key={q} name="faq" className="faq group">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-6 py-6 font-tebal text-xl font-semibold tracking-[-0.01em] text-ink focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-lagoon/30">
                {q}
                <span className="flex h-8 w-8 flex-none items-center justify-center text-2xl font-normal text-lagoon transition-transform duration-300 group-open:rotate-45" aria-hidden="true">
                  +
                </span>
              </summary>
              <p className="faq-a pb-6 pr-10 text-[1.05rem] leading-relaxed text-ink-soft">{a}</p>
            </details>
          ))}
        </div>
      </section>

      {/* pasang di HP: malam berbintang, menyambung ke footer */}
      <section id="pasang" className="bintang relative isolate bg-[linear-gradient(180deg,#1a2e66_0%,#0b2149_100%)] text-white">
        <div className={`${wadah} grid items-center gap-12 py-24 md:grid-cols-2 md:py-32`}>
          <div>
            <h2 className="font-tebal text-[clamp(2.2rem,4.2vw,3.6rem)] font-bold leading-[1.02] tracking-[-0.035em]">Simpan Keluh di layar utama.</h2>
            <p className="mt-4 max-w-md text-lg leading-relaxed text-white/70">Tanpa toko aplikasi. Sekali ketuk dari layar HP, langsung ke tombol rekam.</p>
          </div>
          <div className="max-w-md rounded-[1.75rem] bg-white p-6 text-ink md:justify-self-end md:p-7">
            <InstallTabs />
          </div>
        </div>
      </section>
    </main>
  );
}
