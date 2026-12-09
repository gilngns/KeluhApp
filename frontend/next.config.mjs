import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

const nextConfig = {
  outputFileTracingRoot: dirname(fileURLToPath(import.meta.url)),
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  reactStrictMode: true,
  poweredByHeader: false,
};

export default nextConfig;
