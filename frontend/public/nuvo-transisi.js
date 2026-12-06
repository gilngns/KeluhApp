// Transisi nuvo antarhalaman (landing <-> ruang curhat).
// 1. Klik tautan: nuvo mulai menutup dan animasi logo (partikel berudu -> logo lama -> logo baru) langsung ikut muncul.
// 2. Setelah animasi logo selesai, pindah halaman.
// 3. Halaman tujuan dibuka tertutup nuvo dengan logo akhir; logo memudar bersamaan dengan nuvo membelah.
// Nuvo: gambar WebP transparan (public/nuvo/) yang dirender sekali dari gumpalan bergradasi + filter noise SVG.
// Animasinya hanya menggeser gambar (transform), jadi ringan dan mulus di HP maupun desktop.
// Tautan yang memicu: href="/ruang/index.html" atau atribut data-nuvo.
// Tangkap ajakan pasang PWA sedini mungkin. Chrome bisa mengirimnya sebelum React selesai hidrasi; kalau baru
// didengarkan dari lib/install.ts, event-nya terlewat dan tombol Pasang jatuh ke panduan titik tiga.
window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); window.__keluhPasang = e; });
(function () {
  var KEY = 'keluh-nuvo';
  var CLOSE_MS = 800, OPEN_MS = 1000;
  // HP lemah (RAM <= 2 GB, <= 4 inti, atau mode hemat data; HP 4 GB tetap dapat animasi): kelas `hemat` di <html> menghentikan hiasan yang bergerak terus
  // (app/globals.css, ruang/index.html), dan transisi + splash diperlakukan seperti "kurangi animasi".
  var hemat = (navigator.deviceMemory || 8) <= 2 || (navigator.hardwareConcurrency || 8) <= 4 ||
    !!(navigator.connection && navigator.connection.saveData);
  if (hemat) document.documentElement.classList.add('hemat');
  var reduce = hemat || matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Tiba lewat transisi? Tirai nuvo halaman tujuan dibuat dari CSS saja (pseudo-elemen <html>/<body>), jadi sudah
  // ikut terlukis di frame PERTAMA, sebelum <body> selesai di-parse. Dulu tirai dibuat lewat JS saat DOMContentLoaded,
  // sehingga ada jeda layar kosong 150-400 ms di antara dua halaman.
  var datang = false, pembuka = false;
  try {
    datang = sessionStorage.getItem(KEY) === '1'; sessionStorage.removeItem(KEY);
    // Masuk pertama ke situs (sekali per tab, bukan ruang curhat): tirai nuvo yang sama, tanpa logo, langsung membuka.
    if (!datang && location.pathname.indexOf('/ruang/') !== 0 && !sessionStorage.getItem('keluh-pembuka')) {
      sessionStorage.setItem('keluh-pembuka', '1');
      pembuka = datang = true;
    }
  } catch (e) {}
  if (datang && !reduce) {
    window.__keluhNuvoDatang = true;
    document.documentElement.classList.add('nuvo-datang', 'no-splash');
    var G = '#dfe5ef', E = 'cubic-bezier(.65,0,.25,1)';
    var dini = document.createElement('style');
    dini.id = 'nuvo-dini';
    dini.textContent =
      'html.nuvo-datang{background:' + G + '}' +
      'html.nuvo-datang:not(.nuvo-isi) body>*{visibility:hidden}' +
      'html.nuvo-datang #splash{display:none!important}' +
      // dua tepian nuvo: posisi & ukuran sama persis dengan .bank di tirai halaman asal
      'html.nuvo-datang::before,html.nuvo-datang::after{content:"";position:fixed;left:-12vw;right:-12vw;height:64vh;height:64dvh;z-index:9999;pointer-events:none;' +
      'background:url(/nuvo/atas.webp) no-repeat 50% 100%/cover;will-change:transform;transition:transform ' + OPEN_MS + 'ms ' + E + '}' +
      'html.nuvo-datang::before{top:0}' +
      'html.nuvo-datang::after{bottom:0;background-image:url(/nuvo/bawah.webp);background-position:50% 0}' +
      // latar abu di tengah + logo akhir (sama dengan akhir animasi logo di halaman asal)
      'html.nuvo-datang body::before{content:"";position:fixed;inset:0;z-index:9998;background:' + G + ';pointer-events:none;transition:opacity ' + OPEN_MS * 0.6 + 'ms ease}' +
      'html.nuvo-datang body::after{content:' + (pembuka ? 'none' : '""') + ';position:fixed;z-index:10000;left:50%;top:calc(50% - 24px);width:min(55vw,240px);height:min(55vw,240px);' +
      'transform:translate(-50%,-50%);background:url(/logo-b.svg) no-repeat center/contain;pointer-events:none;transition:opacity ' + OPEN_MS * 0.7 + 'ms ease}' +
      'html.nuvo-buka::before{transform:translate3d(0,-104%,0)}html.nuvo-buka::after{transform:translate3d(0,104%,0)}' +
      'html.nuvo-buka body::before,html.nuvo-buka body::after{opacity:0}';
    (document.head || document.documentElement).appendChild(dini);
  }

  var css =
    '#nuvo-tirai{position:fixed;inset:0;z-index:9999;pointer-events:none;overflow:hidden}' +
    '#nuvo-tirai.aktif{pointer-events:auto}' +
    '#nuvo-tirai .bank{position:absolute;left:-12vw;right:-12vw;height:64vh;height:64dvh;will-change:transform;backface-visibility:hidden}' +
    '#nuvo-tirai .atas{top:0;transform:translate3d(0,-104%,0)}' +
    '#nuvo-tirai .bawah{bottom:0;transform:translate3d(0,104%,0)}' +
    '#nuvo-tirai.tutup .atas,#nuvo-tirai.tutup .bawah{transform:translate3d(0,0,0)}' +
    '#nuvo-tirai .bank img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 100%;pointer-events:none;user-select:none}' +
    '#nuvo-tirai .bawah img{object-position:50% 0}' +
    '#nuvo-tirai .logo-anim{position:absolute;inset:0;opacity:0;transition:opacity .35s ease;will-change:opacity}' +
    '#nuvo-tirai .logo-anim.tampil{opacity:1}' +
    '#nuvo-tirai .logo-anim canvas{position:absolute;inset:0}' +
    '#nuvo-tirai .logo-anim img{position:absolute;opacity:0;transition:opacity .3s ease;will-change:opacity}' +
    '#nuvo-tirai .logo-anim img.show{opacity:1}';

  // Gambar nuvo dimuat & di-decode lebih dulu supaya saat menutup tidak ada frame kosong.
  var NUVO = ['/nuvo/atas.webp', '/nuvo/bawah.webp'];
  var nuvoSiap = Promise.all(NUVO.map(function (u) {
    var i = new Image();
    i.src = u;
    return i.decode ? i.decode().catch(function () {}) : Promise.resolve();
  }));

  // Satu tepian nuvo = satu gambar; tepi bergelombang menghadap ke tengah layar.
  function bank(atas) {
    var b = document.createElement('div');
    b.className = 'bank ' + (atas ? 'atas' : 'bawah');
    b.innerHTML = '<img src="' + NUVO[atas ? 0 : 1] + '" alt="" decoding="sync">';
    return b;
  }

  function buat(tertutup) {
    var old = document.getElementById('nuvo-tirai');
    if (old) old.remove();
    if (!document.getElementById('nuvo-tirai-css')) {
      var st = document.createElement('style');
      st.id = 'nuvo-tirai-css';
      st.textContent = css;
      document.head.appendChild(st);
    }
    var t = document.createElement('div');
    t.id = 'nuvo-tirai';
    t.setAttribute('aria-hidden', 'true');
    var a = bank(true), b = bank(false);
    var dur = (tertutup ? OPEN_MS : CLOSE_MS) + 'ms';
    a.style.transition = b.style.transition = 'transform ' + dur + ' cubic-bezier(.65,0,.25,1)';
    t.appendChild(a);
    t.appendChild(b);
    if (tertutup) t.className = 'aktif tutup';
    document.body.appendChild(t);
    return t;
  }

  // ---------- Animasi logo di tengah nuvo (sama dengan splash Keluh) ----------
  function animasiLogo(wadah, selesai) {
    var box = document.createElement('div');
    box.className = 'logo-anim';
    // tanpa tulisan "Keluh": huruf web belum tentu siap di halaman tujuan, jadi akan berganti font di tengah transisi
    box.innerHTML = '<canvas></canvas><img class="lama" src="/logo-keluh.svg" alt=""><img class="baru" src="/logo-b.svg" alt="">';
    wadah.appendChild(box);
    var cv = box.querySelector('canvas'), ctx = cv.getContext('2d');
    var lama = box.querySelector('.lama'), baru = box.querySelector('.baru');
    var W = innerWidth, H = innerHeight, dpr = Math.min(devicePixelRatio || 1, 1.5);
    cv.width = W * dpr; cv.height = H * dpr; cv.style.width = W + 'px'; cv.style.height = H + 'px';
    var S = Math.round(Math.min(W * 0.55, 240)), cx = W / 2, cy = H / 2 - 24, ox = cx - S / 2, oy = cy - S / 2;
    lama.style.cssText = baru.style.cssText = 'left:' + ox + 'px;top:' + oy + 'px;width:' + S + 'px;height:' + S + 'px';
    var ASSEMBLE = 800, JITTER = 300, SOLID_AT = 1100, SWAP = 200, MORPH_AT = 1750, MORPH = 900, WAVE = 320, RESOLVE_AT = 3000, END_AT = 3450;
    var BODY = new Path2D('M-0.77-0.64A1 1 0 1 1-0.77 0.64C-1.6 0.55-2.4 0.5-3.4 0.25C-2.4 0.05-1.6-0.4-0.77-0.64Z');
    function c01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
    function eo(t) { return 1 - Math.pow(1 - t, 3); }
    function eio(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
    function load(src) {
      return new Promise(function (ok, no) {
        var i = new Image();
        i.onload = function () {
          if (i.decode) i.decode().then(function () { ok(i); }, function () { ok(i); });
          else ok(i);
        };
        i.onerror = no;
        i.src = src;
      });
    }
    function sample(img, step) {
      var c = document.createElement('canvas'); c.width = c.height = S;
      var g = c.getContext('2d'); g.drawImage(img, 0, 0, S, S);
      var d = g.getImageData(0, 0, S, S).data, pts = [];
      for (var y = 0; y < S; y += step) for (var x = 0; x < S; x += step) {
        var i = (y * S + x) * 4;
        if (d[i + 3] > 140) pts.push({ x: ox + x, y: oy + y, r: d[i], g: d[i + 1], b: d[i + 2] });
      }
      return pts;
    }
    function sudut(p, q) { return Math.atan2(p.y - cy, p.x - cx) - Math.atan2(q.y - cy, q.x - cx); }
    function pad(l, n) { while (l.length < n) l.push(l[(Math.random() * l.length) | 0]); return l; }
    box.classList.add('tampil');
    Promise.all([load('/logo-keluh.svg'), load('/logo-b.svg')]).then(function (imgs) {
      var step = Math.max(6, Math.round(S / 40));
      var A = sample(imgs[0], step), B = sample(imgs[1], step);
      if (!A.length || !B.length) return selesai();
      var n = Math.max(A.length, B.length);
      A = pad(A, n).sort(sudut); B = pad(B, n).sort(sudut);
      var R = Math.max(W, H) * 0.6, half = S / 2;
      var P = A.map(function (a, i) {
        var b = B[i], ang = Math.random() * 6.283, rad = R * (0.5 + Math.random() * 0.5);
        var sx = cx + Math.cos(ang) * rad, sy = cy + Math.sin(ang) * rad;
        return { a: a, b: b, sx: sx, sy: sy, d1: Math.random() * JITTER, d2: Math.hypot(a.x - cx, a.y - cy) / half * WAVE + Math.random() * 100,
          sw: (Math.random() - 0.5) * S * 0.9, tw: Math.random() * 6.28, sz: 0.8 + Math.random() * 0.45,
          inA: Math.atan2(a.y - sy, a.x - sx), outA: Math.atan2(b.y - a.y, b.x - a.x) };
      });
      var head = step * 0.42, t0 = 0, resolved = false;
      function pos(p, t) {
        var a = p.a, b = p.b, e, k;
        if (t < MORPH_AT) {
          e = eo(c01((t - p.d1) / ASSEMBLE)); k = Math.sin(Math.PI * e) * 0.5;
          return [p.sx + (a.x - p.sx) * e - (a.y - p.sy) / R * p.sw * k, p.sy + (a.y - p.sy) * e + (a.x - p.sx) / R * p.sw * k, a.r, a.g, a.b, e, p.inA];
        }
        e = eio(c01((t - MORPH_AT - p.d2) / MORPH)); k = Math.sin(Math.PI * e);
        var dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1;
        var x = a.x + dx * e - dy / len * p.sw * k * 0.6, y = a.y + dy * e + dx / len * p.sw * k * 0.6;
        x += (x - cx) * 0.35 * k; y += (y - cy) * 0.35 * k;
        return [x, y, a.r + (b.r - a.r) * e, a.g + (b.g - a.g) * e, a.b + (b.b - a.b) * e, 1, e > 0 ? p.outA : p.inA];
      }
      function frame(now) {
        if (!t0) t0 = now;
        var t = now - t0;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
        var vis = t < MORPH_AT ? 1 - c01((t - SOLID_AT) / SWAP) : c01((t - MORPH_AT) / SWAP) * (1 - c01((t - RESOLVE_AT - 150) / 400));
        for (var i = 0; vis > 0 && i < n; i++) {
          var p = P[i], q = pos(p, t - 32), o = pos(p, t), vx = o[0] - q[0], vy = o[1] - q[1];
          var ang = vx * vx + vy * vy > 0.02 ? Math.atan2(vy, vx) + Math.sin(t / 90 + p.tw) * 0.25 : o[6];
          var r = head * p.sz, co = Math.cos(ang) * r * dpr, si = Math.sin(ang) * r * dpr;
          ctx.globalAlpha = o[5] * vis;
          ctx.setTransform(co, si, -si, co, o[0] * dpr, o[1] * dpr);
          ctx.fillStyle = 'rgb(' + (o[2] | 0) + ',' + (o[3] | 0) + ',' + (o[4] | 0) + ')';
          ctx.fill(BODY);
        }
        lama.classList.toggle('show', t >= SOLID_AT && t < MORPH_AT);
        if (!resolved && t >= RESOLVE_AT) { resolved = true; baru.classList.add('show'); }
        if (t >= END_AT) return selesai();
        requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    }).catch(selesai);
  }

  // Tutup nuvo; animasi logo mulai selagi nuvo masih bergerak menutup.
  function tutupLaluPergi(href) {
    if (reduce) return (location.href = href);
    var t = buat(false);
    t.classList.add('aktif');
    // latar tengah ikut memudar ke warna yang sama dengan halaman tujuan, supaya saat pindah halaman tidak ada lompatan
    t.style.transition = 'background-color ' + CLOSE_MS + 'ms ease';
    t.style.backgroundColor = 'rgba(223,229,239,0)';
    // tunggu gambar nuvo siap (maks 150 ms) lalu 2 frame, supaya transisi dimulai dari posisi yang sudah terlukis
    Promise.race([nuvoSiap, new Promise(function (ok) { setTimeout(ok, 150); })]).then(function () {
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          t.classList.add('tutup');
          t.style.backgroundColor = '#dfe5ef';
          setTimeout(function () {
            animasiLogo(t, function () {
              try { sessionStorage.setItem(KEY, '1'); } catch (e) {}
              location.href = href;
            });
          }, 220);
        });
      });
    });
  }

  // Tiba lewat transisi: tirai CSS sudah terlukis. Tunggu halaman & gambar siap di baliknya, munculkan isi halaman
  // (masih tertutup latar abu) satu frame lebih dulu supaya render pertamanya tidak memotong animasi, lalu buka.
  function tunggu(ms) { return new Promise(function (ok) { setTimeout(ok, ms); }); }
  function bukaNuvo() {
    if (!datang || reduce) return;
    var root = document.documentElement;
    var logo = new Image();
    if (!pembuka) logo.src = '/logo-b.svg'; // tirai pembuka tanpa logo
    var logoSiap = pembuka || !logo.decode ? Promise.resolve() : logo.decode().catch(function () {});
    var pageReady = new Promise(function (ok) {
      if (document.readyState === 'complete') return ok();
      window.addEventListener('load', ok, { once: true });
      setTimeout(ok, 320);
    });
    Promise.all([pageReady, Promise.race([logoSiap, tunggu(180)]), Promise.race([nuvoSiap, tunggu(200)])]).then(function () {
      root.classList.add('nuvo-isi');
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          root.classList.add('nuvo-buka');
          setTimeout(function () {
            root.classList.remove('nuvo-datang', 'nuvo-isi', 'nuvo-buka');
            var d = document.getElementById('nuvo-dini');
            if (d) d.remove();
          }, OPEN_MS + 80);
        });
      });
    });
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href="/ruang/index.html"], a[data-nuvo]');
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target === '_blank') return;
    e.preventDefault();
    tutupLaluPergi(a.getAttribute('href'));
  });

  // Kembali lewat tombol back (bfcache): jangan sisakan tirai tertutup.
  window.addEventListener('pageshow', function (e) {
    if (e.persisted) { var t = document.getElementById('nuvo-tirai'); if (t) t.remove(); }
  });

  bukaNuvo();
})();
