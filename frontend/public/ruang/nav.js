(function () {
  var html = document.documentElement;
  if (document.fonts && document.fonts.load) {
    var retryBtn = function () {
      document.fonts.load('24px "Material Symbols Outlined"', 'home').then(function (f) { if (f.length) html.classList.add('ikon-siap'); });
    };
    retryBtn();
    document.fonts.addEventListener('loadingdone', retryBtn);
  } else html.classList.add('ikon-siap');

  var arrives = null;
  try {
    arrives = sessionStorage.getItem('keluh-nav-tiba');
    sessionStorage.removeItem('keluh-nav-tiba');
  } catch (e) {}

  var CSS_STYLE = [['Shrikhand', 400, -6, 0], ['DynaPuff', 600, 6, -0.04], ['Caprasimo', 400, -4, 0.03], ['Gluten', 700, 7, -0.03]];
  [].forEach.call(document.querySelectorAll('[data-judul-hias]'), function (h) {
    var text = h.textContent, n = 0;
    h.setAttribute('aria-label', text);
    h.textContent = '';
    text.split('').forEach(function (c) {
      if (c === ' ') return h.appendChild(document.createTextNode(' '));
      var g = CSS_STYLE[n++ % CSS_STYLE.length], s = document.createElement('span');
      s.setAttribute('aria-hidden', 'true');
      s.style.cssText = "display:inline-block;font-family:'" + g[0] + "';font-weight:" + g[1] + ';transform:translateY(' + g[3] + 'em) rotate(' + g[2] + 'deg)';
      s.textContent = c;
      h.appendChild(s);
    });
  });

  function showContent() {
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { html.classList.add('halaman-siap'); });
    });
  }
  if (html.classList.contains('tunggu-aset')) {
    if (arrives !== null || !document.fonts || !document.fonts.load) {
      showContent();
    } else {
      Promise.race([
        Promise.all([document.fonts.ready, document.fonts.load('26px Shrikhand', 'S')]),
        new Promise(function (ok) { setTimeout(ok, 220); })
      ]).then(showContent, showContent);
    }
  } else html.classList.add('halaman-siap');

  var container = document.getElementById('nav-bawah');
  if (!container) return;
  var activeState = container.getAttribute('data-aktif');

  var ICON_SVG = {
    beranda: '<path d="M4 21V9l8-6 8 6v12h-6v-7h-4v7H4Z"/>',
    curhat: '<path d="M7 18V6h2v12H7Zm4 4V2h2v20h-2Zm-8-8v-4h2v4H3Zm12 4V6h2v12h-2Zm4-4v-4h2v4h-2Z"/>',
    statistik: '<path d="M21 8c-1.45 0-2.26 1.44-1.93 2.51l-3.55 3.56c-.3-.09-.74-.09-1.04 0l-2.55-2.55C12.27 10.45 11.46 9 10 9c-1.45 0-2.27 1.44-1.93 2.52l-4.56 4.55C2.44 15.74 1 16.55 1 18c0 1.1.9 2 2 2 1.45 0 2.26-1.44 1.93-2.51l4.55-4.56c.3.09.74.09 1.04 0l2.55 2.55C12.73 16.55 13.54 18 15 18c1.45 0 2.27-1.44 1.93-2.52l3.56-3.55c1.07.33 2.51-.48 2.51-1.93 0-1.1-.9-2-2-2Zm-6 1 .94-2.07L18 6l-2.06-.93L15 3l-.92 2.07L12 6l2.08.93ZM3.5 11 4 9l2-.5L4 8l-.5-2L3 8l-2 .5L3 9Z"/>'
  };

  var ITEMS = [
    ['beranda', 'beranda.html', 'Beranda'],
    ['curhat', 'index.html', 'Curhat'],
    ['statistik', 'statistik.html', 'Statistik']
  ];
  var slowly = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function makeIcon(lock) {
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'currentColor');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('class', 'nav-ikon');
    svg.innerHTML = ICON_SVG[lock] || '';
    return svg;
  }

  var activeIdx = Math.max(0, ITEMS.map(function (d) { return d[0]; }).indexOf(activeState));
  var isMoving = false;

  var nav = document.createElement('nav');
  nav.setAttribute('aria-label', 'Menu utama');
  nav.className = 'nav-takik';
  nav.style.setProperty('--i', activeIdx);
  var rounded = document.createElement('span');
  rounded.className = 'takik-bulat';
  rounded.setAttribute('aria-hidden', 'true');
  var roundIcon = makeIcon(ITEMS[activeIdx][0]);
  rounded.appendChild(roundIcon);
  var rel = document.createElement('span');
  rel.className = 'takik-rel';
  rel.setAttribute('aria-hidden', 'true');
  rel.appendChild(rounded);
  nav.appendChild(rel);

  var items = [];
  function moveTo(idx, href) {
    if (isMoving || idx === activeIdx) return;
    try { sessionStorage.setItem('keluh-ruang-splash', '1'); } catch (e) {}
    if (slowly) {
      location.href = href;
      return;
    }
    isMoving = true;
    try { sessionStorage.setItem('keluh-nav-tiba', String(idx)); } catch (e) {}
    items.forEach(function (el, n) {
      if (n === idx) el.setAttribute('aria-current', 'page');
      else el.removeAttribute('aria-current');
    });
    nav.style.setProperty('--i', idx);
    setTimeout(function () { roundIcon.innerHTML = ICON_SVG[ITEMS[idx][0]] || ''; }, 85);
    html.classList.add('pindah-keluar');
    setTimeout(function () { location.href = href; }, 185);
  }

  ITEMS.forEach(function (d, i) {
    var a = document.createElement('a');
    a.href = d[1];
    a.className = 'takik-item font-label text-[11.5px] font-semibold';
    if (i === activeIdx) a.setAttribute('aria-current', 'page');
    a.appendChild(makeIcon(d[0]));
    a.appendChild(document.createTextNode(d[2]));
    a.addEventListener('click', function (e) {
      if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      moveTo(i, d[1]);
    });
    items.push(a);
    nav.appendChild(a);
  });
  container.appendChild(nav);

  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || nav.contains(a) || a.target === '_blank') return;
    var href = a.getAttribute('href') || '';
    for (var i = 0; i < ITEMS.length; i++) {
      if (href === ITEMS[i][1] || href === '/ruang/' + ITEMS[i][1]) {
        e.preventDefault();
        moveTo(i, href);
        return;
      }
    }
  });

  var dari = -1;
  try {
    var fromPos = sessionStorage.getItem('keluh-nav-dari');
    sessionStorage.removeItem('keluh-nav-dari');
    if (fromPos !== null && fromPos !== '') dari = Number(fromPos);
  } catch (e) {}
  if (!slowly && arrives === null && dari >= 0 && dari < ITEMS.length && dari !== activeIdx) {
    nav.classList.add('tanpa-geser');
    nav.style.setProperty('--i', dari);
    roundIcon.innerHTML = ICON_SVG[ITEMS[dari][0]] || '';
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      nav.classList.remove('tanpa-geser');
      nav.style.setProperty('--i', activeIdx);
      setTimeout(function () { roundIcon.innerHTML = ICON_SVG[ITEMS[activeIdx][0]] || ''; }, 100);
    }); });
  }

  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    isMoving = false;
    html.classList.remove('pindah-keluar');
    html.classList.add('halaman-siap');
    nav.style.setProperty('--i', activeIdx);
    roundIcon.innerHTML = ICON_SVG[ITEMS[activeIdx][0]] || '';
    items.forEach(function (el, n) {
      if (n === activeIdx) el.setAttribute('aria-current', 'page');
      else el.removeAttribute('aria-current');
    });
  });

  ITEMS.forEach(function (d, i) {
    if (i === activeIdx) return;
    var l = document.createElement('link');
    l.rel = 'prefetch'; l.href = d[1];
    document.head.appendChild(l);
  });

  var column = document.getElementById('text-input');
  var phoneScreen = matchMedia('(pointer: coarse), (max-width: 767px)');
  if (column) {
    column.addEventListener('focus', function () { if (phoneScreen.matches) html.classList.add('ketik'); });
    column.addEventListener('blur', function () { html.classList.remove('ketik'); });
  }
})();
