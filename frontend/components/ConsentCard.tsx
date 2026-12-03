"use client";

import { useState } from "react";

const POINTS = [
  "Rekaman suaramu (paling lama 1 menit) dikirim ke server Keluh untuk diubah jadi teks dan dibaca ketegangan nadanya.",
  "Teksnya diolah model AI di server Keluh sendiri, bukan layanan AI pihak ketiga.",
  "Pesan balasan untukmu dibacakan lewat ElevenLabs. Yang dikirim hanya teks pesan itu, bukan rekaman atau ceritamu.",
  "Aplikasi Keluh tidak menyimpan rekamanmu: diproses di memori server, lalu dilepas.",
  "Teks dan hasilnya ada di memori server sampai kamu mengakhiri sesi atau membatalkan persetujuan. Kalau ditinggal begitu saja, terhapus otomatis sesudah 30 menit tanpa aktivitas.",
  "Di perangkat ini hanya disimpan catatan kecil (waktu, skor, dan jeda), bukan rekaman atau ceritamu.",
  "Keluh bukan layanan darurat atau pengganti psikolog. Sebaiknya jangan sebut nama lengkap atau alamat siapa pun.",
];

/** Tampil menggantikan tombol rekam sampai pengguna setuju: sebelum itu tidak ada yang direkam atau dikirim. */
export default function ConsentCard({ onAgree }: { onAgree: () => void }) {
  const [checked, setChecked] = useState(false);
  return (
    <section aria-labelledby="h-setuju" className="rounded-3xl bg-white p-6 text-left text-ink md:p-7">
      <h2 id="h-setuju" className="font-display text-2xl leading-snug">
        Sebelum kamu cerita
      </h2>
      <ul className="mt-4 list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-soft">
        {POINTS.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ul>
      <label className="mt-5 flex cursor-pointer items-start gap-3 text-sm font-semibold">
        <input type="checkbox" checked={checked} onChange={(e) => setChecked(e.target.checked)} className="mt-0.5 h-5 w-5 flex-none accent-lagoon" />
        <span>Aku paham dan setuju suaraku dikirim ke server untuk diproses.</span>
      </label>
      <button type="button" className="btn-primary mt-5 disabled:cursor-not-allowed disabled:opacity-40" disabled={!checked} onClick={onAgree}>
        Setuju dan lanjut
      </button>
      <p className="mt-4 text-sm text-ink-soft">
        Belum mau? Nggak apa-apa.{" "}
        <a href="/" className="font-semibold text-lagoon underline underline-offset-4">
          Kembali ke beranda
        </a>
      </p>
    </section>
  );
}
