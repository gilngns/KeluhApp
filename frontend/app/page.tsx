import Coba from "@/components/landing/Coba";
import ContohCerita from "@/components/landing/ContohCerita";
import HeroLangit from "@/components/landing/HeroLangit";
import InstallTabs from "@/components/landing/InstallTabs";
import Langkah from "@/components/landing/Langkah";
import Napas from "@/components/landing/Napas";

// Desain lama ada di backup/desain-v1/. Halaman ini satu langit: pagi di atas, malam di bawah.

// Pertanyaan yang biasa ditanya anak muda; jawaban privasi mengikuti backend (Groq untuk transkrip, ElevenLabs untuk suara balasan).
const FAQ = [
  ["Harus bikin akun?", "Nggak. Buka, langsung cerita. Keluh nggak minta nama, email, atau nomor HP."],
  ["Orang tua atau temanku bisa baca curhatanku?", "Riwayat curhat cuma tersimpan di browser HP-mu sendiri, nggak di akun mana pun. Tapi siapa pun yang pegang HP-mu dalam keadaan terbuka bisa melihatnya. Hapus satu per satu, atau semuanya lewat Pengaturan → Hapus semua riwayat."],
  ["Suaraku disimpan di mana?", "Rekaman dikirim lewat koneksi terenkripsi ke server Keluh, dianalisis, lalu dibuang. Supaya Nuvo cepat menjawab, potongan rekaman tiap giliran diubah jadi tulisan oleh Groq, yang menurut kebijakannya tidak menyimpan rekaman itu. Teks dan hasilnya di server hilang saat kamu menghapusnya, atau otomatis setelah 30 menit tidak aktif. Riwayat obrolan tersimpan di perangkatmu sendiri dan bisa kamu hapus. Jawaban Nuvo di obrolan suara dibacakan lewat ElevenLabs: hanya teks jawaban itu yang dikirim ke sana. Curhat lewat tulisan tidak dibacakan."],
  ["Berapa lama aku harus cerita?", "Idealnya 30–45 detik, minimal 5 detik, paling lama 60 detik. Cukup buat satu hal yang lagi bikin penuh."],
  ["Nuvo bakal ingat ceritaku?", "Kalau kamu mau. Ringkasan satu kalimat dari cerita terakhirmu disimpan di perangkatmu sendiri, jadi Nuvo bisa nanya kabarnya besok. Bisa dimatikan di Pengaturan."],
  ["Lagi nggak bisa ngomong. Bisa ngetik aja?", "Bisa. Ketik di kolom bawah, lalu kirim. Cocok kalau lagi di kelas, di angkot, atau ada orang di sebelahmu."],
  ["Keluh bisa gantiin psikolog?", "Nggak. Keluh tempat ngeluarin isi kepala dulu, bukan diagnosis atau terapi. Kalau bebannya terasa terlalu berat, ngobrol sama orang yang kamu percaya atau hubungi Healing119 di 119 ext 8 (24 jam)."],
  ["Kalau aku kepikiran nyakitin diri sendiri?", "Kalau ceritamu menyebut itu, Keluh langsung kasih nomor bantuan: 119 ext 8, atau 112 kalau darurat. Hubungi sekarang, jangan ditunda, dan kabari orang yang kamu percaya."],
  ["Bisa dipasang kayak aplikasi?", "Bisa, tanpa Play Store atau App Store. Lihat cara pasangnya di bawah. Setelah dipasang, Keluh tetap bisa dibuka walau lagi offline."],
];

// sumber sama dengan README ("Kenapa Keluh?")
const DATA = [
  ["9 dari 10", "orang dengan depresi di Indonesia belum terjangkau layanan kesehatan. Paling banyak dialami usia 15–24 tahun.", "Kemenkes, SKI 2023"],
  ["±10%", "dari 7 juta anak yang diskrining menunjukkan gejala depresi atau kecemasan.", "Kemenkes, Cek Kesehatan Gratis 2025–2026"],
  ["1.270", "kasus bunuh diri tercatat Januari–November 2025, lebih dari 100 setiap bulan.", "Pusiknas Polri"],
  ["720.000+", "orang di dunia meninggal karena bunuh diri setiap tahun.", "WHO 2025"],
];

// kenapa Keluh dibuat, dipecah per pertanyaan (sumber: docs/LATAR-BELAKANG.md)
const ALASAN = [
  [
    "Kenapa Keluh ada",
    "Jarak antara “aku butuh cerita” dan “ada yang dengerin” masih jauh. Psikolog klinis di puskesmas se-Indonesia cuma sekitar 203 orang, jadi banyak yang akhirnya memendam sendiri sampai numpuk.",
    "Kemenkes, 2026",
  ],
  [
    "Kenapa bisa dibuat sekarang",
    "Pengenal suara, pembaca emosi, dan model bahasa sekarang cukup ringan untuk jalan di server kami sendiri. Ceritamu dibaca tanpa dikirim ke perusahaan AI lain, dan pola pikirnya dicek pakai pendekatan CBT yang sudah lama dipakai psikolog.",
    "",
  ],
  [
    "Buat siapa",
    "Anak muda 15–24 tahun, kelompok dengan angka depresi tertinggi: pelajar, mahasiswa, dan yang baru mulai kerja. Juga siapa pun yang lagi penuh tapi belum siap, atau belum bisa, ke psikolog.",
    "Kemenkes, SKI 2023",
  ],
];

// masalah sehari-hari -> yang dilakukan Keluh (sama dengan tabel "Peran Keluh App" di docs/LATAR-BELAKANG.md)
const SOLUSI = [
  ["Sungkan cerita ke orang", "Cerita ke Nuvo lewat suara atau ketikan. Tanpa akun, tanpa dihakimi."],
  ["Bingung sama perasaan sendiri", "Nada suara dan kata-katamu dibaca, lalu kalimat yang paling berat ditandai."],
  ["Kepikiran dari satu sisi terus", "Kamu dapat satu cara pandang yang lebih seimbang dan satu langkah kecil."],
  ["Pengin belanja impulsif pas stres", "Ada jeda 5–10 menit dulu sebelum checkout."],
  ["Napas mulai memburu", "Latihan napas 4-4-6 bareng Nuvo."],
  ["Lagi di titik bahaya", "Hasil AI disembunyikan, nomor Healing119 langsung tampil paling atas."],
];

const judul2 = "font-display text-[clamp(2.2rem,4.4vw,3.8rem)] leading-[1.04] tracking-[-0.025em]";

export default function Landing() {
  return (
    <main className="langit overflow-x-clip">
      <HeroLangit />
      <ContohCerita />
      <Coba />

      {/* Sore: cara kerja sebagai cerita gulir */}
      <section id="cara-kerja" className="bg-[linear-gradient(180deg,#f1f5fb_0%,#f7eee8_60%,#fde7d3_100%)]">
        <div className="mx-auto w-full max-w-[90rem] px-5 pt-24 md:px-10 md:pt-32">
          <h2 className={`${judul2} reveal max-w-2xl text-ink`}>Dari cerita sampai hilang, kurang dari semenit.</h2>
          <Langkah />
        </div>
      </section>

      {/* Sore menjelang senja: kenapa Keluh ada (sumber sama dengan README) */}
      <section id="kenapa" className="huruf-bricolage bg-[#fde7d3]">
        <div className="mx-auto w-full max-w-[90rem] px-5 py-24 md:px-10 md:py-32">
          <div className="grid gap-6 lg:grid-cols-12 lg:items-end">
            <h2 className={`${judul2} reveal text-ink lg:col-span-7`}>Banyak yang memendam sendirian.</h2>
            <p className="reveal max-w-md text-lg leading-relaxed text-ink-soft lg:col-span-5">
              Keluh hadir di titik paling awal: saat kamu cuma butuh didengar, sebelum bebannya numpuk.
            </p>
          </div>
          <dl className="mt-14 grid gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-4">
            {DATA.map(([angka, isi, sumber]) => (
              <div key={angka} className="reveal border-l border-ink/20 pl-5">
                <dt className="font-display text-[clamp(2.4rem,3.8vw,3.4rem)] leading-none tracking-[-0.03em] text-ink">{angka}</dt>
                <dd className="mt-3 leading-relaxed text-ink-soft">{isi}</dd>
                <dd className="mt-3 text-sm text-lagoon">{sumber}</dd>
              </div>
            ))}
          </dl>
          <p className="reveal mt-14 max-w-2xl text-lg leading-relaxed text-ink">
            Kalau kamu lagi di titik itu, kamu nggak sendirian. Hubungi{" "}
            <a href="https://www.healing119.id/" target="_blank" rel="noopener noreferrer" className="font-semibold text-lagoon underline underline-offset-4">
              Healing119 di <span className="whitespace-nowrap">119 ext 8</span>
            </a>
            , 24 jam.
          </p>

          {/* alasan, kenapa bisa dibuat, dan untuk siapa; lalu masalah -> jawaban Keluh */}
          <div className="mt-24 border-t border-ink/15 pt-16 md:mt-32 md:pt-20">
            <h2 className={`${judul2} reveal max-w-3xl text-ink`}>Kenapa Keluh dibuat, dan buat siapa.</h2>
            <div className="mt-12 grid gap-10 md:grid-cols-3 md:gap-8">
              {ALASAN.map(([judul, isi, sumber], i) => (
                <div key={judul} className="reveal border-l border-ink/20 pl-5">
                  <p className="font-display text-xl text-lagoon">0{i + 1}</p>
                  <h3 className="mt-2 font-display text-[clamp(1.5rem,2.2vw,1.9rem)] leading-tight tracking-[-0.02em] text-ink">{judul}</h3>
                  <p className="mt-3 leading-relaxed text-ink-soft">{isi}</p>
                  {sumber && <p className="mt-3 text-sm text-lagoon">{sumber}</p>}
                </div>
              ))}
            </div>

            <h3 className="reveal mt-20 font-display text-[clamp(1.6rem,2.6vw,2.2rem)] leading-tight tracking-[-0.02em] text-ink">
              Yang dibantu Keluh, satu per satu.
            </h3>
            <dl className="mt-8 divide-y divide-ink/15 border-y border-ink/15">
              {SOLUSI.map(([masalah, jawab]) => (
                <div key={masalah} className="reveal grid gap-1 py-5 md:grid-cols-[1fr_1.5fr] md:gap-8">
                  <dt className="font-display text-lg text-ink">{masalah}</dt>
                  <dd className="leading-relaxed text-ink-soft">{jawab}</dd>
                </div>
              ))}
            </dl>
            <p className="reveal mt-8 max-w-2xl leading-relaxed text-ink-soft">
              Keluh nggak menggantikan psikolog. Tugasnya menemani di titik paling awal, lalu menjembatani ke bantuan profesional kalau bebannya sudah terlalu berat.
            </p>
          </div>
        </div>
      </section>

      {/* Senja: ruang napas */}
      <section id="ruang-napas" className="layar-penuh flex flex-col justify-center bg-[linear-gradient(180deg,#fde7d3_0%,#f0cdd0_38%,#a99bd0_78%,#2f437f_100%)]">
        <div className="mx-auto w-full max-w-[90rem] px-5 pb-28 pt-24 md:px-10">
          <h2 className={`${judul2} reveal mx-auto max-w-2xl text-center text-ink`}>
            Belum siap cerita? <span className="text-dusk">Napas dulu.</span>
          </h2>
          <p className="reveal mx-auto mt-4 max-w-md text-center text-lg text-ink-soft">Tarik 4 detik, tahan 4, hembuskan 6. Tiga putaran cukup buat menurunkan tempo.</p>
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
            <p className="mt-4 max-w-sm leading-relaxed text-white/70">Mau tahu cara modelnya dilatih?</p>
            <a href="/tentang/" className="mt-5 inline-block font-semibold text-sea underline-offset-4 hover:underline">
              Baca tentang model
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
        <div className="mx-auto w-full max-w-[90rem] px-5 py-24 md:px-10 md:py-28">
          <div className="reveal mx-auto max-w-2xl text-center">
            <h2 className={judul2}>Simpan Keluh di layar utama.</h2>
            <p className="mx-auto mt-4 max-w-md text-lg leading-relaxed text-white/70">Tanpa toko aplikasi. Sekali ketuk dari layar HP, langsung ke tombol rekam.</p>
          </div>
          {/* carousel 7 layar (sama dengan README, docs/images/keluh-carousel.svg); dimuat belakangan karena ±1,1 MB */}
          <img
            src="/media/keluh-carousel.svg"
            alt="Tujuh layar Keluh di HP berputar: beranda, coba, ruang napas, ruang curhat, obrolan, pengaturan dengan statistik, dan mode biru tua."
            width={1600}
            height={900}
            loading="lazy"
            decoding="async"
            // HP: diperbesar 165% dan dipotong tepinya (HP terluar memang pudar) supaya HP tengah tetap terbaca
            className="hemat-sembunyi relative left-1/2 mt-4 w-[165%] max-w-none -translate-x-1/2 sm:w-full sm:max-w-6xl"
          />
          {/* HP lemah (kelas hemat): satu layar diam ±50 KB, bukan carousel beranimasi yang berat dilukis terus-menerus */}
          <img
            src="/media/layar-beranda.webp"
            alt="Layar beranda Keluh di HP."
            width={582}
            height={1200}
            loading="lazy"
            decoding="async"
            className="hemat-saja mx-auto mt-8 w-56"
          />
          <div className="reveal mx-auto mt-2 max-w-md rounded-[1.75rem] bg-white p-6 text-ink md:p-7">
            <InstallTabs />
          </div>
        </div>
      </section>
    </main>
  );
}
