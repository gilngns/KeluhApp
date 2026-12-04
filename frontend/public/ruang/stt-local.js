// Perekam ruang curhat. Tidak ada pengenal suara di browser: rekaman dikirim ke server Keluh, yang menyalinnya
// jadi teks. Lihat docs/TEKNIS.md, "Transkripsi".
// Sahutan: jeda bicara dideteksi dari keras-pelannya suara. Tiap jeda, potongan ucapan sesudah jeda sebelumnya
// diserahkan untuk disahut; balasan boleh minta ditunda (delay) sampai diamnya cukup lama. Rekaman tidak pernah dikirim sendiri: pengguna yang menekan Selesai.
// API: KeluhLocalSTT.start({ onTick, onLimit, onSahut(potongan: Blob) -> Promise<{ putar() -> Promise } | null>,
//      }) -> Promise (ditolak bila mikrofon tidak bisa)
//      KeluhLocalSTT.stop() -> { seconds, audio: Promise<Blob> }
//      KeluhLocalSTT.cancel()
(function () {
  var MAX_SECONDS = 60;
  // ms
  var JEDA_SAHUT = 700;           // diam sesudah bicara: waktunya disahut
  var BICARA_MIN = 200;           // "hai" pun harus terdengar
  var SAHUT_MAKS = 25;            // batas per rekaman
  var BATAS_TUNGGU = 12000;       // sahutan yang tidak datang dilupakan

  var stream = null, rec = null, chunks = [], mulaiPada = 0, dijeda = 0, jedaSejak = 0, detak = null, konteks = null;

  function release() {
    clearInterval(detak);
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    stream = null;
    if (konteks) konteks.close().catch(function () {});
    konteks = null;
  }

  function pickMime() {
    return ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']
      .filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0];
  }

  // lama rekaman tanpa waktu dijeda
  function lamanya() {
    return (Date.now() - mulaiPada - dijeda - (jedaSejak ? Date.now() - jedaSejak : 0)) / 1000;
  }

  // -> fungsi pengukur keras suara (RMS), atau null bila browser tidak mendukung (tombol kirim tetap bisa dipakai)
  function pengukur(s) {
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    konteks = new AC();
    if (konteks.state === 'suspended') konteks.resume().catch(function () {});
    var a = konteks.createAnalyser();
    a.fftSize = 4096; // ±85 ms per ukuran, agar kata pendek tidak lolos di antara dua ukuran
    konteks.createMediaStreamSource(s).connect(a);
    var data = new Float32Array(a.fftSize);
    return function () {
      a.getFloatTimeDomainData(data);
      for (var i = 0, j = 0; i < data.length; i++) j += data[i] * data[i];
      return Math.sqrt(j / data.length);
    };
  }

  // Giliran bicara. dengar(keras, dt, menunggu) dipanggil berkala; -> 'sahut' | null
  function giliran() {
    var lantai = null, runtun = 0, hening = 0, baru = 0, jumlah = 0;
    function dengar(keras, dt, menunggu) {
      if (lantai === null) lantai = Math.min(keras, 0.004);
      var suara = keras > Math.max(0.006, lantai * 2.8); // AGC mati: suara di mikrofon laptop bisa pelan
      // lantai bising: cepat turun, lambat naik (hampir tidak naik selagi orang bicara)
      lantai = Math.min(0.015, keras < lantai ? lantai * 0.7 + keras * 0.3 : lantai + (keras - lantai) * (suara ? 0.0005 : 0.02));
      runtun = suara ? runtun + 1 : 0;
      if (runtun >= 2) { // satu ketukan sesaat bukan bicara
        var tambah = runtun === 2 ? dt * 2 : dt;
        baru += tambah;
        hening = 0;
      } else if (!suara) hening += dt;
      if (menunggu || jumlah >= SAHUT_MAKS || baru < BICARA_MIN || hening < JEDA_SAHUT) return null;
      jumlah++;
      baru = 0;
      return 'sahut';
    }
    return {
      dengar: dengar,
      bicaraLagi: function () { return baru >= 500; },
      lanjut: function () { hening = 0; runtun = 0; } // sesudah sahutan diputar: diam dihitung dari awal lagi
    };
  }

  function start(hooks) {
    var h = hooks || {};
    if (!window.MediaRecorder) return Promise.reject(new Error('tanpa perekam'));
    // AGC & peredam bising dimatikan agar dinamika nada asli (fitur model emosi) tidak diratakan browser;
    // peredam bising juga terukur memperburuk salinan teks (diuji 4 Des dengan peredam di server).
    return navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: false, autoGainControl: false } })
      .then(function (s) {
        stream = s;
        var mime = pickMime();
        var ini = rec = new MediaRecorder(s, mime ? { mimeType: mime } : undefined);
        chunks = [];
        rec.ondataavailable = function (e) { if (e.data.size) chunks.push(e.data); };
        rec.start(250);
        mulaiPada = Date.now();
        dijeda = jedaSejak = 0;
        var keras = pengukur(s), obrolan = giliran(), terakhir = Date.now();
        var menunggu = 0, nomor = 0, menyahut = false, potongan = null;

        // perekam kedua untuk potongan sejak jeda sebelumnya (potongan WebM dari perekam utama tidak berdiri sendiri)
        function potonganBaru() {
          var isi = [], r = new MediaRecorder(s, mime ? { mimeType: mime } : undefined);
          r.ondataavailable = function (e) { if (e.data.size) isi.push(e.data); };
          r.start();
          return {
            rekam: r,
            ambil: function () {
              return new Promise(function (ok) {
                r.onstop = function () { ok(new Blob(isi, { type: r.mimeType || 'audio/webm' })); };
                r.stop();
              });
            }
          };
        }
        if (keras && h.onSahut) potongan = potonganBaru();

        // Nuvo menyahut: kedua perekam dijeda agar suaranya sendiri tidak ikut terekam.
        function putar(balasan) {
          menyahut = true;
          rec.pause();
          potongan.rekam.pause();
          jedaSejak = Date.now();
          var sudah = false;
          function kembali() {
            if (sudah) return;
            sudah = true;
            setTimeout(function () { // beri jeda sebentar agar gema habis
              if (rec !== ini) return; // sudah dikirim atau dibatalkan
              dijeda += Date.now() - jedaSejak;
              jedaSejak = 0;
              rec.resume();
              potongan.rekam.resume();
              obrolan.lanjut();
              menyahut = false;
            }, 200);
          }
          Promise.resolve(balasan.putar()).then(kembali, kembali);
          setTimeout(kembali, 10000); // jaga-jaga bila pemutar tidak pernah selesai
        }

        function sahut() {
          var ini_ = ++nomor, lama = potongan;
          menunggu = Date.now();
          potongan = potonganBaru();
          lama.ambil().then(h.onSahut).then(function (balasan) {
            function jawab() {
              if (rec !== ini || ini_ !== nomor || !menunggu) return; // pengguna sudah bicara lagi: jangan dipotong
              menunggu = 0;
              if (balasan) putar(balasan); else obrolan.lanjut();
            }
            // delay = diam yang diminta sejak bicara terakhir; JEDA_SAHUT sudah berlalu saat potongan dikirim
            var sisa = balasan && balasan.delay ? balasan.delay - JEDA_SAHUT - (Date.now() - menunggu) : 0;
            if (sisa > 0) setTimeout(jawab, sisa); else jawab();
          }, function () { if (ini_ === nomor) menunggu = 0; });
        }

        detak = setInterval(function () {
          var kini = Date.now(), dt = Math.min(kini - terakhir, 500);
          terakhir = kini;
          if (menyahut || rec !== ini) return;
          var d = lamanya();
          if (h.onTick) h.onTick(Math.floor(d));
          if (d >= MAX_SECONDS) { if (h.onLimit) h.onLimit(); return; }
          if (!keras || !potongan) return;
          if (menunggu && (obrolan.bicaraLagi() || kini - menunggu > BATAS_TUNGGU)) { menunggu = 0; obrolan.lanjut(); }
          if (obrolan.dengar(keras(), dt, !!menunggu) === 'sahut') sahut();
        }, 80);
      });
  }

  function stop() {
    var r = rec, potongan = chunks, seconds = lamanya();
    var blob = new Promise(function (resolve) {
      function jadi() { resolve(new Blob(potongan, { type: (r && r.mimeType) || 'audio/webm' })); }
      if (!r || r.state === 'inactive') return jadi();
      r.onstop = jadi;
      r.stop();
    });
    rec = null;
    clearInterval(detak);
    blob.then(release, release); // lepaskan mikrofon sesudah potongan terakhir diterima
    return { seconds: seconds, audio: blob };
  }

  function cancel() {
    if (rec) { rec.ondataavailable = rec.onstop = null; if (rec.state !== 'inactive') rec.stop(); }
    rec = null;
    chunks = [];
    release();
  }

  window.KeluhLocalSTT = { start: start, stop: stop, cancel: cancel };
})();
