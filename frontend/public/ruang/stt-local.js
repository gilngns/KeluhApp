(function () {
  var MAX_SECONDS = 60;
  var JEDA_PENDEK = 650;
  var JEDA_GILIRAN = 1000;
  var JEDA_DRAF = 350;
  var SELANG_CICIL = 1500;
  var PENDEK = 1500;
  var BICARA_MIN = 160;
  var BATAS_PUTAR = 20000;

  var sesi = null;

  function pickMime() {
    return ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']
      .filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0];
  }

  function pengukur(o) {
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    o.konteks = new AC();
    if (o.konteks.state === 'suspended') o.konteks.resume().catch(function () {});
    var a = o.konteks.createAnalyser();
    a.fftSize = 4096;
    o.konteks.createMediaStreamSource(o.stream).connect(a);
    var data = new Float32Array(a.fftSize);
    return function () {
      a.getFloatTimeDomainData(data);
      for (var i = 0, j = 0; i < data.length; i++) j += data[i] * data[i];
      return Math.sqrt(j / data.length);
    };
  }

  function pendeteksi() {
    var riwayat = [], umur = 0, puncak = 0, runtun = 0, hening = 0, bicara = 0;
    function lantai() {
      var min = Infinity;
      for (var i = 2; i < riwayat.length; i++) min = Math.min(min, (riwayat[i] + riwayat[i - 1] + riwayat[i - 2]) / 3);
      return min === Infinity ? null : min;
    }
    return {
      dengar: function (keras, dt) {
        umur += dt;
        if (keras > 0.00001 || umur > 1000) { riwayat.push(keras); if (riwayat.length > 75) riwayat.shift(); }
        var l = lantai();
        var suara = l !== null && keras > Math.max(0.006, Math.min(l, 0.025) * 1.9, puncak * 0.12);
        puncak *= 0.99;
        runtun = suara ? runtun + 1 : 0;
        if (runtun >= 2) {
          bicara += runtun === 2 ? dt * 2 : dt;
          hening = 0;
          puncak = Math.max(puncak, Math.min(keras, 0.2));
        } else if (!suara) hening += dt;
        return { bicara: bicara, hening: hening };
      },
      bicara: function () { return bicara; },
      baru: function () { puncak = runtun = hening = bicara = 0; }
    };
  }

  function rekamGiliran(o) {
    var isi = [], r = new MediaRecorder(o.stream, o.mime ? { mimeType: o.mime } : undefined);
    r.ondataavailable = function (e) { if (e.data.size) isi.push(e.data); };
    r.start(100);
    o.draf = null;
    o.cicil = { sibuk: false, kapan: Date.now(), bicara: 0 };
    o.giliran = {
      mulai: Date.now(),
      sejauhIni: function () { return new Blob(isi, { type: r.mimeType || 'audio/webm' }); },
      ambil: function () {
        return new Promise(function (ok) {
          function jadi() { ok(new Blob(isi, { type: r.mimeType || 'audio/webm' })); }
          if (r.state === 'inactive') return jadi();
          r.onstop = jadi;
          r.stop();
        });
      },
      buang: function () { r.ondataavailable = r.onstop = null; if (r.state !== 'inactive') r.stop(); }
    };
  }

  function lepas(o) {
    clearInterval(o.detak);
    o.stream.getTracks().forEach(function (t) { t.stop(); });
    if (o.konteks) o.konteks.close().catch(function () {});
  }

  function keadaan(o, k) {
    o.keadaan = k;
    if (o.hooks.onKeadaan) o.hooks.onKeadaan(k);
  }

  function dengarkanLagi(o) {
    if (sesi !== o || o.keadaan === 'dengar') return;
    o.deteksi.baru();
    rekamGiliran(o);
    keadaan(o, 'dengar');
  }

  function simak(o, janji) {
    var g = o.giliran;
    janji.then(function (h) {
      if (sesi !== o || o.giliran !== g || o.keadaan !== 'dengar' || !h || !h.draf || h.diam * 1000 < JEDA_GILIRAN) return;
      o.draf = { bicara: o.deteksi.bicara(), janji: janji };
      kirimGiliran(o);
    }, function () {});
  }

  function cicil(o, d, kini) {
    if (!o.hooks.onCicil || !d || d.bicara < BICARA_MIN) return;
    if (d.hening >= JEDA_DRAF) {
      if (!o.draf || o.draf.bicara !== d.bicara) {
        o.draf = { bicara: d.bicara, janji: o.hooks.onCicil(o.giliran.sejauhIni(), true) };
        simak(o, o.draf.janji);
      }
    } else if (!o.cicil.sibuk && kini - o.cicil.kapan >= SELANG_CICIL && d.bicara - o.cicil.bicara >= 300) {
      var c = o.cicil;
      c.sibuk = true;
      c.kapan = kini;
      c.bicara = d.bicara;
      var usai = function () { c.sibuk = false; };
      var janji = o.hooks.onCicil(o.giliran.sejauhIni(), false);
      janji.then(usai, usai);
      simak(o, janji);
    }
  }

  function kirimGiliran(o) {
    if (sesi !== o || o.keadaan !== 'dengar') return;
    keadaan(o, 'pikir');
    var kembali = function () { setTimeout(function () { dengarkanLagi(o); }, 300); };
    var draf = o.draf && o.deteksi && o.draf.bicara === o.deteksi.bicara() ? o.draf.janji : null;
    o.giliran.ambil().then(function (blob) { return o.hooks.onGiliran(blob, draf); }).then(function (balasan) {
      if (sesi !== o) return;
      if (!balasan) return kembali();
      keadaan(o, 'bicara');
      var jaga = new Promise(function (ok) { setTimeout(ok, BATAS_PUTAR); });
      return Promise.race([balasan.putar(), jaga]).then(kembali, kembali);
    }).catch(kembali);
  }

  function start(hooks) {
    if (!window.MediaRecorder) return Promise.reject(new Error('tanpa perekam'));
    return navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: false, autoGainControl: false } })
      .then(function (s) {
        var o = sesi = { stream: s, mime: pickMime(), hooks: hooks || {}, deteksi: pendeteksi(), keadaan: '' };
        var keras = o.keras = pengukur(o), terakhir = Date.now();
        dengarkanLagi(o);
        o.detak = setInterval(function () {
          var kini = Date.now(), dt = Math.min(kini - terakhir, 500);
          terakhir = kini;
          if (sesi !== o || o.keadaan !== 'dengar') return;
          var d = keras ? o.deteksi.dengar(keras(), dt) : null;
          var penuh = kini - o.giliran.mulai >= (keras ? MAX_SECONDS : 12) * 1000;
          var jeda = d && d.bicara < PENDEK ? JEDA_PENDEK : JEDA_GILIRAN;
          if (d && d.bicara >= BICARA_MIN && (d.hening >= jeda || penuh)) kirimGiliran(o);
          else if (penuh && d) { o.giliran.buang(); o.deteksi.baru(); rekamGiliran(o); }
          else if (penuh) kirimGiliran(o);
          else cicil(o, d, kini);
        }, 80);
      });
  }

  function stop() {
    var o = sesi;
    sesi = null;
    if (!o) return Promise.resolve(null);
    clearInterval(o.detak);
    var adaUcapan = o.keadaan === 'dengar' && (!o.keras || o.deteksi.bicara() >= BICARA_MIN);
    if (!adaUcapan) {
      if (o.keadaan === 'dengar') o.giliran.buang();
      lepas(o);
      return Promise.resolve(null);
    }
    return o.giliran.ambil().then(function (blob) { lepas(o); return blob; });
  }

  function cancel() {
    var o = sesi;
    sesi = null;
    if (!o) return;
    if (o.giliran) o.giliran.buang();
    lepas(o);
  }

  window.KeluhLocalSTT = { start: start, stop: stop, cancel: cancel };
})();
