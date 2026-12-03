// Perekam ruang curhat + speech-to-text di perangkat (Whisper di stt-worker.js).
// Satu aliran mikrofon dipakai dua hal: berkas rekaman (dikirim ke server untuk nada suara) dan teks langsung.
// Teks di perangkat adalah jalur utama; bila belum siap/gagal, server yang menyalin.
// API: KeluhLocalSTT.start({ onText, onStatus, onTick, onLimit }) -> Promise (ditolak bila mikrofon tidak bisa)
//      KeluhLocalSTT.stop() -> { seconds, audio: Promise<Blob>, text: Promise<string> }  text '' = pakai server
//      KeluhLocalSTT.cancel()
(function () {
  var MAX_SECONDS = 60;
  var RATE = 16000;
  var SEGMENT = RATE * 6;
  var TUNGGU_TEKS = 12000; // ms menunggu teks di perangkat sebelum menyerahkannya ke server
  var worker = null, ready = false, seq = 0, pending = {}, hooks = {};
  var stream = null, ctx = null, node = null, rec = null, chunks = [], mulaiPada = 0, detak = null;
  var buf = new Float32Array(RATE * 60), length = 0;      // seluruh rekaman, 16 kHz mono
  var segStart = 0, committed = '', lastSent = 0, busy = false;

  function status(msg) { if (hooks.onStatus) hooks.onStatus(msg); }

  function getWorker() {
    if (!worker) {
      try {
        worker = new Worker('stt-worker.js', { type: 'module' });
      } catch (e) { return null; } // browser lama: server yang menyalin
      worker.onmessage = function (e) {
        var m = e.data;
        if (m.type === 'ready') ready = true; // tanpa persen unduhan: model dimuat diam-diam
        else {
          var cb = pending[m.id];
          delete pending[m.id];
          if (cb) cb(m);
        }
      };
      worker.postMessage({ type: 'load' });
    }
    return worker;
  }

  function transcribe(audio) {
    var w = getWorker();
    if (!w) return Promise.reject(new Error('tanpa worker'));
    var id = ++seq;
    return new Promise(function (resolve, reject) {
      pending[id] = function (m) { if (m.type === 'error') reject(new Error(m.message)); else resolve(m.text); };
      w.postMessage({ type: 'transcribe', id: id, audio: audio }, [audio.buffer]);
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

  // Lewati hening: Whisper mengarang kalimat ("Terima kasih") dari audio kosong.
  function hasSpeech(a) {
    var s = 0;
    for (var i = 0; i < a.length; i++) s += a[i] * a[i];
    return a.length > RATE * 0.3 && Math.sqrt(s / a.length) > 0.008;
  }

  // Rata-ratakan turun ke 16 kHz (mikrofon berjalan di 44,1/48 kHz).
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
      if (!stream || from !== segStart) return; // sudah berhenti, atau segmen sudah pindah
      var shown = (committed + ' ' + text).trim();
      if (to - from >= SEGMENT) { committed = shown; segStart = to; } // kunci segmen ini
      if (shown && hooks.onText) hooks.onText(shown);
    }, function () { busy = false; });
  }

  function release() {
    clearInterval(detak);
    if (node) { node.onaudioprocess = null; node.disconnect(); }
    if (ctx) ctx.close();
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    node = ctx = stream = null;
  }

  function reset() { length = 0; segStart = 0; committed = ''; lastSent = 0; busy = false; }

  function pickMime() {
    return ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']
      .filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0];
  }

  function start(h) {
    hooks = h || {};
    reset();
    getWorker();
    if (!window.MediaRecorder) return Promise.reject(new Error('tanpa perekam'));
    // AGC & peredam bising dimatikan agar dinamika nada asli (fitur model emosi) tidak diratakan browser
    return navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: false, autoGainControl: false } })
      .then(function (s) {
        stream = s;
        var mime = pickMime();
        rec = new MediaRecorder(s, mime ? { mimeType: mime } : undefined);
        chunks = [];
        rec.ondataavailable = function (e) { if (e.data.size) chunks.push(e.data); };
        rec.start(250);
        mulaiPada = Date.now();
        detak = setInterval(function () {
          var d = (Date.now() - mulaiPada) / 1000;
          if (hooks.onTick) hooks.onTick(Math.floor(d));
          if (d >= MAX_SECONDS && hooks.onLimit) hooks.onLimit();
        }, 250);
        ctx = new (window.AudioContext || window.webkitAudioContext)();
        var ratio = ctx.sampleRate / RATE;
        // jalan pintas: ScriptProcessorNode usang tapi jalan di mana-mana; pindah ke AudioWorklet bila dihapus browser
        node = ctx.createScriptProcessor(4096, 1, 1);
        node.onaudioprocess = function (e) {
          append(downsample(e.inputBuffer.getChannelData(0), ratio));
          liveTick();
        };
        ctx.createMediaStreamSource(s).connect(node);
        node.connect(ctx.destination); // harus tersambung agar berjalan; keluarannya hening
        return ctx.resume();
      });
  }

  function stop() {
    var r = rec, potongan = chunks, seconds = (Date.now() - mulaiPada) / 1000;
    var blob = new Promise(function (resolve) {
      function jadi() { resolve(new Blob(potongan, { type: (r && r.mimeType) || 'audio/webm' })); }
      if (!r || r.state === 'inactive') return jadi();
      r.onstop = jadi;
      r.stop();
    });
    var audio = buf.slice(0, length);
    rec = null;
    blob.then(release, release); // lepaskan mikrofon sesudah potongan terakhir diterima
    reset();
    var text = Promise.resolve('');
    // model belum siap (masih diunduh) → jangan membuat orang menunggu: server yang menyalin
    if (ready && hasSpeech(audio)) {
      var batas = new Promise(function (resolve) { setTimeout(function () { resolve(''); }, TUNGGU_TEKS); });
      text = Promise.race([transcribe(audio), batas]).catch(function () { return ''; });
    }
    status('');
    return { seconds: seconds, audio: blob, text: text };
  }

  function cancel() {
    if (rec) { rec.ondataavailable = rec.onstop = null; if (rec.state !== 'inactive') rec.stop(); }
    rec = null;
    chunks = [];
    release();
    reset();
    status('');
  }

  // Unduh & panaskan model di latar agar mikrofon langsung siap nanti.
  function preload() { getWorker(); }

  window.KeluhLocalSTT = { start: start, stop: stop, cancel: cancel, preload: preload };
})();
