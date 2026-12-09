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
  var busy = false;

  var crisisWords = /bunuh diri|mau mati|pengen mati|ingin mati|akhiri hidup|mengakhiri hidup|menyakiti diri|nyakitin diri|self.?harm|suicide|\bbun ?dir\b|bnh diri|unalive|gantung diri|minum racun|potong nadi|\bkms\b/i;

  function setTheme(blue) {
    htmlEl.classList.toggle('dark', blue);
    themeSwitch.setAttribute('aria-checked', blue ? 'true' : 'false');
    themeMeta.setAttribute('content', blue ? '#0B1C30' : '#F8F9FF');
  }
  try { var saved = localStorage.getItem('keluh-theme'); setTheme(saved === 'blue' || saved === 'dark'); } catch (e) { setTheme(false); }

  var REMEMBER_KEY = 'keluh-app.ingat';
  var rememberSwitch = document.getElementById('ingat-switch');
  function canRemember() { try { return localStorage.getItem(REMEMBER_KEY) !== '0'; } catch (e) { return false; } }
  function setRemember(nyala) { rememberSwitch.setAttribute('aria-checked', nyala ? 'true' : 'false'); }
  setRemember(canRemember());
  rememberSwitch.addEventListener('click', function () {
    var nyala = rememberSwitch.getAttribute('aria-checked') !== 'true';
    setRemember(nyala);
    try { localStorage.setItem(REMEMBER_KEY, nyala ? '1' : '0'); } catch (e) {}
  });

  themeSwitch.addEventListener('click', function () {
    var blue = themeSwitch.getAttribute('aria-checked') !== 'true';
    setTheme(blue);
    try { localStorage.setItem('keluh-theme', blue ? 'blue' : 'light'); } catch (e) {}
  });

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
  btnMenu.addEventListener('click', function () {
    if (!isDesktop()) return setDrawer(true);
    var dismiss = workspace.classList.toggle('sidebar-tutup');
    drawer.inert = dismiss;
    btnMenu.setAttribute('aria-expanded', dismiss ? 'false' : 'true');
  });
  document.getElementById('btn-drawer-close').addEventListener('click', function () { setDrawer(false); });
  backdrop.addEventListener('click', function () { setDrawer(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (confirm.classList.contains('is-open')) answerConfirm(false);
    else if (settings.classList.contains('is-open')) setSettings(false);
    else if (moodIsland && (moodIsland.classList.contains('is-open') || moodIsland.classList.contains('is-hovered'))) {
      moodIsland.classList.remove('is-open', 'is-hovered');
      syncIslandShift();
    }
    else if (!isDesktop() && !drawer.inert) setDrawer(false);
  });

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

  var settings = document.getElementById('settings');
  settings.inert = true;
  var lastFocus = null;
  function setSettings(open) {
    settings.classList.toggle('is-open', open);
    settings.setAttribute('aria-hidden', open ? 'false' : 'true');
    settings.inert = !open;
    if (open) {
      lastFocus = document.activeElement;
      if (!isDesktop() && !drawer.inert) setDrawer(false);
      document.getElementById('theme-switch').focus();
    } else if (lastFocus) {
      lastFocus.focus();
    }
  }
  var confirm = document.getElementById('konfirmasi');
  confirm.inert = true;
  var confirmReply = null, confirmFocus = null;
  function answerConfirm(ya) {
    if (!confirmReply) return;
    var cb = confirmReply;
    confirmReply = null;
    confirm.classList.remove('is-open');
    confirm.setAttribute('aria-hidden', 'true');
    confirm.inert = true;
    if (confirmFocus && document.contains(confirmFocus)) confirmFocus.focus();
    cb(ya);
  }
  function ask(message, label, proceed) {
    if (confirmReply) answerConfirm(false);
    confirmFocus = document.activeElement;
    document.getElementById('konf-pesan').textContent = message;
    document.getElementById('konf-ya').textContent = label;
    confirmReply = function (ya) { if (ya) proceed(); };
    confirm.inert = false;
    confirm.setAttribute('aria-hidden', 'false');
    confirm.classList.add('is-open');
    confirm.querySelector('[data-batal].font-label').focus();
  }
  confirm.querySelectorAll('[data-batal]').forEach(function (el) {
    el.addEventListener('click', function () { answerConfirm(false); });
  });
  document.getElementById('konf-ya').addEventListener('click', function () { answerConfirm(true); });

  document.getElementById('btn-settings').addEventListener('click', function () { setSettings(true); });
  document.getElementById('btn-settings-close').addEventListener('click', function () { setSettings(false); });
  document.getElementById('settings-backdrop').addEventListener('click', function () { setSettings(false); });

  var STORE = 'keluh-sessions';
  var MAX_SESSIONS = 50;
  var sessions = [];
  var current = null;
  try { sessions = JSON.parse(localStorage.getItem(STORE)) || []; } catch (e) { sessions = []; }
  if (!Array.isArray(sessions)) sessions = [];

  function saveSessions() {
    try { localStorage.setItem(STORE, JSON.stringify(sessions)); } catch (e) { /* storage full or blocked: chat still works, just not saved */ }
  }

  function record(session, role, text, result) {
    if (!session) {
      session = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), title: text.slice(0, 60), updatedAt: 0, messages: [] };
      current = session;
    }
    var message = { role: role, text: text };
    if (result) message.result = result;
    session.messages.push(message);
    session.updatedAt = Date.now();
    sessions = [session].concat(sessions.filter(function (s) { return s.id !== session.id; })).slice(0, MAX_SESSIONS);
    saveSessions();
    setTimeout(function () {
      if (isDesktop() || !drawer.inert) renderSessions();
      if (window.KeluhBattery) KeluhBattery.refresh();
    }, 520);
    return session;
  }

  function group(ts) {
    var d = new Date(ts), now = new Date();
    var day = function (x) { return new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(); };
    var diff = Math.round((day(now) - day(d)) / 864e5);
    return diff <= 0 ? 'Hari ini' : diff === 1 ? 'Kemarin' : diff < 7 ? '7 hari terakhir' : 'Sebelumnya';
  }

  function renderSessions() {
    var frag = document.createDocumentFragment();
    sessionEmpty.classList.toggle('hidden', sessions.length > 0);
    sessionList.classList.toggle('hidden', sessions.length === 0);
    document.getElementById('session-count').textContent = sessions.length ? sessions.length + ' cerita' : '';
    var label = null;
    sessions.forEach(function (s) {
      var g = group(s.updatedAt);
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
      title.textContent = s.title;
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
        ask('Obrolan "' + s.title + '" akan dihapus dari perangkat ini dan tidak bisa dikembalikan.', 'Hapus', function () {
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

  var RATE_KEY = 'keluh-app.suara-laju';
  var RATE_LABELS = { slow: 'Slow', normal: 'Normal', fast: 'Fast' };
  function readRate() {
    try {
      var v = localStorage.getItem(RATE_KEY);
      return RATE_LABELS[v] ? v : 'normal';
    } catch (e) { return 'normal'; }
  }
  function setVoiceRate(rate) {
    if (!RATE_LABELS[rate]) rate = 'normal';
    try { localStorage.setItem(RATE_KEY, rate); } catch (e) {}
    var label = RATE_LABELS[rate];
    document.querySelectorAll('[data-suara-laju-label]').forEach(function (el) {
      el.textContent = label;
    });
    document.querySelectorAll('[data-suara-laju]').forEach(function (btn) {
      var activeState = btn.getAttribute('data-suara-laju') === rate;
      btn.setAttribute('aria-pressed', activeState ? 'true' : 'false');
    });
    document.dispatchEvent(new CustomEvent('keluh-suara', { detail: { rate: rate } }));
  }
  document.querySelectorAll('[data-suara-laju]').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      setVoiceRate(btn.getAttribute('data-suara-laju'));
    });
  });
  setVoiceRate(readRate());
  document.addEventListener('keluh-momen', function () {
    if (window.KeluhBattery) KeluhBattery.refresh();
  });

  function syncLayout() {
    if (isDesktop()) {
      var dismiss = workspace.classList.contains('sidebar-tutup');
      drawer.inert = dismiss;
      drawer.classList.remove('-translate-x-full');
      backdrop.classList.add('opacity-0', 'pointer-events-none');
      btnMenu.setAttribute('aria-expanded', dismiss ? 'false' : 'true');
      renderSessions();
    } else {
      var open = !drawer.classList.contains('-translate-x-full');
      drawer.inert = !open;
      btnMenu.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
  }
  syncLayout();
  if (window.KeluhBattery) KeluhBattery.refresh();
  if (desktopMQ.addEventListener) desktopMQ.addEventListener('change', syncLayout);
  else if (desktopMQ.addListener) desktopMQ.addListener(syncLayout);

  function resetChat() {
    if (chat) cancelChat();
    KeluhResult.halt();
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
    var show = function () {
      resetChat();
      chatThread.style.opacity = '0';
      s.messages.forEach(function (m, i) {
        var sesudah = s.messages[i + 1];
        if (m.role === 'user' && sesudah && sesudah.result && sesudah.result.chat) return;
        appendMessage(m.role, m.text, false, m.result && KeluhResult.card(m.result));
      });
      requestAnimationFrame(function () { chatThread.style.opacity = ''; });
    };
    if (chatThread.classList.contains('hidden') || reduceMotionMQ.matches) return show();
    chatThread.style.opacity = '0';
    setTimeout(function () { if (current === s) show(); }, 200);
  }

  document.getElementById('btn-new').addEventListener('click', function () { newChat(); if (!isDesktop()) setDrawer(false); });
  document.getElementById('btn-clear-all').addEventListener('click', function () {
    if (!sessions.length) return;
    ask('Semua ' + sessions.length + ' cerita di perangkat ini akan dihapus dan tidak bisa dikembalikan.', 'Hapus semua', function () {
      sessions = [];
      try { localStorage.removeItem(STORE); } catch (e) {}
      KeluhResult.removeMoment();
      KeluhAPI.endAllSessions();
      newChat();
      renderSessions();
      if (window.KeluhBattery) KeluhBattery.refresh();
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

  function launchSendFly(bubble, wrapper) {
    bubble.style.opacity = '';
    wrapper.scrollIntoView({ behavior: 'smooth', block: 'end' });
    if (reduceMotionMQ.matches) return;
    bubble.classList.add('msg-send-fly');
    bubble.addEventListener('animationend', function () { bubble.classList.remove('msg-send-fly'); }, { once: true });
  }

  function appendMessage(role, text, animate, fillCard) {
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
    if (fillCard) {
      bubble.className = 'w-full rounded-lg px-gutter-md py-gutter-lg bg-light-surface-container-lowest dark:bg-dark-surface-container border border-light-outline-variant dark:border-dark-outline-variant text-light-on-surface dark:text-dark-on-surface';
      bubble.appendChild(fillCard);
    } else {
      bubble.appendChild(p);
    }

    wrapper.appendChild(bubble);
    chatThread.appendChild(wrapper);
    var posisi = fillCard ? 'start' : 'end';

    if (hiddenThread) {
      if (shouldAnimate && role === 'user') {
        bubble.style.opacity = '0';
        showChatStage(function () { launchSendFly(bubble, wrapper); });
      } else {
        showChatStage(function () { wrapper.scrollIntoView({ behavior: 'auto', block: posisi }); });
      }
      return { bubble: bubble, text: p };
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
    return { bubble: bubble, text: p };
  }

  var persetujuan = document.getElementById('persetujuan');
  var checkmark = document.getElementById('setuju-centang');
  var btnConsent = document.getElementById('setuju-ya');
  var proceedConsent = null;
  persetujuan.inert = true;
  KeluhAPI.POIN_PERSETUJUAN.forEach(function (p) {
    var li = document.createElement('li');
    li.textContent = p;
    document.getElementById('setuju-poin').appendChild(li);
  });
  function openConsent(openDrawer) {
    persetujuan.classList.toggle('is-open', openDrawer);
    persetujuan.setAttribute('aria-hidden', openDrawer ? 'false' : 'true');
    persetujuan.inert = !openDrawer;
    if (openDrawer) checkmark.focus();
  }
  function withConsent(proceed) {
    if (KeluhAPI.hasConsent()) return proceed();
    proceedConsent = proceed;
    checkmark.checked = false;
    btnConsent.disabled = true;
    openConsent(true);
  }
  checkmark.addEventListener('change', function () { btnConsent.disabled = !checkmark.checked; });
  btnConsent.addEventListener('click', function () {
    if (!checkmark.checked) return;
    KeluhAPI.giveConsent();
    openConsent(false);
    var proceed = proceedConsent;
    proceedConsent = null;
    if (proceed) proceed();
  });
  document.getElementById('setuju-tidak').addEventListener('click', function () { proceedConsent = null; openConsent(false); });
  var btnCancelConsent = document.getElementById('btn-batal-setuju');
  btnCancelConsent.addEventListener('click', function () {
    var label = btnCancelConsent.lastElementChild;
    label.textContent = 'Menghapus…';
    KeluhAPI.revokeConsent().then(function (success) {
      label.textContent = success ? 'Persetujuan dibatalkan, data di server dihapus' : 'Dibatalkan. Sisa data di server terhapus otomatis dalam 30 menit';
      setTimeout(function () { label.textContent = 'Batalkan persetujuan & hapus data di server'; }, 4000);
    });
  });

  function retryButton(message, retry) {
    var k = document.createElement('div');
    k.className = 'flex flex-col gap-gutter-sm';
    var p = document.createElement('p');
    p.textContent = message;
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'self-start rounded-full px-gutter-md py-gutter-sm font-label text-label-lg bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary';
    b.textContent = 'Coba lagi';
    b.addEventListener('click', function () {
      if (busy) return;
      k.closest('[data-balasan]').remove();
      retry();
    });
    k.appendChild(p);
    k.appendChild(b);
    return k;
  }

  function curhat(story, gelembung, sessionId) {
    busy = true;
    var waiting = appendMessage('ai', '', true);
    var nuvo = story.chat
      ? KeluhResult.nuvoWaiting('berpikir', 'Nuvo lagi merangkum obrolan kalian')
      : KeluhResult.nuvoWaiting('berpikir', 'Nuvo lagi membaca ceritamu');
    waiting.text.appendChild(nuvo);
    waiting.bubble.parentElement.setAttribute('data-balasan', '');
    var isVisible = function () { return current === sessionId && waiting.bubble.isConnected; };
    var sid, analyze;
    var sendStory = story.chat
      ? story.chat.sessionId.then(function (id) { sid = id; return KeluhAPI.finish(id, story.clip); })
      : KeluhAPI.newSession().then(function (id) { sid = id; return KeluhAPI.writeText(id, story.text, story.invited); });
    sendStory.then(function (a) {
      if (story.crisis) { a.crisis = true; a.support = a.support || story.crisis; }
      analyze = a;
      if (a.offtopic || a.shortClip) {
        KeluhAPI.endSession(sid).catch(function () {});
        delayed = a.shortClip ? { sessionId: sessionId, text: story.text, invited: true } : { sessionId: null, text: '' };
        waiting.text.textContent = a.replyText;
        record(sessionId, 'ai', a.replyText);
        return;
      }
      var text = a.transcript.text.trim();
      if (!text) {
        KeluhAPI.endSession(sid).catch(function () {});
        KeluhResult.silence();
        waiting.text.textContent = 'Aku belum dengar apa-apa. Coba lagi ya, sedikit lebih dekat ke mikrofon.';
        return;
      }
      return resume2(a);
    }).catch(function (e) {
      KeluhResult.silence();
      var emergency = (analyze && analyze.crisis) || crisisWords.test(story.text || (analyze && analyze.transcript.text) || '');
      waiting.text.textContent = '';
      waiting.bubble.textContent = '';
      if (emergency) waiting.bubble.appendChild(KeluhResult.supportCard(analyze && analyze.support));
      if (e.status === 422 || e.status === 400) {
        var p = document.createElement('p');
        p.textContent = e.message;
        waiting.bubble.appendChild(p);
      } else {
        waiting.bubble.appendChild(retryButton(e.message, function () {
          withConsent(function () { curhat(story, gelembung, sessionId); });
        }));
      }
    }).finally(function () { busy = false; });

    function resume2(a) {
      analyze = a;
      if (a.crisis) KeluhResult.silence();
      waiting.text.appendChild(nuvo.pose('berpikir', 'Sebentar ya, Nuvo lagi mikir'));
      if (a.crisis && isVisible()) waiting.bubble.insertBefore(KeluhResult.supportCard(a.support), waiting.text);
      return KeluhAPI.reframe(sid).then(function (rf) {
        var h = KeluhResult.ringkas(a, rf);
        if (h.crisis) KeluhResult.silence();
        h.chat = !!story.chat;
        KeluhResult.recordMoment(h.t, h.score, h.chat && a.vocal && a.vocal.recorded, h.feeling, h.topic);
        var seen = current, visibleNow = isVisible();
        var stored = record(sessionId, 'ai', (h.chat && h.ringkasan) || h.gist || h.note, h);
        if (visibleNow) sessionId = stored;
        else current = seen;
        if (!isVisible()) return;
        if (!h.crisis) nuvo.pose('menyemangati', 'Hampir siap');
        waiting.bubble.parentElement.remove();
        appendMessage('ai', '', true, KeluhResult.card(h, sid, null));
      });
    }
  }

  var GREETINGS = /^(h+a+l+o+|h+a+i+|hi+|hey+|hei+|p+|tes+|test|ping|permisi|misi|assalamu'?alaikum|ass?alamualaikum|selamat (pagi|siang|sore|malam)|pagi|siang|sore|malam|nuvo)( nuvo| juga| semua)?[!?.,\s]*$/i;
  var GREET_BACK = 'Halo juga! Lagi kepikiran apa hari ini? Ceritain aja, aku dengerin.';
  var delayed = { sessionId: null, text: '' };

  function send(text) {
    text = text.trim();
    if (busy || !/[\p{L}\p{N}]/u.test(text)) return false;
    withConsent(function () {
      textInput.value = '';
      var gelembung = appendMessage('user', text, true);
      var sessionId = record(current, 'user', text);
      if (delayed.sessionId !== sessionId) delayed = { sessionId: sessionId, text: '', invited: false };
      if (GREETINGS.test(text)) {
        setTimeout(function () { appendMessage('ai', GREET_BACK, true); record(sessionId, 'ai', GREET_BACK); }, 450);
        return;
      }
      var story = { text: (delayed.text ? delayed.text + ' ' : '') + text, invited: !!delayed.invited };
      delayed = { sessionId: null, text: '' };
      setTimeout(function () { curhat(story, gelembung, sessionId); }, 450);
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

  var chat = null;
  var LISTENING = caption.textContent.trim();
  var voiceStatus = document.getElementById('voice-status');
  function desc(text) {
    caption.textContent = text;
    caption.classList.toggle('berisi', text !== LISTENING);
  }
  function setVoiceStatus(msg) { voiceStatus.textContent = msg || ''; }

  function voiceFallback(msg) {
    setRecordingUI(false);
    setVoiceStatus('');
    welcomeHeading.textContent = msg;
    textInput.focus();
    setTimeout(function () { welcomeHeading.textContent = defaultHeading; }, 4000);
  }

  var HINTS = {
    listen: 'Ngomong aja. Kalau kamu diam sebentar, gantian Nuvo.',
    pikir: '',
    speaking: 'Nuvo lagi ngomong'
  };

  var TIMES_OF_DAY = ['tadi', 'kemarin', 'dua hari lalu', 'tiga hari lalu'];
  function lastStory() {
    if (!canRemember()) return null;
    var day = function (t) { var d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); };
    for (var i = 0; i < sessions.length; i++) {
      var message = sessions[i].messages || [];
      for (var j = message.length - 1; j >= 0; j--) {
        var h = message[j].result;
        if (!h || typeof h.t !== 'number') continue;
        var diff = Math.round((day(Date.now()) - day(h.t)) / 864e5);
        if (diff < 0 || diff > 3) return null;
        if (h.crisis || !h.ringkasan) return null;
        return { text: h.ringkasan, when: TIMES_OF_DAY[diff] };
      }
    }
    return null;
  }

  function turn(convo, utterance, draft) {
    var run = convo.sessionId.then(function (id) {
      var biasa = function () { return KeluhAPI.reply(id, utterance); };
      if (!draft) return biasa();
      return draft.then(function (h) { return h && h.draft ? KeluhAPI.commit(id, h.draft).catch(biasa) : biasa(); });
    }).then(function (r) {
      var seq = ++convo.seq;
      if (chat !== convo) return null;
      if (r.user) convo.message.push(r);
      if (r.crisis) { convo.crisis = r.support; setTimeout(endChat, 0); return null; }
      if (convo.dismiss || !r.text) return null;
      return {
        play: function () {
          return KeluhResult.reply(r, function () { if (chat === convo) desc(r.text); }).then(function () {
            if (r.done) endChat(); else if (convo.seq === seq) desc(LISTENING);
          });
        }
      };
    }, function (e) {
      if (chat === convo && !convo.dismiss) desc(e.message);
      return null;
    });
    convo.run = run;
    return run;
  }

  function capture(convo, clip, reply) {
    return convo.sessionId.then(function (id) { return KeluhAPI.early(id, clip, reply); })
      .catch(function () { return null; });
  }

  function startVoice() {
    if (busy || chat) return;
    if (!window.KeluhLocalSTT || !navigator.mediaDevices || !window.MediaRecorder) {
      return voiceFallback('Browser ini belum dukung suara. Ketik aja curhatanmu ya.');
    }
    withConsent(function () {
      KeluhResult.halt();
      KeluhResult.prepareReply();
      var terakhir = lastStory();
      var sessionId = KeluhAPI.newSession().then(function (id) {
        if (!terakhir) return id;
        return KeluhAPI.remember(id, terakhir.text, terakhir.when).then(function () { return id; }, function () { return id; });
      });
      var convo = chat = { sessionId: sessionId, message: [], seq: 0, run: Promise.resolve() };
      convo.sessionId.catch(function () {});
      setRecordingUI(true);
      desc(LISTENING);
      KeluhLocalSTT.start({
        onTurn: function (utterance, draft) { return turn(convo, utterance, draft); },
        onCicil: function (clip, reply) { return capture(convo, clip, reply); },
        onCondition: function (k) { if (chat === convo) setVoiceStatus(HINTS[k]); }
      }).catch(function (err) {
        cancelChat();
        voiceFallback(err && err.name === 'NotAllowedError' ? 'Izin mikrofon ditolak. Ketik aja curhatanmu ya.' : 'Mikrofon nggak bisa dipakai. Ketik aja ya.');
      });
    });
  }

  function cancelChat() {
    var convo = chat;
    chat = null;
    KeluhLocalSTT.cancel();
    KeluhResult.halt();
    setRecordingUI(false);
    setVoiceStatus('');
    desc(LISTENING);
    if (convo) convo.sessionId.then(KeluhAPI.endSession).catch(function () {});
  }

  function endChat() {
    var convo = chat;
    if (!convo || convo.dismiss) return;
    convo.dismiss = true;
    var clip = KeluhLocalSTT.stop();
    KeluhResult.halt();
    setRecordingUI(false);
    setVoiceStatus('Sebentar ya…');
    Promise.all([clip, convo.run]).then(function (h) {
      if (chat !== convo) return;
      chat = null;
      setVoiceStatus('');
      desc(LISTENING);
      if (!convo.message.length && !h[0]) {
        convo.sessionId.then(KeluhAPI.endSession).catch(function () {});
        return voiceFallback('Belum ada cerita yang kedengaran. Coba ngobrol lagi, ya.');
      }
      curhat({ chat: convo, clip: h[0], crisis: convo.crisis }, null, current);
    });
  }

  btnVoiceToggle.addEventListener('click', function () {
    if (chat) cancelChat(); else startVoice();
  });
  btnMiniMic.addEventListener('click', function () { if (!busy) showVoiceStage(true); });
  btnStopSend.addEventListener('click', endChat);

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
    textInput.blur();
    welcomeHeading.classList.remove('opacity-30', 'scale-95');
    btnVoiceToggle.classList.remove('opacity-30', 'scale-90');
    if (sendArrow && !reduceMotionMQ.matches) {
      sendArrow.classList.remove('btn-send-swoosh');
      void sendArrow.offsetWidth;
      sendArrow.classList.add('btn-send-swoosh');
    }
  });

  btnClear.addEventListener('click', newChat);

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.getRegistrations().then(function (sessionIds) {
        sessionIds.forEach(function (r) { if (new URL(r.scope).pathname === '/ruang/') r.unregister(); });
        return navigator.serviceWorker.register('/sw.js', { scope: '/' });
      }).catch(function () {});
    });
  }
})();
