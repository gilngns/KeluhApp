"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import MedanSuara, { PALET, type Mood } from "./MedanSuara";

// Tiap suasana hati: ekspresi Nuvo saat menebak, ekspresi saat membalas, dan balasannya.
const MOOD: Record<Mood, { nuvo: string; balasNuvo: string; balas: string }> = {
  netral: { nuvo: "mendengarkan", balasNuvo: "mendengarkan", balas: "Aku dengerin. Mau lanjut cerita lebih panjang?" },
  capek: { nuvo: "mengantuk", balasNuvo: "menyemangati", balas: "Kamu udah jalan jauh banget hari ini. Boleh kok berhenti sebentar." },
  cemas: { nuvo: "kewalahan", balasNuvo: "memeluk", balas: "Pikiranmu lagi lari ke banyak arah. Tarik napas, nanti kita urai satu-satu." },
  kesel: { nuvo: "terkejut", balasNuvo: "mendengarkan", balas: "Wajar kesel. Keluarin aja semuanya, nggak ada yang ngehakimin." },
  sedih: { nuvo: "sedih", balasNuvo: "memeluk", balas: "Makasih udah cerita. Sedihmu valid, dan kamu nggak sendirian." },
  lega: { nuvo: "bahagia", balasNuvo: "bahagia", balas: "Ikut lega! Apa yang bikin harimu lebih ringan?" },
};

// Tebakan kasar dari kata kunci, cuma buat demo di halaman depan (balasan asli ada di ruang curhat).
const KATA: [Mood, RegExp][] = [
  ["capek", /\b(cap[e]?k|cape|lelah|ngantuk|letih|burn ?out|penat|numpuk)/i],
  ["cemas", /\b(cemas|takut|khawatir|was-?was|deg-?degan|overthink|panik|gelisah|lolos)/i],
  ["kesel", /\b(kesel|kesal|marah|benci|sebel|sebal|anjir|bete|muak)/i],
  ["sedih", /\b(sedih|nangis|kecewa|sendiri(an)?|hampa|kangen|patah)/i],
  ["lega", /\b(lega|senang|seneng|bahagia|syukur|bersyukur|tenang|happy)/i],
];
const tebak = (teks: string): Mood | null => KATA.find(([, re]) => re.test(teks))?.[0] ?? null;

// pendek supaya muat 2 baris di HP; yang terakhir hanya tampil di layar lebar
const SARAN = ["capek, kerjaan numpuk", "takut gagal", "kesel sama temen", "akhirnya lega", "sedih tanpa alasan"];

/** Bagian "coba dulu": satu kalimat besar yang bisa diketik. Nuvo menebak rasanya, garis latar ikut berubah warna. */
export default function Coba() {
  const [mood, setMood] = useState<Mood>("netral");
  const [teks, setTeks] = useState("");
  const [tahap, setTahap] = useState<"diam" | "mikir" | "balas">("diam");
  const [mic, setMic] = useState<"mati" | "minta" | "aktif" | "ditolak">("mati");
  const energi = useRef(0);
  const cincin = useRef<HTMLSpanElement>(null);
  const micRef = useRef<{ stop: () => void } | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  useEffect(() => {
    // muat semua ekspresi lebih dulu supaya pergantian Nuvo tidak berkedip, tapi baru saat bagian ini hampir terlihat
    // (sebelumnya 1,5 dtk setelah halaman dibuka, ±120 KB walau pengunjung tidak menggulir sampai sini)
    const io = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return;
        io.disconnect();
        new Set(Object.values(MOOD).flatMap((m) => [m.nuvo, m.balasNuvo]).concat("berpikir", "headphone")).forEach((n) => {
          new Image().src = `/maskot/${n}.webp`;
        });
      },
      { rootMargin: "600px 0px" },
    );
    const sec = document.getElementById("coba");
    if (sec) io.observe(sec);
    return () => {
      io.disconnect();
      clearTimeout(timer.current);
      micRef.current?.stop();
    };
  }, []);

  const ketik = (v: string) => {
    setTeks(v);
    setTahap("diam");
    energi.current = Math.min(1, energi.current + 0.22);
    setMood(tebak(v) ?? (v.trim() ? mood : "netral"));
  };

  const kirim = (isi: string) => {
    if (!isi.trim()) return;
    setMood(tebak(isi) ?? mood);
    setTahap("mikir");
    energi.current = 1;
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setTahap("balas"), 1100);
  };
  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    kirim(teks);
  };

  // Mic: hanya membaca keras-lemah suara untuk menggerakkan garis. Tidak direkam, tidak dikirim ke mana pun.
  const cobaMic = async () => {
    if (micRef.current) return micRef.current.stop();
    if (!navigator.mediaDevices?.getUserMedia) return setMic("ditolak");
    setMic("minta");
    try {
      const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      const ac = new AudioContext();
      const an = ac.createAnalyser();
      an.fftSize = 512;
      ac.createMediaStreamSource(s).connect(an);
      const buf = new Float32Array(an.fftSize);
      let raf = 0;
      const stop = () => {
        cancelAnimationFrame(raf);
        clearTimeout(batas);
        s.getTracks().forEach((t) => t.stop());
        ac.close();
        micRef.current = null;
        cincin.current?.style.setProperty("--lv", "0");
        setMic("mati");
      };
      const batas = setTimeout(stop, 12000);
      const loop = () => {
        an.getFloatTimeDomainData(buf);
        let sum = 0;
        for (const v of buf) sum += v * v;
        const lv = Math.min(1, Math.sqrt(sum / buf.length) * 7);
        energi.current = Math.max(energi.current, lv);
        cincin.current?.style.setProperty("--lv", lv.toFixed(3));
        raf = requestAnimationFrame(loop);
      };
      micRef.current = { stop };
      setMic("aktif");
      loop();
    } catch {
      setMic("ditolak");
    }
  };

  const nuvo = mic === "aktif" ? "headphone" : tahap === "mikir" ? "berpikir" : tahap === "balas" ? MOOD[mood].balasNuvo : teks.trim() ? MOOD[mood].nuvo : "mengintip";
  const bubble =
    mic === "aktif" ? "Ngomong aja, aku dengerin."
    : mic === "ditolak" ? "Mic-nya belum diizinkan. Ketik aja, ya."
    : tahap === "mikir" ? "Hmm…"
    : tahap === "balas" ? MOOD[mood].balas
    : teks.trim() ? "Aku dengerin…"
    : "Tulis apa aja. Nggak ada jawaban yang salah.";

  return (
    <section id="coba" className="relative isolate overflow-hidden bg-[linear-gradient(180deg,#fbfcfd_0%,#f1f5fb_100%)]">
      <MedanSuara mood={mood} energi={energi} />
      {/* HP: judul -> Nuvo + balon (balasan langsung kelihatan di atas kolom ketik) -> kalimat -> chip geser -> tombol.
          Desktop: judul & form di kiri, Nuvo di kolom kanan. */}
      <div className="layar-penuh mx-auto grid w-full max-w-[90rem] content-center gap-6 px-5 py-20 md:grid-cols-[1.35fr_1fr] md:items-center md:gap-x-14 md:gap-y-0 md:px-10 md:py-24">
        <h2 className="max-w-lg font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight text-ink md:col-start-1 md:row-start-1 md:self-end">
          Coba dulu. Satu kalimat cukup.
        </h2>

        <div className="flex flex-col md:col-start-2 md:row-span-2 md:row-start-1 md:items-center md:text-center">
          <div className="flex items-end gap-3 md:flex-col-reverse md:items-center md:gap-5">
            <div className="relative flex-none">
              <span
                ref={cincin}
                aria-hidden="true"
                className="absolute inset-[8%] -z-10 rounded-full transition-[background-color] duration-700"
                style={{ background: `${PALET[mood][1]}33`, transform: "scale(calc(1 + var(--lv, 0) * 0.35))" }}
              />
              <img key={nuvo} src={`/maskot/${nuvo}.webp`} alt="" width={288} height={288} loading="lazy" decoding="async" className="maskot-pop h-24 w-24 md:h-72 md:w-72" />
            </div>
            <p aria-live="polite" className="bubble-say mb-6 min-h-[3.4rem] flex-1 font-display text-base leading-snug md:mb-0 md:max-w-xs md:flex-none md:text-lg">
              {bubble}
            </p>
          </div>
          {tahap === "balas" && (
            <div className="rise-in mt-4 flex flex-wrap items-center gap-x-3 gap-y-2 md:mt-6 md:flex-col">
              {/* Dari contoh di landing: langsung ke ruang curhat, tanpa memicu dialog pasang PWA dulu. */}
              <a href="/ruang/index.html" data-bypass-install className="btn-primary">
                Lanjut cerita di Keluh
              </a>
              <p className="text-xs text-ink-soft">Ini contoh balasan. Yang asli ada di ruang curhat.</p>
            </div>
          )}
        </div>

        <form onSubmit={onSubmit} className="min-w-0 md:col-start-1 md:row-start-2 md:mt-10">
          <label htmlFor="coba-kalimat" className="block font-display text-[2.1rem] leading-[1.02] tracking-[-0.02em] text-ink/40 md:text-[clamp(2.4rem,6vw,5.2rem)]">
            Hari ini aku
          </label>
          <input
            id="coba-kalimat"
            value={teks}
            onChange={(e) => ketik(e.target.value)}
            maxLength={80}
            autoComplete="off"
            placeholder="…"
            className="mt-1 block w-full border-b-2 bg-transparent pb-2 font-display text-[2.1rem] leading-[1.1] tracking-[-0.02em] text-ink outline-none transition-colors duration-500 placeholder:text-ink/25 md:text-[clamp(2.4rem,6vw,5.2rem)]"
            style={{ borderColor: PALET[mood][0] }}
          />
          {/* semua kalimat contoh kelihatan sekaligus (tanpa geser); di HP chip lebih kecil supaya cukup 2-3 baris */}
          <div className="mt-6 flex flex-wrap gap-1.5 md:mt-8 md:gap-2">
            {SARAN.map((s, i) => (
              <button
                key={s}
                type="button"
                onClick={() => {
                  ketik(s);
                  kirim(s);
                }}
                className={`${i === SARAN.length - 1 ? "hidden md:inline-block" : ""} whitespace-nowrap rounded-full border border-ink/15 bg-white/90 px-3 py-1.5 text-sm text-ink transition md:bg-white/80 md:backdrop-blur-sm hover:-translate-y-0.5 hover:border-ink/40 md:px-4 md:py-2 md:text-[0.95rem]`}
              >
                {s}
              </button>
            ))}
          </div>
          <div className="mt-6 flex items-center gap-3 md:mt-8 md:flex-wrap">
            <button type="submit" disabled={!teks.trim()} className="btn-primary flex-1 justify-center md:flex-none">
              Kirim
            </button>
            <button
              type="button"
              onClick={cobaMic}
              disabled={mic === "minta"}
              aria-pressed={mic === "aktif"}
              className="btn-ghost inline-flex items-center gap-2 rounded-full border border-ink/15 bg-white/80 aria-pressed:text-lagoon md:border-transparent md:bg-transparent"
            >
              <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                <rect x="9" y="3" width="6" height="11" rx="3" />
                <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
              </svg>
              {mic === "aktif" ? "Berhenti" : (
                <>
                  <span className="md:hidden">Ngomong</span>
                  <span className="hidden md:inline">Atau ngomong aja</span>
                </>
              )}
            </button>
          </div>
          <p className="mt-3 text-xs text-ink-soft md:text-sm">Suaramu nggak direkam, cuma dipakai buat gerakin garis di belakang.</p>
        </form>
      </div>
    </section>
  );
}
