"use client";

import { setPreferredVoice, speak } from "@/lib/speech";
import { useVoices } from "@/lib/useVoices";

const SAMPLE = "Halo, aku akan membacakan refleksimu pelan-pelan. Tarik napas dulu, ya.";

/** Pilih suara pembaca. Hanya suara yang diproses di perangkat yang ditampilkan (privasi). */
export default function VoicePicker() {
  const { supported, voices, current, refresh } = useVoices();
  if (!supported) return null;

  return (
    <div className="text-sm text-ink-soft print:hidden">
      {voices.length > 0 ? (
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="suara" className="text-ink">
            Suara pembaca
          </label>
          <select
            id="suara"
            value={current?.voiceURI ?? ""}
            onChange={(e) => {
              setPreferredVoice(e.target.value);
              refresh();
              speak(SAMPLE);
            }}
            className="rounded-full border border-line bg-white px-3 py-1.5 text-ink focus:border-lagoon focus:outline-none focus:ring-2 focus:ring-lagoon/30"
          >
            {voices.map((v) => (
              <option key={v.voiceURI} value={v.voiceURI}>
                {v.name.replace(/\s*\(.*?\)\s*/g, " ").trim()}
              </option>
            ))}
          </select>
          <button type="button" onClick={() => speak(SAMPLE)} className="underline underline-offset-4 hover:text-ink">
            Coba dengar
          </button>
        </div>
      ) : (
        <p className="text-ink">Perangkat ini belum punya suara Bahasa Indonesia offline, jadi tombol dengar disembunyikan.</p>
      )}
      <details className="mt-2">
        <summary className="cursor-pointer select-none underline-offset-4 hover:text-ink hover:underline">
          Mau suara perempuan yang lebih natural? Gratis, unduh di perangkatmu
        </summary>
        <ul className="mt-2 list-disc space-y-1 pl-5 leading-relaxed">
          <li>
            <strong className="text-ink">iPhone/iPad:</strong> Pengaturan → Aksesibilitas → Konten Lisan → Suara → Bahasa
            Indonesia → unduh <strong className="text-ink">Damayanti (Ditingkatkan)</strong>.
          </li>
          <li>
            <strong className="text-ink">Android:</strong> Setelan → cari &ldquo;Output text-to-speech&rdquo; → Speech Services
            by Google → Instal data suara → Bahasa Indonesia, lalu pilih suara perempuan.
          </li>
          <li>
            <strong className="text-ink">Windows:</strong> Setelan → Waktu &amp; bahasa → Ucapan → Tambahkan suara → Bahasa
            Indonesia (suara offline Windows saat ini laki-laki).
          </li>
        </ul>
        <p className="mt-2">
          Suara &ldquo;online&rdquo; dari Google/Microsoft sengaja tidak dipakai karena teks yang dibacakan akan dikirim ke
          server mereka. Setelah mengunduh, muat ulang halaman ini.
        </p>
      </details>
    </div>
  );
}
