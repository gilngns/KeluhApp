import type { Support } from "@/lib/types";

const FALLBACK: Support = {
  title: "Kamu tidak harus menghadapinya sendirian",
  message:
    "Sepertinya kamu sedang menanggung sesuatu yang sangat berat. Keluh hanyalah alat refleksi, bukan pengganti bantuan profesional. Bicara dengan konselor bisa membantu, dan layanannya gratis.",
  contacts: [
    { name: "Healing119 (Kemenkes), 24 jam", value: "119 ext 8", href: "tel:119" },
    { name: "Healing119, chat & telepon online", value: "healing119.id", href: "https://www.healing119.id/" },
    { name: "Keadaan darurat", value: "112", href: "tel:112" },
  ],
};

export default function SupportBanner({ support }: { support: Support | null }) {
  const s = support ?? FALLBACK;
  return (
    <section role="alert" className="rounded-2xl bg-ink p-6 text-white md:p-8">
      <h2 className="font-display text-2xl font-semibold">{s.title}</h2>
      <p className="mt-2 max-w-2xl leading-relaxed text-white/85">{s.message}</p>
      <ul className="mt-5 flex flex-wrap gap-3">
        {s.contacts.map((c) => (
          <li key={c.value}>
            <a
              href={c.href}
              target={c.href.startsWith("http") ? "_blank" : undefined}
              rel="noreferrer"
              className="inline-flex flex-col rounded-xl bg-white/10 px-4 py-2.5 transition-colors hover:bg-white/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
            >
              <span className="font-display text-lg font-semibold">{c.value}</span>
              <span className="text-sm text-white/75">{c.name}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
