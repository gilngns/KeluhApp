// API untuk halaman Next (/tentang/). Ruang curhat punya sambungannya sendiri: public/ruang/api.js.
import type { About } from "./types";

// Produksi: kosong (frontend & API satu domain lewat Nginx). Dev: http://localhost:8000
const BASE = (process.env.NEXT_PUBLIC_API_BASE ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function call<T>(path: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { cache: "no-store" });
  } catch {
    throw new ApiError(0, "Server tidak bisa dihubungi. Periksa koneksi internetmu, lalu coba lagi.");
  }
  if (!res.ok) throw new ApiError(res.status, `Terjadi kesalahan (${res.status}).`);
  return res.json() as Promise<T>;
}

export function about() {
  return call<About>("/api/about");
}
