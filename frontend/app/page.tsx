import Coba from "@/components/landing/Coba";
import CtaLengket from "@/components/landing/CtaLengket";
import Cuaca from "@/components/landing/Cuaca";
import HeroAurora from "@/components/landing/HeroAurora";
import InstallTabs from "@/components/landing/InstallTabs";
import JamDua from "@/components/landing/JamDua";
import Langkah from "@/components/landing/Langkah";
import Napas from "@/components/landing/Napas";

// Desain lama ada di backup/desain-v1/ dan backup/desain-v2/ (langit pagi→malam).

const FAQ = [
  ["Apa Keluh pengganti psikolog?", "Bukan. Keluh alat refleksi diri, bukan diagnosis. Kalau beban terasa terlalu berat, hubungi Healing119 di 119 ext 8 (24 jam)."],
  ["Suaraku disimpan di mana?", "Rekaman dikirim lewat koneksi terenkripsi ke server Keluh, dianalisis, lalu dibuang. Transkrip dan hasilnya hilang saat kamu mengakhiri sesi, atau otomatis setelah sesi lama tidak aktif."],
  ["Harus bikin akun?", "Nggak. Buka, tekan rekam, cerita. Keluh nggak minta nama, email, atau nomor HP."],
  ["Berapa lama aku harus cerita?", "Idealnya 30–45 detik, minimal 5 detik, paling lama 60 detik. Cukup buat satu hal yang lagi bikin penuh."],
  ["Kenapa kadang muncul tombol jeda?", "Kalau skor stresmu tinggi, Keluh menawarkan jeda 5–10 menit sebelum kamu memutuskan sesuatu, misalnya checkout belanja. Boleh diabaikan."],
  ["Bisa dipakai tanpa internet?", "Tampilan aplikasi bisa terbuka offline kalau sudah dipasang. Analisis ceritanya tetap butuh internet karena berjalan di server Keluh."],
];

// sumber sama dengan README ("Kenapa Keluh?")
const DATA = [
  ["9 dari 10", "orang dengan depresi di Indonesia belum terjangkau layanan kesehatan. Paling banyak dialami usia 15–24 tahun.", "Kemenkes, SKI 2023"],
  ["±10%", "dari 7 juta anak yang diskrining menunjukkan gejala depresi atau kecemasan.", "Kemenkes, Cek Kesehatan Gratis 2025–2026"],
  ["1.270", "kasus bunuh diri tercatat Januari–November 2025, lebih dari 100 setiap bulan.", "Pusiknas Polri"],
  ["720.000+", "orang di dunia meninggal karena bunuh diri setiap tahun.", "WHO 2025"],
];

// contoh angka; rumusnya sama dengan backend (scoring.final_score)
const SUARA = 48, KATA = 71, AKHIR = Math.round(0.4 * SUARA + 0.6 * KATA);
const HASIL = [
  ["#e8878c", "Pola pikir", "“Aku pasti gagal” ditandai langsung di transkripmu. Keluh mengenali 10 pola distorsi kognitif dari CBT."],
  ["#3fb8aa", "Cara pandang baru", "Satu kalimat yang lebih seimbang, plus satu langkah kecil yang bisa kamu lakuin sekarang juga."],
  ["#e8b04b", "Rem belanja", "Skor 40 ke atas? Keluh nawarin jeda 5 atau 10 menit sebelum checkout. Boleh dilewati."],
];

const judul2 = "font-tebal text-[clamp(2.3rem,4.6vw,4rem)] font-bold leading-[1.02] tracking-[-0.035em]";

export default function Landing() {
  return (
    <main className="langit overflow-x-clip bg-[#f6f8fc]">
      <HeroAurora />
      <JamDua />
      <Coba />
      <Cuaca />

      <section id="cara-kerja" className="bg-[linear-gradient(180deg,#f6f8fc_0%,#eaf3fb_100%)]">
        <div className="mx-auto w-full max-w-[90rem] px-5 pt-24 md:px-10 md:pt-32">
          <p className="label-titik">Cara kerja</p>
          <h2 className={`${judul2} reveal mt-5 max-w-2xl text-ink`}>
            Empat langkah. <span className="text-ink/50">Kurang dari semenit.</span>
          </h2>
          <Langkah />
        </div>
      </section>

      {/* dua sinyal: suara vs kata */}
      <section id="sinyal" className="bg-[#eaf3fb] py-24 md:py-32">
        <div className="mx-auto w-full max-w-[90rem] px-5 md:px-10">
          <div className="reveal mx-auto max-w-3xl text-center">
            <p className="label-titik" style={{ ["--titik" as string]: "#e8b04b" }}>Cara Keluh membaca</p>
            <h2 className={`${judul2} mt-5 text-ink`}>
              Nada suara dan kata-katamu <span className="kilau">bisa beda cerita.</span>
            </h2>
            <p className="mx-auto mt-5 max-w-xl text-lg leading-relaxed text-ink-soft">
              Kadang kata-katanya santai, tapi suaranya tegang. Keluh membaca dua-duanya: ketegangan nada dari model yang dilatih sendiri, dan beban kata-kata dari transkrip.
            </p>
          </div>

          <div className="mx-auto mt-12 max-w-5xl rounded-[2.25rem] border border-white bg-white p-6 shadow-[0_40px_80px_-50px_rgba(11,33,73,0.7)] sm:p-9">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.12em] text-ink-soft">Contoh hasil satu cerita</p>
                <p className="mt-1 font-tebal text-2xl font-bold tracking-[-0.02em] text-ink">Suaranya lebih tenang dari kata-katanya.</p>
              </div>
              <p className="rounded-full bg-mist px-4 py-2 text-sm text-ink-soft">
                Skor akhir <b className="text-ink">0,40 × suara + 0,60 × kata</b>
              </p>
            </div>

            <div className="mt-8 grid gap-5">
              {[
                ["Tekanan suara", SUARA, "#2b7a80"],
                ["Beban kata", KATA, "#2d508e"],
                ["Skor stres akhir", AKHIR, "#e8b04b"],
              ].map(([nama, nilai, warna]) => (
                <div key={nama as string} className="grid grid-cols-[7.5rem_1fr_2.5rem] items-center gap-4 sm:grid-cols-[10rem_1fr_3rem]">
                  <span className="text-sm font-semibold text-ink">{nama}</span>
                  <span className="h-3.5 overflow-hidden rounded-full bg-ink/[0.06]">
                    <span className="block h-full rounded-full" style={{ width: `${nilai}%`, background: warna as string }} />
                  </span>
                  <span className="text-right font-tebal text-xl font-bold text-ink">{nilai}</span>
                </div>
              ))}
            </div>

            <div className="mt-9 grid gap-3 border-t border-line/70 pt-6 md:grid-cols-3">
              {HASIL.map(([warna, judul, isi]) => (
                <div key={judul} className="rounded-2xl bg-mist/70 p-4">
                  <p className="label-titik !text-[0.68rem]" style={{ ["--titik" as string]: warna }}>{judul}</p>
                  <p className="mt-2 text-[0.95rem] leading-relaxed text-ink">{isi}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* kenapa Keluh ada */}
      <section id="kenapa" className="bg-[linear-gradient(180deg,#eaf3fb_0%,#f6f8fc_100%)] py-24 md:py-32">
        <div className="mx-auto w-full max-w-[90rem] px-5 md:px-10">
          <div className="reveal grid gap-6 md:grid-cols-[1fr_1fr] md:items-end">
            <div>
              <p className="label-titik" style={{ ["--titik" as string]: "#6c9bcf" }}>Kenapa Keluh ada</p>
              <h2 className={`${judul2} mt-5 text-ink`}>
                Banyak yang <span className="sapuan">mendem sendirian.</span>
              </h2>
            </div>
            <p className="max-w-md text-lg leading-relaxed text-ink-soft md:justify-self-end">
              Keluh hadir di titik paling awal: saat kamu cuma butuh didengar, sebelum bebannya numpuk.
            </p>
          </div>
          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {DATA.map(([angka, isi, sumber]) => (
              <div key={angka} className="reveal flex flex-col rounded-[1.75rem] border border-white bg-white p-6 shadow-[0_20px_40px_-34px_rgba(11,33,73,0.7)]">
                <p className="font-tebal text-[2.6rem] font-extrabold leading-none tracking-[-0.04em] text-ink">{angka}</p>
                <p className="mt-3 flex-1 leading-relaxed text-ink-soft">{isi}</p>
                <p className="mt-4 text-xs font-semibold text-lagoon">{sumber}</p>
              </div>
            ))}
          </div>
          <p className="mt-6 rounded-2xl bg-white/70 px-5 py-4 text-ink">
            Kalau kamu lagi di titik itu, kamu nggak sendirian. Hubungi{" "}
            <a href="https://www.healing119.id/" target="_blank" rel="noopener noreferrer" className="font-semibold text-lagoon underline underline-offset-4">
              Healing119 di 119 ext 8
            </a>{" "}
            (24 jam).
          </p>
        </div>
      </section>

      {/* ruang napas: kartu pastel supaya cincin putih kelihatan */}
      <section id="ruang-napas" className="bg-[#f6f8fc] px-3 py-16 md:px-6 md:py-24">
        <div className="mx-auto w-full max-w-[90rem] rounded-[2.5rem] bg-[linear-gradient(160deg,#c9e0f8_0%,#d9d2f5_55%,#fbd3c9_100%)] px-5 py-16 md:px-10 md:py-20">
          <div className="reveal mx-auto max-w-2xl text-center">
            <p className="label-titik" style={{ ["--titik" as string]: "#2d508e" }}>Ruang napas</p>
            <h2 className={`${judul2} mt-5 text-ink`}>
              Belum siap cerita? <span className="text-dusk">Napas dulu</span> bareng Nuvo.
            </h2>
          </div>
          <div className="mt-8">
            <Napas />
          </div>
        </div>
      </section>

      <section id="faq" className="bg-[#f6f8fc] py-24 md:py-32">
        <div className="mx-auto grid w-full max-w-[90rem] gap-12 px-5 md:grid-cols-[1fr_1.6fr] md:gap-16 md:px-10">
          <div className="reveal md:sticky md:top-28 md:self-start">
            <p className="label-titik">FAQ</p>
            <h2 className={`${judul2} mt-5 text-ink`}>Yang sering ditanyain.</h2>
            <p className="mt-4 max-w-sm leading-relaxed text-ink-soft">Masih ragu? Lihat juga cara modelnya bekerja.</p>
            <a href="/tentang/" className="mt-5 inline-block font-semibold text-lagoon underline-offset-4 hover:underline">
              Tentang model
            </a>
            <img src="/maskot/mengintip.webp" alt="" width={180} height={180} className="nuvo-float mt-8 hidden h-44 w-44 md:block" loading="lazy" />
          </div>
          <div className="grid gap-3">
            {FAQ.map(([q, a]) => (
              <details key={q} name="faq" className="faq group rounded-[1.5rem] border border-white bg-white px-5 shadow-[0_14px_30px_-28px_rgba(11,33,73,0.7)] md:px-7">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-6 py-5 font-tebal text-lg font-semibold tracking-[-0.01em] text-ink focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-lagoon/30 md:text-xl">
                  {q}
                  <span className="flex h-9 w-9 flex-none items-center justify-center rounded-full bg-mist text-lg text-lagoon transition-transform duration-300 group-open:rotate-45" aria-hidden="true">
                    +
                  </span>
                </summary>
                <p className="faq-a pb-6 pr-10 text-[1.05rem] leading-relaxed text-ink-soft">{a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      {/* pasang di HP: malam berbintang, menyambung ke footer */}
      <section id="pasang" className="bintang relative isolate bg-[linear-gradient(180deg,#1a2e66_0%,#0b2149_100%)] text-white">
        <span aria-hidden="true" className="bulan absolute right-[8%] top-[14%] -z-10 hidden h-28 w-28 rounded-full md:block" />
        <div className="mx-auto grid w-full max-w-[90rem] items-center gap-12 px-5 py-24 md:grid-cols-[1fr_1fr] md:px-10 md:py-32">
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

      <CtaLengket />
    </main>
  );
}
