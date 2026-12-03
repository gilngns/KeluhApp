// "Jam 2 pagi": momen yang jadi alasan Keluh dibuat. Tanpa JS: gelembung muncul lewat .bubble-in saat digulir.

const IKON = {
  bulan: <path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z" />,
  kabut: <path d="M4 10h11a3 3 0 1 0-3-3M3 14h15a3 3 0 1 1-3 3M6 18h5" />,
  keranjang: <path d="M5 8h14l-1.5 10.5a2 2 0 0 1-2 1.5h-7a2 2 0 0 1-2-1.5L5 8Zm4 0V6a3 3 0 0 1 6 0v2" />,
};

const RASA = [
  { ikon: "bulan", warna: "#e8878c", judul: "Udah jam 2 pagi, otak masih rame.", isi: "Pikiran muter terus kayak feed yang nggak bisa ditutup." },
  { ikon: "kabut", warna: "#6c9bcf", judul: "Ada rasa, tapi nggak ada namanya.", isi: "Capek? Sedih? Kesel? Kayaknya semuanya sekaligus." },
  { ikon: "keranjang", warna: "#e8b04b", judul: "Checkout dulu, mikir belakangan.", isi: "Belanja buat nenangin diri. Keluh kasih jeda sebelum kamu nyesel." },
] as const;

const PIKIRAN = [
  ["“Tadi aku ngomong aneh nggak sih di kelas?”", "mr-auto"],
  ["“Kenapa rasanya kosong, padahal nggak ada apa-apa?”", "ml-auto"],
  ["“Scroll sekali lagi, abis itu tidur…”", "mr-auto"],
] as const;

export default function JamDua() {
  return (
    <section className="bg-[#f6f8fc] py-24 md:py-32">
      <div className="mx-auto grid w-full max-w-[90rem] items-center gap-14 px-5 md:px-10 lg:grid-cols-2">
        <div className="reveal">
          <p className="label-titik" style={{ ["--titik" as string]: "#e8878c" }}>Buat momen yang susah dikata-katain</p>
          <h2 className="mt-5 font-tebal text-[clamp(2.3rem,4.6vw,4rem)] font-bold leading-[1.02] tracking-[-0.035em] text-ink">
            Buat rasa yang <span className="text-lagoon">nggak bisa</span> dijelasin. Buat malam yang <span className="text-lagoon">nggak kelar-kelar.</span>
          </h2>
          <p className="mt-5 max-w-lg text-lg leading-relaxed text-ink-soft">
            Kebanyakan aplikasi jurnal nyuruh kamu nulis panjang. Keluh cukup dengerin kamu ngomong setengah menit, lalu balikin ceritamu dengan kata-kata yang lebih tenang.
          </p>
          <ul className="mt-8 grid max-w-lg gap-3">
            {RASA.map((r) => (
              <li key={r.judul} className="flex items-start gap-4 rounded-2xl border border-line/70 bg-white px-4 py-3.5 shadow-[0_10px_24px_-22px_rgba(11,33,73,0.6)]">
                <span className="grid h-10 w-10 flex-none place-items-center rounded-xl text-white" style={{ background: r.warna }}>
                  <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    {IKON[r.ikon]}
                  </svg>
                </span>
                <span>
                  <span className="block font-semibold text-ink">{r.judul}</span>
                  <span className="block text-sm text-ink-soft">{r.isi}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>

        {/* layar kunci tengah malam */}
        <div className="bintang relative isolate mx-auto w-full max-w-[34rem] overflow-hidden rounded-[2.25rem] bg-[linear-gradient(180deg,#1a2350_0%,#2b2f6b_55%,#4a3d86_100%)] px-6 pb-7 pt-10 text-white shadow-[0_40px_80px_-40px_rgba(26,35,80,0.9)] sm:px-8">
          <span aria-hidden="true" className="bulan absolute right-5 top-5 -z-10 h-10 w-10 rounded-full sm:right-8 sm:top-8 sm:h-16 sm:w-16" />
          <p className="text-center font-tebal text-[3.6rem] font-semibold sm:text-[4.5rem] leading-none tracking-[-0.04em] text-white/90">02.14</p>
          <p className="mt-2 text-center text-xs font-semibold uppercase tracking-[0.2em] text-white/55">selasa · masih melek</p>

          <div className="mt-10 flex flex-col gap-3">
            {PIKIRAN.map(([t, posisi], i) => (
              <p key={t} className={`bubble-in ${i ? "bubble-late" : ""} ${posisi} max-w-[80%] rounded-2xl border border-white/15 bg-white/10 px-4 py-3 text-sm backdrop-blur-sm`}>
                {t}
              </p>
            ))}
          </div>

          <div className="bubble-in bubble-late mt-5 flex items-end gap-3">
            <img src="/maskot/memeluk.webp" alt="" width={72} height={72} className="h-16 w-16 flex-none" loading="lazy" />
            <div className="rounded-2xl bg-white/90 px-4 py-3 text-ink">
              <p className="label-titik !text-[0.66rem]" style={{ ["--titik" as string]: "#3fb8aa" }}>Nuvo nangkep</p>
              <p className="mt-1 font-semibold leading-snug">Kamu bukan nggak bisa tidur. Harimu aja belum sempat selesai.</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
