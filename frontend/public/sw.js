/* Service worker Keluh (satu-satunya, scope "/"): hanya menyimpan CANGKANG aplikasi (HTML, JS/CSS, font, ikon)
 * agar terbuka cepat di HP dan tampilannya tetap bisa dibuka tanpa internet.
 *
 * Yang TIDAK PERNAH masuk cache:
 *  - apa pun di /api/ (rekaman audio, transkrip, skor, hasil analisis, sesi)
 *  - semua request selain GET (upload rekaman memakai POST)
 *  - request ke origin lain (API di port berbeda saat development), kecuali Google Fonts
 *  - model suara di perangkat (±80 MB): sudah disimpan sendiri oleh transformers.js
 *  - blob:, data:, dan media stream mikrofon (tidak lewat fetch sama sekali)
 */
const VERSION = "keluh-shell-v30"; // naikkan setiap daftar cangkang berubah
const RUANG = ["index.html", "ruang.css", "app.js", "api.js", "hasil.js", "splash.js", "caption.js", "stt-local.js", "stt-worker.js", "icons/logo-a.svg", "icons/logo-b.svg"].map((f) => "/ruang/" + f);
const SHELL = ["/", "/tentang/", "/pasang/", "/manifest.webmanifest", "/favicon.svg", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/apple-touch-icon.png", "/logo-keluh.svg", "/logo-b.svg", "/nuvo-transisi.js", "/nuvo/atas.webp", "/nuvo/bawah.webp", ...RUANG];
const FONT = /^fonts\.(googleapis|gstatic)\.com$/;
// Di localhost nama berkas build tidak selalu berubah (next dev): selalu utamakan jaringan.
const LOKAL = /^(localhost|127\.0\.0\.1)$/.test(self.location.hostname);

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(VERSION)
      .then((c) => c.addAll(SHELL.map((u) => new Request(u, { cache: "reload" }))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      // hanya cache cangkang milik kita yang dibuang; cache model suara (transformers.js) dibiarkan
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("keluh-") && k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

function isPrivate(url, request) {
  if (request.method !== "GET") return true;
  if (url.origin !== self.location.origin) return !FONT.test(url.hostname);
  return url.pathname.startsWith("/api/");
}

function simpan(request, res) {
  if (res.ok || res.type === "opaque") {
    const copy = res.clone(); // clone sebelum body dibaca browser
    caches.open(VERSION).then((c) => c.put(request, copy));
  }
  return res;
}

const cacheDulu = (request) => caches.match(request).then((hit) => hit || fetch(request).then((res) => simpan(request, res)));

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (isPrivate(url, request)) return; // biarkan browser menangani langsung, tanpa cache

  // Halaman: utamakan jaringan (versi terbaru), cadangan cangkang dari cache saat offline.
  if (request.mode === "navigate") {
    const cadangan = url.pathname.startsWith("/ruang") ? "/ruang/index.html" : "/";
    event.respondWith(
      fetch(request)
        .then((res) => simpan(request, res))
        .catch(() => caches.match(request, { ignoreSearch: true }).then((hit) => hit || caches.match(cadangan))),
    );
    return;
  }

  // Ruang curhat (berkas tanpa hash di nama): utamakan jaringan agar pembaruan langsung terpakai.
  if (url.origin === self.location.origin && (url.pathname.startsWith("/ruang/") || (LOKAL && url.pathname.startsWith("/_next/")))) {
    event.respondWith(
      fetch(request, { cache: "no-cache" })
        .then((res) => simpan(request, res))
        .catch(() => caches.match(request).then((hit) => hit || Response.error())),
    );
    return;
  }

  // Aset build Next.js (nama berhash), ikon, maskot, dan font: cache dulu.
  if (FONT.test(url.hostname) || /^\/(_next\/static|icons|maskot|nuvo)\//.test(url.pathname) || url.pathname === "/favicon.svg") {
    event.respondWith(cacheDulu(request));
  }
  // Selain itu: tidak disentuh.
});
