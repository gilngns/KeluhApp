// Sambungan ruang curhat ke API Keluh, termasuk persetujuan sebelum apa pun dikirim ke server.
// API: window.KeluhAPI
(function () {
  // Produksi: satu domain dengan API (Nginx). Dev (dev.ps1): frontend :3000, backend :8000.
  var lokal = /^(localhost|127\.0\.0\.1)$/.test(location.hostname) && location.port === '3000';
  var BASE = lokal ? location.protocol + '//' + location.hostname + ':8000' : '';

  // Samakan dengan CONSENT_VERSION di backend/app/consent.py (diperiksa tests/test_consent.py). Naikkan bila teks berubah.
  var CONSENT_VERSION = "audio-10";
  var POIN_PERSETUJUAN = [
    'Rekaman suaramu (paling lama 1 menit) dikirim ke server Keluh untuk diubah jadi teks dan dibaca ketegangan nadanya. Selagi kamu bicara, potongan sesudah tiap jeda juga dikirim ke server Keluh agar Nuvo bisa langsung menyahut. Salinan teksnya tampil di obrolanmu.',
    'Tulisan yang kamu ketik juga dikirim ke server Keluh. Semua teks diolah model AI di server Keluh sendiri, bukan layanan AI pihak ketiga.',
    'Pesan balasan untukmu dibacakan lewat ElevenLabs. Yang dikirim hanya teks pesan balasan itu, termasuk ringkasan singkat ceritamu, bukan rekaman atau transkrip lengkapmu.',
    'Aplikasi Keluh tidak menyimpan rekamanmu: diproses di memori server, lalu dilepas.',
    'Teks dan hasilnya ada di memori server sampai kamu menghapusnya atau membatalkan persetujuan. Kalau ditinggal, terhapus otomatis sesudah 30 menit tanpa aktivitas.',
    'Riwayat obrolan (ceritamu dan balasannya) tersimpan di perangkat ini, bisa dihapus kapan saja.',
    'Keluh bukan layanan darurat atau pengganti psikolog. Sebaiknya jangan sebut nama lengkap atau alamat siapa pun.'
  ];

  // Persetujuan berlaku selama tab terbuka (sessionStorage): perangkat bisa dipakai bergantian.
  var KUNCI = 'keluh.persetujuan.' + CONSENT_VERSION;
  var SESI = 'keluh.persetujuan.sesi';
  var ingat = false, daftar = [];

  function setuju() {
    try { return ingat || sessionStorage.getItem(KUNCI) === 'setuju'; } catch (e) { return ingat; }
  }
  function beriPersetujuan() {
    ingat = true;
    try { sessionStorage.setItem(KUNCI, 'setuju'); } catch (e) { /* cukup di memori */ }
  }
  function sesiTercatat() {
    try {
      var a = JSON.parse(sessionStorage.getItem(SESI) || '[]');
      return daftar.concat(Array.isArray(a) ? a : []).filter(function (x, i, s) { return typeof x === 'string' && s.indexOf(x) === i; });
    } catch (e) { return daftar; }
  }
  function catatSesi(ids) {
    daftar = ids;
    try { sessionStorage.setItem(SESI, JSON.stringify(ids)); } catch (e) { /* cukup di memori */ }
  }

  function galat(status, pesan) {
    var e = new Error(pesan);
    e.status = status;
    return e;
  }

  function pesanGalat(status) {
    if (status === 429) return 'Terlalu sering mencoba. Tunggu sebentar, lalu coba lagi.';
    if (status === 413) return 'Rekamannya terlalu besar. Coba cerita lebih singkat, ya.';
    if (status >= 500) return 'Server Keluh sedang bermasalah atau ramai. Coba lagi sebentar lagi.';
    return 'Ada yang tidak beres. Coba lagi, ya.';
  }

  function minta(path, opsi, batasDetik) {
    var pengendali = window.AbortController ? new AbortController() : null;
    var waktu = pengendali && setTimeout(function () { pengendali.abort(); }, (batasDetik || 30) * 1000);
    var init = Object.assign({ cache: 'no-store' }, opsi || {});
    if (pengendali) init.signal = pengendali.signal;
    return fetch(BASE + path, init).then(function (res) {
      if (res.ok) return res;
      return res.json().catch(function () { return {}; }).then(function (b) {
        throw galat(res.status, typeof b.detail === 'string' ? b.detail : pesanGalat(res.status));
      });
    }, function () {
      throw galat(0, 'Server Keluh tidak bisa dihubungi. Periksa koneksi internetmu, lalu coba lagi.');
    }).finally(function () { if (waktu) clearTimeout(waktu); });
  }
  function json(path, opsi, batas) {
    return minta(path, opsi, batas).then(function (r) { return r.json(); });
  }
  function kirimJson(path, isi, batas) {
    return json(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(isi) }, batas);
  }

  var BELUM = 'Setujui dulu pengiriman ke server sebelum bercerita.';

  // Sesi baru yang sudah menyatakan setuju. Tanpa persetujuan di tab ini, tidak ada yang dikirim.
  function sesiBaru() {
    if (!setuju()) return Promise.reject(galat(403, BELUM));
    return json('/api/sessions', { method: 'POST' }).then(function (s) {
      var id = s.session_id;
      return kirimJson('/api/sessions/' + id + '/consent', { version: CONSENT_VERSION, agree: true }).then(function () {
        catatSesi(sesiTercatat().concat(id));
        return id;
      });
    });
  }

  function analisis(id, audio) {
    if (!setuju()) return Promise.reject(galat(403, BELUM)); // dibatalkan selagi menunggu
    var form = new FormData();
    var ext = audio.type.indexOf('mp4') >= 0 ? 'm4a' : audio.type.indexOf('ogg') >= 0 ? 'ogg' : 'webm';
    form.append('audio', audio, 'rekaman.' + ext);
    return json('/api/sessions/' + id + '/analyze', { method: 'POST', body: form }, 180);
  }

  function sahut(id, audio) {
    if (!setuju()) return Promise.reject(galat(403, BELUM));
    var form = new FormData();
    form.append('audio', audio, 'potongan.' + (audio.type.indexOf('mp4') >= 0 ? 'm4a' : audio.type.indexOf('ogg') >= 0 ? 'ogg' : 'webm'));
    return json('/api/sessions/' + id + '/sahut', { method: 'POST', body: form }, 12);
  }

  function akhiri(id) {
    catatSesi(sesiTercatat().filter(function (x) { return x !== id; }));
    return json('/api/sessions/' + id, { method: 'DELETE', keepalive: true });
  }

  function akhiriSemua() {
    return Promise.all(sesiTercatat().map(function (id) {
      return akhiri(id).then(function () { return true; }, function () { return false; });
    })).then(function (hasil) { return hasil.every(Boolean); });
  }

  function batalkanPersetujuan() {
    ingat = false;
    try { sessionStorage.removeItem(KUNCI); } catch (e) { /* tidak ada yang tersimpan */ }
    return akhiriSemua();
  }

  window.KeluhAPI = {
    POIN_PERSETUJUAN: POIN_PERSETUJUAN,
    setuju: setuju,
    beriPersetujuan: beriPersetujuan,
    batalkanPersetujuan: batalkanPersetujuan,
    sesiBaru: sesiBaru,
    analisis: analisis,
    sahut: sahut,
    tulis: function (id, teks) { return kirimJson('/api/sessions/' + id + '/text', { text: teks.slice(0, 4000) }); },
    reframe: function (id) { return json('/api/sessions/' + id + '/reframe', { method: 'POST' }, 200); },
    suara: function (id) { return json('/api/sessions/' + id + '/voice', null, 15); },
    audioSuara: function (id) { return minta('/api/sessions/' + id + '/voice/audio', null, 30).then(function (r) { return r.blob(); }); },
    akhiri: akhiri,
    akhiriSemua: akhiriSemua
  };
})();
