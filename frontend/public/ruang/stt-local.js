(function () {
  var MAX_SECONDS = 60;
  var SHORT_GAP = 650;
  var TURN_GAP = 1000;
  var DRAFT_GAP = 350;
  var EARLY_INTERVAL = 1500;
  var PENDEK = 1500;
  var BICARA_MIN = 160;
  var PLAY_LIMIT = 20000;

  var sessionId = null;

  function pickMime() {
    return ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']
      .filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0];
  }

  function pengukur(o) {
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    o.context = new AC();
    if (o.context.state === 'suspended') o.context.resume().catch(function () {});
    var a = o.context.createAnalyser();
    a.fftSize = 4096;
    o.context.createMediaStreamSource(o.stream).connect(a);
    var data = new Float32Array(a.fftSize);
    return function () {
      a.getFloatTimeDomainData(data);
      for (var i = 0, j = 0; i < data.length; i++) j += data[i] * data[i];
      return Math.sqrt(j / data.length);
    };
  }

  function detector() {
    var history = [], age = 0, peak = 0, streak = 0, quiet = 0, speaking = 0;
    function lantai() {
      var min = Infinity;
      for (var i = 2; i < history.length; i++) min = Math.min(min, (history[i] + history[i - 1] + history[i - 2]) / 3);
      return min === Infinity ? null : min;
    }
    return {
      listen: function (loud, dt) {
        age += dt;
        if (loud > 0.00001 || age > 1000) { history.push(loud); if (history.length > 75) history.shift(); }
        var l = lantai();
        var voice = l !== null && loud > Math.max(0.006, Math.min(l, 0.025) * 1.9, peak * 0.12);
        peak *= 0.99;
        streak = voice ? streak + 1 : 0;
        if (streak >= 2) {
          speaking += streak === 2 ? dt * 2 : dt;
          quiet = 0;
          peak = Math.max(peak, Math.min(loud, 0.2));
        } else if (!voice) quiet += dt;
        return { speaking: speaking, quiet: quiet };
      },
      speaking: function () { return speaking; },
      isNew: function () { peak = streak = quiet = speaking = 0; }
    };
  }

  function recordTurn(o) {
    var content = [], r = new MediaRecorder(o.stream, o.mime ? { mimeType: o.mime } : undefined);
    r.ondataavailable = function (e) { if (e.data.size) content.push(e.data); };
    r.start(100);
    o.draft = null;
    o.early = { busy: false, when: Date.now(), speaking: 0 };
    o.turn = {
      begin: Date.now(),
      soFar: function () { return new Blob(content, { type: r.mimeType || 'audio/webm' }); },
      take: function () {
        return new Promise(function (ok) {
          function resolveStop() { ok(new Blob(content, { type: r.mimeType || 'audio/webm' })); }
          if (r.state === 'inactive') return resolveStop();
          r.onstop = resolveStop;
          r.stop();
        });
      },
      buang: function () { r.ondataavailable = r.onstop = null; if (r.state !== 'inactive') r.stop(); }
    };
  }

  function lepas(o) {
    clearInterval(o.beat);
    o.stream.getTracks().forEach(function (t) { t.stop(); });
    if (o.context) o.context.close().catch(function () {});
  }

  function condition(o, k) {
    o.condition = k;
    if (o.hooks.onCondition) o.hooks.onCondition(k);
  }

  function listenAgain(o) {
    if (sessionId !== o || o.condition === 'dengar') return;
    o.detect.isNew();
    recordTurn(o);
    condition(o, 'dengar');
  }

  function watchChat(o, pending) {
    var g = o.turn;
    pending.then(function (h) {
      if (sessionId !== o || o.turn !== g || o.condition !== 'dengar' || !h || !h.draft || h.silence * 1000 < TURN_GAP) return;
      o.draft = { speaking: o.detect.speaking(), pending: pending };
      sendTurn(o);
    }, function () {});
  }

  function early(o, d, currentView) {
    if (!o.hooks.onCicil || !d || d.speaking < BICARA_MIN) return;
    if (d.quiet >= DRAFT_GAP) {
      if (!o.draft || o.draft.speaking !== d.speaking) {
        o.draft = { speaking: d.speaking, pending: o.hooks.onCicil(o.turn.soFar(), true) };
        watchChat(o, o.draft.pending);
      }
    } else if (!o.early.busy && currentView - o.early.when >= EARLY_INTERVAL && d.speaking - o.early.speaking >= 300) {
      var c = o.early;
      c.busy = true;
      c.when = currentView;
      c.speaking = d.speaking;
      var afterEnd = function () { c.busy = false; };
      var pending = o.hooks.onCicil(o.turn.soFar(), false);
      pending.then(afterEnd, afterEnd);
      watchChat(o, pending);
    }
  }

  function sendTurn(o) {
    if (sessionId !== o || o.condition !== 'dengar') return;
    condition(o, 'pikir');
    var goBack = function () { setTimeout(function () { listenAgain(o); }, 300); };
    var draft = o.draft && o.detect && o.draft.speaking === o.detect.speaking() ? o.draft.pending : null;
    o.turn.take().then(function (blob) { return o.hooks.onTurn(blob, draft); }).then(function (replyText) {
      if (sessionId !== o) return;
      if (!replyText) return goBack();
      condition(o, 'bicara');
      var jaga = new Promise(function (ok) { setTimeout(ok, PLAY_LIMIT); });
      return Promise.race([replyText.play(), jaga]).then(goBack, goBack);
    }).catch(goBack);
  }

  function start(hooks) {
    if (!window.MediaRecorder) return Promise.reject(new Error('tanpa perekam'));
    return navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: false, autoGainControl: false } })
      .then(function (s) {
        var o = sessionId = { stream: s, mime: pickMime(), hooks: hooks || {}, detect: detector(), condition: '' };
        var loud = o.loud = pengukur(o), terakhir = Date.now();
        listenAgain(o);
        o.beat = setInterval(function () {
          var currentView = Date.now(), dt = Math.min(currentView - terakhir, 500);
          terakhir = currentView;
          if (sessionId !== o || o.condition !== 'dengar') return;
          var d = loud ? o.detect.listen(loud(), dt) : null;
          var full = currentView - o.turn.begin >= (loud ? MAX_SECONDS : 12) * 1000;
          var gap = d && d.speaking < PENDEK ? SHORT_GAP : TURN_GAP;
          if (d && d.speaking >= BICARA_MIN && (d.quiet >= gap || full)) sendTurn(o);
          else if (full && d) { o.turn.buang(); o.detect.isNew(); recordTurn(o); }
          else if (full) sendTurn(o);
          else early(o, d, currentView);
        }, 80);
      });
  }

  function stop() {
    var o = sessionId;
    sessionId = null;
    if (!o) return Promise.resolve(null);
    clearInterval(o.beat);
    var hasUtterance = o.condition === 'dengar' && (!o.loud || o.detect.speaking() >= BICARA_MIN);
    if (!hasUtterance) {
      if (o.condition === 'dengar') o.turn.buang();
      lepas(o);
      return Promise.resolve(null);
    }
    return o.turn.take().then(function (blob) { lepas(o); return blob; });
  }

  function cancel() {
    var o = sessionId;
    sessionId = null;
    if (!o) return;
    if (o.turn) o.turn.buang();
    lepas(o);
  }

  window.KeluhLocalSTT = { start: start, stop: stop, cancel: cancel };
})();
