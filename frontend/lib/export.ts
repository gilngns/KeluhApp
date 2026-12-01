import type { Mirror, Reframe, Transcript, VocalResult } from "./types";

export interface ExportData {
  date: Date;
  vocal: VocalResult;
  transcript: Transcript;
  reframe: Reframe | null;
  mirror: Mirror | null;
  ownReframes: Record<number, string>;
}

export function toMarkdown(d: ExportData): string {
  const tanggal = d.date.toLocaleString("id-ID", { dateStyle: "full", timeStyle: "short" });
  const lines: string[] = [
    `# Refleksi EchoMirror`,
    ``,
    `${tanggal}`,
    ``,
    `## Suara dan kata`,
    ``,
    `- Tekanan nada suara: **${Math.round(d.vocal.stress)}/100** (emosi dominan: ${d.vocal.dominant_label})`,
  ];
  if (d.mirror) {
    lines.push(
      `- Beban isi kata-kata: **${Math.round(d.mirror.text)}/100**`,
      `- Skor stres akhir: **${Math.round(d.mirror.final)}/100** (${d.mirror.final_level}; 40% suara + 60% kata)`,
      ``,
      `> ${d.mirror.insight}`,
    );
  }
  if (d.reframe?.summary) lines.push(``, d.reframe.summary);
  lines.push(``, `## Yang kamu ceritakan`, ``, d.transcript.text || "_(tidak ada kata yang terdeteksi)_");

  if (d.reframe?.findings.length) {
    lines.push(``, `## Pola pikir yang terdeteksi`);
    d.reframe.findings.forEach((f, i) => {
      lines.push(``, `### ${i + 1}. ${f.name}`, ``, `> “${f.quote}”`, ``, f.explanation);
      if (f.reframe) lines.push(``, `**Sudut pandang lain:** ${f.reframe}`);
      lines.push(``, `**Pertanyaan pemandu:** ${f.question}`);
      const own = d.ownReframes[i]?.trim();
      if (own) lines.push(``, `**Versiku sendiri:** ${own}`);
    });
  }
  if (d.reframe) {
    lines.push(``, `## Untuk direnungkan`, ``, d.reframe.reflection_question, ``, `## Satu langkah kecil hari ini`, ``, d.reframe.small_step);
  }
  if (d.mirror?.shield.active) {
    const s = d.mirror.shield;
    lines.push(``, `## Rem jeda belanja`, ``, `Beri jeda ${s.pause_minutes} menit sebelum checkout.`);
    if (s.trigger) lines.push(``, `Yang mungkin memicu: ${s.trigger}`);
    lines.push(``, ...s.questions.map((q) => `- [ ] ${q}`), ``, `**Coba ini dulu:** ${s.alternative}`);
  }
  lines.push(
    ``,
    `---`,
    `_Dibuat oleh EchoMirror. Ini alat refleksi diri, bukan diagnosis. Jika kamu butuh dukungan, hubungi Healing119 (119 ext 8) atau healing119.id._`,
    ``,
  );
  return lines.join("\n");
}

export function downloadText(filename: string, text: string, mime = "text/markdown;charset=utf-8"): void {
  const url = URL.createObjectURL(new Blob([text], { type: mime }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function fileStamp(date: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${p(date.getMonth() + 1)}-${p(date.getDate())}_${p(date.getHours())}${p(date.getMinutes())}`;
}
