(function () {
  var isLocal = /^(localhost|127\.0\.0\.1)$/.test(location.hostname) && location.port === '3000';
  var BASE = isLocal ? location.protocol + '//' + location.hostname + ':8000' : '';

  var CONSENT_VERSION = "audio-21";
  var POIN_PERSETUJUAN = [
    'Ceritamu — yang kamu ucapkan maupun yang kamu ketik — dikirim ke Keluh supaya bisa didengar dan dibalas Nuvo.',
    'Untuk memahami ceritamu lalu menyiapkan balasan Nuvo dan kartu hasil, isinya diproses oleh layanan AI. Supaya cepat, ini bisa lewat layanan AI pihak ketiga (server di luar negeri); kalau itu tidak dipakai, semuanya diproses di server Keluh sendiri.',
    'Biar ucapanmu cepat berubah jadi tulisan, sepotong rekamannya dibantu layanan lain sebentar, lalu langsung dilepas — tidak disimpan.',
    'Suara balasan Nuvo juga dibacakan lewat layanan lain. Yang dikirim ke sana cuma tulisan balasannya, bukan ceritamu.',
    'Keluh tidak menyimpan rekaman atau ceritamu. Semuanya diproses sebentar lalu hilang, dan terhapus sendiri kalau kamu tinggalkan.',
    'Kalau di HP ini ada ceritamu dari 3 hari terakhir, ringkasan singkatnya ikut dikirim pas mulai ngobrol, biar Nuvo bisa nanya kabarmu. Bisa dimatikan di Pengaturan.',
    'Catatan hasil ceritamu disimpan di HP ini saja, dan bisa kamu hapus kapan pun.',
    'Keluh itu teman cerita, bukan layanan darurat atau pengganti psikolog. Sebaiknya jangan sebut nama lengkap atau alamat siapa pun.'
  ];

  var CONSENT_KEY = 'keluh.persetujuan.' + CONSENT_VERSION;
  var SESSION_KEY = 'keluh.persetujuan.sesi';
  var remember = false, sessionIds = [];

  function hasConsent() {
    try { return remember || localStorage.getItem(CONSENT_KEY) === 'setuju'; } catch (e) { return remember; }
  }
  function giveConsent() {
    remember = true;
    try { localStorage.setItem(CONSENT_KEY, 'setuju'); } catch (e) { /* cukup di memori */ }
  }
  function recordedSessions() {
    try {
      var a = JSON.parse(sessionStorage.getItem(SESSION_KEY) || '[]');
      return sessionIds.concat(Array.isArray(a) ? a : []).filter(function (x, i, s) { return typeof x === 'string' && s.indexOf(x) === i; });
    } catch (e) { return sessionIds; }
  }
  function recordSessions(ids) {
    sessionIds = ids;
    try { sessionStorage.setItem(SESSION_KEY, JSON.stringify(ids)); } catch (e) { /* cukup di memori */ }
  }

  function makeError(status, message) {
    var e = new Error(message);
    e.status = status;
    return e;
  }

  function errorText(status) {
    if (status === 429) return 'Terlalu sering mencoba. Tunggu sebentar, lalu coba lagi.';
    if (status === 413) return 'Rekamannya terlalu besar. Coba cerita lebih singkat, ya.';
    if (status >= 500) return 'Server Keluh sedang bermasalah atau ramai. Coba lagi sebentar lagi.';
    return 'Ada yang tidak beres. Coba lagi, ya.';
  }

  function httpGet(path, opts, timeoutSec) {
    var controller = window.AbortController ? new AbortController() : null;
    var waitTimer = controller && setTimeout(function () { controller.abort(); }, (timeoutSec || 30) * 1000);
    var init = Object.assign({ cache: 'no-store' }, opts || {});
    if (controller) init.signal = controller.signal;
    return fetch(BASE + path, init).then(function (res) {
      if (res.ok) return res;
      return res.json().catch(function () { return {}; }).then(function (b) {
        throw makeError(res.status, typeof b.detail === 'string' ? b.detail : errorText(res.status));
      });
    }, function () {
      throw makeError(0, 'Server Keluh tidak bisa dihubungi. Periksa koneksi internetmu, lalu coba lagi.');
    }).finally(function () { if (waitTimer) clearTimeout(waitTimer); });
  }
  function json(path, opts, limit) {
    return httpGet(path, opts, limit).then(function (r) { return r.json(); });
  }
  function postJson(path, content, limit) {
    return json(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(content) }, limit);
  }

  var NEED_CONSENT = 'Setujui dulu pengiriman ke server sebelum bercerita.';

  function newSession() {
    if (!hasConsent()) return Promise.reject(makeError(403, NEED_CONSENT));
    return json('/api/sessions', { method: 'POST' }).then(function (s) {
      var id = s.session_id;
      return postJson('/api/sessions/' + id + '/consent', { version: CONSENT_VERSION, agree: true }).then(function () {
        recordSessions(recordedSessions().concat(id));
        return id;
      });
    });
  }

  function analyze(id, audio) {
    if (!hasConsent()) return Promise.reject(makeError(403, NEED_CONSENT));
    var form = new FormData();
    var ext = audio.type.indexOf('mp4') >= 0 ? 'm4a' : audio.type.indexOf('ogg') >= 0 ? 'ogg' : 'webm';
    form.append('audio', audio, 'rekaman.' + ext);
    return json('/api/sessions/' + id + '/analyze', { method: 'POST', body: form }, 180);
  }

  function reply(id, audio) {
    if (!hasConsent()) return Promise.reject(makeError(403, NEED_CONSENT));
    var form = new FormData();
    form.append('audio', audio, audioName('potongan', audio));
    return json('/api/sessions/' + id + '/reply', { method: 'POST', body: form }, 40).then(function (r) {
      r.sessionId = id;
      return r;
    });
  }

  function early(id, audio, reply) {
    if (!hasConsent()) return Promise.reject(makeError(403, NEED_CONSENT));
    var form = new FormData();
    form.append('audio', audio, audioName('potongan', audio));
    return json('/api/sessions/' + id + '/reply/early' + (reply ? '?reply=true' : ''), { method: 'POST', body: form }, 20);
  }

  function commit(id, draft) {
    if (!hasConsent()) return Promise.reject(makeError(403, NEED_CONSENT));
    return json('/api/sessions/' + id + '/reply/commit?draft=' + draft, { method: 'POST' }, 40).then(function (r) {
      r.sessionId = id;
      return r;
    });
  }

  function replyVoice(id, abortSignal) {
    if (!hasConsent()) return Promise.reject(makeError(403, NEED_CONSENT));
    return fetch(BASE + '/api/sessions/' + id + '/reply/voice', { cache: 'no-store', signal: abortSignal }).then(function (res) {
      if (!res.ok || !res.body) throw makeError(res.status, errorText(res.status));
      return res;
    });
  }

  function audioName(baseName, audio) {
    return baseName + '.' + (audio.type.indexOf('mp4') >= 0 ? 'm4a' : audio.type.indexOf('ogg') >= 0 ? 'ogg' : 'webm');
  }

  function finish(id, clip) {
    if (!hasConsent()) return Promise.reject(makeError(403, NEED_CONSENT));
    var form = new FormData();
    if (clip) form.append('audio', clip, audioName('potongan', clip));
    return json('/api/sessions/' + id + '/finish', { method: 'POST', body: clip ? form : undefined }, 180);
  }

  function endSession(id) {
    recordSessions(recordedSessions().filter(function (x) { return x !== id; }));
    return json('/api/sessions/' + id, { method: 'DELETE', keepalive: true });
  }

  function endAllSessions() {
    return Promise.all(recordedSessions().map(function (id) {
      return endSession(id).then(function () { return true; }, function () { return false; });
    })).then(function (result) { return result.every(Boolean); });
  }

  function revokeConsent() {
    remember = false;
    try { localStorage.removeItem(CONSENT_KEY); } catch (e) { /* tidak ada yang tersimpan */ }
    return endAllSessions();
  }

  window.KeluhAPI = {
    POIN_PERSETUJUAN: POIN_PERSETUJUAN,
    hasConsent: hasConsent,
    giveConsent: giveConsent,
    revokeConsent: revokeConsent,
    newSession: newSession,
    analyze: analyze,
    reply: reply,
    replyVoice: replyVoice,
    early: early,
    commit: commit,
    finish: finish,
    remember: function (id, text, when) { return postJson('/api/sessions/' + id + '/remember', { text: text.slice(0, 240), when: when }); },
    writeText: function (id, text, wasInvited) {
      return postJson('/api/sessions/' + id + '/text', { text: text.slice(0, 4000), invited: !!wasInvited });
    },
    reframe: function (id) { return json('/api/sessions/' + id + '/reframe', { method: 'POST' }, 200); },
    voice: function (id) { return json('/api/sessions/' + id + '/voice', null, 15); },
    voiceAudio: function (id) { return httpGet('/api/sessions/' + id + '/voice/audio', null, 30).then(function (r) { return r.blob(); }); },
    endSession: endSession,
    endAllSessions: endAllSessions
  };
})();
