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
  var replyIndex = 0;
  var transcript = '';

  // shortcut: canned empathetic replies, no AI yet; swap getReply() for a backend call when the API exists.
  var replies = [
    'Kedengarannya ini berat banget buat kamu. Wajar kok merasa kewalahan. Mau cerita bagian mana yang paling bikin sesak dulu?',
    'Makasih udah mau cerita di sini. Kamu nggak harus nyelesain semuanya sekarang. Ambil napas pelan dulu, aku dengerin.',
    'Perasaanmu itu valid. Boleh ceritain lebih lanjut, apa yang paling kamu butuhin saat ini?',
    'Aku di sini. Pelan-pelan aja ceritanya, nggak ada yang buru-buru.'
  ];
  var crisisWords = /bunuh diri|mau mati|pengen mati|ingin mati|akhiri hidup|menyakiti diri|nyakitin diri|self.?harm|suicide/i;
  var crisisReply = 'Aku khawatir sama kamu, dan aku senang kamu mau bilang. Kamu nggak sendirian. Tolong hubungi Layanan Sehat Jiwa (SEJIWA) di 119 ekstensi 8, atau 112 kalau keadaannya darurat. Kalau bisa, kabari juga orang yang kamu percaya sekarang.';

  function getReply(text) {
    if (crisisWords.test(text)) return crisisReply;
    return replies[replyIndex++ % replies.length];
  }

  // Two themes: white (default) and deep navy (`dark` class). An old saved 'dark' value maps to navy.
  function setTheme(blue) {
    htmlEl.classList.toggle('dark', blue);
    themeSwitch.setAttribute('aria-checked', blue ? 'true' : 'false');
    themeMeta.setAttribute('content', blue ? '#0B1C30' : '#F8F9FF');
  }
  try { var saved = localStorage.getItem('keluh-theme'); setTheme(saved === 'blue' || saved === 'dark'); } catch (e) { setTheme(false); }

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

  // ---- Dynamic Island Statistik Mood & Rem Doomspending (hover smooth + histeresis anti-kedip) ----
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
  function record(session, role, text) {
    if (!session) {
      session = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), title: text.slice(0, 60), updatedAt: 0, messages: [] };
      current = session;
    }
    session.messages.push({ role: role, text: text });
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

  // ---- Statistik mood interaktif (hari, jam sekian, & rem doomspending) ----
  var HARI_SINGKAT = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];
  var BULAN_SINGKAT = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
  var SAMPLE_PATTERN = [
    { time: '19.20 WIB', duration: '40 dtk', mood: 'Cukup tenang', mascot: 'berpikir', height: 32, tone: 'mid', doom: 'Aman · tidak ada pemicu belanja impulsif' },
    { time: '22.10 WIB', duration: '45 dtk', mood: 'Kewalahan', mascot: 'kewalahan', height: 20, tone: 'low', doom: 'Waspada · ingin jajan malam (jeda 5 mnt)' },
    { time: '20.35 WIB', duration: '32 dtk', mood: 'Mulai lega', mascot: 'lega', height: 40, tone: 'good', doom: 'Aman · dorongan checkout mereda' },
    { time: '16.45 WIB', duration: '38 dtk', mood: 'Lelah', mascot: 'berselimut', height: 28, tone: 'mid', doom: 'Sedang · rawan belanja saat capek (jeda 5 mnt)' },
    { time: '23.15 WIB', duration: '48 dtk', mood: 'Stres tinggi', mascot: 'menangis', height: 15, tone: 'low', doom: 'Rawan doomspending · jeda 10 mnt selesai' },
    { time: '11.20 WIB', duration: '30 dtk', mood: 'Lega', mascot: 'lega', height: 44, tone: 'good', doom: 'Aman · keputusan lebih sadar' },
    { time: '20.50 WIB', duration: '33 dtk', mood: 'Mulai lega', mascot: 'bahagia', height: 50, tone: 'peak', doom: 'Aman · tidak ada dorongan belanja' }
  ];
  var TONE_CLASS = {
    low: 'bg-light-primary dark:bg-[#3A68B0]',
    mid: 'bg-light-primary-container dark:bg-[#5B8EE6]',
    good: 'bg-light-secondary dark:bg-dark-secondary',
    peak: 'bg-light-relief dark:bg-[#72F8E9]'
  };
  var activeMoodIdx = 6;
  var moodDays = [];

  function dayKey(d) {
    return d.getFullYear() + '-' + d.getMonth() + '-' + d.getDate();
  }

  function buildMoodDays() {
    var now = new Date();
    var byDay = {};
    sessions.forEach(function (s) {
      var d = new Date(s.updatedAt);
      var k = dayKey(d);
      if (!byDay[k]) byDay[k] = [];
      byDay[k].push(s);
    });
    var days = [];
    for (var i = 6; i >= 0; i--) {
      var d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
      var k = dayKey(d);
      var idx = 6 - i;
      var base = SAMPLE_PATTERN[idx];
      var real = byDay[k];
      var dateLabel = (i === 0 ? 'Hari ini, ' : '') + HARI_SINGKAT[d.getDay()] + ' ' + d.getDate() + ' ' + BULAN_SINGKAT[d.getMonth()];
      if (real && real.length) {
        var latest = new Date(real[0].updatedAt);
        var hh = String(latest.getHours()).padStart(2, '0');
        var mm = String(latest.getMinutes()).padStart(2, '0');
        var isLate = latest.getHours() >= 21 || latest.getHours() < 5;
        days.push({
          day: HARI_SINGKAT[d.getDay()],
          dateLabel: dateLabel,
          time: hh + '.' + mm + ' WIB',
          duration: real.length + ' sesi lokal',
          mood: base.mood,
          height: base.height,
          tone: base.tone,
          doom: isLate ? 'Jam rawan malam (' + hh + '.' + mm + ') · cek rem jeda sebelum checkout' : 'Tercatat pukul ' + hh + '.' + mm + ' · kondisi relatif stabil',
          hasReal: true
        });
      } else {
        days.push({
          day: HARI_SINGKAT[d.getDay()],
          dateLabel: dateLabel,
          time: base.time,
          duration: base.duration,
          mood: base.mood,
          height: base.height,
          tone: base.tone,
          doom: base.doom,
          hasReal: false
        });
      }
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
      btn.setAttribute('aria-label', d.dateLabel + ' pukul ' + d.time + ': ' + d.mood);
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
    var moodText = d.duration + ' · ' + d.mood;

    var islandPill = document.getElementById('island-time-pill');
    var islandWhen = document.getElementById('island-detail-when');
    var islandMood = document.getElementById('island-detail-mood');
    var islandDoom = document.getElementById('island-detail-doom');
    if (islandPill) islandPill.textContent = d.day + ' · ' + d.time;
    if (islandWhen) islandWhen.textContent = whenText;
    if (islandMood) islandMood.textContent = moodText;
    if (islandDoom) islandDoom.textContent = 'Rem doomspending: ' + d.doom;

    var setBadge = document.getElementById('settings-day-badge');
    var setWhen = document.getElementById('settings-detail-when');
    var setMood = document.getElementById('settings-detail-mood');
    var setDoom = document.getElementById('settings-detail-doom');
    if (setBadge) setBadge.textContent = d.time;
    if (setWhen) setWhen.textContent = whenText;
    if (setMood) setMood.textContent = moodText;
    if (setDoom) setDoom.textContent = 'Rem belanja: ' + d.doom;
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

  function refreshMoodStats() {
    moodDays = buildMoodDays();
    var hasAnyReal = moodDays.some(function (d) { return d.hasReal; });
    var pauses = 2;
    try {
      var mRaw = JSON.parse(localStorage.getItem('keluh-app.momen.v1') || '[]');
      if (Array.isArray(mRaw) && mRaw.length) {
        pauses = mRaw.filter(function (m) { return m && m.paused; }).length || pauses;
      }
    } catch (e) {}

    var countVal = sessions.length ? Math.max(5, sessions.length) : 5;
    var countText = String(countVal);
    var srcText = hasAnyReal ? 'Contoh pola + jam sesi lokal' : 'Contoh data, belum dari ceritamu';

    var ic = document.getElementById('island-count');
    var sc = document.getElementById('settings-stat-count');
    var idm = document.getElementById('island-doom-main');
    var sds = document.getElementById('settings-doom-summary');
    var isrc = document.getElementById('island-source');
    var ssrc = document.getElementById('settings-stat-source');
    if (ic) ic.textContent = countText;
    if (sc) sc.textContent = countText;
    if (idm) idm.textContent = pauses + 'x jeda diambil · checkout tertunda';
    if (sds) sds.textContent = pauses + 'x jeda diambil · rawan jam 21.00–23.59 WIB';
    if (isrc) isrc.textContent = srcText;
    if (ssrc) ssrc.textContent = 'Makin tinggi = makin lega · ' + srcText;

    renderBarGroup('island-bars', moodDays, true);
    renderBarGroup('settings-bars', moodDays, false);
    updateMoodReadout();
  }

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
    if (isRecording) stopVoice(false);
    if (window.speechSynthesis) window.speechSynthesis.cancel();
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
      s.messages.forEach(function (m) { appendMessage(m.role, m.text, false); });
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

  function speak(text, label) {
    var synth = window.speechSynthesis;
    if (!synth) { label.textContent = 'Suara tidak didukung'; return; }
    if (synth.speaking) { synth.cancel(); return; }
    var u = new SpeechSynthesisUtterance(text);
    u.lang = 'id-ID';
    u.rate = 0.95;
    u.onstart = function () { label.textContent = 'Memutar suara...'; };
    u.onend = u.onerror = function () { label.textContent = 'Dengarkan suara'; };
    synth.speak(u);
  }

  // Bubble pesan baru muncul halus dari bawah. Tanpa mengukur posisi (getBoundingClientRect) supaya tidak memaksa layout.
  function launchSendFly(bubble, wrapper) {
    bubble.style.opacity = '';
    wrapper.scrollIntoView({ behavior: 'smooth', block: 'end' });
    if (reduceMotionMQ.matches) return;
    bubble.classList.add('msg-send-fly');
    bubble.addEventListener('animationend', function () { bubble.classList.remove('msg-send-fly'); }, { once: true });
  }

  function appendMessage(role, text, animate) {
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
    bubble.appendChild(p);

    if (role === 'ai') {
      var playRow = document.createElement('button');
      playRow.type = 'button';
      playRow.className = 'self-start inline-flex items-center gap-gutter-xs text-light-secondary dark:text-dark-secondary font-label text-label-sm hover:opacity-80 transition-opacity duration-state-change';
      playRow.innerHTML = '<span class="material-symbols-outlined text-[18px]" style="font-variation-settings: \'FILL\' 1;">volume_up</span><span>Dengarkan suara</span>';
      playRow.addEventListener('click', function () {
        speak(text, playRow.querySelector('span:last-child'));
      });
      bubble.appendChild(playRow);
    }

    wrapper.appendChild(bubble);
    chatThread.appendChild(wrapper);

    if (hiddenThread) {
      if (shouldAnimate && role === 'user') {
        bubble.style.opacity = '0';
        showChatStage(function () { launchSendFly(bubble, wrapper); });
      } else {
        showChatStage(function () { wrapper.scrollIntoView({ behavior: 'auto', block: 'end' }); });
      }
      return;
    }

    if (shouldAnimate && role === 'user') {
      launchSendFly(bubble, wrapper);
    } else if (shouldAnimate && role === 'ai') {
      wrapper.scrollIntoView({ behavior: 'smooth', block: 'end' });
      bubble.classList.add('msg-ai-in');
      bubble.addEventListener('animationend', function () { bubble.classList.remove('msg-ai-in'); }, { once: true });
    } else {
      wrapper.scrollIntoView({ behavior: animate === false ? 'auto' : 'smooth', block: 'end' });
    }
  }

  function send(text, sourceEl) {
    text = text.trim();
    if (!/[\p{L}\p{N}]/u.test(text)) return; // mis. "..." dari pengenal suara saat audio tidak jelas
    appendMessage('user', text, true);
    var session = record(current, 'user', text);
    setTimeout(function () {
      var reply = getReply(text);
      record(session, 'ai', reply);
      // only show it if the user is still looking at that chat
      if (current === session) appendMessage('ai', reply, true);
    }, 600);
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

  // Pengenal suara browser (tanpa unduhan). Whisper di perangkat (stt-local.js, unduh ~80 MB) hanya dipakai
  // bila browser tidak punya layanan suara (mis. Brave, Firefox) atau sedang offline.
  var Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  var rec = null;
  var useLocal = !Recognition;

  // Layanan suara browser menyensor kata kasar jadi huruf awal + bintang ("k*****"). Saat marah kata itu wajar,
  // jadi dikembalikan dari huruf awal + panjangnya.
  // shortcut: satu kata per kombinasi huruf+panjang; tambah ke daftar ini kalau ada kata lain yang sering tersensor.
  var KASAR = {};
  ['kontol', 'memek', 'asu', 'pukimak', 'henceut', 'anjing', 'bangsat', 'babi', 'tai', 'goblok', 'tolol', 'bajingan',
    'jancok', 'kampret', 'ngentot', 'ngewe', 'peler', 'kimak', 'monyet', 'entot', 'cuk', 'fuck', 'shit'].forEach(function (w) {
    var key = w[0] + w.length;
    if (!KASAR[key]) KASAR[key] = w;
  });
  function unmask(text) {
    return String(text).replace(/([a-z])(\*+)/gi, function (all, first, stars) {
      var word = KASAR[first.toLowerCase() + (stars.length + 1)];
      if (!word) return all;
      return first === first.toUpperCase() ? first + word.slice(1) : word;
    });
  }
  var activeMode = 'none'; // 'none' | 'web' | 'local'
  var recWantStop = false;
  var recSendOnEnd = false;
  var recFinalized = false;
  var recEndTimer = null;
  var recRestarts = 0;
  var recCommitted = '';
  var recSessionFinal = '';
  var localPrefix = '';

  function joinSpeech() {
    var out = [];
    for (var i = 0; i < arguments.length; i++) {
      var part = String(arguments[i] || '').replace(/\s+/g, ' ').trim();
      if (part) out.push(part);
    }
    return out.join(' ');
  }

  var sttPreloaded = false;
  function warmVoice() {
    if (!sttPreloaded && window.KeluhLocalSTT) {
      sttPreloaded = true;
      KeluhLocalSTT.preload();
    }
  }
  function scheduleLocalWarm() {
    setTimeout(function () {
      if ('requestIdleCallback' in window) requestIdleCallback(warmVoice, { timeout: 2500 });
      else warmVoice();
    }, 2400);
  }
  if (useLocal || !navigator.onLine) {
    scheduleLocalWarm();
  } else if (navigator.brave && typeof navigator.brave.isBrave === 'function') {
    navigator.brave.isBrave().then(function (yes) {
      if (yes) {
        useLocal = true;
        scheduleLocalWarm();
      }
    }).catch(function () {});
  }
  btnVoiceToggle.addEventListener('pointerdown', function () {
    if (useLocal || !navigator.onLine) warmVoice();
  }, { once: true });
  btnMiniMic.addEventListener('pointerdown', function () {
    if (useLocal || !navigator.onLine) warmVoice();
  }, { once: true });
  var voiceStatus = document.getElementById('voice-status');
  function setVoiceStatus(msg) { voiceStatus.textContent = msg || ''; }

  function voiceFallback(msg) {
    activeMode = 'none';
    setRecordingUI(false);
    setVoiceStatus('');
    welcomeHeading.textContent = msg;
    textInput.focus();
    setTimeout(function () { welcomeHeading.textContent = defaultHeading; }, 4000);
  }

  function finishWebSend() {
    if (recFinalized) return;
    recFinalized = true;
    clearTimeout(recEndTimer);
    recEndTimer = null;
    activeMode = 'none';
    setRecordingUI(false);
    setVoiceStatus('');
    if (recSendOnEnd) {
      recSendOnEnd = false;
      var out = transcript.trim();
      if (out) send(out, caption);
      else voiceFallback('Aku belum dengar apa-apa. Coba lagi ya.');
    }
  }

  if (Recognition) {
    rec = new Recognition();
    rec.lang = 'id-ID';
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    rec.onresult = function (e) {
      var sessionFinal = '';
      var interim = '';
      for (var i = 0; i < e.results.length; i++) {
        var chunk = String(e.results[i][0].transcript || '').trim();
        if (!chunk) continue;
        if (e.results[i].isFinal) sessionFinal += (sessionFinal ? ' ' : '') + chunk;
        else interim += (interim ? ' ' : '') + chunk;
      }
      recSessionFinal = sessionFinal;
      var combined = joinSpeech(recCommitted, sessionFinal, interim);
      if (combined) recRestarts = 0;
      transcript = unmask(combined);
      if (window.KeluhCaption) KeluhCaption.update(transcript); // live words immediately as user speaks
    };
    rec.onerror = function (e) {
      clearTimeout(recEndTimer);
      recEndTimer = null;
      if (e.error === 'not-allowed') {
        recWantStop = true;
        recSendOnEnd = false;
        recFinalized = true;
        voiceFallback('Izin mikrofon ditolak. Ketik aja curhatanmu ya.');
      } else if (e.error === 'audio-capture') {
        recWantStop = true;
        recSendOnEnd = false;
        recFinalized = true;
        voiceFallback('Mikrofon nggak terdeteksi. Ketik aja curhatanmu ya.');
      } else if (e.error === 'service-not-allowed' || e.error === 'network' || e.error === 'language-not-supported') {
        // Layanan speech browser mati/diblokir (mis. Brave) atau offline: langsung pindah ke Whisper lokal.
        recWantStop = true;
        recSendOnEnd = false;
        recFinalized = true;
        if (e.error === 'service-not-allowed' || (e.error === 'network' && navigator.onLine)) useLocal = true;
        startLocal(transcript);
      } else if (e.error !== 'no-speech' && e.error !== 'aborted') {
        recWantStop = true;
        recSendOnEnd = false;
        recFinalized = true;
        voiceFallback('Suaramu belum ketangkap. Coba lagi atau ketik aja.');
      }
    };
    rec.onend = function () {
      if (activeMode !== 'web') return;
      recCommitted = joinSpeech(recCommitted, recSessionFinal);
      recSessionFinal = '';
      if (!recWantStop && isRecording) {
        // Browser menghentikan sesi saat hening sebentar: lanjutkan otomatis tanpa memutus rekaman pengguna.
        if (recRestarts < 4) {
          recRestarts++;
          try {
            rec.start();
            return;
          } catch (err) {}
        }
        activeMode = 'none';
        startLocal(transcript);
        return;
      }
      finishWebSend();
    };
  }

  function startVoice() {
    if (useLocal || !rec || !navigator.onLine) return startLocal('');
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    clearTimeout(recEndTimer);
    recEndTimer = null;
    transcript = '';
    recCommitted = '';
    recSessionFinal = '';
    recWantStop = false;
    recSendOnEnd = false;
    recFinalized = false;
    recRestarts = 0;
    activeMode = 'web';
    setVoiceStatus('');
    if (window.KeluhCaption) KeluhCaption.clear();
    try {
      rec.start();
      setRecordingUI(true);
    } catch (e) {
      activeMode = 'none';
      startLocal('');
    }
  }

  function startLocal(seedText) {
    if (!window.KeluhLocalSTT || !navigator.mediaDevices || !window.Worker) {
      return voiceFallback('Browser ini belum dukung suara. Ketik aja curhatanmu ya.');
    }
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    var prefix = String(seedText || '').trim();
    localPrefix = prefix;
    transcript = prefix;
    activeMode = 'local';
    if (window.KeluhCaption) {
      if (prefix) KeluhCaption.update(prefix);
      else KeluhCaption.clear();
    }
    setRecordingUI(true);
    KeluhLocalSTT.start({
      onText: function (t) {
        transcript = joinSpeech(localPrefix, t);
        if (window.KeluhCaption) KeluhCaption.update(transcript);
      },
      onStatus: setVoiceStatus
    }).catch(function (err) {
      activeMode = 'none';
      localPrefix = '';
      KeluhLocalSTT.cancel();
      voiceFallback(err && err.name === 'NotAllowedError' ? 'Izin mikrofon ditolak. Ketik aja curhatanmu ya.' : 'Mikrofon nggak bisa dipakai. Ketik aja ya.');
    });
  }

  function stopVoice(sendIt) {
    if (activeMode === 'local') {
      activeMode = 'none';
      setRecordingUI(false);
      var prefixAtStop = localPrefix;
      var baseText = transcript;
      localPrefix = '';
      if (!sendIt) return KeluhLocalSTT.cancel();
      KeluhLocalSTT.stop().then(function (text) {
        var finalOut = joinSpeech(prefixAtStop, text) || joinSpeech(baseText);
        if (finalOut) send(finalOut, caption);
        else voiceFallback('Aku belum dengar apa-apa. Coba lagi ya.');
      }, function () {
        setVoiceStatus('');
        if (baseText && baseText.trim()) send(baseText.trim(), caption);
        else voiceFallback('Pengenal suara gagal dimuat. Cek internet lalu coba lagi.');
      });
      return;
    }
    if (activeMode === 'web' && rec) {
      recWantStop = true;
      recSendOnEnd = sendIt;
      recFinalized = false;
      clearTimeout(recEndTimer);
      if (!sendIt) {
        recFinalized = true;
        activeMode = 'none';
        setRecordingUI(false);
        setVoiceStatus('');
        try { rec.abort(); } catch (e) {}
        return;
      }
      setRecordingUI(false);
      recEndTimer = setTimeout(finishWebSend, 650);
      try { rec.stop(); } catch (e) { finishWebSend(); }
      return;
    }
    activeMode = 'none';
    setRecordingUI(false);
  }

  btnVoiceToggle.addEventListener('click', function () {
    if (isRecording) stopVoice(false); else startVoice();
  });
  btnMiniMic.addEventListener('click', function () { showVoiceStage(true); });
  btnStopSend.addEventListener('click', function () { stopVoice(true); });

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
    var val = textInput.value;
    if (!/[\p{L}\p{N}]/u.test(val.trim())) return;
    textInput.value = '';
    welcomeHeading.classList.remove('opacity-30', 'scale-95');
    btnVoiceToggle.classList.remove('opacity-30', 'scale-90');
    if (sendArrow && !reduceMotionMQ.matches) {
      sendArrow.classList.remove('btn-send-swoosh');
      void sendArrow.offsetWidth;
      sendArrow.classList.add('btn-send-swoosh');
    }
    send(val, textForm);
  });

  btnClear.addEventListener('click', newChat);

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () { navigator.serviceWorker.register('sw.js'); });
  }
})();
