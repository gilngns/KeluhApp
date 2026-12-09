const VERSION = "keluh-shell-v69";
const RUANG = ["index.html", "beranda.html", "statistik.html", "ruang.css", "app.js", "api.js", "hasil.js", "baterai.js", "nav.js", "splash.js", "stt-local.js", "icons/logo-a.svg", "icons/logo-b.svg"].map((f) => "/ruang/" + f);
const SHELL = ["/", "/tentang/", "/pasang/", "/manifest.webmanifest", "/favicon.svg", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/apple-touch-icon.png", "/logo-keluh.svg", "/logo-b.svg", "/nuvo-transisi.js", "/nuvo/atas.webp", "/nuvo/bawah.webp", ...RUANG];
const FONT = /^fonts\.(googleapis|gstatic)\.com$/;
const LOKAL = /^(localhost|127\.0\.0\.1)$/.test(self.location.hostname);

self.addEventListener("install", (event) => {
  if (LOKAL) return event.waitUntil(self.skipWaiting());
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
    const copy = res.clone();
    caches.open(VERSION).then((c) => c.put(request, copy));
  }
  return res;
}

const cacheDulu = (request) => caches.match(request).then((hit) => hit || fetch(request).then((res) => simpan(request, res)));

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (isPrivate(url, request)) return;

  if (request.mode === "navigate") {
    const cadangan = url.pathname.startsWith("/ruang") ? "/ruang/index.html" : "/";
    event.respondWith(
      fetch(request)
        .then((res) => simpan(request, res))
        .catch(() => caches.match(request, { ignoreSearch: true }).then((hit) => hit || caches.match(cadangan))),
    );
    return;
  }

  if (url.origin === self.location.origin && (url.pathname.startsWith("/ruang/") || (LOKAL && url.pathname.startsWith("/_next/")))) {
    event.respondWith(
      fetch(request, { cache: "no-cache" })
        .then((res) => simpan(request, res))
        .catch(() => caches.match(request).then((hit) => hit || Response.error())),
    );
    return;
  }

  if (!LOKAL && (FONT.test(url.hostname) || /^\/(_next\/static|icons|maskot|nuvo)\//.test(url.pathname) || url.pathname === "/favicon.svg")) {
    event.respondWith(cacheDulu(request));
  }
});
