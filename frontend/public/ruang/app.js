(function () {
  var htmlEl = document.documentElement;
  var themeMeta = document.querySelector('meta[name="theme-color"]');
  var themeSwitch = document.getElementById('theme-switch');
  var drawer = document.getElementById('drawer');
  var backdrop = document.getElementById('drawer-backdrop');
  var btnMenu = document.getElementById('btn-menu');
  var sessionList = document.getElementById('session-list');
  var sessionEmpty = document.getElementById('session-empty');
  var caption = document.getElementById('caption');
  var btnClear = document.getElementById('btn-clear');
  var voiceStage = document.getElementById('voice-stage');
  var welcomeHeading = document.getElementById('welcome-heading');
  var chatThread = document.getElementById('chat-thread');
  var bottomDock = document.getElementById('bottom-dock');
  var btnVoiceToggle = document.getElementById('btn-voice-toggle');
  var btnMiniMic = document.getElementById('btn-mini-mic');
  var btnStopSend = document.getElementById('btn-stop-send');
  var waveform = document.getElementById('waveform');
  var textForm = document.getElementById('text-form');
  var textInput = document.getElementById('text-input');
  var defaultHeading = welcomeHeading.textContent.trim();

  var isRecording = false;
  var sibuk = false; // satu cerita diproses pada satu waktu

  // Penjaga di perangkat: kartu bantuan tetap muncul walau server tidak bisa dihubungi. Server memeriksa lebih teliti.
  var crisisWords = /bunuh diri|mau mati|pengen mati|ingin mati|akhiri hidup|mengakhiri hidup|menyakiti diri|nyakitin diri|self.?harm|suicide/i;

  // Two themes: white (default) and deep navy (`dark` class). An old saved 'dark' value maps to navy.
  function setTheme(blue) {
    htmlEl.classList.toggle('dark', blue);
    themeSwitch.setAttribute('aria-checked', blue ? 'true' : 'false');
    themeMeta.setAttribute('content', blue ? '#0B1C30' : '#F8F9FF');
  }
  try { var saved = localStorage.getItem('keluh-theme'); setTheme(saved === 'blue' || saved === 'dark'); } catch (e) { setTheme(false); }

  // Nuvo ingat cerita terakhir: bawaan nyala, bisa dimatikan di Pengaturan
  var KUNCI_INGAT = 'keluh-app.ingat';
  var ingatSwitch = document.getElementById('ingat-switch');
  function bolehIngat() { try { return localStorage.getItem(KUNCI_INGAT) !== '0'; } catch (e) { return false; } }
  function setIngat(nyala) { ingatSwitch.setAttribute('aria-checked', nyala ? 'true' : 'false'); }
  setIngat(bolehIngat());
  ingatSwitch.addEventListener('click', function () {
    var nyala = ingatSwitch.getAttribute('aria-checked') !== 'true';
    setIngat(nyala);
    try { localStorage.setItem(KUNCI_INGAT, nyala ? '1' : '0'); } catch (e) {}
  });

  themeSwitch.addEventListener('click', function () {
    var blue = themeSwitch.getAttribute('aria-checked') !== 'true';
    setTheme(blue);
    try { localStorage.setItem('keluh-theme', blue ? 'blue' : 'light'); } catch (e) {}
  });

  // ---- Sidebar (otomatis aktif di desktop, drawer geser di HP) ----
  var desktopMQ = window.matchMedia('(min-width: 768px)');
  function isDesktop() { return desktopMQ.matches; }
  var workspace = document.getElementById('workspace');
  var moodIsland = document.getElementById('mood-island');
  var hoverTimer = null;
  function syncIslandShift() {
    if (!workspace || !moodIsland) return;
    workspace.classList.toggle('island-active', moodIsland.classList.contains('is-hovered') || moodIsland.classList.contains('is-open'));
  }

  function setDrawer(open) {
    if (isDesktop()) {
      drawer.inert = false;
      drawer.classList.remove('-translate-x-full');
      backdrop.classList.add('opacity-0', 'pointer-events-none');
      btnMenu.setAttribute('aria-expanded', 'true');
      renderSessions();
      return;
    }
    drawer.classList.toggle('-translate-x-full', !open);
    drawer.inert = !open;
    backdrop.classList.toggle('opacity-0', !open);
    backdrop.classList.toggle('pointer-events-none', !open);
    btnMenu.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) { renderSessions(); document.getElementById('btn-new').focus(); } else { btnMenu.focus(); }
  }
  btnMenu.addEventListener('click', function () { setDrawer(true); });
  document.getElementById('btn-drawer-close').addEventListener('click', function () { setDrawer(false); });
  backdrop.addEventListener('click', function () { setDrawer(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (konfirmasi.classList.contains('is-open')) jawabKonfirmasi(false); // tutup dialog konfirmasi dulu, pengaturan tetap terbuka
    else if (settings.classList.contains('is-open')) setSettings(false);
    else if (moodIsland && (moodIsland.classList.contains('is-open') || moodIsland.classList.contains('is-hovered'))) {
      moodIsland.classList.remove('is-open', 'is-hovered');
      syncIslandShift();
    }
    else if (!isDesktop() && !drawer.inert) setDrawer(false);
  });

  // ---- Dynamic Island Statistik Mood (hover smooth + histeresis anti-kedip) ----
  if (moodIsland) {
    moodIsland.addEventListener('mouseenter', function () {
      if (hoverTimer) { clearTimeout(hoverTimer); hoverTimer = null; }
      moodIsland.classList.add('is-hovered');
      syncIslandShift();
    });
    moodIsland.addEventListener('mouseleave', function () {
      if (hoverTimer) clearTimeout(hoverTimer);
      hoverTimer = setTimeout(function () {
        moodIsland.classList.remove('is-hovered', 'is-open');
        syncIslandShift();
      }, 95);
    });
    moodIsland.addEventListener('click', function (e) {
      if (window.matchMedia('(hover: none)').matches && !e.target.closest('button')) {
        e.stopPropagation();
        moodIsland.classList.toggle('is-open');
        syncIslandShift();
      }
    });
    moodIsland.addEventListener('keydown', function (e) {
      if ((e.key === 'Enter' || e.key === ' ') && e.target === moodIsland) {
        e.preventDefault();
        moodIsland.classList.toggle('is-open');
        syncIslandShift();
      }
    });
    document.addEventListener('click', function (e) {
      if (!moodIsland.contains(e.target)) {
        moodIsland.classList.remove('is-open', 'is-hovered');
        syncIslandShift();
      }
    });
  }

  // ---- Pengaturan (lembar bawah / kartu) ----
  var settings = document.getElementById('settings');
  settings.inert = true;
  var lastFocus = null;
  function setSettings(open) {
    settings.classList.toggle('is-open', open);
    settings.setAttribute('aria-hidden', open ? 'false' : 'true');
    settings.inert = !open; // tertutup = tidak bisa difokus/diklik selama fade-out
    if (open) {
      lastFocus = document.activeElement;
      if (!isDesktop() && !drawer.inert) setDrawer(false);
      document.getElementById('theme-switch').focus();
    } else if (lastFocus) {
      lastFocus.focus();
    }
  }
  // ---- Konfirmasi hapus permanen (pengganti confirm() bawaan browser) ----
  var konfirmasi = document.getElementById('konfirmasi');
  konfirmasi.inert = true;
  var konfJawab = null, konfFokus = null;
  function jawabKonfirmasi(ya) {
    if (!konfJawab) return;
    var cb = konfJawab;
    konfJawab = null;
    konfirmasi.classList.remove('is-open');
    konfirmasi.setAttribute('aria-hidden', 'true');
    konfirmasi.inert = true;
    if (konfFokus && document.contains(konfFokus)) konfFokus.focus();
    cb(ya);
  }
  // tanya(pesan, label, lanjut): lanjut() hanya dipanggil bila pengguna menekan tombol hapus
  function tanya(pesan, label, lanjut) {
    if (konfJawab) jawabKonfirmasi(false);
    konfFokus = document.activeElement;
    document.getElementById('konf-pesan').textContent = pesan;
    document.getElementById('konf-ya').textContent = label;
    konfJawab = function (ya) { if (ya) lanjut(); };
    konfirmasi.inert = false;
    konfirmasi.setAttribute('aria-hidden', 'false');
    konfirmasi.classList.add('is-open');
    konfirmasi.querySelector('[data-batal].font-label').focus(); // fokus awal di Batal: aman kalau Enter tidak sengaja
  }
  konfirmasi.querySelectorAll('[data-batal]').forEach(function (el) {
    el.addEventListener('click', function () { jawabKonfirmasi(false); });
  });
  document.getElementById('konf-ya').addEventListener('click', function () { jawabKonfirmasi(true); });

  document.getElementById('btn-settings').addEventListener('click', function () { setSettings(true); });
  document.getElementById('btn-settings-side').addEventListener('click', function () { setSettings(true); });
  document.getElementById('btn-settings-close').addEventListener('click', function () { setSettings(false); });
  document.getElementById('settings-backdrop').addEventListener('click', function () { setSettings(false); });

  // ---- Saved sessions (localStorage, this device only) ----
  // Shape: [{ id, title, updatedAt, messages: [{ role: 'user' | 'ai', text }] }], newest first.
  var STORE = 'keluh-sessions';
  var MAX_SESSIONS = 50;
  var sessions = [];
  var current = null;
  try { sessions = JSON.parse(localStorage.getItem(STORE)) || []; } catch (e) { sessions = []; }
  if (!Array.isArray(sessions)) sessions = [];

  function saveSessions() {
    try { localStorage.setItem(STORE, JSON.stringify(sessions)); } catch (e) { /* storage full or blocked: chat still works, just not saved */ }
  }

  // Add a message to a session (creates the current one on first message) and move it to the top.
  function record(session, role, text, hasil) {
    if (!session) {
      session = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), title: text.slice(0, 60), updatedAt: 0, messages: [] };
      current = session;
    }
    var pesan = { role: role, text: text };
    if (hasil) pesan.hasil = hasil;
    session.messages.push(pesan);
    session.updatedAt = Date.now();
    sessions = [session].concat(sessions.filter(function (s) { return s.id !== session.id; })).slice(0, MAX_SESSIONS);
    saveSessions();
    setTimeout(function () {
      if (isDesktop() || !drawer.inert) renderSessions();
      if (typeof refreshMoodStats === 'function') refreshMoodStats();
    }, 520); // setelah animasi kirim (420 ms) supaya render sidebar/statistik tidak bikin patah
    return session;
  }

  // Label kelompok tanggal untuk daftar riwayat
  function kelompok(ts) {
    var d = new Date(ts), now = new Date();
    var hari = function (x) { return new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(); };
    var selisih = Math.round((hari(now) - hari(d)) / 864e5);
    return selisih <= 0 ? 'Hari ini' : selisih === 1 ? 'Kemarin' : selisih < 7 ? '7 hari terakhir' : 'Sebelumnya';
  }

  function renderSessions() {
    var frag = document.createDocumentFragment();
    sessionEmpty.classList.toggle('hidden', sessions.length > 0);
    sessionList.classList.toggle('hidden', sessions.length === 0);
    document.getElementById('session-count').textContent = sessions.length ? sessions.length + ' cerita' : '';
    var label = null;
    sessions.forEach(function (s) {
      var g = kelompok(s.updatedAt);
      if (g !== label) {
        label = g;
        var h = document.createElement('p');
        h.className = 'px-3 pt-4 pb-1.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant';
        h.textContent = g;
        frag.appendChild(h);
      }
      var row = document.createElement('div');
      var active = current && current.id === s.id;
      row.className = 'group relative flex items-center gap-1 rounded-2xl transition-colors ' + (active ? 'bg-light-surface-container dark:bg-dark-surface-container' : 'hover:bg-light-surface-container-low dark:hover:bg-dark-surface-container');
      if (active) {
        var bar = document.createElement('span');
        bar.className = 'absolute left-0 top-3 bottom-3 w-1 rounded-full bg-light-secondary dark:bg-dark-secondary';
        row.appendChild(bar);
      }

      var open = document.createElement('button');
      open.type = 'button';
      open.className = 'flex-1 min-w-0 text-left pl-4 pr-1 py-2.5';
      if (active) open.setAttribute('aria-current', 'true');
      var title = document.createElement('span');
      title.className = 'block truncate font-body text-body-md font-semibold';
      title.textContent = s.title; // user text: textContent only, never innerHTML
      var last = s.messages[s.messages.length - 1];
      var meta = document.createElement('span');
      meta.className = 'mt-0.5 flex items-center gap-1.5 font-label text-label-sm font-normal text-light-on-surface-variant dark:text-dark-on-surface-variant';
      var jam = document.createElement('span');
      jam.className = 'shrink-0';
      jam.textContent = new Date(s.updatedAt).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' });
      var cuplik = document.createElement('span');
      cuplik.className = 'truncate';
      cuplik.textContent = last && last.role === 'ai' ? '· ' + last.text : '';
      meta.appendChild(jam);
      meta.appendChild(cuplik);
      open.appendChild(title);
      open.appendChild(meta);
      open.addEventListener('click', function () { openSession(s.id); });

      var del = document.createElement('button');
      del.type = 'button';
      del.setAttribute('aria-label', 'Hapus obrolan: ' + s.title);
      del.className = 'mr-1 w-9 h-9 shrink-0 rounded-full flex items-center justify-center text-light-on-surface-variant dark:text-dark-on-surface-variant opacity-60 group-hover:opacity-100 focus-visible:opacity-100 hover:text-light-error dark:hover:text-dark-error';
      del.innerHTML = '<span class="material-symbols-outlined text-[20px]">delete</span>';
      del.addEventListener('click', function () {
        tanya('Obrolan "' + s.title + '" akan dihapus dari perangkat ini dan tidak bisa dikembalikan.', 'Hapus', function () {
          sessions = sessions.filter(function (x) { return x.id !== s.id; });
          saveSessions();
          if (current && current.id === s.id) newChat();
          renderSessions();
        });
      });

      row.appendChild(open);
      row.appendChild(del);
      frag.appendChild(row);
    });
    sessionList.textContent = '';
    sessionList.appendChild(frag);
  }

  // ---- Statistik mood interaktif (hari & jam sekian) ----
  var HARI_SINGKAT = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];
  var BULAN_SINGKAT = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
  var TONE_CLASS = {
    kosong: 'bg-light-outline-variant dark:bg-dark-outline-variant',
    low: 'bg-light-primary dark:bg-[#3A68B0]',
    mid: 'bg-light-primary-container dark:bg-[#5B8EE6]',
    good: 'bg-light-secondary dark:bg-dark-secondary',
    peak: 'bg-light-relief dark:bg-[#72F8E9]'
  };
  var activeMoodIdx = 6;
  var moodDays = [];

  function tingkat(skor) {
    if (skor >= 67) return { nama: 'Berat', maskot: 'memeluk', tone: 'low' };
    if (skor >= 40) return { nama: 'Cukup tegang', maskot: 'berpikir', tone: 'mid' };
    return { nama: 'Relatif tenang', maskot: 'lega', tone: 'good' };
  }
  function rata(a) { return a.reduce(function (s, x) { return s + x; }, 0) / a.length; }
  function jam(t) { var d = new Date(t); return String(d.getHours()).padStart(2, '0') + '.' + String(d.getMinutes()).padStart(2, '0'); }

  function dayKey(d) {
    return d.getFullYear() + '-' + d.getMonth() + '-' + d.getDate();
  }

  function buildMoodDays(momen) {
    var now = new Date(), days = [];
    for (var i = 6; i >= 0; i--) {
      var d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
      var isi = momen.filter(function (m) { return dayKey(new Date(m.t)) === dayKey(d); });
      var label = (i === 0 ? 'Hari ini, ' : '') + HARI_SINGKAT[d.getDay()] + ' ' + d.getDate() + ' ' + BULAN_SINGKAT[d.getMonth()];
      if (!isi.length) {
        days.push({ day: HARI_SINGKAT[d.getDay()], dateLabel: label, time: '–', detail: 'Belum ada cerita', height: 6, tone: 'kosong' });
        continue;
      }
      var skor = rata(isi.map(function (m) { return m.final; })), t = tingkat(skor);
      days.push({
        day: HARI_SINGKAT[d.getDay()], dateLabel: label, time: jam(isi[isi.length - 1].t) + ' WIB',
        detail: isi.length + ' cerita · ' + t.nama, height: Math.round(12 + (100 - skor) * 0.38), tone: t.tone
      });
    }
    return days;
  }

  function renderBarGroup(containerId, days, isIsland) {
    var box = document.getElementById(containerId);
    if (!box) return;
    box.textContent = '';
    days.forEach(function (d, i) {
      var active = i === activeMoodIdx;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.setAttribute('data-day-idx', String(i));
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      btn.setAttribute('aria-label', d.dateLabel + ': ' + d.detail);
      btn.className = 'flex flex-1 flex-col items-center gap-1 rounded-lg py-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary dark:focus-visible:ring-dark-secondary cursor-pointer';

      var bar = document.createElement('span');
      bar.className = (isIsland ? 'mood-island-bar ' : '') + 'w-2.5 rounded-full transition-opacity duration-150 ' + TONE_CLASS[d.tone] +
        (active ? ' opacity-100 ring-2 ring-light-secondary dark:ring-dark-secondary ring-offset-1 ring-offset-white dark:ring-offset-[#0B1C30]' : ' opacity-65');
      bar.style.height = (isIsland ? d.height : Math.round(d.height * 1.05)) + 'px';

      var lbl = document.createElement('span');
      lbl.className = 'font-label font-semibold text-[10px] transition-colors duration-150 ' + (active
        ? 'text-light-primary dark:text-dark-on-surface'
        : 'text-light-on-surface-variant dark:text-dark-on-surface-variant');
      lbl.textContent = d.day;

      btn.appendChild(bar);
      btn.appendChild(lbl);
      btn.addEventListener('mouseenter', function () { selectMoodDay(i); });
      btn.addEventListener('click', function () { selectMoodDay(i); });
      box.appendChild(btn);
    });
  }

  function updateMoodReadout() {
    var d = moodDays[activeMoodIdx];
    if (!d) return;
    var whenText = d.dateLabel + ' · ' + d.time;
    var moodText = d.detail;

    var islandPill = document.getElementById('island-time-pill');
    var islandWhen = document.getElementById('island-detail-when');
    var islandMood = document.getElementById('island-detail-mood');
    if (islandPill) islandPill.textContent = d.day + ' · ' + d.time;
    if (islandWhen) islandWhen.textContent = whenText;
    if (islandMood) islandMood.textContent = moodText;

    var setBadge = document.getElementById('settings-day-badge');
    var setWhen = document.getElementById('settings-detail-when');
    var setMood = document.getElementById('settings-detail-mood');
    if (setBadge) setBadge.textContent = d.time;
    if (setWhen) setWhen.textContent = whenText;
    if (setMood) setMood.textContent = moodText;
  }

  function selectMoodDay(idx) {
    if (activeMoodIdx === idx) return;
    activeMoodIdx = idx;
    ['island-bars', 'settings-bars'].forEach(function (id) {
      var box = document.getElementById(id);
      if (!box) return;
      var btns = box.querySelectorAll('button[data-day-idx]');
      btns.forEach(function (btn, i) {
        var active = i === activeMoodIdx;
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        var bar = btn.firstElementChild;
        var lbl = btn.lastElementChild;
        if (bar) {
          bar.classList.toggle('ring-2', active);
          bar.classList.toggle('ring-light-secondary', active);
          bar.classList.toggle('dark:ring-dark-secondary', active);
          bar.classList.toggle('ring-offset-1', active);
          bar.classList.toggle('ring-offset-white', active);
          bar.classList.toggle('dark:ring-offset-[#0B1C30]', active);
          bar.classList.toggle('opacity-100', active);
          bar.classList.toggle('opacity-65', !active);
        }
        if (lbl) {
          lbl.className = 'font-label font-semibold text-[10px] transition-colors duration-150 ' + (active
            ? 'text-light-primary dark:text-dark-on-surface'
            : 'text-light-on-surface-variant dark:text-dark-on-surface-variant');
        }
      });
    });
    updateMoodReadout();
  }

  function isi(id, teks) { var e = document.getElementById(id); if (e) e.textContent = teks; }

  function refreshMoodStats() {
    var batas = Date.now() - 7 * 864e5;
    var momen = KeluhHasil.momen().filter(function (m) { return m.t >= batas; });
    moodDays = buildMoodDays(momen);
    var durasi = momen.filter(function (m) { return m.d; }).map(function (m) { return m.d; });
    var hitung = {};
    momen.forEach(function (m) { var n = tingkat(m.final).nama; hitung[n] = (hitung[n] || 0) + 1; });
    var sering = Object.keys(hitung).sort(function (a, b) { return hitung[b] - hitung[a]; })[0];
    var contoh = momen.filter(function (m) { return tingkat(m.final).nama === sering; })[0];
    var tegang = momen.filter(function (m) { return m.final >= 40; });
    var malam = tegang.filter(function (m) { var h = new Date(m.t).getHours(); return h >= 18; }).length;
    var rawan = tegang.length >= 2 && malam * 2 > tegang.length ? 'Tegang paling sering malam hari' : 'Pola jam belum terlihat';
    ['island-count', 'settings-stat-count'].forEach(function (id) { isi(id, String(momen.length)); });
    ['island-avg', 'settings-stat-avg'].forEach(function (id) { isi(id, durasi.length ? String(Math.round(rata(durasi))) : '–'); });
    ['island-mood-top', 'settings-stat-top'].forEach(function (id) { isi(id, sering || 'Belum ada'); });
    ['island-mood-img', 'settings-stat-img'].forEach(function (id) {
      var img = document.getElementById(id);
      if (img) img.src = '/maskot/' + (contoh ? tingkat(contoh.final).maskot : 'menyapa') + '.webp';
    });
    // Baterai mental: pola topik x perasaan (14 hari). Pulau tingginya tetap, jadi di sana versi pendeknya
    // menggantikan pola jam; Pengaturan punya bloknya sendiri dengan kalimat lengkap.
    var pl = KeluhHasil.pola()[0];
    isi('island-pola', pl ? pl.perasaan.charAt(0).toUpperCase() + pl.perasaan.slice(1) + ' tiap cerita soal ' + pl.topik + ' (' + pl.kali + ' dari ' + pl.dari + ')' : rawan);
    isi('settings-pola', rawan);
    isi('settings-baterai', pl ? KeluhHasil.kalimatPola(pl) : 'Belum kelihatan. Cerita aja terus, nanti polanya muncul sendiri.');
    var sumber = momen.length ? '' : 'Belum ada cerita 7 hari ini';
    isi('island-source', sumber);
    isi('settings-stat-source', 'Makin tinggi = makin lega' + (sumber ? ' · ' + sumber : ''));

    if (window.KeluhBaterai) KeluhBaterai.segarkan();
    renderBarGroup('island-bars', moodDays, true);
    renderBarGroup('settings-bars', moodDays, false);
    updateMoodReadout();
  }
  document.addEventListener('keluh-momen', refreshMoodStats);

  function syncLayout() {
    if (isDesktop()) {
      drawer.inert = false;
      drawer.classList.remove('-translate-x-full');
      backdrop.classList.add('opacity-0', 'pointer-events-none');
      btnMenu.setAttribute('aria-expanded', 'true');
      renderSessions();
    } else {
      var open = !drawer.classList.contains('-translate-x-full');
      drawer.inert = !open;
      btnMenu.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
  }
  syncLayout();
  refreshMoodStats();
  if (desktopMQ.addEventListener) desktopMQ.addEventListener('change', syncLayout);
  else if (desktopMQ.addListener) desktopMQ.addListener(syncLayout);

  function resetChat() {
    if (obrolan) batalObrolan();
    KeluhHasil.henti();
    chatThread.innerHTML = '';
    chatThread.style.opacity = '';
  }

  function newChat() {
    resetChat();
    current = null;
    showVoiceStage(false);
    if (isDesktop() || !drawer.inert) renderSessions();
  }

  function openSession(id) {
    var s = sessions.find(function (x) { return x.id === id; });
    if (!s) return;
    if (current === s) { if (!isDesktop()) setDrawer(false); return; }
    current = s;
    if (isDesktop()) renderSessions();
    else setDrawer(false);
    var tampilkan = function () {
      resetChat();
      chatThread.style.opacity = '0';
      s.messages.forEach(function (m, i) {
        var sesudah = s.messages[i + 1];
        if (m.role === 'user' && sesudah && sesudah.hasil && sesudah.hasil.obrolan) return; // salinan obrolan lama
        appendMessage(m.role, m.text, false, m.hasil && KeluhHasil.kartu(m.hasil));
      });
      requestAnimationFrame(function () { chatThread.style.opacity = ''; }); // fade masuk (transisi opacity #chat-thread)
    };
    // obrolan lama memudar dulu, baru isi obrolan yang dipilih
    if (chatThread.classList.contains('hidden') || reduceMotionMQ.matches) return tampilkan();
    chatThread.style.opacity = '0';
    setTimeout(function () { if (current === s) tampilkan(); }, 200);
  }

  document.getElementById('btn-new').addEventListener('click', function () { newChat(); if (!isDesktop()) setDrawer(false); });
  document.getElementById('btn-clear-all').addEventListener('click', function () {
    if (!sessions.length) return;
    tanya('Semua ' + sessions.length + ' cerita di perangkat ini akan dihapus dan tidak bisa dikembalikan.', 'Hapus semua', function () {
      sessions = [];
      try { localStorage.removeItem(STORE); } catch (e) {}
      KeluhHasil.hapusMomen();
      KeluhAPI.akhiriSemua();
      newChat();
      renderSessions();
      refreshMoodStats();
    });
  });

  var chatRevealQueue = [];
  var chatRevealTimer = null;
  var reduceMotionMQ = window.matchMedia('(prefers-reduced-motion: reduce)');

  function showChatStage(onShown) {
    if (onShown) chatRevealQueue.push(onShown);
    voiceStage.classList.add('opacity-0', 'scale-90', 'pointer-events-none');
    if (chatRevealTimer) return;
    chatRevealTimer = setTimeout(function () {
      chatRevealTimer = null;
      voiceStage.classList.add('hidden');
      chatThread.classList.remove('hidden', 'opacity-0', 'translate-y-2');
      btnMiniMic.classList.remove('hidden');
      var queue = chatRevealQueue.splice(0);
      queue.forEach(function (fn) { fn(); });
    }, 200);
  }

  function showVoiceStage(startRecording) {
    if (chatRevealTimer) { clearTimeout(chatRevealTimer); chatRevealTimer = null; }
    chatRevealQueue = [];
    chatThread.classList.add('opacity-0', 'translate-y-2');
    setTimeout(function () {
      chatThread.classList.add('hidden');
      btnMiniMic.classList.add('hidden');
      voiceStage.classList.remove('hidden');
      requestAnimationFrame(function () {
        voiceStage.classList.remove('opacity-0', 'scale-90', 'pointer-events-none');
        if (startRecording) startVoice();
      });
    }, 220);
  }

  // Bubble pesan baru muncul halus dari bawah. Tanpa mengukur posisi (getBoundingClientRect) supaya tidak memaksa layout.
  function launchSendFly(bubble, wrapper) {
    bubble.style.opacity = '';
    wrapper.scrollIntoView({ behavior: 'smooth', block: 'end' });
    if (reduceMotionMQ.matches) return;
    bubble.classList.add('msg-send-fly');
    bubble.addEventListener('animationend', function () { bubble.classList.remove('msg-send-fly'); }, { once: true });
  }

  function appendMessage(role, text, animate, isiKartu) {
    var shouldAnimate = animate !== false && !reduceMotionMQ.matches;
    var hiddenThread = chatThread.classList.contains('hidden');

    var wrapper = document.createElement('div');
    wrapper.className = role === 'user' ? 'flex justify-end' : 'flex justify-start';

    var bubble = document.createElement('div');
    if (role === 'user') {
      bubble.className = 'max-w-[85%] rounded-lg rounded-br-sm px-gutter-md py-gutter-sm bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-body text-body-md text-pretty';
    } else {
      bubble.className = 'max-w-[88%] rounded-lg rounded-bl-sm px-gutter-md py-gutter-sm bg-light-surface-container-lowest dark:bg-dark-surface-container border border-light-outline-variant dark:border-dark-outline-variant text-light-on-surface dark:text-dark-on-surface font-body text-body-md text-pretty flex flex-col gap-gutter-sm';
    }

    var p = document.createElement('p');
    p.textContent = text;
    if (isiKartu) {
      bubble.className = 'w-full rounded-lg px-gutter-md py-gutter-lg bg-light-surface-container-lowest dark:bg-dark-surface-container border border-light-outline-variant dark:border-dark-outline-variant text-light-on-surface dark:text-dark-on-surface'; // kartu hasil: selebar layar, bukan gelembung
      bubble.appendChild(isiKartu);
    } else {
      bubble.appendChild(p);
    }

    wrapper.appendChild(bubble);
    chatThread.appendChild(wrapper);
    var posisi = isiKartu ? 'start' : 'end'; // kartu dibaca dari atas, bukan langsung digulung ke ujungnya

    if (hiddenThread) {
      if (shouldAnimate && role === 'user') {
        bubble.style.opacity = '0';
        showChatStage(function () { launchSendFly(bubble, wrapper); });
      } else {
        showChatStage(function () { wrapper.scrollIntoView({ behavior: 'auto', block: posisi }); });
      }
      return { bubble: bubble, teks: p };
    }

    if (shouldAnimate && role === 'user') {
      launchSendFly(bubble, wrapper);
    } else if (shouldAnimate && role === 'ai') {
      wrapper.scrollIntoView({ behavior: 'smooth', block: posisi });
      bubble.classList.add('msg-ai-in');
      bubble.addEventListener('animationend', function () { bubble.classList.remove('msg-ai-in'); }, { once: true });
    } else {
      wrapper.scrollIntoView({ behavior: animate === false ? 'auto' : 'smooth', block: posisi });
    }
    return { bubble: bubble, teks: p };
  }

  // ---- persetujuan: sebelum ini tidak ada yang direkam atau dikirim ----
  var persetujuan = document.getElementById('persetujuan');
  var centang = document.getElementById('setuju-centang');
  var tombolSetuju = document.getElementById('setuju-ya');
  var lanjutSetuju = null;
  persetujuan.inert = true;
  KeluhAPI.POIN_PERSETUJUAN.forEach(function (p) {
    var li = document.createElement('li');
    li.textContent = p;
    document.getElementById('setuju-poin').appendChild(li);
  });
  function bukaPersetujuan(buka) {
    persetujuan.classList.toggle('is-open', buka);
    persetujuan.setAttribute('aria-hidden', buka ? 'false' : 'true');
    persetujuan.inert = !buka;
    if (buka) centang.focus();
  }
  function denganPersetujuan(lanjut) {
    if (KeluhAPI.setuju()) return lanjut();
    lanjutSetuju = lanjut;
    centang.checked = false;
    tombolSetuju.disabled = true;
    bukaPersetujuan(true);
  }
  centang.addEventListener('change', function () { tombolSetuju.disabled = !centang.checked; });
  tombolSetuju.addEventListener('click', function () {
    if (!centang.checked) return;
    KeluhAPI.beriPersetujuan();
    bukaPersetujuan(false);
    var lanjut = lanjutSetuju;
    lanjutSetuju = null;
    if (lanjut) lanjut();
  });
  document.getElementById('setuju-tidak').addEventListener('click', function () { lanjutSetuju = null; bukaPersetujuan(false); });
  var btnBatalSetuju = document.getElementById('btn-batal-setuju');
  btnBatalSetuju.addEventListener('click', function () {
    var label = btnBatalSetuju.lastElementChild;
    label.textContent = 'Menghapus…';
    KeluhAPI.batalkanPersetujuan().then(function (beres) {
      label.textContent = beres ? 'Persetujuan dibatalkan, data di server dihapus' : 'Dibatalkan. Sisa data di server terhapus otomatis dalam 30 menit';
      setTimeout(function () { label.textContent = 'Batalkan persetujuan & hapus data di server'; }, 4000);
    });
  });

  // ---- satu alur cerita: kirim → analisis → kartu hasil ----
  function tombolUlang(pesan, ulang) {
    var k = document.createElement('div');
    k.className = 'flex flex-col gap-gutter-sm';
    var p = document.createElement('p');
    p.textContent = pesan;
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'self-start rounded-full px-gutter-md py-gutter-sm font-label text-label-lg bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary';
    b.textContent = 'Coba lagi';
    b.addEventListener('click', function () {
      if (sibuk) return;
      k.closest('[data-balasan]').remove();
      ulang();
    });
    k.appendChild(p);
    k.appendChild(b);
    return k;
  }

  // cerita: { teks } untuk tulisan, atau { obrolan, potongan } sesudah ngobrol dengan Nuvo
  function curhat(cerita, gelembung, sesi) {
    sibuk = true;
    var tunggu = appendMessage('ai', '', true);
    var nuvo = cerita.obrolan
      ? KeluhHasil.nuvoTunggu('berpikir', 'Nuvo lagi merangkum obrolan kalian')
      : KeluhHasil.nuvoTunggu('berpikir', 'Nuvo lagi membaca ceritamu');
    tunggu.teks.appendChild(nuvo);
    tunggu.bubble.parentElement.setAttribute('data-balasan', '');
    // sapaan "aku dengerin dulu" selagi diproses; dipanggil langsung agar browser masih mengizinkan suara
    if (!cerita.obrolan && !crisisWords.test(cerita.teks || '')) KeluhHasil.sapa();
    // pengguna bisa pindah obrolan selagi menunggu
    var tampil = function () { return current === sesi && tunggu.bubble.isConnected; };
    var sid, analisis;
    var kirimCerita = cerita.obrolan
      ? cerita.obrolan.sesi.then(function (id) { sid = id; return KeluhAPI.selesai(id, cerita.potongan); })
      : KeluhAPI.sesiBaru().then(function (id) { sid = id; return KeluhAPI.tulis(id, cerita.teks); });
    kirimCerita.then(function (a) {
      if (cerita.krisis) { a.crisis = true; a.support = a.support || cerita.krisis; } // terdengar saat mengobrol
      analisis = a;
      var teks = a.transcript.text.trim();
      if (!teks) {
        KeluhAPI.akhiri(sid).catch(function () {});
        KeluhHasil.diam();
        tunggu.teks.textContent = 'Aku belum dengar apa-apa. Coba lagi ya, sedikit lebih dekat ke mikrofon.';
        return;
      }
      return lanjutkan(a);
    }).catch(function (e) {
      KeluhHasil.diam();
      var darurat = (analisis && analisis.crisis) || crisisWords.test(cerita.teks || (analisis && analisis.transcript.text) || '');
      tunggu.teks.textContent = '';
      tunggu.bubble.textContent = '';
      if (darurat) tunggu.bubble.appendChild(KeluhHasil.kartuDukungan(analisis && analisis.support));
      if (e.status === 422 || e.status === 400) { // rekaman ditolak: mengirim ulang tidak akan menolong
        var p = document.createElement('p');
        p.textContent = e.message;
        tunggu.bubble.appendChild(p);
      } else {
        tunggu.bubble.appendChild(tombolUlang(e.message, function () {
          denganPersetujuan(function () { curhat(cerita, gelembung, sesi); });
        }));
      }
    }).finally(function () { sibuk = false; });

    function lanjutkan(a) {
      analisis = a;
      if (a.crisis) KeluhHasil.diam(); // bantuan darurat tampil tanpa suara sapaan
      tunggu.teks.appendChild(nuvo.pose('berpikir', 'Sebentar ya, Nuvo lagi mikir'));
      if (a.crisis && tampil()) tunggu.bubble.insertBefore(KeluhHasil.kartuDukungan(a.support), tunggu.teks);
      return KeluhAPI.reframe(sid).then(function (rf) {
        var h = KeluhHasil.ringkas(a, rf);
        if (h.krisis) KeluhHasil.diam();
        h.obrolan = !!cerita.obrolan;
        KeluhHasil.catatMomen(h.t, h.skor, h.obrolan && a.vocal && a.vocal.recorded, h.perasaan, h.topik);
        // obrolan suara: yang disimpan di perangkat hanya kartunya, bukan salinan obrolan
        var dilihat = current, terlihat = tampil();
        var tersimpan = record(sesi, 'ai', (h.obrolan && h.ringkasan) || h.inti || h.catatan, h);
        if (terlihat) sesi = tersimpan;
        else current = dilihat; // pengguna sudah pindah obrolan: jangan ditarik kembali
        if (!tampil()) return;
        if (!h.krisis) nuvo.pose('menyemangati', 'Hampir siap');
        return (h.krisis || h.obrolan ? Promise.resolve(null) : KeluhHasil.siapkanPesan(sid)).then(function (pesan) {
          if (!tampil()) return;
          tunggu.bubble.parentElement.remove();
          appendMessage('ai', '', true, KeluhHasil.kartu(h, sid, pesan));
        });
      });
    }
  }

  // Tulisan yang terlalu pendek untuk dibaca sebagai cerita ("halo", "p", "capek") tidak langsung dijadikan kartu:
  // Nuvo membalas dulu dan mengajak cerita, lalu tulisan berikutnya digabung. Paling banyak sekali mengajak.
  var SAPAAN = /^(h+a+l+o+|h+a+i+|hi+|hey+|hei+|p+|tes+|test|ping|permisi|misi|assalamu'?alaikum|ass?alamualaikum|selamat (pagi|siang|sore|malam)|pagi|siang|sore|malam|nuvo)( nuvo| juga| semua)?[!?.,\s]*$/i;
  var tertunda = { sesi: null, teks: '' };
  function kataDari(t) { return (t.match(/[\p{L}\p{N}]+/gu) || []).length; }
  function balasAjakan(sapaan) {
    return sapaan ? 'Halo juga! Lagi kepikiran apa hari ini? Ceritain aja, aku dengerin.'
      : 'Aku dengerin. Boleh ceritain lebih lengkap, lagi kenapa?';
  }

  function send(text) {
    text = text.trim();
    if (sibuk || !/[\p{L}\p{N}]/u.test(text)) return false;
    denganPersetujuan(function () {
      textInput.value = '';
      var gelembung = appendMessage('user', text, true);
      var sesi = record(current, 'user', text);
      if (tertunda.sesi !== sesi) tertunda = { sesi: sesi, teks: '', diajak: false };
      var gabung = (tertunda.teks ? tertunda.teks + ' ' : '') + text;
      var sapaan = SAPAAN.test(text);
      var pendek = sapaan || kataDari(gabung) < 5;
      if (pendek && !crisisWords.test(gabung) && (!tertunda.diajak || SAPAAN.test(gabung))) {
        tertunda.teks = sapaan ? tertunda.teks : gabung;  // sapaan tidak ikut jadi isi cerita
        tertunda.diajak = true;
        var balas = balasAjakan(sapaan);
        setTimeout(function () { appendMessage('ai', balas, true); record(sesi, 'ai', balas); }, 450);
        return;
      }
      tertunda = { sesi: null, teks: '' };
      setTimeout(function () { curhat({ teks: gabung }, gelembung, sesi); }, 450);
    });
    return true;
  }

  function setRecordingUI(active) {
    isRecording = active;
    btnVoiceToggle.setAttribute('aria-pressed', active ? 'true' : 'false');
    waveform.classList.toggle('wave-idle', !active);
    waveform.classList.toggle('wave-active', active);
    btnVoiceToggle.classList.toggle('scale-105', active);
    ['opacity-0', 'scale-95', 'pointer-events-none'].forEach(function (c) {
      welcomeHeading.classList.toggle(c, active);
      bottomDock.classList.toggle(c, active);
    });
    ['opacity-0', 'scale-90', 'pointer-events-none'].forEach(function (c) {
      btnStopSend.classList.toggle(c, !active);
    });
    caption.classList.toggle('opacity-0', !active);
  }

  // Rekam saja (stt-local.js); server yang menyalin. Layanan suara bawaan browser sengaja tidak dipakai:
  // ia mengirim suara ke pihak ketiga dan menyaring kata kasar.
  var obrolan = null; // obrolan suara yang sedang berjalan
  var DENGAR = caption.textContent.trim();
  var voiceStatus = document.getElementById('voice-status');
  function keterangan(teks) {
    caption.textContent = teks;
    caption.classList.toggle('berisi', teks !== DENGAR); // titik "mendengarkan" tidak menempel pada kalimat
  }
  function setVoiceStatus(msg) { voiceStatus.textContent = msg || ''; }

  function voiceFallback(msg) {
    setRecordingUI(false);
    setVoiceStatus('');
    welcomeHeading.textContent = msg;
    textInput.focus();
    setTimeout(function () { welcomeHeading.textContent = defaultHeading; }, 4000);
  }

  var PETUNJUK = {
    dengar: 'Ngomong aja. Kalau kamu diam sebentar, gantian Nuvo.',
    pikir: '',
    bicara: 'Nuvo lagi ngomong'
  };

  // Cerita terakhir (3 hari) dari riwayat di perangkat ini -> { teks, kapan } atau null
  var KAPAN = ['tadi', 'kemarin', 'dua hari lalu', 'tiga hari lalu'];
  function ceritaTerakhir() {
    if (!bolehIngat()) return null;
    var hari = function (t) { var d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); };
    for (var i = 0; i < sessions.length; i++) {
      var pesan = sessions[i].messages || [];
      for (var j = pesan.length - 1; j >= 0; j--) {
        var h = pesan[j].hasil;
        if (!h || typeof h.t !== 'number') continue;
        var selisih = Math.round((hari(Date.now()) - hari(h.t)) / 864e5);
        if (selisih < 0 || selisih > 3) return null; // riwayat urut terbaru: yang lebih lama tidak perlu dicek
        if (h.krisis || !h.ringkasan) return null; // cerita yang sangat berat tidak diungkit otomatis
        return { teks: h.ringkasan, kapan: KAPAN[selisih] };
      }
    }
    return null;
  }

  // satu giliran: kirim ucapan, lalu putar balasan Nuvo
  function giliran(ruang, ucapan, draf) {
    var jalan = ruang.sesi.then(function (id) {
      var biasa = function () { return KeluhAPI.sahut(id, ucapan); };
      if (!draf) return biasa();
      return draf.then(function (h) { return h && h.draf ? KeluhAPI.pakai(id, h.draf).catch(biasa) : biasa(); });
    }).then(function (r) {
      var nomor = ++ruang.nomor; // sudah ada balasan: salinan ucapan yang datang terlambat tidak menimpanya
      if (obrolan !== ruang) return null; // dibatalkan
      if (r.user) ruang.pesan.push(r);
      if (r.crisis) { ruang.krisis = r.support; setTimeout(akhiriObrolan, 0); return null; } // langsung ke bantuan
      if (ruang.tutup || !r.text) return null; // tidak terdengar apa-apa
      return {
        putar: function () {
          // tulisannya muncul bersamaan dengan suaranya, bukan sebagai tahap tersendiri
          return KeluhHasil.sahut(r, function () { if (obrolan === ruang) keterangan(r.text); }).then(function () {
            if (r.done) akhiriObrolan(); else if (ruang.nomor === nomor) keterangan(DENGAR);
          });
        }
      };
    }, function (e) {
      if (obrolan === ruang && !ruang.tutup) keterangan(e.message);
      return null;
    });
    ruang.jalan = jalan;
    return jalan;
  }

  // selagi pengguna bicara: server menyalin dan menyiapkan jawaban di belakang layar
  function tangkap(ruang, potongan, balas) {
    return ruang.sesi.then(function (id) { return KeluhAPI.cicil(id, potongan, balas); })
      .catch(function () { return null; }); // gagal: giliran tetap dikirim utuh seperti biasa
  }

  function startVoice() {
    if (sibuk || obrolan) return;
    if (!window.KeluhLocalSTT || !navigator.mediaDevices || !window.MediaRecorder) {
      return voiceFallback('Browser ini belum dukung suara. Ketik aja curhatanmu ya.');
    }
    denganPersetujuan(function () {
      KeluhHasil.henti();
      KeluhHasil.siapkanSahut(); // selagi masih dalam klik pengguna, agar balasannya boleh diputar
      var terakhir = ceritaTerakhir();
      var sesi = KeluhAPI.sesiBaru().then(function (id) {
        if (!terakhir) return id;
        return KeluhAPI.ingat(id, terakhir.teks, terakhir.kapan).then(function () { return id; }, function () { return id; });
      });
      var ruang = obrolan = { sesi: sesi, pesan: [], nomor: 0, jalan: Promise.resolve() };
      ruang.sesi.catch(function () {});
      setRecordingUI(true);
      keterangan(DENGAR);
      KeluhLocalSTT.start({
        onGiliran: function (ucapan, draf) { return giliran(ruang, ucapan, draf); },
        onCicil: function (potongan, balas) { return tangkap(ruang, potongan, balas); },
        onKeadaan: function (k) { if (obrolan === ruang) setVoiceStatus(PETUNJUK[k]); }
      }).catch(function (err) {
        batalObrolan();
        voiceFallback(err && err.name === 'NotAllowedError' ? 'Izin mikrofon ditolak. Ketik aja curhatanmu ya.' : 'Mikrofon nggak bisa dipakai. Ketik aja ya.');
      });
    });
  }

  function batalObrolan() {
    var ruang = obrolan;
    obrolan = null;
    KeluhLocalSTT.cancel();
    KeluhHasil.henti();
    setRecordingUI(false);
    setVoiceStatus('');
    keterangan(DENGAR);
    if (ruang) ruang.sesi.then(KeluhAPI.akhiri).catch(function () {});
  }

  // "Aku udah lega": langsung ke kartu ringkasan; obrolannya tidak ditampilkan lagi
  function akhiriObrolan() {
    var ruang = obrolan;
    if (!ruang || ruang.tutup) return;
    ruang.tutup = true;
    var potongan = KeluhLocalSTT.stop();
    KeluhHasil.henti();
    setRecordingUI(false);
    setVoiceStatus('Sebentar ya…');
    Promise.all([potongan, ruang.jalan]).then(function (h) {
      if (obrolan !== ruang) return;
      obrolan = null;
      setVoiceStatus('');
      keterangan(DENGAR);
      if (!ruang.pesan.length && !h[0]) {
        ruang.sesi.then(KeluhAPI.akhiri).catch(function () {});
        return voiceFallback('Belum ada cerita yang kedengaran. Coba ngobrol lagi, ya.');
      }
      curhat({ obrolan: ruang, potongan: h[0], krisis: ruang.krisis }, null, current);
    });
  }

  btnVoiceToggle.addEventListener('click', function () {
    if (obrolan) batalObrolan(); else startVoice();
  });
  btnMiniMic.addEventListener('click', function () { if (!sibuk) showVoiceStage(true); });
  btnStopSend.addEventListener('click', akhiriObrolan);

  textInput.addEventListener('focus', function () {
    if (!voiceStage.classList.contains('hidden') && !isRecording) {
      welcomeHeading.classList.add('opacity-30', 'scale-95');
      btnVoiceToggle.classList.add('opacity-30', 'scale-90');
    }
  });
  textInput.addEventListener('blur', function () {
    if (!textInput.value.trim() && !isRecording) {
      welcomeHeading.classList.remove('opacity-30', 'scale-95');
      btnVoiceToggle.classList.remove('opacity-30', 'scale-90');
    }
  });

  var sendArrow = textForm.querySelector('button[type="submit"] .material-symbols-outlined');
  textForm.addEventListener('submit', function (e) {
    e.preventDefault();
    if (!send(textInput.value)) return;
    welcomeHeading.classList.remove('opacity-30', 'scale-95');
    btnVoiceToggle.classList.remove('opacity-30', 'scale-90');
    if (sendArrow && !reduceMotionMQ.matches) {
      sendArrow.classList.remove('btn-send-swoosh');
      void sendArrow.offsetWidth;
      sendArrow.classList.add('btn-send-swoosh');
    }
  });

  btnClear.addEventListener('click', newChat);

  // Satu service worker untuk seluruh situs (/sw.js). Pendaftaran lama khusus /ruang/ dicabut.
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.getRegistrations().then(function (daftar) {
        daftar.forEach(function (r) { if (new URL(r.scope).pathname === '/ruang/') r.unregister(); });
        return navigator.serviceWorker.register('/sw.js', { scope: '/' });
      }).catch(function () {});
    });
  }
})();
