// Nav bawah ruang curhat: Beranda | Curhat (tombol tengah menonjol) | Statistik.
// Dipasang ke <div id="nav-bawah" data-aktif="beranda|curhat|statistik">. Di halaman curhat, tombol tengah
// langsung memulai/mengakhiri bicara (sama dengan mengetuk bar audio); di halaman lain ia membuka ruang curhat.
(function () {
  var wadah = document.getElementById('nav-bawah');
  if (!wadah) return;
  var aktif = wadah.getAttribute('data-aktif');

  var BIASA = 'flex flex-col items-center gap-0.5 pt-2 pb-1 rounded-2xl font-label text-[11.5px] font-semibold transition-colors ';
  var NYALA = 'text-light-primary dark:text-dark-primary';
  var MATI = 'text-light-on-surface-variant dark:text-dark-on-surface-variant hover:text-light-on-surface dark:hover:text-dark-on-surface';

  function ikon(nama, isi) {
    var s = document.createElement('span');
    s.className = 'material-symbols-outlined text-[24px]';
    if (isi) s.style.fontVariationSettings = "'FILL' 1";
    s.textContent = nama;
    return s;
  }
  function item(id, href, nama, label) {
    var a = document.createElement('a'), nyala = aktif === id;
    a.href = href;
    a.className = BIASA + (nyala ? NYALA : MATI);
    if (nyala) a.setAttribute('aria-current', 'page');
    a.appendChild(ikon(nama, nyala));
    a.appendChild(document.createTextNode(label));
    return a;
  }

  var nav = document.createElement('nav');
  nav.setAttribute('aria-label', 'Menu utama');
  nav.className = 'mx-auto w-full max-w-sm grid grid-cols-3 items-end';
  nav.appendChild(item('beranda', 'beranda.html', 'home', 'Beranda'));

  // Tombol tengah: lingkaran besar yang naik di atas garis nav
  var curhat = document.createElement(aktif === 'curhat' ? 'button' : 'a');
  if (aktif === 'curhat') {
    curhat.type = 'button';
    curhat.setAttribute('aria-label', 'Mulai curhat lewat suara');
    curhat.addEventListener('click', function () {
      var bar = document.getElementById('btn-voice-toggle');
      if (bar) bar.click();
    });
  } else {
    curhat.href = 'index.html';
    curhat.setAttribute('aria-label', 'Curhat ke Nuvo');
  }
  curhat.className = 'group flex flex-col items-center gap-1 -mt-7 font-label text-[11.5px] font-bold ' + (aktif === 'curhat' ? NYALA : MATI);
  var bulat = document.createElement('span');
  bulat.className = 'w-16 h-16 rounded-full flex items-center justify-center text-white ' +
    'bg-gradient-to-br from-light-primary to-light-secondary dark:from-[#3A68B0] dark:to-[#00897B] ' +
    'ring-[5px] ring-light-surface dark:ring-dark-surface shadow-[0_12px_28px_-10px_rgba(15,56,117,0.75)] ' +
    'transition-transform duration-200 group-hover:-translate-y-0.5 group-active:scale-95';
  var mic = ikon('graphic_eq', true);
  mic.className = 'material-symbols-outlined text-[30px]';
  bulat.appendChild(mic);
  curhat.appendChild(bulat);
  curhat.appendChild(document.createTextNode('Curhat'));
  nav.appendChild(curhat);

  nav.appendChild(item('statistik', 'statistik.html', 'insights', 'Statistik'));
  wadah.appendChild(nav);
})();
