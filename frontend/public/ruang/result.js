(function () {
  var MOMENTS = 'keluh-app.momen.v1';
  var TEXT = 'font-body text-body-md text-light-on-surface dark:text-dark-on-surface';
  var LEMAH = 'font-label text-label-sm font-normal text-light-on-surface-variant dark:text-dark-on-surface-variant';
  var BUTTONS = 'self-start rounded-full px-gutter-md py-gutter-sm font-label text-label-lg bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary';
  var LINKS = 'self-start inline-flex items-center gap-gutter-xs font-label text-label-sm text-light-secondary dark:text-dark-secondary hover:opacity-80';
  var BODY_TEXT = 'font-body text-[17px] leading-[1.7] max-w-[62ch] text-pretty text-light-on-surface dark:text-dark-on-surface';
  var TITLES = 'font-label text-label-lg text-light-on-surface-variant dark:text-dark-on-surface-variant';

  var STEP_BOX = 'rounded-lg bg-light-surface-container-low dark:bg-dark-surface-container-low px-gutter-md py-gutter-md';

  var SUPPORT = {
    title: 'Kamu tidak harus menghadapinya sendirian',
    message: 'Sepertinya kamu sedang menanggung sesuatu yang sangat berat. Keluh hanyalah alat refleksi, bukan pengganti bantuan profesional. Bicara dengan konselor bisa membantu, dan layanannya gratis.',
    contacts: [
      { name: 'Healing119 (Kemenkes), 24 jam', value: '119 ext 8', href: 'tel:119' },
      { name: 'Healing119, chat & telepon online', value: 'healing119.id', href: 'https://www.healing119.id/' },
      { name: 'Keadaan darurat', value: '112', href: 'tel:112' }
    ]
  };

  var activeState = [];

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function button(cls, text, click) {
    var b = el('button', cls, text);
    b.type = 'button';
    b.addEventListener('click', click);
    return b;
  }

  function nuvoWaiting(image, label, small) {
    var k = el('span', 'nuvo-tunggu' + (small ? ' nuvo-kecil' : ''));
    k.setAttribute('role', 'status');
    var pic = el('picture');
    var silence = el('source');
    silence.media = '(prefers-reduced-motion: reduce)';
    silence.srcset = '/media/nuvo-loading-diam.webp';
    var img = el('img');
    img.alt = '';
    img.width = img.height = 112;
    img.src = document.documentElement.classList.contains('hemat') ? '/media/nuvo-loading-diam.webp' : '/media/nuvo-loading.webp';
    pic.appendChild(silence);
    pic.appendChild(img);
    var voice = el('span', 'sr-only');
    k.appendChild(pic);
    k.appendChild(voice);
    k.pose = function (g, l) {
      voice.textContent = l;
      return k;
    };
    return k.pose(image, label);
  }

  function moment() {
    try {
      var a = JSON.parse(localStorage.getItem(MOMENTS) || '[]');
      return Array.isArray(a) ? a.filter(function (m) { return m && typeof m.t === 'number' && typeof m.final === 'number'; }) : [];
    } catch (e) { return []; }
  }
  function saveMoment(a) {
    try { localStorage.setItem(MOMENTS, JSON.stringify(a.slice(-200))); } catch (e) { /* mode privat: catatan memang opsional */ }
  }
  function recordMoment(t, final, duration, feeling, topic) {
    var m = { t: t, final: Math.round(final) };
    if (duration) m.d = Math.round(duration);
    if (feeling && feeling.length) m.p = feeling.slice(0, 2);
    if (topic && topic.length) m.k = topic.slice(0, 2);
    saveMoment(moment().concat(m));
  }
  function momentRating(t, r) {
    var a = moment();
    for (var i = a.length - 1; i >= 0; i--) {
      if (a[i].t === t) { a[i].r = r; saveMoment(a); return; }
    }
  }

  var PATTERN_DAYS = 14, PATTERN_MIN = 3;
  var FILLERS = ['lega', 'senang', 'bangga'];
  function pattern() {
    var limit = Date.now() - PATTERN_DAYS * 864e5, per = {};
    moment().forEach(function (m) {
      if (m.t < limit || !Array.isArray(m.k)) return;
      m.k.forEach(function (k) {
        if (typeof k !== 'string') return;
        var x = per[k] || (per[k] = { n: 0, p: {} });
        x.n++;
        (Array.isArray(m.p) ? m.p : []).forEach(function (p) { x.p[p] = (x.p[p] || 0) + 1; });
      });
    });
    var result = [];
    Object.keys(per).forEach(function (k) {
      var x = per[k], best = null;
      if (x.n < PATTERN_MIN) return;
      Object.keys(x.p).forEach(function (p) {
        var c = x.p[p];
        if (c >= 2 && c * 5 >= x.n * 3 && (!best || c > best.times)) best = { topic: k, feeling: p, times: c, dari: x.n };
      });
      if (best) { best.filler = FILLERS.indexOf(best.feeling) >= 0; result.push(best); }
    });
    return result.sort(function (a, b) { return b.times - a.times || b.times / b.dari - a.times / a.dari; });
  }
  function patternSentence(x) {
    var base = x.times + ' dari ' + x.dari + ' kali kamu cerita soal ' + x.topic + ', kamu ngerasa ' + x.feeling + '.';
    return x.filler ? base + ' Kayaknya itu salah satu pengisi energimu.'
      : 'Kamu sadar nggak, ' + base + ' Mungkin energimu sering kesedot di situ?';
  }
  function removeMoment() {
    try { localStorage.removeItem(MOMENTS); } catch (e) { /* tidak ada */ }
  }

  var RATE_MAP = { slow: 0.85, normal: 1.0, fast: 1.18 };
  function voiceRate() {
    try { return RATE_MAP[localStorage.getItem('keluh-app.suara-laju')] || 1.0; } catch (e) { return 1.0; }
  }

  function localVoice() {
    if (!window.speechSynthesis) return null;
    var v = window.speechSynthesis.getVoices().filter(function (x) { return x.localService && x.lang.toLowerCase().replace('_', '-').indexOf('id') === 0; });
    var choice = null;
    try { choice = localStorage.getItem('keluh-app.suara'); } catch (e) { /* abaikan */ }
    return v.filter(function (x) { return x.voiceURI === choice; })[0]
      || v.filter(function (x) { return /damayanti|gadis|female|wanita|perempuan/i.test(x.name); })[0] || v[0] || null;
  }
  function supportCard(support) {
    var s = support || SUPPORT;
    var k = el('div', 'rounded-md bg-light-primary text-light-on-primary px-gutter-md py-gutter-md flex flex-col gap-gutter-sm');
    k.setAttribute('role', 'alert');
    k.appendChild(el('h2', 'font-headline text-headline-md', s.title));
    k.appendChild(el('p', 'font-body text-body-md', s.message));
    s.contacts.forEach(function (c) {
      var a = el('a', 'rounded-md bg-white/15 px-gutter-md py-gutter-sm flex flex-col hover:bg-white/25');
      a.href = c.href;
      if (c.href.indexOf('http') === 0) { a.target = '_blank'; a.rel = 'noreferrer'; }
      a.appendChild(el('span', 'font-headline text-headline-md', c.value));
      a.appendChild(el('span', 'font-label text-label-sm font-normal', c.name));
      k.appendChild(a);
    });
    return k;
  }

  var GREETING_GAP = 7000;
  var greeting = null, main = null, turn = 0, gap = null;
  function playGreeting(baseName) {
    greeting = new Audio('/suara/' + baseName + '.mp3');
    greeting.playbackRate = voiceRate();
    greeting.play().catch(function () {});
    return greeting;
  }
  function cukup() {
    clearTimeout(gap);
    if (greeting) greeting.onended = null;
  }
  function silence() {
    cukup();
    if (greeting) greeting.pause();
    greeting = null;
  }
  function greet() {
    silence();
    if (main) main.pause();
    playGreeting('dengar-' + (turn++ % 2 + 1)).onended = function () {
      gap = setTimeout(function () { playGreeting('tunggu'); }, GREETING_GAP);
    };
    activeState.push(silence);
  }
  function afterGreeting(f) {
    cukup();
    if (!greeting || greeting.paused || greeting.ended) return f();
    greeting.addEventListener('ended', f, { once: true });
  }

  var klip = {};
  var rekaman = {}, player = null, context = null;
  function muat(baseName) {
    return rekaman[baseName] || (rekaman[baseName] = fetch('/suara/' + baseName + '.mp3').then(function (r) {
      return r.ok ? r.blob().then(function (b) { return URL.createObjectURL(b); }) : null;
    }).catch(function () { delete rekaman[baseName]; return null; }));
  }
  function prepareReply() {
    player = player || new Audio();
    var K = window.AudioContext || window.webkitAudioContext;
    if (K && !context) context = new K();
    if (context && context.state === 'suspended') context.resume().catch(function () {});
    ['hai', 'boleh', 'panggil'].forEach(muat);
  }

  function readSelf(text) {
    return new Promise(function (finish) {
      var v = localVoice();
      if (!v) return setTimeout(finish, Math.min(5000, 900 + text.length * 50));
      var u = new SpeechSynthesisUtterance(text);
      u.voice = v;
      u.lang = v.lang;
      u.rate = 0.95 * voiceRate();
      u.onend = u.onerror = function () { finish(); };
      window.speechSynthesis.speak(u);
    });
  }

  function playSequence(urls) {
    return urls.reduce(function (backlog, url) {
      return backlog.then(function (proceed) {
        if (!proceed) return false;
        return new Promise(function (ok) {
          player.onended = function () { ok(true); };
          player.onerror = function () { ok(false); };
          player.onpause = function () { if (!player.ended) ok(false); };
          player.src = url;
          player.playbackRate = voiceRate();
          player.play().catch(function () { ok(false); });
        });
      });
    }, Promise.resolve(true));
  }

  var RATE = 24000, PENYANGGA = 0.15;
  function playStream(sid, doStop, begin) {
    if (!context || !window.AbortController) return Promise.resolve(false);
    var control = new AbortController(), sourceUrl = [], remaining = null, when = 0, afterEnd = false;
    var downloadLimit = setTimeout(function () { control.abort(); }, 30000);
    doStop.push(function () {
      afterEnd = true;
      control.abort();
      sourceUrl.forEach(function (s) { try { s.stop(); } catch (e) { /* sudah berhenti */ } });
    });
    function schedule(bytes) {
      if (remaining) {
        var gabung = new Uint8Array(remaining.length + bytes.length);
        gabung.set(remaining);
        gabung.set(bytes, remaining.length);
        bytes = gabung;
      }
      var n = bytes.length >> 1;
      remaining = bytes.length % 2 ? bytes.slice(n * 2) : null;
      if (!n) return;
      var buf = context.createBuffer(1, n, RATE), data = buf.getChannelData(0);
      var view = new DataView(bytes.buffer, bytes.byteOffset, n * 2);
      for (var i = 0; i < n; i++) data[i] = view.getInt16(i * 2, true) / 32768;
      var s = context.createBufferSource();
      s.buffer = buf;
      s.connect(context.destination);
      when = Math.max(when, context.currentTime + (sourceUrl.length ? 0.02 : PENYANGGA));
      s.start(when);
      if (!sourceUrl.length) begin();
      when += buf.duration;
      sourceUrl.push(s);
    }
    function complete() {
      clearTimeout(downloadLimit);
      if (afterEnd || !sourceUrl.length) return sourceUrl.length > 0;
      return new Promise(function (ok) {
        setTimeout(function () { ok(true); }, Math.max(0, when - context.currentTime) * 1000 + 80);
      });
    }
    return context.resume().then(function () { return KeluhAPI.replyVoice(sid, control.signal); }).then(function (res) {
      var reader = res.body.getReader();
      return (function read() {
        return reader.read().then(function (p) {
          if (p.done || afterEnd) return null;
          schedule(p.value);
          return read();
        });
      })();
    }).then(complete, complete);
  }

  function reply(r, begin) {
    prepareReply();
    var cancel = false, doStop = [], already = false;
    var tandai = function () { if (!already && begin) begin(); already = true; };
    activeState.push(function () { cancel = true; player.pause(); doStop.forEach(function (f) { f(); }); });
    if (r.voice) {
      return playStream(r.sessionId, doStop, tandai).then(function (audible) {
        if (audible || cancel) return null;
        tandai();
        return readSelf(r.text);
      });
    }
    return Promise.all((r.clips || []).map(muat)).then(function (urls) {
      if (cancel) return null;
      tandai();
      return urls.length && urls.every(Boolean) ? playSequence(urls) : readSelf(r.text);
    });
  }

  var MSG_LIMIT = 90000;

  function prepareMessage(sid) {
    var begin = Date.now(), stopped = false;
    activeState.push(function () { stopped = true; });
    return new Promise(function (sendText) {
      var sendVoice, sentDone = false, hasText = false;
      var voice = new Promise(function (r) { sendVoice = r; });
      function text(v) {
        if (v && (v.sentences || []).length) hasText = true;
      }
      function finish(blob) {
        sendVoice(blob);
        if (sentDone) return;
        sentDone = true;
        sendText(hasText || blob ? { voice: voice } : null);
      }
      function again() {
        if (stopped || Date.now() - begin > MSG_LIMIT) return finish(null);
        setTimeout(check, 800);
      }
      function check() {
        KeluhAPI.voice(sid).then(function (v) {
          text(v);
          if (v.status === 'writing' || v.status === 'speaking') return again();
          if (v.status === 'ready') return KeluhAPI.voiceAudio(sid).then(finish, function () { finish(null); });
          finish(null);
        }, function (e) { if (e.status === 404) finish(null); else again(); });
      }
      setTimeout(check, 200);
    });
  }

  function voiceCard(message) {
    var k = el('div', 'flex flex-col gap-gutter-sm');
    var note = el('p', LEMAH);
    note.setAttribute('aria-live', 'polite');
    note.appendChild(nuvoWaiting('headphone', 'Suaranya menyusul sebentar lagi', true));
    k.appendChild(note);
    message.voice.then(function (blob) {
      if (!blob) {
        cukup();
        note.textContent = 'Suaranya sedang tidak tersedia, jadi kali ini ringkasannya saja.';
        return;
      }
      attachPlayer(k, note, blob);
    });
    return k;
  }

  function attachPlayer(k, note, blob) {
    var url = URL.createObjectURL(blob), audio = new Audio(url);
    audio.playbackRate = voiceRate();
    var b = button(BUTTONS, 'Dengarkan pesan', function () {
      if (!audio.paused) return audio.pause();
      silence();
      audio.currentTime = 0;
      audio.playbackRate = voiceRate();
      audio.play().catch(function () {});
    });
    audio.onplay = function () { b.textContent = 'Berhenti'; };
    audio.onpause = audio.onended = function () { b.textContent = 'Dengarkan lagi'; };
    var syncRate = function () { audio.playbackRate = voiceRate(); };
    document.addEventListener('keluh-suara', syncRate);
    activeState.push(function () { document.removeEventListener('keluh-suara', syncRate); audio.pause(); URL.revokeObjectURL(url); });
    note.replaceWith(b);
    afterGreeting(function () {
      if (!k.isConnected) return;
      main = audio;
      audio.playbackRate = voiceRate();
      audio.play().catch(function () {});
    });
  }

  document.addEventListener('keluh-suara', function () {
    var l = voiceRate();
    if (greeting) greeting.playbackRate = l;
    if (player) player.playbackRate = l;
    if (main) main.playbackRate = l;
  });

  function ringkas(analyze, rf) {
    var r = rf.reframe, m = rf.mirror, crisis = !!(analyze.crisis || rf.crisis);
    var findingList = r.findings || [];
    var main = findingList.filter(function (f) { return f.reframe; })[0] || findingList[0];
    return {
      t: Date.now(),
      crisis: crisis,
      support: crisis ? rf.support || analyze.support : null,
      quoteText: crisis || !main ? '' : main.quote,
      ringkasan: crisis ? '' : r.summary,
      gist: crisis ? r.summary : main ? main.reframe || main.explanation : m.insight,
      smallStep: r.small_step,
      ask: r.reflection_question,
      findingList: crisis ? [] : findingList.map(function (f) { return { baseName: f.name, quoteText: f.quote, explainText: f.explanation, perspective: f.reframe }; }),
      score: m.final, level: m.final_level, voice: m.vocal, words: m.text, note: m.insight,
      feeling: crisis ? [] : (r.feelings || []).slice(0, 2),
      topic: crisis ? [] : (r.topics || []).slice(0, 2),
      fallback: r.source === 'fallback'
    };
  }

  function feelingName(p) {
    if (!p || !p.length) return '';
    return 'Kedengarannya kamu lagi ' + p.join(' dan ') + '.';
  }

  function section(heading, content, cls) {
    var b = el('section', 'flex flex-col gap-gutter-xs' + (cls ? ' ' + cls : ''));
    b.appendChild(el('h3', TITLES, heading));
    content.forEach(function (t) { if (t) b.appendChild(el('p', BODY_TEXT, t)); });
    return b;
  }

  var RATING_OPTIONS = [
    { r: 0, text: 'Belum ngebantu' },
    { r: 1, text: 'Lumayan' },
    { r: 2, text: 'Ngebantu banget' }
  ];
  var SOFT_RATINGS = 'self-start rounded-full px-gutter-md py-gutter-sm font-label text-label-lg bg-light-surface-container-low dark:bg-dark-surface-container-low text-light-on-surface dark:text-dark-on-surface';
  function ratingCard(t) {
    var b = el('section', 'flex flex-col gap-gutter-sm');
    b.appendChild(el('h3', TITLES, 'Sesi ini kerasa ngebantu nggak?'));
    var line = el('div', 'flex flex-wrap gap-gutter-sm');
    var semua = [];
    RATING_OPTIONS.forEach(function (n) {
      var bt = button(SOFT_RATINGS, n.text, function () {
        momentRating(t, n.r);
        semua.forEach(function (x) { x.disabled = true; });
        bt.className = BUTTONS;
        b.appendChild(el('p', LEMAH, 'Makasih, catatanmu kesimpen di HP ini aja.'));
      });
      semua.push(bt);
      line.appendChild(bt);
    });
    b.appendChild(line);
    return b;
  }

  function card(h, sid, message) {
    var k = el('article', 'kartu-hasil w-full flex flex-col gap-gutter-lg text-left');
    if (h.crisis) k.appendChild(supportCard(h.support));
    var nuvo = h.crisis || h.score >= 67 ? 'memeluk' : h.score >= 40 ? 'menyemangati' : 'lega';
    var header = el('header', 'flex items-center gap-gutter-sm');
    var img = el('img', 'w-14 h-14 shrink-0');
    img.src = '/maskot/' + nuvo + '.webp';
    img.alt = '';
    header.appendChild(img);
    if (!h.crisis) header.appendChild(el('h2', 'font-headline text-headline-md text-pretty', 'Makasih udah cerita.'));
    k.appendChild(header);
    if (h.crisis) {
      if (h.gist) k.appendChild(el('p', BODY_TEXT, h.gist));
      if (sid) k.appendChild(deleteButton(sid));
      return k;
    }
    k.appendChild(section('Yang aku tangkap', [feelingName(h.feeling), h.ringkasan || h.gist]));
    var p = sid && pattern().filter(function (x) { return (h.topic || []).indexOf(x.topic) >= 0 && (h.feeling || []).indexOf(x.feeling) >= 0; })[0];
    if (p) {
      var bp = section('Pola yang mulai kelihatan', [patternSentence(p)]);
      k.appendChild(bp);
    }
    var perspective = h.findingList.filter(function (f) { return f.perspective; })[0];
    if (perspective) k.appendChild(section('Coba lihat dari sisi lain', [perspective.perspective]));
    if (h.smallStep) k.appendChild(section('Satu langkah kecil, kalau kamu mau', [h.smallStep], STEP_BOX));
    if (h.score >= 67) k.appendChild(section('Kalau beratnya nggak kunjung reda', ['Ngobrol sama psikolog atau konselor bisa bantu banget. Healing119 gratis: telepon 119 ext 8 atau chat di healing119.id.']));
    if (message) {
      k.appendChild(voiceCard(message));
    } else {
      if (sid) cukup();
    }

    var d = el('details', 'border-t border-light-outline-variant dark:border-dark-outline-variant pt-gutter-sm');
    d.appendChild(el('summary', 'cursor-pointer font-label text-label-lg py-gutter-xs', 'Lihat selengkapnya'));
    var content = el('div', 'flex flex-col gap-gutter-lg pt-gutter-md pb-gutter-sm');
    if (h.ask) content.appendChild(section('Buat direnungkan pelan-pelan', [h.ask]));
    h.findingList.forEach(function (f) {
      var b = section('Pola pikir yang mungkin muncul: ' + f.baseName, ['Kamu bilang, “' + f.quoteText + '”', f.explainText]);
      if (f !== perspective && f.perspective) b.appendChild(el('p', BODY_TEXT, 'Sisi lainnya: ' + f.perspective));
      content.appendChild(b);
    });
    if (h.fallback) content.appendChild(el('p', LEMAH, 'Kali ini Nuvo cuma bisa membaca ceritamu sekilas. Coba lagi nanti ya.'));
    d.appendChild(content);
    if (content.childNodes.length) k.appendChild(d);
    if (sid) k.appendChild(ratingCard(h.t));
    if (sid) k.appendChild(deleteButton(sid));
    return k;
  }

  function deleteButton(sid) {
    var b = button(LINKS, 'Hapus cerita ini dari server', function () {
      b.disabled = true;
      KeluhAPI.endSession(sid).then(function () { b.textContent = 'Sudah dihapus dari server'; }, function (e) {
        if (e.status === 404) b.textContent = 'Sudah dihapus dari server';
        else { b.disabled = false; b.textContent = 'Gagal menghapus, coba lagi'; }
      });
    });
    return b;
  }

  function halt() {
    activeState.splice(0).forEach(function (f) { f(); });
    if (window.speechSynthesis) window.speechSynthesis.cancel();
  }

  window.KeluhResult = {
    card: card, prepareMessage: prepareMessage, supportCard: supportCard, ringkas: ringkas, halt: halt,
    moment: moment, recordMoment: recordMoment, removeMoment: removeMoment, pattern: pattern, patternSentence: patternSentence, nuvoWaiting: nuvoWaiting, greet: greet, silence: silence,
    prepareReply: prepareReply, reply: reply
  };
})();
