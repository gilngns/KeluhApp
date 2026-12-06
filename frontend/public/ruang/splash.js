// Particle morph splash: particles fly in to build the old logo, then swirl across and recolour into the new logo.
(function () {
  var s = document.getElementById('splash');
  try {
    var mode = localStorage.getItem('keluh-theme');
    if (mode === 'blue' || mode === 'dark') document.documentElement.classList.add('dark'); // old 'dark' value -> blue
  } catch (e) {}
  // Muat gambar Nuvo + font ikon selagi splash/awan tampil, supaya setelahnya tidak ada yang muncul belakangan.
  // Tetap jalan walau splash dilewati (datang lewat transisi nuvo). Paling lama 6 dtk, internet lambat tidak menahan app.
  var hemat = document.documentElement.classList.contains('hemat'); // HP lemah, lihat nuvo-transisi.js
  var GAMBAR = ['bahagia', 'berpikir', 'berselimut', 'headphone', 'lega', 'memeluk', 'mengantuk', 'mengintip', 'menyapa',
    'menyemangati', 'sedih'].map(function (n) { return '/maskot/' + n + '.webp'; })
    .concat(hemat ? '/media/nuvo-loading-diam.webp' : '/media/nuvo-loading.webp');
  var siap = Promise.race([
    Promise.all(GAMBAR.map(function (u) {
      return new Promise(function (ok) { var i = new Image(); i.onload = i.onerror = ok; i.src = u; });
    }).concat(new Promise(function (ok) {
      if (!document.fonts || !document.fonts.load) return ok();
      // stylesheet ikon di index.html dimuat tertunda, jadi cek lagi tiap ada font selesai dimuat
      function cek() { document.fonts.load('24px "Material Symbols Outlined"', 'home').then(function (f) { if (f.length) ok(); }); }
      cek();
      document.fonts.addEventListener('loadingdone', cek);
    }))),
    new Promise(function (ok) { setTimeout(ok, 6000); })
  ]);

  if (!s) return;
  // Logo pembuka cukup sekali per sesi aplikasi; pindah dari Beranda/Statistik ke Curhat tidak mengulangnya
  try {
    if (sessionStorage.getItem('keluh-ruang-splash')) return s.remove();
    sessionStorage.setItem('keluh-ruang-splash', '1');
  } catch (e) { /* mode privat: tampilkan saja */ }
  // datang lewat transisi nuvo: animasi logo sudah diputar di tengah nuvo
  if (window.__keluhNuvoDatang || document.documentElement.classList.contains('nuvo-datang')) return s.remove();
  if (hemat || matchMedia('(prefers-reduced-motion: reduce)').matches) return s.remove(); // animasi partikel berat di HP lemah

  var done = false;
  function close() {
    if (done) return;
    done = true;
    s.classList.add('out');
    setTimeout(function () { s.remove(); }, 450);
  }
  s.addEventListener('click', close);

  var canvas = s.querySelector('canvas');
  var ctx = canvas.getContext('2d');
  var oldImg = s.querySelector('.logo-old');
  var finalImg = s.querySelector('.logo-new');
  var word = s.querySelector('.wordmark');

  var W = innerWidth, H = innerHeight; // ukuran saat mulai; semua koordinat partikel dihitung dari sini

  var S = Math.round(Math.min(W * 0.62, 260));        // logo box size
  var cx = W / 2, cy = H / 2 - 30;
  var ox = cx - S / 2, oy = cy - S / 2;
  finalImg.style.width = finalImg.style.height = oldImg.style.width = oldImg.style.height = S + 'px';

  // Ukuran layar bisa berubah sesudah skrip jalan (zoom browser baru diterapkan, jendela dimaksimalkan,
  // HP diputar), jadi dicek tiap bingkai; kalau berubah, seluruh animasi digeser agar tetap di tengah.
  var dpr, vw, vh, dx, dy;
  function fit() {
    var d = Math.min(devicePixelRatio || 1, 1.5);
    if (innerWidth === vw && innerHeight === vh && d === dpr) return;
    vw = innerWidth; vh = innerHeight; dpr = d;
    dx = (vw - W) / 2; dy = (vh - H) / 2;
    canvas.width = vw * dpr; canvas.height = vh * dpr;
    canvas.style.width = vw + 'px'; canvas.style.height = vh + 'px';
    finalImg.style.left = oldImg.style.left = (ox + dx) + 'px';
    finalImg.style.top = oldImg.style.top = (oy + dy) + 'px';
    word.style.top = (oy + dy + S + 18) + 'px';
  }
  fit();

  // Timeline (ms): particles gather -> detailed logo shown solid -> breaks into particles -> simple logo.
  var ASSEMBLE = 900, ASSEMBLE_JITTER = 350;
  var OLD_SOLID_AT = 1250, SWAP = 200;
  var MORPH_AT = 2050, MORPH = 1000, MORPH_WAVE = 380;
  var RESOLVE_AT = 3400, END_AT = 4350;

  function load(src) {
    return new Promise(function (ok, fail) {
      var i = new Image();
      i.onload = function () { if (i.decode) i.decode().then(function () { ok(i); }, function () { ok(i); }); else ok(i); };
      i.onerror = fail;
      i.src = src;
    });
  }

  // Sample opaque pixels of a logo on a grid -> list of {x, y, r, g, b}.
  function sample(img, step) {
    var c = document.createElement('canvas');
    c.width = c.height = S;
    var g = c.getContext('2d');
    g.drawImage(img, 0, 0, S, S);
    var d = g.getImageData(0, 0, S, S).data, pts = [];
    for (var y = 0; y < S; y += step) {
      for (var x = 0; x < S; x += step) {
        var i = (y * S + x) * 4;
        if (d[i + 3] > 140) pts.push({ x: ox + x, y: oy + y, r: d[i], g: d[i + 1], b: d[i + 2] });
      }
    }
    return pts;
  }

  // Tadpole particle shape (unit size: head radius 1 at 0,0 facing +x).
  // Head and tail as one path so each particle is a single fill (perf: thousands per frame).
  var BODY = new Path2D('M-0.77-0.64A1 1 0 1 1-0.77 0.64C-1.6 0.55-2.4 0.5-3.4 0.25C-2.4 0.05-1.6-0.4-0.77-0.64Z');

  // Draw one tadpole at (x, y), facing its movement (vx, vy); when still it keeps facing `rest` (radians).
  function drawTadpole(c, x, y, vx, vy, rest, r, cr, cg, cb, phase) {
    var moving = vx * vx + vy * vy > 0.02;
    var ang = moving ? Math.atan2(vy, vx) + Math.sin(phase) * 0.25 : rest;
    var cos = Math.cos(ang) * r * dpr, sin = Math.sin(ang) * r * dpr;
    c.setTransform(cos, sin, -sin, cos, (x + dx) * dpr, (y + dy) * dpr);
    c.fillStyle = 'rgb(' + (cr | 0) + ',' + (cg | 0) + ',' + (cb | 0) + ')';
    c.fill(BODY);
  }

  function byAngle(p, q) { return Math.atan2(p.y - cy, p.x - cx) - Math.atan2(q.y - cy, q.x - cx); }
  function pad(list, n) { while (list.length < n) list.push(list[(Math.random() * list.length) | 0]); return list; }
  function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }
  function easeInOut(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }

  Promise.all([load('icons/logo-a.svg'), load('icons/logo-b.svg')]).then(function (imgs) {
    var step = Math.max(6, Math.round(S / 40));
    var A = sample(imgs[0], step), B = sample(imgs[1], step);
    if (!A.length || !B.length) return close();
    var n = Math.max(A.length, B.length);
    // Pair by angle around the centre so particles sweep around instead of crossing randomly.
    A = pad(A, n).sort(byAngle); B = pad(B, n).sort(byAngle);

    var R = Math.max(W, H) * 0.7, half = S / 2;
    var P = A.map(function (a, i) {
      var b = B[i], ang = Math.random() * Math.PI * 2, rad = R * (0.5 + Math.random() * 0.6);
      return {
        a: a, b: b,
        sx: cx + Math.cos(ang) * rad, sy: cy + Math.sin(ang) * rad,
        d1: Math.random() * ASSEMBLE_JITTER,
        d2: Math.hypot(a.x - cx, a.y - cy) / half * MORPH_WAVE + Math.random() * 120,
        swirl: (Math.random() - 0.5) * S * 0.9,
        tw: Math.random() * 6.28,
        size: 0.8 + Math.random() * 0.45,
        inAng: Math.atan2(a.y - (cy + Math.sin(ang) * rad), a.x - (cx + Math.cos(ang) * rad)),
        outAng: Math.atan2(b.y - a.y, b.x - a.x)
      };
    });
    var head = step * 0.42;
    var t0 = 0, resolved = false;
    var out = { x: 0, y: 0, r: 0, g: 0, b: 0, alpha: 0 }, prev = { x: 0, y: 0 };

    // Where particle p is at time t (writes into o).
    function posAt(p, t, o) {
      var a = p.a, b = p.b, e, k;
      if (t < MORPH_AT) {
        e = easeOut(clamp01((t - p.d1) / ASSEMBLE));
        k = Math.sin(Math.PI * e) * 0.5;
        // perpendicular push gives the incoming stream a curve
        o.x = p.sx + (a.x - p.sx) * e - (a.y - p.sy) / R * p.swirl * k;
        o.y = p.sy + (a.y - p.sy) * e + (a.x - p.sx) / R * p.swirl * k;
        o.r = a.r; o.g = a.g; o.b = a.b; o.alpha = e; o.rest = p.inAng;
      } else {
        e = easeInOut(clamp01((t - MORPH_AT - p.d2) / MORPH));
        k = Math.sin(Math.PI * e);
        var dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1;
        o.x = a.x + dx * e - dy / len * p.swirl * k * 0.6;
        o.y = a.y + dy * e + dx / len * p.swirl * k * 0.6;
        // burst outward mid-flight, then pull back in
        o.x += (o.x - cx) * 0.35 * k; o.y += (o.y - cy) * 0.35 * k;
        o.r = a.r + (b.r - a.r) * e; o.g = a.g + (b.g - a.g) * e; o.b = a.b + (b.b - a.b) * e;
        o.alpha = 1; o.rest = e > 0 ? p.outAng : p.inAng;
      }
      return o;
    }

    function frame(now) {
      if (done) return;
      if (!t0) t0 = now;
      var t = now - t0;
      fit();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, vw, vh);
      // Particles hide while the solid detailed logo is on screen, then take over again to transform.
      var vis = t < MORPH_AT
        ? 1 - clamp01((t - OLD_SOLID_AT) / SWAP)
        : clamp01((t - MORPH_AT) / SWAP) * (1 - clamp01((t - RESOLVE_AT - 150) / 450));

      for (var i = 0; vis > 0 && i < n; i++) {
        var p = P[i];
        posAt(p, t - 32, prev);
        var o = posAt(p, t, out);
        ctx.globalAlpha = o.alpha * vis;
        drawTadpole(ctx, o.x, o.y, o.x - prev.x, o.y - prev.y, o.rest, head * p.size, o.r, o.g, o.b, t / 90 + p.tw);
      }

      oldImg.classList.toggle('show', t >= OLD_SOLID_AT && t < MORPH_AT);
      if (!resolved && t >= RESOLVE_AT) {
        resolved = true;
        finalImg.classList.add('show');
        setTimeout(function () { word.classList.add('show'); }, 150);
      }
      if (t >= END_AT) return siap.then(close); // tunggu gambar & ikon siap (maks 6 dtk sejak dibuka)
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }).catch(close);
})();
