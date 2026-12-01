/**
 * Catatan ringan di browser (localStorage). Disengaja minimal agar tetap sejalan dengan prinsip privasi:
 * hanya WAKTU sesi, SKOR stres akhir, dan apakah jeda berhasil diambil. Tidak ada transkrip, rekaman,
 * atau isi cerita. Tidak pernah dikirim ke server. Bisa dihapus kapan saja lewat clearMoments().
 */

const KEY = "echomirror.momen.v1";
const MAX = 200;

export interface Moment {
  /** epoch ms saat hasil sesi muncul; sekaligus id */
  t: number;
  /** Skor Stres Akhir 0–100 */
  final: number;
  /** jeda rem belanja diselesaikan sampai habis */
  paused?: boolean;
}

export interface MomentSummary {
  sessions: number;
  pauses: number;
  /** Pola ringan; null bila sesi masih sedikit */
  pattern: string | null;
}

function read(): Moment[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = JSON.parse(window.localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(raw) ? raw.filter((m) => typeof m?.t === "number" && typeof m?.final === "number") : [];
  } catch {
    return [];
  }
}

function write(ms: Moment[]) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(ms.slice(-MAX)));
  } catch {
    /* mode privat / penyimpanan penuh: catatan ringan memang opsional */
  }
}

export function loadMoments(): Moment[] {
  return read();
}

export function recordSession(t: number, final: number) {
  const ms = read();
  const i = ms.findIndex((m) => m.t === t);
  if (i >= 0) ms[i] = { ...ms[i], final: Math.round(final) };
  else ms.push({ t, final: Math.round(final) });
  write(ms);
}

export function markPaused(t: number) {
  const ms = read();
  const m = ms.find((x) => x.t === t);
  if (m) m.paused = true;
  else ms.push({ t, final: 0, paused: true });
  write(ms);
}

export function clearMoments() {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    /* abaikan */
  }
}

const BUCKETS: [number, number, string][] = [
  [0, 5, "dini hari (00.00–05.00)"],
  [5, 11, "pagi (05.00–11.00)"],
  [11, 15, "siang (11.00–15.00)"],
  [15, 18, "sore (15.00–18.00)"],
  [18, 24, "malam (18.00–24.00)"],
];

function bucket(t: number) {
  const h = new Date(t).getHours();
  return BUCKETS.find(([a, b]) => h >= a && h < b)?.[2] ?? "";
}

export function summarize(ms: Moment[]): MomentSummary {
  const pauses = ms.filter((m) => m.paused).length;
  let pattern: string | null = null;
  const tense = ms.filter((m) => m.final >= 40);
  if (ms.length >= 3 && tense.length >= 2) {
    const count = new Map<string, number>();
    tense.forEach((m) => count.set(bucket(m.t), (count.get(bucket(m.t)) ?? 0) + 1));
    const [top, n] = [...count.entries()].sort((a, b) => b[1] - a[1])[0];
    if (n >= 2) pattern = `Ketegangan paling sering muncul di ${top}.`;
  }
  return { sessions: ms.length, pauses, pattern };
}
