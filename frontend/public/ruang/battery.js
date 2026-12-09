(function () {
  var MOMENTS = 'keluh-app.momen.v1';
  var DAYS = 7, START_VAL = 70;
  var FILLERS = ['lega', 'senang', 'bangga'];
  var DRAINING = ['capek', 'tertekan', 'kesepian', 'sedih', 'cemas', 'takut'];
  var DAY_NAMES = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];

  function moment() {
    try {
      var a = JSON.parse(localStorage.getItem(MOMENTS) || '[]');
      return Array.isArray(a) ? a.filter(function (m) { return m && typeof m.t === 'number' && typeof m.final === 'number'; }) : [];
    } catch (e) { return []; }
  }

  function dayStart(t) { var d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); }
  function daysAgo(t, currentView) { return Math.round((dayStart(currentView) - dayStart(t)) / 864e5); }
  function lateNight(t) { var h = new Date(t).getHours(); return h < 5; }

  function effect(m, currentView) {
    var w = 1 - 0.1 * daysAgo(m.t, currentView), p = Array.isArray(m.p) ? m.p : [];
    return {
      story: 4 * w,
      heavy: (m.final >= 67 ? -10 : m.final >= 40 ? -5 : 0) * w,
      night: (lateNight(m.t) ? -8 : 0) * w,
      ngisi: (p.some(function (x) { return FILLERS.indexOf(x) >= 0; }) ? 5 : 0) * w,
      kuras: (p.some(function (x) { return DRAINING.indexOf(x) >= 0; }) ? -3 : 0) * w
    };
  }

  function level(n) {
    if (n >= 75) return { baseName: 'Penuh', color: 'penuh', mascot: 'bahagia' };
    if (n >= 50) return { baseName: 'Cukup', color: 'cukup', mascot: 'lega' };
    if (n >= 25) return { baseName: 'Mulai lowbat', color: 'lowbat', mascot: 'mengantuk' };
    return { baseName: 'Lowbat', color: 'kosong', mascot: 'berselimut' };
  }

  function compute(semua, currentView) {
    currentView = currentView || Date.now();
    var limit = dayStart(currentView) - (DAYS - 1) * 864e5;
    var content = (semua || moment()).filter(function (m) { return m.t >= limit && m.t <= currentView + 6e4; });
    if (!content.length) return null;
    var count = { story: 0, heavy: 0, night: 0, ngisi: 0, kuras: 0 };
    content.forEach(function (m) {
      var p = effect(m, currentView);
      Object.keys(count).forEach(function (k) { count[k] += p[k]; });
    });
    var percent = Math.round(Math.max(5, Math.min(100, START_VAL + count.story + count.heavy + count.night + count.ngisi + count.kuras)));
    return { percent: percent, level: level(percent), details: count, story: content };
  }

  function rounded(x) { return Math.round(x); }
  function computeFeel(n) {
    var c = {};
    n.forEach(function (m) { (Array.isArray(m.p) ? m.p : []).forEach(function (p) { c[p] = (c[p] || 0) + 1; }); });
    return Object.keys(c).map(function (k) { return { feel: k, times: c[k] }; })
      .sort(function (a, b) { return b.times - a.times; });
  }
  function rata(a) { return a.reduce(function (s, x) { return s + x; }, 0) / a.length; }

  function condition(b, currentView) {
    currentView = currentView || Date.now();
    var n = b.story, a = [];
    var perDay = {};
    n.forEach(function (m) { var h = new Date(m.t).getDay(); perDay[h] = (perDay[h] || 0) + 1; });
    var busyDay = Object.keys(perDay).sort(function (x, y) { return perDay[y] - perDay[x]; })[0];
    a.push('Seminggu ini kamu cerita ' + n.length + ' kali' +
      (n.length >= 3 && perDay[busyDay] >= 2 ? ', paling sering hari ' + DAY_NAMES[busyDay] + '.' : '.'));

    var feel = computeFeel(n)[0];
    if (feel && feel.times >= 2) {
      a.push('Perasaan yang paling sering terdengar: ' + feel.feel + ' (' + feel.times + ' kali).' +
        (FILLERS.indexOf(feel.feel) >= 0 ? ' Senang dengernya.' : ''));
    }

    var night = n.filter(function (m) { return lateNight(m.t); }).length;
    if (night) {
      a.push(night + ' dari ' + n.length + ' ceritamu lewat tengah malam. Kurang tidur bikin perasaan gampang terasa lebih berat.');
    }

    var isNew = n.filter(function (m) { return daysAgo(m.t, currentView) <= 2; }).map(function (m) { return m.final; });
    var oldAge = n.filter(function (m) { return daysAgo(m.t, currentView) > 2; }).map(function (m) { return m.final; });
    if (isNew.length >= 2 && oldAge.length >= 2) {
      var differ = rata(isNew) - rata(oldAge);
      if (differ <= -10) a.push('Tiga hari terakhir ceritamu terdengar lebih ringan dibanding awal minggu.');
      else if (differ >= 10) a.push('Tiga hari terakhir ceritamu terdengar lebih berat dibanding awal minggu. Pelan-pelan aja.');
    }
    return a;
  }

  function saran(b) {
    if (!b) return 'Cerita sebentar ke Nuvo hari ini, nanti baterainya mulai kebaca.';
    var feel = computeFeel(b.story)[0];
    var night = b.story.filter(function (m) { return lateNight(m.t); }).length;
    if (night >= 2 || (night && night * 2 >= b.story.length)) {
      return 'Malam ini coba taruh HP jauh dari kasur sebelum jam 11. Ceritanya bisa dilanjut besok pagi, Nuvo masih ada.';
    }
    if (feel && feel.feel === 'capek' && feel.times >= 2) {
      return 'Kalau bisa, sisihkan 15 menit hari ini buat istirahat tanpa layar. Rebahan juga boleh kok.';
    }
    if (b.percent < 50) {
      return 'Coba jalan kaki 10 menit, minum air putih, atau kabari satu orang yang kamu percaya. Hal kecil gini bantu ngisi ulang.';
    }
    if (b.percent >= 75) return 'Baterai lagi bagus. Ingat-ingat apa yang bikin kamu lega minggu ini, biar bisa diulang.';
    return 'Jaga ritmenya: makan teratur, tidur sebelum tengah malam, dan cerita kalau mulai penuh pikiran.';
  }

  var CHEERS = [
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
  function cheer(currentView) {
    var d = new Date(currentView || Date.now());
    var dayIndex = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5);
    return CHEERS[((dayIndex * 7) % CHEERS.length + CHEERS.length) % CHEERS.length];
  }

  function text(id, t) { var e = document.getElementById(id); if (e) e.textContent = t; }
  function li(content, cssClass) { var e = document.createElement('li'); if (cssClass) e.className = cssClass; e.textContent = content; return e; }

  function greeting(currentView) {
    var h = new Date(currentView).getHours();
    if (h < 5) return 'Masih bangun?';
    if (h < 11) return 'Selamat pagi';
    if (h < 15) return 'Selamat siang';
    if (h < 18) return 'Selamat sore';
    return 'Selamat malam';
  }

  function capital(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : '–'; }
  function activeDay(n) {
    var present = {};
    n.forEach(function (m) { present[dayStart(m.t)] = true; });
    return Object.keys(present).length;
  }
  function setupBreath() {
    var btn = document.getElementById('btn-napas'), textEl = document.getElementById('napas-teks'), ring = document.getElementById('napas-lingkar');
    if (!btn || !textEl || !ring) return;
    var timer = null, FASE = [['tarik', 'Tarik napas', 4], ['tahan', 'Tahan sebentar', 4], ['hembus', 'Hembuskan pelan', 6]];
    var rotation = 0, step = 0, remaining = 0;
    function stop(message) {
      if (timer) { clearInterval(timer); timer = null; }
      ring.setAttribute('data-fase', 'diam');
      textEl.textContent = message || 'Siap mulai? 3 putaran pelan.';
      btn.textContent = 'Mulai napas';
    }
    function tick() {
      var f = FASE[step];
      ring.setAttribute('data-fase', f[0]);
      textEl.textContent = f[1] + ' · ' + remaining + ' dtk (putaran ' + (rotation + 1) + '/3)';
      if (--remaining > 0) return;
      if (++step >= FASE.length) { step = 0; rotation++; }
      if (rotation >= 3) return stop('Selesai. Semoga napasmu agak lebih lega.');
      remaining = FASE[step][2];
    }
    btn.addEventListener('click', function () {
      if (timer) return stop();
      rotation = 0; step = 0; remaining = FASE[0][2];
      btn.textContent = 'Berhenti';
      tick();
      timer = setInterval(tick, 1000);
    });
  }

  function showPage() {
    var currentView = Date.now(), b = compute(null, currentView);
    text('sapaan', greeting(currentView));
    document.getElementById('tengah-malam').hidden = !lateNight(currentView);
    text('penyemangat', cheer(currentView));
    text('saran', saran(b));
    text('beranda-jml', b ? String(b.story.length) : '0');
    text('beranda-hari', (b ? activeDay(b.story) : 0) + '/7');
    var topFeel = b ? computeFeel(b.story)[0] : null;
    text('beranda-rasa', topFeel ? capital(topFeel.feel) : '–');
    setupBreath();
    if (!b) return;
    var content = document.getElementById('batre-isi');
    if (content) {
      content.className = 'batre-isi isi-' + b.level.color;
      requestAnimationFrame(function () { content.style.width = b.percent + '%'; });
    }
    var cell = document.querySelectorAll('#batre .batre-sel > i');
    requestAnimationFrame(function () {
      cell.forEach(function (el, i) {
        el.className = 'isi-' + b.level.color;
        el.style.width = Math.max(0, Math.min(100, (b.percent - i * 20) * 5)) + '%';
      });
    });
    var pill = document.getElementById('batre-pil');
    if (pill) pill.className = pill.className.replace(/\bpil-[\w-]+\b/, 'pil-' + b.level.color);
    document.getElementById('batre').setAttribute('aria-label', 'Baterai ' + b.percent + ' persen, ' + b.level.baseName.toLowerCase());
    text('batre-persen', b.percent + '%');
    text('batre-nama', b.level.baseName);
    document.getElementById('batre-maskot').src = '/maskot/' + b.level.mascot + '.webp';
    document.getElementById('batre-kosong').hidden = true;
  }

  var DAY_SHORT = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];
  var TIME = [
    { baseName: 'Pagi', icon: 'wb_twilight', dari: 5, sampai: 11 },
    { baseName: 'Siang', icon: 'light_mode', dari: 11, sampai: 15 },
    { baseName: 'Sore & malam', icon: 'nights_stay', dari: 15, sampai: 24 },
    { baseName: 'Lewat tengah malam', icon: 'bedtime', dari: 0, sampai: 5 }
  ];
  function loadColor(score) { return score >= 67 ? 'isi-kosong' : score >= 40 ? 'isi-lowbat' : 'isi-penuh'; }
  function el(tag, cssClass, content) { var e = document.createElement(tag); if (cssClass) e.className = cssClass; if (content != null) e.textContent = content; return e; }

  function showStats() {
    var currentView = Date.now(), b = compute(null, currentView);
    document.getElementById('stat-kosong').hidden = !!b;
    if (!b) return;
    [].forEach.call(document.querySelectorAll('[data-ada-cerita]'), function (e) { e.hidden = false; });
    var n = b.story;

    var avgLoad = rounded(rata(n.map(function (m) { return m.final; })));
    text('stat-total', String(n.length));
    text('stat-beban', String(avgLoad));
    text('stat-beban-label', avgLoad >= 67 ? 'Berat' : avgLoad >= 40 ? 'Cukup tegang' : 'Ringan');
    text('stat-hari', activeDay(n) + '/7');

    var k = document.getElementById('keadaan');
    condition(b, currentView).forEach(function (t) { k.appendChild(li(t)); });

    var chart = document.getElementById('grafik'), day = [], maxVal = 1;
    for (var i = 6; i >= 0; i--) {
      var awal = dayStart(currentView) - i * 864e5;
      var content = n.filter(function (m) { return dayStart(m.t) === awal; });
      maxVal = Math.max(maxVal, content.length);
      day.push({ awal: awal, content: content });
    }
    day.forEach(function (h, idx) {
      var d = new Date(h.awal), col = el('div', 'flex flex-col items-center gap-1.5 h-full');
      col.setAttribute('role', 'listitem');
      var night = h.content.some(function (m) { return lateNight(m.t); });
      var label = (idx === 6 ? 'Hari ini' : DAY_NAMES[d.getDay()]) + ': ' +
        (h.content.length ? h.content.length + ' cerita' + (night ? ', ada yang lewat tengah malam' : '') : 'belum ada cerita');
      col.setAttribute('aria-label', label);
      var nightSlot = el('span', 'h-4 flex items-center justify-center shrink-0');
      if (night) {
        var nightIcon = el('span', 'material-symbols-outlined text-light-on-surface-variant dark:text-dark-on-surface-variant', 'bedtime');
        nightIcon.style.fontSize = '14px';
        nightSlot.appendChild(nightIcon);
      }
      col.appendChild(nightSlot);
      var barRatio = el('span', 'flex-1 w-full flex items-end justify-center min-h-0');
      var barEl = el('span', 'w-3/5 max-w-6 rounded-full ' + (h.content.length ? loadColor(rata(h.content.map(function (m) { return m.final; }))) : 'bg-light-outline-variant dark:bg-dark-outline-variant'));
      barEl.style.height = h.content.length ? Math.round(18 + 82 * h.content.length / maxVal) + '%' : '6px';
      barRatio.appendChild(barEl);
      col.appendChild(barRatio);
      col.appendChild(el('span', 'shrink-0 font-label text-[11px] font-semibold ' + (idx === 6 ? 'text-light-primary dark:text-dark-primary' : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'), DAY_SHORT[d.getDay()]));
      chart.appendChild(col);
    });

    var feel = computeFeel(n), feelUl = document.getElementById('rasa');
    document.getElementById('rasa-wadah').hidden = !feel.length;
    feel.slice(0, 6).forEach(function (r) {
      var e = el('li', 'rounded-full px-3.5 py-1.5 font-label text-[14px] font-semibold ' + (FILLERS.indexOf(r.feel) >= 0
        ? 'bg-light-secondary-container text-light-on-secondary-container dark:bg-[#00504A] dark:text-[#72F8E9]'
        : 'bg-light-surface-container dark:bg-dark-surface-container'));
      e.textContent = r.feel + ' · ' + r.times + '×';
      feelUl.appendChild(e);
    });

    var lightN = 0, medN = 0, heavyN = 0;
    n.forEach(function (m) {
      if (m.final >= 67) heavyN++;
      else if (m.final >= 40) medN++;
      else lightN++;
    });
    var kBar = document.getElementById('komposisi-bar'), kKet = document.getElementById('komposisi-ket');
    if (kBar && kKet) {
      [['Ringan', lightN, 'isi-penuh'], ['Cukup tegang', medN, 'isi-lowbat'], ['Berat', heavyN, 'isi-kosong']].forEach(function (g) {
        if (!g[1]) return;
        var seg = el('span', 'h-full ' + g[2]);
        seg.style.width = (100 * g[1] / n.length) + '%';
        kBar.appendChild(seg);
        var item = el('span', 'inline-flex items-center gap-1.5');
        item.appendChild(el('span', 'w-2.5 h-2.5 rounded-full ' + g[2]));
        item.appendChild(document.createTextNode(g[0] + ': ' + g[1] + ' (' + Math.round(100 * g[1] / n.length) + '%)'));
        kKet.appendChild(item);
      });
    }

    var detailUl = document.getElementById('rincian-batre');
    if (detailUl) {
      [
        ['Mau bercerita', b.details.story],
        ['Momen lega / senang', b.details.ngisi],
        ['Beban cerita berat', b.details.heavy],
        ['Perasaan menguras', b.details.kuras],
        ['Cerita lewat tengah malam', b.details.night]
      ].forEach(function (f) {
        var v = rounded(f[1]);
        if (!v) return;
        var row = el('li', 'flex items-center justify-between gap-3 rounded-xl bg-light-surface-container-low dark:bg-dark-surface-container px-3.5 py-2 font-body text-[14px]');
        row.appendChild(el('span', '', f[0]));
        row.appendChild(el('span', 'rounded-full px-2.5 py-0.5 font-label text-[12.5px] font-bold tabular-nums ' + (v > 0
          ? 'bg-light-secondary-container text-light-on-secondary-container dark:bg-[#00504A] dark:text-[#72F8E9]'
          : 'bg-light-error-container/70 text-light-on-error-container dark:bg-[#511F1D] dark:text-[#FFB4AB]'),
          (v > 0 ? '+' : '−') + Math.abs(v) + '%'));
        detailUl.appendChild(row);
      });
    }

    var tLimit = currentView - 14 * 864e5, tCompute = {}, topicUl = document.getElementById('topik');
    moment().forEach(function (m) {
      if (m.t < tLimit || !Array.isArray(m.k)) return;
      m.k.forEach(function (k) { if (typeof k === 'string' && k) tCompute[k] = (tCompute[k] || 0) + 1; });
    });
    var topicList = Object.keys(tCompute).map(function (k) { return { topic: k, times: tCompute[k] }; })
      .sort(function (a, b) { return b.times - a.times; }).slice(0, 6);
    var topicBox = document.getElementById('topik-wadah');
    if (topicBox && topicUl) {
      topicBox.hidden = !topicList.length;
      topicList.forEach(function (t) {
        topicUl.appendChild(el('li', 'rounded-full px-3.5 py-1.5 font-label text-[14px] font-semibold bg-light-surface-container dark:bg-dark-surface-container', t.topic + ' · ' + t.times + '×'));
      });
    }

    var hourUl = document.getElementById('jam');
    TIME.forEach(function (w) {
      var c = n.filter(function (m) { var h = new Date(m.t).getHours(); return h >= w.dari && h < w.sampai; }).length;
      var line = el('li', 'grid grid-cols-[1.25rem_10.25rem_1fr_1.75rem] items-center gap-2.5 font-body text-[13.5px] sm:text-[14px]');
      var clockIcon = el('span', 'material-symbols-outlined text-light-on-surface-variant dark:text-dark-on-surface-variant', w.icon);
      clockIcon.style.fontSize = '18px';
      line.appendChild(clockIcon);
      line.appendChild(el('span', 'whitespace-nowrap truncate', w.baseName));
      var rel = el('span', 'h-2.5 rounded-full bg-light-surface-container dark:bg-dark-surface-container overflow-hidden');
      var bar = el('span', 'block h-full rounded-full ' + (w.dari === 0 ? 'isi-lowbat' : 'isi-cukup'));
      bar.style.width = Math.round(100 * c / n.length) + '%';
      rel.appendChild(bar);
      line.appendChild(rel);
      line.appendChild(el('span', 'font-label font-bold tabular-nums text-right', String(c)));
      hourUl.appendChild(line);
    });

    var pattern = window.KeluhResult ? KeluhResult.pattern().slice(0, 3) : [], patternUl = document.getElementById('pola');
    document.getElementById('pola-wadah').hidden = !pattern.length;
    pattern.forEach(function (x) { patternUl.appendChild(li(KeluhResult.patternSentence(x))); });
  }

  function showCard() {
    var b = compute(), content = document.getElementById('batre-mini-isi');
    if (!content) return;
    content.className = 'block h-full rounded-[3px] isi-' + (b ? b.level.color : 'kosong');
    content.style.width = (b ? b.percent : 0) + '%';
    text('batre-mini-teks', b ? b.percent + '% · ' + b.level.baseName : 'Belum terisi');
  }

  if (document.getElementById('batre')) showPage();
  if (document.getElementById('grafik')) showStats();
  if (document.getElementById('batre-mini-isi')) showCard();

  window.KeluhBattery = {
    compute: compute, condition: condition, saran: saran, cheer: cheer,
    lateNight: lateNight, moment: moment, refresh: showCard, cheerCount: CHEERS.length
  };
})();
