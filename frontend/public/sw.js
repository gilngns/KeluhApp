/* Service worker Keluh: hanya menyimpan CANGKANG aplikasi (HTML, JS/CSS, font, ikon) agar terbuka cepat di HP.
 *
 * Yang TIDAK PERNAH masuk cache:
 *  - apa pun di /api/ (rekaman audio, transkrip, skor, hasil analisis, sesi)
 *  - semua request selain GET (upload rekaman memakai POST)
 *  - request ke origin lain (mis. API di domain/port berbeda saat development)
 *  - blob:, data:, dan media stream mikrofon (tidak lewat fetch sama sekali)
 */
const VERSION = "keluh-shell-v26";
const SHELL = ["/", "/ruang/index.html", "/ruang/ruang.css", "/tentang/", "/pasang/", "/manifest.webmanifest", "/favicon.svg", "/icons/icon-192.png", "/icons/icon-512.png", "/logo-keluh.svg", "/logo-b.svg", "/nuvo-transisi.js", "/nuvo/atas.webp", "/nuvo/bawah.webp"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(VERSION)
      .then((c) => c.addAll(SHELL))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

function isPrivate(url, request) {
  return request.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/");
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (isPrivate(url, request)) return; // biarkan browser menangani langsung, tanpa cache

  // Halaman: utamakan jaringan (versi terbaru), cadangan cangkang dari cache saat offline.
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone(); // clone sebelum body dibaca browser
            caches.open(VERSION).then((c) => c.put(request, copy));
          }
          return res;
        })
        .catch(() => caches.match(request).then((hit) => hit || caches.match("/"))),
    );
    return;
  }

  // Aset build Next.js (nama file berisi hash, tidak pernah berubah) + ikon/font: cache dulu.
  if (url.pathname.startsWith("/_next/static/") || url.pathname.startsWith("/icons/") || url.pathname === "/favicon.svg") {
    event.respondWith(
      caches.match(request).then(
        (hit) =>
          hit ||
          fetch(request).then((res) => {
            if (res.ok) {
              const copy = res.clone();
              caches.open(VERSION).then((c) => c.put(request, copy));
            }
            return res;
          }),
      ),
    );
  }
  // Selain itu: tidak disentuh.
});
