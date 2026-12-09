const VERSION = "keluh-shell-v71";
const ROOM = ["index.html", "beranda.html", "statistik.html", "ruang.css", "app.js", "api.js", "result.js", "battery.js", "nav.js", "splash.js", "stt-local.js", "icons/logo-a.svg", "icons/logo-b.svg"].map((f) => "/ruang/" + f);
const SHELL = ["/", "/tentang/", "/pasang/", "/manifest.webmanifest", "/favicon.svg", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/apple-touch-icon.png", "/logo-keluh.svg", "/logo-b.svg", "/nuvo-transition.js", "/nuvo/atas.webp", "/nuvo/bawah.webp", ...ROOM];
const FONT = /^fonts\.(googleapis|gstatic)\.com$/;
const LOCAL = /^(localhost|127\.0\.0\.1)$/.test(self.location.hostname);

self.addEventListener("install", (event) => {
  if (LOCAL) return event.waitUntil(self.skipWaiting());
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

function save(request, res) {
  if (res.ok || res.type === "opaque") {
    const copy = res.clone();
    caches.open(VERSION).then((c) => c.put(request, copy));
  }
  return res;
}

const cacheFirst = (request) => caches.match(request).then((hit) => hit || fetch(request).then((res) => save(request, res)));

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (isPrivate(url, request)) return;

  if (request.mode === "navigate") {
    const fallback = url.pathname.startsWith("/ruang") ? "/ruang/index.html" : "/";
    event.respondWith(
      fetch(request)
        .then((res) => save(request, res))
        .catch(() => caches.match(request, { ignoreSearch: true }).then((hit) => hit || caches.match(fallback))),
    );
    return;
  }

  if (url.origin === self.location.origin && (url.pathname.startsWith("/ruang/") || (LOCAL && url.pathname.startsWith("/_next/")))) {
    event.respondWith(
      fetch(request, { cache: "no-cache" })
        .then((res) => save(request, res))
        .catch(() => caches.match(request).then((hit) => hit || Response.error())),
    );
    return;
  }

  if (!LOCAL && (FONT.test(url.hostname) || /^\/(_next\/static|icons|maskot|nuvo)\//.test(url.pathname) || url.pathname === "/favicon.svg")) {
    event.respondWith(cacheFirst(request));
  }
});
