// On-device speech-to-text (Whisper in stt-worker.js). No word filter, audio never leaves the device.
// Live caption: re-transcribes the current segment about every second; every ~8 s the segment's text is
// locked in and a new segment starts, so each pass stays short. The final text re-reads the whole recording.
// API: KeluhLocalSTT.start({ onText, onStatus }) -> Promise (rejects if mic is unavailable)
//      KeluhLocalSTT.stop() -> Promise<string> final text ('' if silent), rejects if the model failed to load
//      KeluhLocalSTT.cancel()
(function () {
  var RATE = 16000;
  var SEGMENT = RATE * 6;
  var worker = null, ready = false, seq = 0, pending = {}, hooks = {};
  var stream = null, ctx = null, node = null;
  var buf = new Float32Array(RATE * 60), length = 0;      // whole recording, 16 kHz mono
  var segStart = 0, committed = '', lastSent = 0, busy = false;

  function status(msg) { if (hooks.onStatus) hooks.onStatus(msg); }

  function getWorker() {
    if (!worker) {
      worker = new Worker('stt-worker.js', { type: 'module' });
      worker.onmessage = function (e) {
        var m = e.data;
        if (m.type === 'ready') ready = true; // no download % shown: the model is preloaded quietly at app start
        else {
          var cb = pending[m.id];
          delete pending[m.id];
          if (cb) cb(m);
          else if (m.type === 'error') status('Pengenal suara gagal dimuat. Cek internet lalu coba lagi.');
        }
      };
      worker.postMessage({ type: 'load' });
    }
    return worker;
  }

  function transcribe(audio) {
    var id = ++seq;
    return new Promise(function (resolve, reject) {
      pending[id] = function (m) { if (m.type === 'error') reject(new Error(m.message)); else resolve(m.text); };
      getWorker().postMessage({ type: 'transcribe', id: id, audio: audio }, [audio.buffer]);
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

  // Skip near-silence: Whisper hallucinates phrases like "Terima kasih" on empty audio.
  function hasSpeech(a) {
    var s = 0;
    for (var i = 0; i < a.length; i++) s += a[i] * a[i];
    return a.length > RATE * 0.3 && Math.sqrt(s / a.length) > 0.008;
  }

  // Average-pool down to 16 kHz (mic runs at 44.1/48 kHz).
  function downsample(input, ratio) {
    var n = Math.floor(input.length / ratio), out = new Float32Array(n);
    for (var i = 0; i < n; i++) {
      var a = Math.floor(i * ratio), b = Math.floor((i + 1) * ratio), sum = 0;
      for (var j = a; j < b; j++) sum += input[j];
      out[i] = sum / (b - a);
    }
    return out;
  }

  function liveTick() {
    if (!stream || busy || !ready || length - lastSent < RATE * 0.5) return;
    var from = segStart, to = length;
    lastSent = to;
    var audio = buf.slice(from, to);
    if (!hasSpeech(audio)) return;
    busy = true;
    transcribe(audio).then(function (text) {
      busy = false;
      if (!stream || from !== segStart) return; // stopped, or segment moved on meanwhile
      var shown = (committed + ' ' + text).trim();
      if (to - from >= SEGMENT) { committed = shown; segStart = to; } // lock this segment in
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
    return navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } })
      .then(function (s) {
        stream = s;
        ctx = new (window.AudioContext || window.webkitAudioContext)();
        var ratio = ctx.sampleRate / RATE;
        // shortcut: ScriptProcessorNode is deprecated but works everywhere; move to AudioWorklet if browsers drop it
        node = ctx.createScriptProcessor(4096, 1, 1);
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
    var audio = buf.slice(0, length);
    reset();
    if (!hasSpeech(audio)) { status(''); return Promise.resolve(''); }
    // never leave the user waiting forever (e.g. GPU stalls): give up after 45 s, the caller shows a message
    var timeout = new Promise(function (_, reject) { setTimeout(function () { reject(new Error('timeout')); }, 45000); });
    return Promise.race([transcribe(audio), timeout]).then(function (text) { status(''); return text; }, function (err) { status(''); throw err; });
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
