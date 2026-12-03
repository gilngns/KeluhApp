// On-device speech-to-text (Whisper in stt-worker.js). No word filter, audio never leaves the device.
// Live caption: re-transcribes the current segment about every second; every ~8 s the segment's text is
// locked in and a new segment starts, so each pass stays short. The final text re-reads the whole recording.
// API: KeluhLocalSTT.start({ onText, onStatus }) -> Promise (rejects if mic is unavailable)
//      KeluhLocalSTT.stop() -> Promise<string> final text ('' if silent), rejects if the model failed to load
//      KeluhLocalSTT.cancel()
(function () {
  var RATE = 16000;
  var SOFT_SEG = RATE * 3.2;
  var HARD_SEG = RATE * 7.5;
  var worker = null, ready = false, loadingMsg = '', seq = 0, pending = {}, hooks = {};
  var stream = null, ctx = null, node = null;
  var buf = new Float32Array(RATE * 60), length = 0;      // whole recording, 16 kHz mono
  var segStart = 0, committed = '', lastSent = 0, busy = false;

  function status(msg) { if (hooks.onStatus) hooks.onStatus(msg); }

  function getWorker() {
    if (!worker) {
      worker = new Worker('stt-worker.js', { type: 'module' });
      worker.onmessage = function (e) {
        var m = e.data;
        if (m.type === 'ready') {
          ready = true;
          loadingMsg = '';
          status('');
        } else if (m.type === 'progress') {
          loadingMsg = 'Mengunduh suara di perangkat (' + m.pct + '%) · sekali saja';
          if (stream) status(loadingMsg);
        } else if (m.type === 'status') {
          loadingMsg = m.text || '';
          if (stream && !ready) status(loadingMsg);
        } else {
          var cb = pending[m.id];
          delete pending[m.id];
          if (cb) cb(m);
          else if (m.type === 'error') {
            loadingMsg = '';
            status('Pengenal suara gagal dimuat. Cek internet lalu coba lagi.');
          }
        }
      };
      worker.postMessage({ type: 'load' });
    }
    return worker;
  }

  function transcribe(audio, live) {
    var id = ++seq;
    return new Promise(function (resolve, reject) {
      pending[id] = function (m) { if (m.type === 'error') reject(new Error(m.message)); else resolve(m.text); };
      getWorker().postMessage({ type: 'transcribe', id: id, live: Boolean(live), audio: audio }, [audio.buffer]);
    });
  }

  function append(chunk) {
    if (length + chunk.length > buf.length) {
      var bigger = new Float32Array(buf.length * 2);
      bigger.set(buf.subarray(0, length));
      buf = bigger;
    }
    buf.set(chunk, length);
    length += chunk.length;
  }

  // Windowed voice-activity check (~100ms chunks): silences at the start won't drown out soft speech.
  function hasSpeech(a) {
    if (a.length <= RATE * 0.25) return false;
    var win = Math.floor(RATE * 0.1);
    for (var start = 0; start < a.length; start += win) {
      var end = Math.min(a.length, start + win);
      var s = 0, peak = 0;
      for (var i = start; i < end; i++) {
        var v = Math.abs(a[i]);
        if (v > peak) peak = v;
        s += v * v;
      }
      var rms = Math.sqrt(s / (end - start));
      if (rms > 0.0045 || peak > 0.018) return true;
    }
    return false;
  }

  // Trailing ~160ms silence check so we lock segments between words instead of slicing mid-syllable.
  function isTailQuiet(a) {
    var n = Math.min(a.length, Math.floor(RATE * 0.16));
    if (n <= 0) return true;
    var s = 0;
    for (var i = a.length - n; i < a.length; i++) s += a[i] * a[i];
    return Math.sqrt(s / n) < 0.007;
  }

  // Average-pool down to 16 kHz only if the browser's AudioContext refused 16 kHz directly.
  function downsample(input, ratio) {
    if (Math.abs(ratio - 1) < 0.001) return new Float32Array(input);
    var n = Math.floor(input.length / ratio), out = new Float32Array(n);
    for (var i = 0; i < n; i++) {
      var a = Math.floor(i * ratio), b = Math.floor((i + 1) * ratio), sum = 0;
      for (var j = a; j < b; j++) sum += input[j];
      out[i] = sum / (b - a);
    }
    return out;
  }

  function liveTick() {
    if (!stream || busy) return;
    if (!ready) {
      // Keep only a brief tail if nothing was spoken yet while the model warms up.
      if (length - segStart > RATE * 4 && !hasSpeech(buf.subarray(segStart, length))) {
        segStart = Math.max(segStart, length - RATE);
      }
      return;
    }
    if (length - lastSent < RATE * 0.35) return;
    var from = segStart, to = length;
    lastSent = to;
    var audio = buf.slice(from, to);
    if (!hasSpeech(audio)) {
      if (to - from >= RATE * 2) segStart = Math.max(segStart, to - Math.floor(RATE * 0.5));
      return;
    }
    busy = true;
    transcribe(audio, true).then(function (text) {
      busy = false;
      if (!stream || from !== segStart) return; // stopped, or segment moved on meanwhile
      var shown = (committed + ' ' + text).trim();
      var dur = to - from;
      if (dur >= HARD_SEG || (dur >= SOFT_SEG && isTailQuiet(audio))) {
        committed = shown;
        segStart = to;
      }
      if (shown && hooks.onText) hooks.onText(shown);
    }, function () { busy = false; });
  }

  function release() {
    if (node) { node.onaudioprocess = null; node.disconnect(); }
    if (ctx) ctx.close();
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    node = ctx = stream = null;
  }

  function reset() { length = 0; segStart = 0; committed = ''; lastSent = 0; busy = false; }

  function start(h) {
    hooks = h || {};
    reset();
    getWorker();
    if (!ready) status(loadingMsg || 'Menyiapkan pengenal suara di perangkat…');
    return navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } })
      .then(function (s) {
        stream = s;
        var Ctx = window.AudioContext || window.webkitAudioContext;
        try { ctx = new Ctx({ sampleRate: RATE }); } catch (e) { ctx = new Ctx(); }
        var ratio = ctx.sampleRate / RATE;
        // 2048 samples (~128 ms at 16 kHz) keeps live caption ticks nimble.
        node = ctx.createScriptProcessor(2048, 1, 1);
        node.onaudioprocess = function (e) {
          append(downsample(e.inputBuffer.getChannelData(0), ratio));
          liveTick();
        };
        ctx.createMediaStreamSource(s).connect(node);
        node.connect(ctx.destination); // must be connected to run; it outputs silence
        return ctx.resume(); // contexts can start 'suspended' under autoplay rules; then nothing is recorded
      });
  }

  function stop() {
    release();
    var baseText = committed;
    var from = baseText ? segStart : 0;
    var audio = buf.slice(from, length);
    reset();
    if (!hasSpeech(audio)) {
      status('');
      return Promise.resolve(baseText);
    }
    status(ready ? 'Menyelesaikan transkrip…' : (loadingMsg || 'Mengunduh suara di perangkat · sekali saja…'));
    // never leave the user waiting forever (e.g. GPU stalls): give up after 45 s, the caller shows a message
    var timeout = new Promise(function (_, reject) { setTimeout(function () { reject(new Error('timeout')); }, 45000); });
    return Promise.race([transcribe(audio, false), timeout]).then(function (text) {
      status('');
      return (baseText + ' ' + text).trim();
    }, function (err) {
      status('');
      if (baseText) return baseText;
      throw err;
    });
  }

  function cancel() {
    release();
    reset();
    status('');
  }

  // Download + warm up the model in the background so the mic works instantly later.
  function preload() { getWorker(); }

  window.KeluhLocalSTT = { start: start, stop: stop, cancel: cancel, preload: preload };
})();
