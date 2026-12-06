// Nav bawah ruang curhat: Beranda | Curhat (tombol tengah menonjol) | Statistik.
// Dipasang ke <div id="nav-bawah" data-aktif="beranda|curhat|statistik">.
// Saat berpindah halaman, hanya konten di belakang navbar yang fade keluar -> masuk; navbar tetap paling depan.
(function () {
  var html = document.documentElement;
  if (document.fonts && document.fonts.load) {
    var coba = function () {
      document.fonts.load('24px "Material Symbols Outlined"', 'home').then(function (f) { if (f.length) html.classList.add('ikon-siap'); });
    };
    coba();
    document.fonts.addEventListener('loadingdone', coba);
  } else html.classList.add('ikon-siap');

  var tiba = null;
  try {
    tiba = sessionStorage.getItem('keluh-nav-tiba');
    sessionStorage.removeItem('keluh-nav-tiba');
  } catch (e) {}

  // Judul bergaya wordmark "Keluh": tiap huruf font bergantian + sedikit miring (Beranda & Statistik).
  var GAYA = [['Shrikhand', 400, -6, 0], ['DynaPuff', 600, 6, -0.04], ['Caprasimo', 400, -4, 0.03], ['Gluten', 700, 7, -0.03]];
  [].forEach.call(document.querySelectorAll('[data-judul-hias]'), function (h) {
    var teks = h.textContent, n = 0;
    h.setAttribute('aria-label', teks);
    h.textContent = '';
    teks.split('').forEach(function (c) {
      if (c === ' ') return h.appendChild(document.createTextNode(' '));
      var g = GAYA[n++ % GAYA.length], s = document.createElement('span');
      s.setAttribute('aria-hidden', 'true');
      s.style.cssText = "display:inline-block;font-family:'" + g[0] + "';font-weight:" + g[1] + ';transform:translateY(' + g[3] + 'em) rotate(' + g[2] + 'deg)';
      s.textContent = c;
      h.appendChild(s);
    });
  });

  // Munculkan konten belakang dengan halus: saat pindah antartab langsung 2x rAF (font sudah hangat) agar tanpa jeda kaku.
  function tampilkanIsi() {
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { html.classList.add('halaman-siap'); });
    });
  }
  if (html.classList.contains('tunggu-aset')) {
    if (tiba !== null || !document.fonts || !document.fonts.load) {
      tampilkanIsi();
    } else {
      Promise.race([
        Promise.all([document.fonts.ready, document.fonts.load('26px Shrikhand', 'S')]),
        new Promise(function (ok) { setTimeout(ok, 220); })
      ]).then(tampilkanIsi, tampilkanIsi);
    }
  } else html.classList.add('halaman-siap');

  var wadah = document.getElementById('nav-bawah');
  if (!wadah) return;
  var aktif = wadah.getAttribute('data-aktif');

  // Ikon SVG bawaan agar navbar langsung terlukis di frame pertama (tidak pernah kedip menunggu font ikon).
  var IKON_SVG = {
    beranda: '<path d="M4 21V9l8-6 8 6v12h-6v-7h-4v7H4Z"/>',
    curhat: '<path d="M7 18V6h2v12H7Zm4 4V2h2v20h-2Zm-8-8v-4h2v4H3Zm12 4V6h2v12h-2Zm4-4v-4h2v4h-2Z"/>',
    statistik: '<path d="M21 8c-1.45 0-2.26 1.44-1.93 2.51l-3.55 3.56c-.3-.09-.74-.09-1.04 0l-2.55-2.55C12.27 10.45 11.46 9 10 9c-1.45 0-2.27 1.44-1.93 2.52l-4.56 4.55C2.44 15.74 1 16.55 1 18c0 1.1.9 2 2 2 1.45 0 2.26-1.44 1.93-2.51l4.55-4.56c.3.09.74.09 1.04 0l2.55 2.55C12.73 16.55 13.54 18 15 18c1.45 0 2.27-1.44 1.93-2.52l3.56-3.55c1.07.33 2.51-.48 2.51-1.93 0-1.1-.9-2-2-2Zm-6 1 .94-2.07L18 6l-2.06-.93L15 3l-.92 2.07L12 6l2.08.93ZM3.5 11 4 9l2-.5L4 8l-.5-2L3 8l-2 .5L3 9Z"/>'
  };

  var DAFTAR = [
    ['beranda', 'beranda.html', 'Beranda'],
    ['curhat', 'index.html', 'Curhat'],
    ['statistik', 'statistik.html', 'Statistik']
  ];
  var pelan = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function buatIkon(kunci) {
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'currentColor');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('class', 'nav-ikon');
    svg.innerHTML = IKON_SVG[kunci] || '';
    return svg;
  }

  var ke = Math.max(0, DAFTAR.map(function (d) { return d[0]; }).indexOf(aktif));
  var sedangPindah = false;

  var nav = document.createElement('nav');
  nav.setAttribute('aria-label', 'Menu utama');
  nav.className = 'nav-takik';
  nav.style.setProperty('--i', ke);
  var bulat = document.createElement('span');
  bulat.className = 'takik-bulat';
  bulat.setAttribute('aria-hidden', 'true');
  var ikonBulat = buatIkon(DAFTAR[ke][0]);
  bulat.appendChild(ikonBulat);
  var rel = document.createElement('span');
  rel.className = 'takik-rel';
  rel.setAttribute('aria-hidden', 'true');
  rel.appendChild(bulat);
  nav.appendChild(rel);

  var items = [];
  function pindahKe(idx, href) {
    if (sedangPindah || idx === ke) return;
    try { sessionStorage.setItem('keluh-ruang-splash', '1'); } catch (e) {}
    if (pelan) {
      location.href = href;
      return;
    }
    sedangPindah = true;
    try { sessionStorage.setItem('keluh-nav-tiba', String(idx)); } catch (e) {}
    items.forEach(function (el, n) {
      if (n === idx) el.setAttribute('aria-current', 'page');
      else el.removeAttribute('aria-current');
    });
    nav.style.setProperty('--i', idx);
    setTimeout(function () { ikonBulat.innerHTML = IKON_SVG[DAFTAR[idx][0]] || ''; }, 85);
    html.classList.add('pindah-keluar');
    setTimeout(function () { location.href = href; }, 185);
  }

  DAFTAR.forEach(function (d, i) {
    var a = document.createElement('a');
    a.href = d[1];
    a.className = 'takik-item font-label text-[11.5px] font-semibold';
    if (i === ke) a.setAttribute('aria-current', 'page');
    a.appendChild(buatIkon(d[0]));
    a.appendChild(document.createTextNode(d[2]));
    a.addEventListener('click', function (e) {
      if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      pindahKe(i, d[1]);
    });
    items.push(a);
    nav.appendChild(a);
  });
  wadah.appendChild(nav);

  // Tautan internal ruang di luar nav (mis. kartu Baterai mental di sidebar -> beranda.html) ikut transisi halus yang sama.
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || nav.contains(a) || a.target === '_blank') return;
    var href = a.getAttribute('href') || '';
    for (var i = 0; i < DAFTAR.length; i++) {
      if (href === DAFTAR[i][1] || href === '/ruang/' + DAFTAR[i][1]) {
        e.preventDefault();
        pindahKe(i, href);
        return;
      }
    }
  });

  // Datang dari penanda lama (keluh-nav-dari) bila ada
  var dari = -1;
  try {
    var asal = sessionStorage.getItem('keluh-nav-dari');
    sessionStorage.removeItem('keluh-nav-dari');
    if (asal !== null && asal !== '') dari = Number(asal);
  } catch (e) {}
  if (!pelan && tiba === null && dari >= 0 && dari < DAFTAR.length && dari !== ke) {
    nav.classList.add('tanpa-geser');
    nav.style.setProperty('--i', dari);
    ikonBulat.innerHTML = IKON_SVG[DAFTAR[dari][0]] || '';
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      nav.classList.remove('tanpa-geser');
      nav.style.setProperty('--i', ke);
      setTimeout(function () { ikonBulat.innerHTML = IKON_SVG[DAFTAR[ke][0]] || ''; }, 100);
    }); });
  }

  // Kembali lewat tombol back/forward (bfcache): pulihkan konten & posisi lingkaran aktif
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    sedangPindah = false;
    html.classList.remove('pindah-keluar');
    html.classList.add('halaman-siap');
    nav.style.setProperty('--i', ke);
    ikonBulat.innerHTML = IKON_SVG[DAFTAR[ke][0]] || '';
    items.forEach(function (el, n) {
      if (n === ke) el.setAttribute('aria-current', 'page');
      else el.removeAttribute('aria-current');
    });
  });

  // Halaman lain dimuat duluan di belakang layar, jadi pindahnya instan
  DAFTAR.forEach(function (d, i) {
    if (i === ke) return;
    var l = document.createElement('link');
    l.rel = 'prefetch'; l.href = d[1];
    document.head.appendChild(l);
  });

  // Keyboard HP terbuka (kolom ketik fokus, layar sentuh): sembunyikan nav sementara agar kolom ketik dekat keyboard
  var kolom = document.getElementById('text-input');
  var layarHp = matchMedia('(pointer: coarse), (max-width: 767px)');
  if (kolom) {
    kolom.addEventListener('focus', function () { if (layarHp.matches) html.classList.add('ketik'); });
    kolom.addEventListener('blur', function () { html.classList.remove('ketik'); });
  }
})();
