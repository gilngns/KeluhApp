import { CONSENT_VERSION, forgetSessions, hasConsent, rememberSession, revokeConsent, sessionIds } from "./consent";
import type { About, AnalyzeResponse, ReframeResponse, VoiceState } from "./types";

// Produksi: kosong (frontend & API satu domain lewat Nginx). Dev: http://localhost:8000
const BASE = (process.env.NEXT_PUBLIC_API_BASE ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { cache: "no-store", ...init });
  } catch {
    throw new ApiError(0, "Server tidak bisa dihubungi. Periksa koneksi internetmu, lalu coba lagi.");
  }
  if (!res.ok) {
    let detail = `Terjadi kesalahan (${res.status}).`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* body bukan JSON */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export function createSession() {
  return call<{ session_id: string; ttl: number }>("/api/sessions", { method: "POST" });
}

const NEEDS_CONSENT = "Setujui dulu pengiriman suara sebelum merekam.";

/** Satu-satunya jalan audio keluar dari perangkat. Persetujuan dicatat di server dulu; tanpa itu tidak ada unggahan. */
export async function analyze(sessionId: string, audio: Blob) {
  if (!hasConsent()) throw new ApiError(403, NEEDS_CONSENT);
  await call(`/api/sessions/${sessionId}/consent`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ version: CONSENT_VERSION, agree: true }),
  });
  rememberSession(sessionId);
  if (!hasConsent()) throw new ApiError(403, NEEDS_CONSENT); // dibatalkan selagi menunggu
  const form = new FormData();
  const ext = audio.type.includes("mp4") ? "m4a" : audio.type.includes("ogg") ? "ogg" : "webm";
  form.append("audio", audio, `rekaman.${ext}`);
  return call<AnalyzeResponse>(`/api/sessions/${sessionId}/analyze`, { method: "POST", body: form });
}

/** Batalkan persetujuan dan minta server menghapus teks serta hasil sesi yang dibuat dari tab ini. */
export async function withdrawConsent() {
  revokeConsent();
  const ids = sessionIds();
  forgetSessions();
  const done = await Promise.allSettled(ids.map((id) => endSession(id)));
  return done.every((r) => r.status === "fulfilled");
}

export function reframe(sessionId: string) {
  return call<ReframeResponse>(`/api/sessions/${sessionId}/reframe`, { method: "POST" });
}

export function voice(sessionId: string) {
  return call<VoiceState>(`/api/sessions/${sessionId}/voice`);
}

/** Audio pesan utuh (WAV). Diputar dari memori (object URL), tidak disimpan di cache. */
export async function voiceAudio(sessionId: string): Promise<Blob> {
  const res = await fetch(`${BASE}/api/sessions/${sessionId}/voice/audio`, { cache: "no-store" });
  if (!res.ok) throw new ApiError(res.status, "Bagian pesan suara belum siap.");
  return res.blob();
}

export function endSession(sessionId: string, opts: { keepalive?: boolean } = {}) {
  return call<{ deleted: boolean }>(`/api/sessions/${sessionId}`, { method: "DELETE", keepalive: opts.keepalive });
}

export function about() {
  return call<About>("/api/about");
}
