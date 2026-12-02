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

})();
