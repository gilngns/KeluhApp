"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import MedanSuara, { PALET, type Mood } from "./MedanSuara";

// Pilihan suasana hati: ekspresi Nuvo saat dipilih, sapaan Nuvo, dan ekspresi saat membalas.
const MOOD: Record<Mood, { label: string; awan: string; sapa: string; balasAwan: string; balas: string }> = {
  netral: { label: "Biasa aja", awan: "menyapa", sapa: "Hai! Hari ini gimana?", balasAwan: "mendengarkan", balas: "Nuvo dengerin. Kalau mau, ceritain lebih panjang di ruang curhat." },
  capek: { label: "Capek", awan: "mengantuk", sapa: "Capek ya? Sini, rehat bentar.", balasAwan: "menyemangati", balas: "Kedengarannya kamu udah jalan jauh banget hari ini. Boleh kok berhenti sebentar." },
  cemas: { label: "Cemas", awan: "kewalahan", sapa: "Pelan-pelan, kita urai bareng.", balasAwan: "memeluk", balas: "Pikiranmu lagi lari ke banyak arah, ya. Tarik napas dulu, nanti kita urai satu-satu." },
  kesel: { label: "Kesel", awan: "terkejut", sapa: "Keluarin aja, aku nggak nge-judge.", balasAwan: "mendengarkan", balas: "Wajar kok kesel. Ceritain aja semuanya, Nuvo nggak bakal ngehakimin." },
  sedih: { label: "Sedih", awan: "sedih", sapa: "Aku di sini, nggak ke mana-mana.", balasAwan: "memeluk", balas: "Makasih udah mau cerita. Sedihmu valid, dan kamu nggak sendirian." },
  lega: { label: "Lega", awan: "bahagia", sapa: "Wah, ikut seneng dengernya!", balasAwan: "bahagia", balas: "Ikut lega! Apa yang bikin harimu terasa lebih ringan?" },
};
const URUTAN: Mood[] = ["capek", "cemas", "kesel", "sedih", "lega"];

// Tebakan kasar dari kata kunci (bukan analisis AI, cuma buat demo di halaman depan).
const KATA: [Mood, RegExp][] = [
  ["capek", /\b(cap[e]?k|cape|lelah|ngantuk|letih|burn ?out|penat)/i],
  ["cemas", /\b(cemas|takut|khawatir|was-?was|deg-?degan|overthink|panik|gelisah)/i],
  ["kesel", /\b(kesel|kesal|marah|benci|sebel|sebal|anjir|bete|muak)/i],
  ["sedih", /\b(sedih|nangis|kecewa|sendiri(an)?|hampa|kangen|patah)/i],
  ["lega", /\b(lega|senang|seneng|bahagia|syukur|bersyukur|tenang|happy)/i],
];
const tebak = (teks: string): Mood | null => KATA.find(([, re]) => re.test(teks))?.[0] ?? null;

const BAR = [7, 12, 20, 24, 28, 24, 16, 10, 6];

export default function HeroCoba({ children }: { children: ReactNode }) {
  const [mood, setMood] = useState<Mood>("netral");
  const [teks, setTeks] = useState("");
  const [fokus, setFokus] = useState(false);
  const [chat, setChat] = useState<{ teks: string; mood: Mood; dibalas: boolean } | null>(null);
  const [mic, setMic] = useState<"mati" | "minta" | "aktif" | "ditolak">("mati");
  const energi = useRef(0);
  const barRef = useRef<HTMLDivElement>(null);
  const micRef = useRef<{ stop: () => void } | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  // muat semua ekspresi lebih dulu supaya pergantian Nuvo tidak berkedip
  useEffect(() => {
    const id = setTimeout(() => {
      new Set(Object.values(MOOD).flatMap((m) => [m.awan, m.balasAwan]).concat("headphone", "berpikir")).forEach((n) => {
        new Image().src = `/maskot/${n}.webp`;
      });
    }, 1200);
    return () => {
      clearTimeout(id);
      clearTimeout(timer.current);
      micRef.current?.stop();
    };
  }, []);

  const ketik = (v: string) => {
    setTeks(v);
    energi.current = Math.min(1, energi.current + 0.22);
    const m = tebak(v);
    if (m) setMood(m);
  };

  const kirim = (e: FormEvent) => {
    e.preventDefault();
    const isi = teks.trim();
    if (!isi) return;
    const m = tebak(isi) ?? mood;
    setMood(m);
    setChat({ teks: isi, mood: m, dibalas: false });
    setTeks("");
    energi.current = 1;
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setChat((c) => c && { ...c, dibalas: true }), 1100);
  };

  // Mic: hanya membaca keras-lemah suara untuk menggerakkan gelombang. Tidak direkam, tidak dikirim ke mana pun.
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
        barRef.current?.style.setProperty("--lv", "0");
        setMic("mati");
      };
      const batas = setTimeout(stop, 12000);
      const loop = () => {
        an.getFloatTimeDomainData(buf);
        let sum = 0;
        for (const v of buf) sum += v * v;
        const lv = Math.min(1, Math.sqrt(sum / buf.length) * 7);
        energi.current = Math.max(energi.current, lv);
        barRef.current?.style.setProperty("--lv", lv.toFixed(3));
        raf = requestAnimationFrame(loop);
      };
      micRef.current = { stop };
      setMic("aktif");
      loop();
    } catch {
      setMic("ditolak");
    }
  };

  const awan =
    mic === "aktif" ? "headphone"
    : chat && !chat.dibalas ? "berpikir"
    : chat ? MOOD[chat.mood].balasAwan
    : fokus && teks ? "mendengarkan"
    : MOOD[mood].awan;
  const bubble =
    mic === "aktif" ? "Ngomong aja, aku dengerin."
    : mic === "ditolak" ? "Mic-nya belum diizinkan. Ketik aja, ya."
    : chat && !chat.dibalas ? "Hmm…"
    : chat ? "Mau lanjut cerita?"
    : fokus && teks ? "Aku dengerin…"
    : MOOD[mood].sapa;

  return (
    <section className="relative isolate overflow-hidden">
      <MedanSuara mood={mood} energi={energi} />
      <div className="layar mx-auto grid w-full max-w-[90rem] content-center items-center gap-10 px-5 py-10 md:grid-cols-[1.1fr_1fr] md:gap-12 md:px-10">
        {children}

        <div className="flex min-w-0 flex-col items-center gap-6">
          <div className="flex items-end justify-center">
            <div className="relative z-10 -mr-8 mb-2 flex flex-col items-center sm:-mr-10">
              <p className="bubble-say mb-1 max-w-[11rem] text-sm" aria-live="polite">
                {bubble}
              </p>
              <img key={awan} src={`/maskot/${awan}.webp`} alt="" width={256} height={256} className="maskot-pop h-28 w-28 sm:h-40 sm:w-40 md:h-44 md:w-44 lg:h-52 lg:w-52" />
            </div>

            {/* HP berisi layar PWA Keluh yang bisa dicoba langsung */}
            <div className="relative w-[12.5rem] rounded-[2.4rem] border-[7px] border-ink bg-ink shadow-[0_30px_60px_-28px_rgba(11,33,73,0.7)] sm:w-[14rem] lg:w-[15rem] 2xl:w-[16.5rem]">
              <div className="absolute left-1/2 top-1.5 z-10 h-4 w-20 -translate-x-1/2 rounded-full bg-ink" aria-hidden="true" />
              <div className="flex aspect-[9/18.5] flex-col overflow-hidden rounded-[1.9rem] bg-[#F8F9FF] text-[#0B1C30]">
                <div className="flex items-center gap-1.5 px-4 pt-7" aria-hidden="true">
                  <img src="/logo-keluh.svg" alt="" className="h-5 w-5" />
                  <span className="font-display text-[0.8rem] font-bold">Keluh</span>
                  <span className="ml-auto h-2 w-2 rounded-full transition-colors duration-500" style={{ background: PALET[mood][1] }} />
                </div>

                {chat ? (
                  <div className="flex flex-1 flex-col gap-2.5 overflow-hidden px-3 pt-5 text-left text-[0.72rem] leading-snug" aria-live="polite">
                    <p className="rise-in ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-[#0F3875] px-3 py-2 text-white">{chat.teks}</p>
                    {chat.dibalas ? (
                      <>
                        <p className="rise-in max-w-[90%] rounded-2xl rounded-bl-md border border-[#D3E4FE] bg-white px-3 py-2">{MOOD[chat.mood].balas}</p>
                        <a href="/ruang/index.html" className="rise-in mt-1 self-start rounded-full bg-[#0F3875] px-3.5 py-1.5 text-[0.7rem] font-semibold text-white hover:bg-dusk">
                          Lanjut cerita →
                        </a>
                        <p className="rise-in text-[0.6rem] text-[#6b7080]">Contoh balasan. Yang asli ada di ruang curhat.</p>
                      </>
                    ) : (
                      <p className="flex w-14 justify-center gap-1 rounded-2xl rounded-bl-md border border-[#D3E4FE] bg-white py-2.5" aria-label="Nuvo sedang mengetik">
                        {[0, 1, 2].map((i) => (
                          <span key={i} className="dot-pulse" style={{ animationDelay: `${i * 0.15}s` }} />
                        ))}
                      </p>
                    )}
                  </div>
                ) : (
                  <div className="flex flex-1 flex-col items-center justify-center gap-5 px-4 text-center">
                    <p className="font-display text-[0.95rem] font-semibold leading-snug">Ceritain aja apa yang lagi kamu rasain.</p>
                    <div ref={barRef} className={`flex h-16 items-center gap-[5px] ${mic === "aktif" ? "mic-on" : ""}`} aria-hidden="true">
                      {BAR.map((h, i) => (
                        <span
                          key={i}
                          className="wave-bar w-[6px] rounded-full transition-colors duration-500"
                          style={{ height: h * 2.1, background: PALET[mood][i % 2], animationDelay: `${i * 0.12}s`, ["--k" as string]: 0.6 + Math.sin((Math.PI * i) / 8) * 0.9 }}
                        />
                      ))}
                    </div>
                  </div>
                )}

                <form onSubmit={kirim} className="mx-3 mb-5 flex items-center gap-1.5 rounded-full border border-[#C4C6D2] bg-white py-1 pl-3 pr-1 focus-within:border-[#0F3875]">
                  <input
                    value={teks}
                    onChange={(e) => ketik(e.target.value)}
                    onFocus={() => setFokus(true)}
                    onBlur={() => setFokus(false)}
                    maxLength={140}
                    placeholder="Coba ketik satu kalimat…"
                    aria-label="Coba ketik satu kalimat curhatan"
                    className="min-w-0 flex-1 bg-transparent text-[0.7rem] text-[#0B1C30] outline-none placeholder:text-[#6b7080]"
                  />
                  <button type="submit" aria-label="Kirim" className="flex h-6 w-6 flex-none items-center justify-center rounded-full bg-[#0F3875] disabled:opacity-40" disabled={!teks.trim()}>
                    <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <path d="M12 19V5M5 12l7-7 7 7" />
                    </svg>
                  </button>
                </form>
              </div>
            </div>
          </div>

          {/* Coba: pilih perasaan atau ngomong. Gelombang di belakang ikut berubah. */}
          <div className="flex max-w-md flex-col items-center gap-3 text-center">
            <p className="text-sm font-semibold text-ink-soft">Lagi ngerasa apa? Coba pilih, atau ngomong.</p>
            <div className="flex flex-wrap justify-center gap-2">
              {URUTAN.map((m) => (
                <button
                  key={m}
                  type="button"
                  aria-pressed={mood === m}
                  onClick={() => {
                    setMood(mood === m ? "netral" : m);
                    setChat(null);
                    energi.current = Math.max(energi.current, 0.6);
                  }}
                  className="flex items-center gap-2 rounded-full border border-line bg-white/80 px-3.5 py-1.5 text-sm text-ink backdrop-blur-sm transition-colors hover:border-ink-soft aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-white"
                >
                  <span className="h-2.5 w-2.5 rounded-full" style={{ background: `linear-gradient(135deg, ${PALET[m][0]}, ${PALET[m][1]})` }} aria-hidden="true" />
                  {MOOD[m].label}
                </button>
              ))}
              <button
                type="button"
                onClick={cobaMic}
                disabled={mic === "minta"}
                aria-pressed={mic === "aktif"}
                className="flex items-center gap-2 rounded-full border border-lagoon/40 bg-white/80 px-3.5 py-1.5 text-sm font-semibold text-lagoon backdrop-blur-sm transition-colors hover:border-lagoon aria-pressed:border-lagoon aria-pressed:bg-lagoon aria-pressed:text-white"
              >
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                  <rect x="9" y="3" width="6" height="11" rx="3" />
                  <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
                </svg>
                {mic === "aktif" ? "Berhenti" : "Coba ngomong"}
              </button>
            </div>
            <p className="text-xs text-ink-soft">Suaramu nggak direkam, cuma buat gerakin gelombang.</p>
          </div>
        </div>
      </div>
    </section>
  );
}
