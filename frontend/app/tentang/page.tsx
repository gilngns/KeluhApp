"use client";

import { useEffect, useState } from "react";
import * as api from "@/lib/api";
import type { About, CrossLingual, EmotionMetrics } from "@/lib/types";

const LABEL: Record<string, string> = {
  neutral: "Netral",
  happy: "Senang",
  sad: "Sedih",
  angry: "Marah",
  fear: "Cemas",
  disgust: "Jengkel",
  surprise: "Terkejut",
};
const DATASET: Record<string, string> = {
  ravdess: "RAVDESS",
  tess: "TESS",
  crema: "CREMA-D",
  indowave: "IndoWaveSentiment",
  indo_actor: "Indonesian Emotional Speech (aktor)",
};
const INDO = new Set(["indowave", "indo_actor"]);
const MODEL: Record<string, string> = { random_forest: "Random Forest", mlp: "MLP (jaringan saraf)" };

const pct = (v: number) => `${Math.round(v * 100)}%`;

function Confusion({ m }: { m: EmotionMetrics }) {
  if (!m.confusion || !m.labels) return null;
  const labels = m.labels;
  return (
    <figure className="overflow-x-auto">
      <table className="border-separate border-spacing-1 text-sm">
        <caption className="mb-2 text-left text-ink-soft">
          Baris = emosi sebenarnya, kolom = tebakan model. Angka = persentase per baris.
        </caption>
        <thead>
          <tr>
            <th className="sr-only">Sebenarnya</th>
            {labels.map((l) => (
              <th key={l} scope="col" className="px-1 pb-1 text-xs font-normal text-ink-soft">
                {LABEL[l] ?? l}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {m.confusion.map((row, i) => {
            const total = row.reduce((a, b) => a + b, 0) || 1;
            return (
              <tr key={labels[i]}>
                <th scope="row" className="pr-2 text-right text-xs font-normal text-ink-soft">
                  {LABEL[labels[i]] ?? labels[i]}
                </th>
                {row.map((n, j) => {
                  const f = n / total;
                  return (
                    <td
                      key={j}
                      className={`h-11 w-14 rounded-md text-center tabular-nums ${f > 0.5 ? "text-white" : "text-ink"} ${
                        i === j ? "font-semibold" : ""
                      }`}
                      style={{ background: `color-mix(in srgb, var(--color-${i === j ? "dusk" : "amber"}) ${n ? Math.max(18, Math.round(f * 100)) : 0}%, white)` }}
                    >
                      {n ? pct(f) : ""}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </figure>
  );
}

function Score({ label, s, note }: { label: string; s: { accuracy: number; macro_f1: number; n_test: number } | null; note: string }) {
  return (
    <div className="rounded-2xl bg-white p-5">
      <p className="text-sm text-ink-soft">{label}</p>
      {s ? (
        <>
          <p className="mt-1 font-display text-3xl font-semibold text-lagoon">
            {pct(s.accuracy)} <span className="text-base font-normal text-ink-soft">akurasi</span>
          </p>
          <p className="text-sm text-ink-soft">
            macro-F1 {pct(s.macro_f1)} · {s.n_test.toLocaleString("id-ID")} potongan uji
          </p>
        </>
      ) : (
        <p className="mt-1 text-ink-soft">Belum dijalankan.</p>
      )}
      <p className="mt-3 text-sm leading-relaxed text-ink-soft">{note}</p>
    </div>
  );
}

function CrossLingualSection({ c }: { c: CrossLingual }) {
  return (
    <section aria-labelledby="h-indo">
      <h2 id="h-indo" className="font-display text-2xl font-semibold text-ink">
        Diuji pada suara berbahasa Indonesia
      </h2>
      <p className="mt-2 max-w-2xl leading-relaxed text-ink-soft">
        {c.n_files.toLocaleString("id-ID")} rekaman dari {c.n_speakers} pembicara Indonesia (
        {c.datasets.map((d) => DATASET[d] ?? d).join(" + ")}), emosi: {c.labels.map((l) => LABEL[l] ?? l).join(", ")}. Kalau
        menebak asal, akurasinya sekitar {pct(c.chance)}.
      </p>
      <div className="mt-6 grid max-w-3xl gap-5 md:grid-cols-2">
        <Score
          label="Dilatih bahasa Inggris saja"
          s={c.en_only}
          note="Model tidak pernah mendengar suara Indonesia saat latihan. Ini mengukur seberapa jauh pola nada suara terbawa lintas bahasa."
        />
        <Score
          label="Data Indonesia ikut dilatih"
          s={c.combined}
          note="Diuji per pembicara: suara orang Indonesia di data uji tidak pernah didengar saat latihan."
        />
      </div>
    </section>
  );
}

export default function TentangPage() {
  const [data, setData] = useState<About | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.about().then(setData).catch((e) => setError(e instanceof api.ApiError ? e.message : "Gagal memuat data."));
  }, []);

  const m = data?.emotion.metrics;

  return (
    <main className="mx-auto w-full max-w-6xl px-5 pb-20 md:px-8">
      <header className="flex items-center gap-6 py-8 md:py-12">
        <div className="max-w-2xl">
          <p className="eyebrow">Untuk juri dan yang penasaran</p>
          <h1 className="mt-3 font-display text-[clamp(2rem,4vw,3rem)] leading-tight tracking-[-0.02em] text-ink">
            Gimana Nuvo <span className="text-lagoon">mendengarkan</span>
          </h1>
          <p className="mt-3 text-lg leading-relaxed text-ink-soft">
            Semua angka di halaman ini diambil langsung dari server yang sedang berjalan, bukan ditulis tangan.
          </p>
        </div>
        <img src="/maskot/berpikir.webp" alt="" width={160} height={160} className="nuvo-float ml-auto hidden h-40 w-40 flex-none sm:block" />
      </header>

      {error && (
        <p role="alert" className="rounded-xl bg-white p-4 text-ink">
          {error}
        </p>
      )}
      {!data && !error && <p className="text-ink-soft">Memuat…</p>}

      {data && (
        <div className="space-y-16">
          <section aria-labelledby="h-emo" className="grid gap-10 lg:grid-cols-[1fr_1.2fr]">
            <div>
              <h2 id="h-emo" className="font-display text-2xl font-semibold text-ink">
                Model emosi suara
              </h2>
              {data.emotion.source === "heuristic" || !m ? (
                <p className="mt-3 max-w-md leading-relaxed text-ink-soft">
                  Model belum dilatih di server ini, jadi skor suara memakai perkiraan prosodi sederhana. Latih model dengan
                  skrip di <code className="rounded bg-white px-1">backend/ml/</code>.
                </p>
              ) : (
                <>
                  <p className="mt-3 max-w-md leading-relaxed text-ink-soft">
                    {MODEL[data.emotion.model_name ?? ""] ?? data.emotion.model_name}, dilatih sendiri dari{" "}
                    {(m.datasets ?? []).map((d) => DATASET[d] ?? d).join(" + ")} dengan {data.features.count} fitur akustik
                    (MFCC, energi, spektral, nada/F0).
                  </p>
                  <dl className="mt-6 grid grid-cols-2 gap-x-6 gap-y-5">
                    <div>
                      <dt className="text-sm text-ink-soft">Akurasi</dt>
                      <dd className="font-display text-4xl font-semibold text-dusk">{pct(m.accuracy)}</dd>
                    </div>
                    <div>
                      <dt className="text-sm text-ink-soft">Macro-F1</dt>
                      <dd className="font-display text-4xl font-semibold text-dusk">{pct(m.macro_f1)}</dd>
                    </div>
                    <div>
                      <dt className="text-sm text-ink-soft">Klip audio</dt>
                      <dd className="font-display text-2xl font-semibold text-ink">{m.n_files?.toLocaleString("id-ID") ?? "–"}</dd>
                    </div>
                    <div>
                      <dt className="text-sm text-ink-soft">Pembicara</dt>
                      <dd className="font-display text-2xl font-semibold text-ink">{m.n_speakers}</dd>
                    </div>
                  </dl>
                  <p className="mt-6 max-w-md text-sm leading-relaxed text-ink-soft">
                    Diuji dengan {m.cv_folds ?? "beberapa"}-fold cross-validation <strong className="text-ink">per pembicara</strong>:
                    suara di data uji tidak pernah didengar model saat latihan, jadi angka ini mendekati performa pada pengguna baru.
                    {m.augment ? " Data latih ditambah versi ber-noise agar tahan mikrofon HP." : ""}
                  </p>
                  {m.compared && Object.keys(m.compared).length > 1 && (
                    <table className="mt-5 text-sm">
                      <caption className="mb-1 text-left text-ink-soft">Model yang dibandingkan</caption>
                      <tbody>
                        {Object.entries(m.compared).map(([k, v]) => (
                          <tr key={k}>
                            <th scope="row" className="pr-6 text-left font-normal text-ink">
                              {MODEL[k] ?? k} {k === data.emotion.model_name ? "(dipakai)" : ""}
                            </th>
                            <td className="tabular-nums text-ink-soft">macro-F1 {pct(v.macro_f1)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </>
              )}
            </div>
            {m && <Confusion m={m} />}
          </section>

          {m?.cross_lingual_id && <CrossLingualSection c={m.cross_lingual_id} />}

          <section aria-labelledby="h-pipe">
            <h2 id="h-pipe" className="font-display text-2xl font-semibold text-ink">
              Yang terjadi pada suaramu
            </h2>
            <ol className="mt-5 grid gap-5 md:grid-cols-4">
              {[
                ["Decode", "ffmpeg mengubah rekaman menjadi 16 kHz mono langsung di memori."],
                ["Nada suara", `Model emosi menganalisis tiap potongan 3 detik dari ${data.features.count} fitur akustik.`],
                ["Kata-kata", `faster-whisper ${data.whisper.model} (${data.whisper.compute}) mentranskripsi di CPU server.`],
                [
                  "Pola pikir",
                  `${data.llm.model} lewat Ollama (${data.llm.online ? "sedang aktif" : "sedang tidak aktif, cadangan kata kunci dipakai"}).`,
                ],
              ].map(([t, d], i) => (
                <li key={t} className="border-t-2 border-dusk/40 pt-3">
                  <p className="font-display text-lg font-semibold text-ink">
                    {i + 1}. {t}
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-ink-soft">{d}</p>
                </li>
              ))}
            </ol>
            <p className="mt-6 max-w-2xl leading-relaxed text-ink">
              <strong>Skor stres akhir</strong> = 20% tekanan nada suara + 80% beban isi kata. Isi kata diberi bobot lebih besar
              karena lebih bisa diandalkan daripada model suara, terutama untuk suara berbahasa Indonesia. Bila skor akhir
              sedang atau tinggi, muncul <strong>rem jeda belanja</strong>: timer 5–10 menit, tiga pertanyaan sebelum checkout,
              dan satu cara menenangkan diri dari model bahasa. Tidak ada data keuangan yang diminta atau disimpan.
            </p>
            <p className="mt-4 max-w-2xl text-sm leading-relaxed text-ink-soft">
              Audio dibuang setelah dianalisis. Transkrip dan skor hanya ada di memori server dan terhapus saat kamu menekan
              &ldquo;Akhiri sesi&rdquo; atau setelah {data.session_ttl_minutes} menit tidak aktif. Tidak ada database. Satu-satunya
              yang tersimpan lebih lama adalah catatan ringan di browser-mu sendiri (waktu dan skor akhir, tanpa isi cerita) untuk
              menghitung jeda yang kamu ambil; catatan itu tidak pernah dikirim ke server.
            </p>
          </section>

          <section aria-labelledby="h-voice" className="max-w-2xl">
            <h2 id="h-voice" className="font-display text-2xl font-semibold text-ink">
              Suara di &ldquo;Pesan untukmu&rdquo;
            </h2>
            <p className="mt-4 leading-relaxed text-ink">
              Setelah ceritamu dibaca, model bahasa menulis satu kalimat empati dan satu saran kecil. Sisanya disusun dari
              bagian yang sudah diperiksa: sudut pandang lain dari kartu reframing, rem belanja bila perlu, serta pembuka dan
              penutup yang tetap. Kalimat yang ikut membenarkan pikiran berat atau menyarankan belanja dibuang otomatis.
            </p>
            <p className="mt-4 leading-relaxed text-ink">
              Pesan itu dibacakan oleh {data.tts?.model ?? "layanan suara"}
              {data.tts ? ` (${data.tts.online ? "sedang aktif" : "sedang tidak aktif, pesan tampil sebagai teks"})` : ""}. Tiap
              kalimat diberi warna suara sesuai isinya: ikut lirih untuk cerita berat, biasa saat memberi saran, hangat saat
              menutup, dan senang hanya untuk kabar baik. Audionya hanya ada di memori dan ikut terhapus saat sesi diakhiri.
            </p>
            {data.tts?.model.startsWith("ElevenLabs") ? (
              <p className="mt-4 text-sm leading-relaxed text-ink-soft">
                Yang dikirim ke ElevenLabs hanya teks pesan balasan ini, bukan rekaman, transkrip, atau hasil analisismu.
              </p>
            ) : (
            <ul className="mt-4 list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-soft">
              <li>
                Model suara: F5-TTS (Chen dkk., 2024) dengan penyetelan Bahasa Indonesia{" "}
                <a className="underline hover:text-lagoon" href="https://huggingface.co/Eempostor/F5-TTS-INDO-FINETUNE-V2">
                  Eempostor/F5-TTS-INDO-FINETUNE-V2
                </a>
                , lisensi CC BY-NC 4.0 (non-komersial).
              </li>
              <li>
                Rekaman referensi suara: aktris &ldquo;f&rdquo; dari Amalia, Tanaka, Lydia, &amp; Rangkuti (2026),{" "}
                <em>Indonesian Emotional Speech from Counseling Sessions, University Students, and Theater Actors</em>, Mendeley
                Data,{" "}
                <a className="underline hover:text-lagoon" href="https://doi.org/10.17632/d65tc8fwcg.1">
                  doi:10.17632/d65tc8fwcg.1
                </a>
                , lisensi CC BY 4.0. Rekaman dipotong dan dibersihkan dari derau.
              </li>
              <li>Pemeriksa ucapan: faster-whisper small mendengar ulang tiap kalimat dan membuat ulang kalimat yang salah ucap.</li>
            </ul>
            )}
          </section>

          <section aria-labelledby="h-dist">
            <h2 id="h-dist" className="font-display text-2xl font-semibold text-ink">
              {data.distortions.length} pola pikir yang dikenali
            </h2>
            <p className="mt-1 text-sm text-ink-soft">Berdasarkan daftar distorsi kognitif dalam Cognitive Behavioral Therapy (CBT).</p>
            <dl className="mt-6 grid gap-x-10 gap-y-5 md:grid-cols-2">
              {data.distortions.map((d) => (
                <div key={d.id}>
                  <dt className="font-display text-lg font-semibold text-ink">{d.name}</dt>
                  <dd className="text-ink-soft">{d.short}</dd>
                </div>
              ))}
            </dl>
          </section>

          <section aria-labelledby="h-limit" className="max-w-2xl">
            <h2 id="h-limit" className="font-display text-2xl font-semibold text-ink">
              Keterbatasan
            </h2>
            <ul className="mt-4 list-disc space-y-2 pl-5 leading-relaxed text-ink-soft">
              <li>
                {(m?.datasets ?? []).some((d) => INDO.has(d))
                  ? "Dataset latih sebagian besar berisi ucapan akting berbahasa Inggris, ditambah sedikit rekaman aktor Indonesia."
                  : "Dataset latih berisi ucapan akting berbahasa Inggris."}{" "}
                Skor suara sebaiknya dibaca sebagai indikator ketegangan, bukan label emosi yang pasti.
              </li>
              <li>Model bahasa bisa keliru menandai kalimat. Kartu reframing adalah bahan renungan, bukan kebenaran.</li>
              <li>
                Suara pesan dibuat oleh mesin, bukan rekaman manusia. Sesekali ada kata yang terdengar kurang jelas; teks pesannya
                selalu ditampilkan.
              </li>
              <li>Keluh bukan alat diagnosis dan bukan pengganti psikolog.</li>
            </ul>
          </section>
        </div>
      )}
    </main>
  );
}
