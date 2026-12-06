// Baterai mental: perkiraan energi dari cerita 7 hari terakhir di perangkat ini, plus kata penyemangat harian.
// Semua dihitung di browser dengan aturan tetap (tidak ada model, tidak ada yang dikirim ke server). Rumusnya ada di
// docs/TEKNIS.md, sengaja tidak ditampilkan ke pengguna. Ini perkiraan untuk refleksi, bukan alat ukur kesehatan.
// API: window.KeluhBaterai
(function () {
  var MOMEN = 'keluh-app.momen.v1'; // sama dengan hasil.js
  var HARI = 7, AWAL = 70;
  var PENGISI = ['lega', 'senang', 'bangga'];
  var MENGURAS = ['capek', 'tertekan', 'kesepian', 'sedih', 'cemas', 'takut'];
  var NAMA_HARI = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];

  function momen() {
    try {
      var a = JSON.parse(localStorage.getItem(MOMEN) || '[]');
      return Array.isArray(a) ? a.filter(function (m) { return m && typeof m.t === 'number' && typeof m.final === 'number'; }) : [];
    } catch (e) { return []; }
  }

  function awalHari(t) { var d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); }
  function hariLalu(t, kini) { return Math.round((awalHari(kini) - awalHari(t)) / 864e5); }
  // "Lewat tengah malam" = jam 00.00–04.59: waktunya tidur, bukan begadang mikirin masalah.
  function begadang(t) { var h = new Date(t).getHours(); return h < 5; }

  // Satu cerita -> pengaruhnya ke baterai, per sebab. Cerita lama berbobot lebih kecil (hari ini 1, 6 hari lalu 0,4).
  function pengaruh(m, kini) {
    var w = 1 - 0.1 * hariLalu(m.t, kini), p = Array.isArray(m.p) ? m.p : [];
    return {
      cerita: 4 * w,
      berat: (m.final >= 67 ? -10 : m.final >= 40 ? -5 : 0) * w,
      malam: (begadang(m.t) ? -8 : 0) * w,
      ngisi: (p.some(function (x) { return PENGISI.indexOf(x) >= 0; }) ? 5 : 0) * w,
      kuras: (p.some(function (x) { return MENGURAS.indexOf(x) >= 0; }) ? -3 : 0) * w
    };
  }

  function tingkat(n) {
    if (n >= 75) return { nama: 'Penuh', warna: 'penuh', maskot: 'bahagia' };
    if (n >= 50) return { nama: 'Cukup', warna: 'cukup', maskot: 'lega' };
    if (n >= 25) return { nama: 'Mulai lowbat', warna: 'lowbat', maskot: 'mengantuk' };
    return { nama: 'Lowbat', warna: 'kosong', maskot: 'berselimut' };
  }

  // -> null bila belum ada cerita 7 hari ini; selain itu {persen, tingkat, rincian, cerita: [...]}
  function hitung(semua, kini) {
    kini = kini || Date.now();
    var batas = awalHari(kini) - (HARI - 1) * 864e5;
    var isi = (semua || momen()).filter(function (m) { return m.t >= batas && m.t <= kini + 6e4; });
    if (!isi.length) return null;
    var jumlah = { cerita: 0, berat: 0, malam: 0, ngisi: 0, kuras: 0 };
    isi.forEach(function (m) {
      var p = pengaruh(m, kini);
      Object.keys(jumlah).forEach(function (k) { jumlah[k] += p[k]; });
    });
    var persen = Math.round(Math.max(5, Math.min(100, AWAL + jumlah.cerita + jumlah.berat + jumlah.malam + jumlah.ngisi + jumlah.kuras)));
    return { persen: persen, tingkat: tingkat(persen), rincian: jumlah, cerita: isi };
  }

  function bulat(x) { return Math.round(x); }
  function hitungRasa(n) {
    var c = {};
    n.forEach(function (m) { (Array.isArray(m.p) ? m.p : []).forEach(function (p) { c[p] = (c[p] || 0) + 1; }); });
    return Object.keys(c).map(function (k) { return { rasa: k, kali: c[k] }; })
      .sort(function (a, b) { return b.kali - a.kali; });
  }
  function rata(a) { return a.reduce(function (s, x) { return s + x; }, 0) / a.length; }

  // Kalimat "keadaanmu minggu ini": tiap kalimat dari satu hitungan sederhana, tidak ada yang ditebak.
  function keadaan(b, kini) {
    kini = kini || Date.now();
    var n = b.cerita, a = [];
    var perHari = {};
    n.forEach(function (m) { var h = new Date(m.t).getDay(); perHari[h] = (perHari[h] || 0) + 1; });
    var hariRamai = Object.keys(perHari).sort(function (x, y) { return perHari[y] - perHari[x]; })[0];
    a.push('Seminggu ini kamu cerita ' + n.length + ' kali' +
      (n.length >= 3 && perHari[hariRamai] >= 2 ? ', paling sering hari ' + NAMA_HARI[hariRamai] + '.' : '.'));

    var rasa = hitungRasa(n)[0];
    if (rasa && rasa.kali >= 2) {
      a.push('Perasaan yang paling sering terdengar: ' + rasa.rasa + ' (' + rasa.kali + ' kali).' +
        (PENGISI.indexOf(rasa.rasa) >= 0 ? ' Senang dengernya.' : ''));
    }

    var malam = n.filter(function (m) { return begadang(m.t); }).length;
    if (malam) {
      a.push(malam + ' dari ' + n.length + ' ceritamu lewat tengah malam. Kurang tidur bikin perasaan gampang terasa lebih berat.');
    }

    var baru = n.filter(function (m) { return hariLalu(m.t, kini) <= 2; }).map(function (m) { return m.final; });
    var lama = n.filter(function (m) { return hariLalu(m.t, kini) > 2; }).map(function (m) { return m.final; });
    if (baru.length >= 2 && lama.length >= 2) {
      var beda = rata(baru) - rata(lama);
      if (beda <= -10) a.push('Tiga hari terakhir ceritamu terdengar lebih ringan dibanding awal minggu.');
      else if (beda >= 10) a.push('Tiga hari terakhir ceritamu terdengar lebih berat dibanding awal minggu. Pelan-pelan aja.');
    }
    return a;
  }

  // Satu saran untuk hidup yang lebih sehat, dipilih dari sebab yang paling menguras baterai.
  function saran(b) {
    if (!b) return 'Cerita sebentar ke Nuvo hari ini, nanti baterainya mulai kebaca.';
    var rasa = hitungRasa(b.cerita)[0];
    var malam = b.cerita.filter(function (m) { return begadang(m.t); }).length;
    if (malam >= 2 || (malam && malam * 2 >= b.cerita.length)) {
      return 'Malam ini coba taruh HP jauh dari kasur sebelum jam 11. Ceritanya bisa dilanjut besok pagi, Nuvo masih ada.';
    }
    if (rasa && rasa.rasa === 'capek' && rasa.kali >= 2) {
      return 'Kalau bisa, sisihkan 15 menit hari ini buat istirahat tanpa layar. Rebahan juga boleh kok.';
    }
    if (b.persen < 50) {
      return 'Coba jalan kaki 10 menit, minum air putih, atau kabari satu orang yang kamu percaya. Hal kecil gini bantu ngisi ulang.';
    }
    if (b.persen >= 75) return 'Baterai lagi bagus. Ingat-ingat apa yang bikin kamu lega minggu ini, biar bisa diulang.';
    return 'Jaga ritmenya: makan teratur, tidur sebelum tengah malam, dan cerita kalau mulai penuh pikiran.';
  }

  // Kata penyemangat: tulisan sendiri, berganti tiap hari (sama untuk semua orang di hari yang sama).
  var PENYEMANGAT = [
    'Hari ini nggak harus sempurna. Cukup dijalani pelan-pelan.',
    'Kamu udah bertahan sejauh ini. Itu bukan hal kecil.',
    'Istirahat juga bagian dari berjuang, bukan tanda kalah.',
    'Pelan nggak apa-apa, yang penting nggak berhenti peduli sama diri sendiri.',
    'Perasaanmu valid, walaupun belum bisa kamu jelaskan.',
    'Satu langkah kecil hari ini tetap langkah.',
    'Kamu boleh minta tolong. Itu bukan merepotkan.',
    'Nggak semua hal harus selesai hari ini.',
    'Napas dulu. Masalahnya masih bisa ditunggu sebentar.',
    'Kamu lebih dari nilai, target, atau omongan orang.',
    'Hari yang berat bukan berarti hidup yang buruk.',
    'Minum air putih dulu, baru mikir lagi.',
    'Kamu nggak telat. Jalanmu memang beda.',
    'Coba bilang ke diri sendiri: aku udah berusaha.',
    'Tidur cukup itu bukan malas, itu ngecas.',
    'Hal baik kecil tetap layak dirayakan.',
    'Kamu nggak harus kuat terus. Kadang cukup jujur.',
    'Capek itu tanda kamu udah banyak berusaha, bukan tanda kamu lemah.',
    'Besok masih ada kesempatan buat mulai lagi.',
    'Jangan bandingin bab satu hidupmu sama bab dua puluh hidup orang lain.',
    'Kamu pantas diperlakukan baik, termasuk oleh dirimu sendiri.',
    'Kalau hari ini cuma bisa bangun dan makan, itu juga pencapaian.',
    'Pikiran yang berisik boleh ditulis dulu, nggak harus dipecahkan sekarang.',
    'Ada orang yang senang kamu ada, walau mereka jarang bilang.',
    'Kamu nggak sendirian, walaupun rasanya begitu.',
    'Kesalahan kemarin nggak menentukan siapa kamu hari ini.',
    'Matahari pagi gratis. Coba keluar sebentar.',
    'Kamu boleh bilang "nggak" tanpa harus merasa bersalah.',
    'Perlahan juga sampai.',
    'Hari ini cukup jadi versi kamu yang lagi capek. Itu juga kamu.',
    'Coba hitung satu hal yang berjalan baik hari ini. Satu aja cukup.',
    'Kamu udah melewati hari-hari berat sebelumnya. Kamu bisa lagi.',
    'Gerak sedikit, napas panjang, lalu lanjut lagi.',
    'Yang kamu rasakan sekarang nggak akan selamanya begini.',
    'Jaga dirimu kayak kamu jaga sahabat terbaikmu.',
    'Nggak apa-apa belum tahu jawabannya. Pelan-pelan dicari.',
    'Pulang ke diri sendiri dulu sebelum ngurusin semua orang.',
    'Kamu berhak istirahat tanpa harus "pantas" dulu.',
    'Senyum kecil hari ini boleh untuk dirimu sendiri.',
    'Terima kasih udah bertahan hari ini.'
  ];
  function penyemangat(kini) {
    var d = new Date(kini || Date.now());
    var hariKe = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5);
    return PENYEMANGAT[((hariKe * 7) % PENYEMANGAT.length + PENYEMANGAT.length) % PENYEMANGAT.length];
  }

  function teks(id, t) { var e = document.getElementById(id); if (e) e.textContent = t; }
  function li(isi, kelas) { var e = document.createElement('li'); if (kelas) e.className = kelas; e.textContent = isi; return e; }

  // Sapaan beranda menurut jam
  function sapaan(kini) {
    var h = new Date(kini).getHours();
    if (h < 5) return 'Masih bangun?';
    if (h < 11) return 'Selamat pagi';
    if (h < 15) return 'Selamat siang';
    if (h < 18) return 'Selamat sore';
    return 'Selamat malam';
  }

  // Beranda (beranda.html)
  function tampilkanHalaman() {
    var kini = Date.now(), b = hitung(null, kini);
    teks('sapaan', sapaan(kini));
    document.getElementById('tengah-malam').hidden = !begadang(kini);
    teks('penyemangat', penyemangat(kini));
    teks('saran', saran(b));
    if (!b) return;
    var isi = document.getElementById('batre-isi');
    isi.className = 'batre-isi isi-' + b.tingkat.warna;
    requestAnimationFrame(function () { isi.style.width = b.persen + '%'; });
    document.getElementById('batre').setAttribute('aria-label', 'Baterai ' + b.persen + ' persen, ' + b.tingkat.nama.toLowerCase());
    teks('batre-persen', b.persen + '%');
    teks('batre-nama', b.tingkat.nama);
    document.getElementById('batre-maskot').src = '/maskot/' + b.tingkat.maskot + '.webp';
    document.getElementById('batre-kosong').hidden = true;
  }

  // Halaman statistik.html
  var HARI_SINGKAT = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];
  var WAKTU = [ // jam mulai (inklusif) .. jam akhir (eksklusif)
    { nama: 'Pagi', ikon: 'wb_twilight', dari: 5, sampai: 11 },
    { nama: 'Siang', ikon: 'light_mode', dari: 11, sampai: 15 },
    { nama: 'Sore & malam', ikon: 'nights_stay', dari: 15, sampai: 24 },
    { nama: 'Lewat tengah malam', ikon: 'bedtime', dari: 0, sampai: 5 }
  ];
  function warnaBeban(skor) { return skor >= 67 ? 'isi-kosong' : skor >= 40 ? 'isi-lowbat' : 'isi-penuh'; }
  function el(tag, kelas, isi) { var e = document.createElement(tag); if (kelas) e.className = kelas; if (isi != null) e.textContent = isi; return e; }

  function tampilkanStatistik() {
    var kini = Date.now(), b = hitung(null, kini);
    document.getElementById('stat-kosong').hidden = !!b;
    if (!b) return;
    [].forEach.call(document.querySelectorAll('[data-ada-cerita]'), function (e) { e.hidden = false; });
    var n = b.cerita;

    var k = document.getElementById('keadaan');
    keadaan(b, kini).forEach(function (t) { k.appendChild(li(t)); });

    // Grafik: satu batang per hari, tinggi = jumlah cerita, warna = rata-rata beratnya
    var grafik = document.getElementById('grafik'), hari = [], maks = 1;
    for (var i = 6; i >= 0; i--) {
      var awal = awalHari(kini) - i * 864e5;
      var isi = n.filter(function (m) { return awalHari(m.t) === awal; });
      maks = Math.max(maks, isi.length);
      hari.push({ awal: awal, isi: isi });
    }
    hari.forEach(function (h, idx) {
      var d = new Date(h.awal), kol = el('div', 'flex flex-col items-center justify-end gap-1 h-full');
      kol.setAttribute('role', 'listitem');
      var malam = h.isi.some(function (m) { return begadang(m.t); });
      var label = (idx === 6 ? 'Hari ini' : NAMA_HARI[d.getDay()]) + ': ' +
        (h.isi.length ? h.isi.length + ' cerita' + (malam ? ', ada yang lewat tengah malam' : '') : 'belum ada cerita');
      kol.setAttribute('aria-label', label);
      kol.appendChild(el('span', 'material-symbols-outlined text-[14px] text-light-on-surface-variant dark:text-dark-on-surface-variant' + (malam ? '' : ' invisible'), 'bedtime'));
      var batang = el('span', 'w-full max-w-7 rounded-lg ' + (h.isi.length ? warnaBeban(rata(h.isi.map(function (m) { return m.final; }))) : 'bg-light-outline-variant dark:bg-dark-outline-variant'));
      batang.style.height = h.isi.length ? Math.round(18 + 82 * h.isi.length / maks) + '%' : '6px';
      kol.appendChild(batang);
      kol.appendChild(el('span', 'font-label text-[11px] font-semibold ' + (idx === 6 ? 'text-light-primary dark:text-dark-primary' : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'), HARI_SINGKAT[d.getDay()]));
      grafik.appendChild(kol);
    });

    // Perasaan
    var rasa = hitungRasa(n), ulRasa = document.getElementById('rasa');
    document.getElementById('rasa-wadah').hidden = !rasa.length;  // bagian kosong tidak perlu tampil
    rasa.slice(0, 6).forEach(function (r) {
      var e = el('li', 'rounded-full px-3.5 py-1.5 font-label text-[14px] font-semibold ' + (PENGISI.indexOf(r.rasa) >= 0
        ? 'bg-light-secondary-container text-light-on-secondary-container dark:bg-[#00504A] dark:text-[#72F8E9]'
        : 'bg-light-surface-container dark:bg-dark-surface-container'));
      e.textContent = r.rasa + ' · ' + r.kali + '×';
      ulRasa.appendChild(e);
    });

    // Jam cerita
    var ulJam = document.getElementById('jam');
    WAKTU.forEach(function (w) {
      var c = n.filter(function (m) { var h = new Date(m.t).getHours(); return h >= w.dari && h < w.sampai; }).length;
      var baris = el('li', 'grid grid-cols-[1.5rem_9.5rem_1fr_1.5rem] items-center gap-2 font-body text-[14px] whitespace-nowrap');
      baris.appendChild(el('span', 'material-symbols-outlined text-[18px] text-light-on-surface-variant dark:text-dark-on-surface-variant', w.ikon));
      baris.appendChild(el('span', '', w.nama));
      var rel = el('span', 'h-2.5 rounded-full bg-light-surface-container dark:bg-dark-surface-container overflow-hidden');
      var bar = el('span', 'block h-full rounded-full ' + (w.dari === 0 ? 'isi-lowbat' : 'isi-cukup'));
      bar.style.width = Math.round(100 * c / n.length) + '%';
      rel.appendChild(bar);
      baris.appendChild(rel);
      baris.appendChild(el('span', 'font-label font-bold tabular-nums text-right', String(c)));
      ulJam.appendChild(baris);
    });

    // Pola topik (14 hari, dari hasil.js)
    var pola = window.KeluhHasil ? KeluhHasil.pola().slice(0, 3) : [], ulPola = document.getElementById('pola');
    document.getElementById('pola-wadah').hidden = !pola.length;
    pola.forEach(function (x) { ulPola.appendChild(li(KeluhHasil.kalimatPola(x))); });
  }

  // Kartu kecil di sidebar ruang curhat
  function tampilkanKartu() {
    var b = hitung(), isi = document.getElementById('batre-mini-isi');
    if (!isi) return;
    isi.className = 'block h-full rounded-[3px] isi-' + (b ? b.tingkat.warna : 'kosong');
    isi.style.width = (b ? b.persen : 0) + '%';
    teks('batre-mini-teks', b ? b.persen + '% · ' + b.tingkat.nama : 'Belum terisi');
  }

  if (document.getElementById('batre')) tampilkanHalaman();
  if (document.getElementById('grafik')) tampilkanStatistik();
  if (document.getElementById('batre-mini-isi')) tampilkanKartu();  // app.js menyegarkan lagi tiap ada cerita baru

  window.KeluhBaterai = {
    hitung: hitung, keadaan: keadaan, saran: saran, penyemangat: penyemangat,
    begadang: begadang, momen: momen, segarkan: tampilkanKartu, jumlahPenyemangat: PENYEMANGAT.length
  };
})();
