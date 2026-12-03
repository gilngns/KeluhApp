// Persetujuan sebelum rekaman suara dikirim ke server. Berlaku selama tab ini terbuka (sessionStorage):
// perangkat bisa dipakai bergantian, jadi tidak disimpan permanen. Server memeriksa ulang di tiap sesi.
// Samakan dengan CONSENT_VERSION di backend/app/consent.py. Naikkan setiap isi persetujuan berubah.
export const CONSENT_VERSION = "audio-3";
const KEY = `keluh.persetujuan.${CONSENT_VERSION}`;
const SESSIONS = "keluh.persetujuan.sesi";

let memory = false; // cadangan bila penyimpanan browser diblokir

export function hasConsent(): boolean {
  try {
    return memory || window.sessionStorage.getItem(KEY) === "setuju";
  } catch {
    return memory;
  }
}

export function grantConsent(): void {
  memory = true;
  try {
    window.sessionStorage.setItem(KEY, "setuju");
  } catch {
    /* cukup di memori */
  }
}

export function revokeConsent(): void {
  memory = false;
  try {
    window.sessionStorage.removeItem(KEY);
  } catch {
    /* tidak ada yang tersimpan */
  }
}

let sent: string[] = []; // sesi yang sudah dikirimi persetujuan, agar bisa dihapus saat persetujuan dibatalkan

export function sessionIds(): string[] {
  try {
    const raw = JSON.parse(window.sessionStorage.getItem(SESSIONS) ?? "[]");
    return [...new Set([...sent, ...(Array.isArray(raw) ? raw.filter((x) => typeof x === "string") : [])])];
  } catch {
    return sent;
  }
}

export function rememberSession(id: string): void {
  sent = [...new Set([...sessionIds(), id])];
  try {
    window.sessionStorage.setItem(SESSIONS, JSON.stringify(sent));
  } catch {
    /* cukup di memori */
  }
}

export function forgetSessions(): void {
  sent = [];
  try {
    window.sessionStorage.removeItem(SESSIONS);
  } catch {
    /* tidak ada yang tersimpan */
  }
}
