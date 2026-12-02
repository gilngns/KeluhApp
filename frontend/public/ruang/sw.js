// Bump CACHE when shipping changes so clients drop the old shell.
var CACHE = 'keluh-v43';
var SHELL = ['./', 'index.html', 'ruang.css', 'app.js', 'splash.js', 'caption.js', 'stt-local.js', 'stt-worker.js', 'manifest.webmanifest', 'icons/logo-a.svg', 'icons/logo-b.svg', 'icons/icon-192.png', 'icons/icon-512.png'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return c.addAll(SHELL.map(function (u) { return new Request(u, { cache: 'reload' }); }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

// Network first so updates show up, cache as offline fallback (also caches Tailwind CDN + Google Fonts).
self.addEventListener('fetch', function (e) {
  if (e.request.method !== 'GET') return;
  var url = new URL(e.request.url);
  // Only cache our own files + the page's CDN styles/fonts. The voice model (~77 MB) and its runtime are
  // cached by transformers.js itself; copying them here would double the storage.
  if (url.origin !== self.location.origin && !/^(cdn\.tailwindcss\.com|fonts\.googleapis\.com|fonts\.gstatic\.com)$/.test(url.hostname)) return;
  // Own files always revalidate with the server, so a stale HTTP cache can't serve an old app after an update.
  var sameOrigin = url.origin === self.location.origin;
  e.respondWith(
    fetch(e.request, sameOrigin ? { cache: 'no-cache' } : undefined).then(function (res) {
      var copy = res.clone();
      caches.open(CACHE).then(function (c) { c.put(e.request, copy); });
      return res;
    }).catch(function () {
      return caches.match(e.request).then(function (hit) {
        return hit || (e.request.mode === 'navigate' ? caches.match('index.html') : Response.error());
      });
    })
  );
});
