import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Kunci root ke folder frontend/ agar lockfile lain di folder induk tidak dianggap root workspace.
  outputFileTracingRoot: dirname(fileURLToPath(import.meta.url)),
  // Build statis (folder out/) yang disajikan Nginx: tidak ada proses Node di VPS,
  // hemat ~150 MB RAM untuk Whisper & Ollama.
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  reactStrictMode: true,
  poweredByHeader: false,
};

export default nextConfig;
