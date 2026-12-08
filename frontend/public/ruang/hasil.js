// Kartu hasil di ruang curhat: perasaan yang terdengar, sudut pandang lain, dukungan krisis, dan "Pesan untukmu".
// Semua teks dari pengguna/AI dipasang lewat textContent (tidak pernah innerHTML).
// API: window.KeluhHasil
(function () {
  var MOMEN = 'keluh-app.momen.v1'; // waktu, skor, durasi, label perasaan & topik: statistik di perangkat ini
  var TEKS = 'font-body text-body-md text-light-on-surface dark:text-dark-on-surface';
  var LEMAH = 'font-label text-label-sm font-normal text-light-on-surface-variant dark:text-dark-on-surface-variant';
  var TOMBOL = 'self-start rounded-full px-gutter-md py-gutter-sm font-label text-label-lg bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary';
  var TAUTAN = 'self-start inline-flex items-center gap-gutter-xs font-label text-label-sm text-light-secondary dark:text-dark-secondary hover:opacity-80';
  // Teks kartu hasil: besar, renggang, rata kiri, baris pendek (WCAG 1.4.8) agar enak dibaca saat pikiran penuh
  var BACA = 'font-body text-[17px] leading-[1.7] max-w-[62ch] text-pretty text-light-on-surface dark:text-dark-on-surface';
  var JUDUL = 'font-label text-label-lg text-light-on-surface-variant dark:text-dark-on-surface-variant';

  var KOTAK_LANGKAH = 'rounded-lg bg-light-surface-container-low dark:bg-dark-surface-container-low px-gutter-md py-gutter-md';

  var DUKUNGAN = {
    title: 'Kamu tidak harus menghadapinya sendirian',
    message: 'Sepertinya kamu sedang menanggung sesuatu yang sangat berat. Keluh hanyalah alat refleksi, bukan pengganti bantuan profesional. Bicara dengan konselor bisa membantu, dan layanannya gratis.',
    contacts: [
      { name: 'Healing119 (Kemenkes), 24 jam', value: '119 ext 8', href: 'tel:119' },
      { name: 'Healing119, chat & telepon online', value: 'healing119.id', href: 'https://www.healing119.id/' },
      { name: 'Keadaan darurat', value: '112', href: 'tel:112' }
    ]
  };

  var aktif = []; // fungsi penghenti (timer, audio, polling) milik kartu yang sedang tampil

  function el(tag, cls, teks) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (teks) e.textContent = teks;
    return e;
  }
  function tombol(cls, teks, klik) {
    var b = el('button', cls, teks);
    b.type = 'button';
    b.addEventListener('click', klik);
    return b;
  }

  // ---- animasi menunggu: Nuvo yang bergerak, tanpa tulisan. Keterangannya hanya untuk pembaca layar ----
  // Tanda menunggu: animasi Nuvo memuat (satu webp beranimasi; versi diam bila pengguna memilih kurangi gerakan).
  // `gambar` tetap diterima supaya pemanggil lama tidak berubah, tapi tampilannya selalu animasi yang sama.
  function nuvoTunggu(gambar, label, kecil) {
    var k = el('span', 'nuvo-tunggu' + (kecil ? ' nuvo-kecil' : ''));
    k.setAttribute('role', 'status');
    var pic = el('picture');
    var diam = el('source');
    diam.media = '(prefers-reduced-motion: reduce)';
    diam.srcset = '/media/nuvo-loading-diam.webp';
    var img = el('img');
    img.alt = '';
    img.width = img.height = 112;
    // HP lemah: versi diam (±3 KB) alih-alih webp beranimasi (±360 KB) yang berat diurai
    img.src = document.documentElement.classList.contains('hemat') ? '/media/nuvo-loading-diam.webp' : '/media/nuvo-loading.webp';
    pic.appendChild(diam);
    pic.appendChild(img);
    var suara = el('span', 'sr-only');
    k.appendChild(pic);
    k.appendChild(suara);
    k.pose = function (g, l) {
      suara.textContent = l;
      return k;
    };
    return k.pose(gambar, label);
  }

  // ---- catatan ringan di perangkat ----
  function momen() {
    try {
      var a = JSON.parse(localStorage.getItem(MOMEN) || '[]');
      return Array.isArray(a) ? a.filter(function (m) { return m && typeof m.t === 'number' && typeof m.final === 'number'; }) : [];
    } catch (e) { return []; }
  }
  function simpanMomen(a) {
    try { localStorage.setItem(MOMEN, JSON.stringify(a.slice(-200))); } catch (e) { /* mode privat: catatan memang opsional */ }
  }
  function catatMomen(t, final, durasi, perasaan, topik) {
    var m = { t: t, final: Math.round(final) };
    if (durasi) m.d = Math.round(durasi);
    if (perasaan && perasaan.length) m.p = perasaan.slice(0, 2);
    if (topik && topik.length) m.k = topik.slice(0, 2);
    simpanMomen(momen().concat(m));
  }
  // seberapa membantu sesi ini menurut pengguna (0..2): dicatat di catatan cerita yang waktunya sama
  function nilaiMomen(t, r) {
    var a = momen();
    for (var i = a.length - 1; i >= 0; i--) {
      if (a[i].t === t) { a[i].r = r; simpanMomen(a); return; }
    }
  }

  // ---- "Baterai mental": pola topik x perasaan dari catatan di perangkat ini ----
  // Model hanya memberi label per cerita; pola dihitung di sini dengan aturan tetap, jadi tidak bisa mengarang.
  // Syarat: topik yang sama muncul >= 3 kali dalam 14 hari, dan satu perasaan ikut di >= 60% cerita itu.
  var POLA_HARI = 14, POLA_MIN = 3;
  var PENGISI = ['lega', 'senang', 'bangga'];
  function pola() {
    var batas = Date.now() - POLA_HARI * 864e5, per = {};
    momen().forEach(function (m) {
      if (m.t < batas || !Array.isArray(m.k)) return;
      m.k.forEach(function (k) {
        if (typeof k !== 'string') return;
        var x = per[k] || (per[k] = { n: 0, p: {} });
        x.n++;
        (Array.isArray(m.p) ? m.p : []).forEach(function (p) { x.p[p] = (x.p[p] || 0) + 1; });
      });
    });
    var hasil = [];
    Object.keys(per).forEach(function (k) {
      var x = per[k], terbaik = null;
      if (x.n < POLA_MIN) return;
      Object.keys(x.p).forEach(function (p) {
        var c = x.p[p];
        if (c >= 2 && c * 5 >= x.n * 3 && (!terbaik || c > terbaik.kali)) terbaik = { topik: k, perasaan: p, kali: c, dari: x.n };
      });
      if (terbaik) { terbaik.pengisi = PENGISI.indexOf(terbaik.perasaan) >= 0; hasil.push(terbaik); }
    });
    return hasil.sort(function (a, b) { return b.kali - a.kali || b.kali / b.dari - a.kali / a.dari; });
  }
  function kalimatPola(x) {
    var dasar = x.kali + ' dari ' + x.dari + ' kali kamu cerita soal ' + x.topik + ', kamu ngerasa ' + x.perasaan + '.';
    return x.pengisi ? dasar + ' Kayaknya itu salah satu pengisi energimu.'
      : 'Kamu sadar nggak, ' + dasar + ' Mungkin energimu sering kesedot di situ?';
  }
  function hapusMomen() {
    try { localStorage.removeItem(MOMEN); } catch (e) { /* tidak ada */ }
  }

  // ---- kecepatan bicara pilihan pengguna (Slow / Normal / Fast), diterapkan di browser ----
  var PETA_LAJU = { slow: 0.85, normal: 1.0, fast: 1.18 };
  function lajuSuara() {
    try { return PETA_LAJU[localStorage.getItem('keluh-app.suara-laju')] || 1.0; } catch (e) { return 1.0; }
  }

  // ---- pembaca suara perangkat. Hanya suara lokal: suara "online" mengirim teks ke Google/Microsoft ----
  function suaraLokal() {
    if (!window.speechSynthesis) return null;
    var v = window.speechSynthesis.getVoices().filter(function (x) { return x.localService && x.lang.toLowerCase().replace('_', '-').indexOf('id') === 0; });
    var pilihan = null;
    try { pilihan = localStorage.getItem('keluh-app.suara'); } catch (e) { /* abaikan */ }
    return v.filter(function (x) { return x.voiceURI === pilihan; })[0]
      || v.filter(function (x) { return /damayanti|gadis|female|wanita|perempuan/i.test(x.name); })[0] || v[0] || null;
  }
  // ---- dukungan profesional ----
  function kartuDukungan(dukungan) {
    var s = dukungan || DUKUNGAN;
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

  // ---- sapaan selagi diproses: rekaman tetap (dibuat sekali dengan ElevenLabs) ----
  // Satu sapaan langsung (dua variasi bergantian); bila balasan belum juga siap, satu lagi sesudah jeda.
  var JEDA_SAPAAN = 7000; // ms sesudah sapaan pertama selesai
  var sapaan = null, utama = null, giliran = 0, jeda = null;
  function putarSapaan(nama) {
    sapaan = new Audio('/suara/' + nama + '.mp3');
    sapaan.playbackRate = lajuSuara();
    sapaan.play().catch(function () {}); // browser menahan suara: cukup animasi Nuvo
    return sapaan;
  }
  // balasan sudah datang (atau tidak akan datang): jangan mulai sapaan susulan
  function cukup() {
    clearTimeout(jeda);
    if (sapaan) sapaan.onended = null;
  }
  function diam() {
    cukup();
    if (sapaan) sapaan.pause();
    sapaan = null;
  }
  function sapa() {
    diam();
    if (utama) utama.pause(); // pesan sebelumnya tidak menimpa sapaan
    putarSapaan('dengar-' + (giliran++ % 2 + 1)).onended = function () {
      jeda = setTimeout(function () { putarSapaan('tunggu'); }, JEDA_SAPAAN);
    };
    aktif.push(diam);
  }
  // jalankan sesudah sapaan yang sedang berbunyi selesai (atau langsung)
  function sesudahSapaan(f) {
    cukup();
    if (!sapaan || sapaan.paused || sapaan.ended) return f();
    sapaan.addEventListener('ended', f, { once: true });
  }

  // ---- sahutan kilat selagi pengguna bercerita (mode ngobrol): dari server, atau rekaman baku bila gagal ----
  var klip = {};
  var rekaman = {}, pemutar = null, konteks = null;
  // -> Promise<URL | null>; null bila rekaman balasan itu belum dibuat (backend/scripts/buat_suara.py)
  function muat(nama) {
    return rekaman[nama] || (rekaman[nama] = fetch('/suara/' + nama + '.mp3').then(function (r) {
      return r.ok ? r.blob().then(function (b) { return URL.createObjectURL(b); }) : null;
    }).catch(function () { delete rekaman[nama]; return null; }));
  }
  // dipanggil selagi masih dalam klik pengguna: pemutarnya dibuat dan sapaan yang paling sering dimuat lebih dulu
  function siapkanSahut() {
    pemutar = pemutar || new Audio();
    var K = window.AudioContext || window.webkitAudioContext;
    if (K && !konteks) konteks = new K();
    if (konteks && konteks.state === 'suspended') konteks.resume().catch(function () {});
    ['hai', 'boleh', 'panggil'].forEach(muat);
  }

  // tanpa rekaman: dibacakan suara bawaan perangkat bila ada yang lokal, selain itu cukup waktu untuk membaca
  function bacaSendiri(teks) {
    return new Promise(function (selesai) {
      var v = suaraLokal();
      if (!v) return setTimeout(selesai, Math.min(5000, 900 + teks.length * 50));
      var u = new SpeechSynthesisUtterance(teks);
      u.voice = v;
      u.lang = v.lang;
      u.rate = 0.95 * lajuSuara();
      u.onend = u.onerror = function () { selesai(); };
      window.speechSynthesis.speak(u);
    });
  }

  function putarUrut(urls) {
    return urls.reduce(function (antre, url) {
      return antre.then(function (lanjut) {
        if (!lanjut) return false;
        return new Promise(function (ok) {
          pemutar.onended = function () { ok(true); };
          pemutar.onerror = function () { ok(false); };
          pemutar.onpause = function () { if (!pemutar.ended) ok(false); };
          pemutar.src = url;
          pemutar.playbackRate = lajuSuara();
          pemutar.play().catch(function () { ok(false); });
        });
      });
    }, Promise.resolve(true));
  }

  // Suara jawaban diputar selagi masih diunduh -> Promise<boolean>; false bila tidak ada bunyi yang sempat diputar.
  var LAJU = 24000, PENYANGGA = 0.15; // detik ditahan sebelum bunyi pertama, agar tidak tersendat
  function putarAlir(sid, hentikan, mulai) {
    if (!konteks || !window.AbortController) return Promise.resolve(false);
    var kendali = new AbortController(), sumber = [], sisa = null, kapan = 0, usai = false;
    var batasUnduh = setTimeout(function () { kendali.abort(); }, 30000);
    hentikan.push(function () {
      usai = true;
      kendali.abort();
      sumber.forEach(function (s) { try { s.stop(); } catch (e) { /* sudah berhenti */ } });
    });
    function jadwalkan(bytes) {
      if (sisa) { // potongan jaringan bisa memotong satu sampel di tengah
        var gabung = new Uint8Array(sisa.length + bytes.length);
        gabung.set(sisa);
        gabung.set(bytes, sisa.length);
        bytes = gabung;
      }
      var n = bytes.length >> 1;
      sisa = bytes.length % 2 ? bytes.slice(n * 2) : null;
      if (!n) return;
      var buf = konteks.createBuffer(1, n, LAJU), data = buf.getChannelData(0);
      var lihat = new DataView(bytes.buffer, bytes.byteOffset, n * 2);
      for (var i = 0; i < n; i++) data[i] = lihat.getInt16(i * 2, true) / 32768;
      var s = konteks.createBufferSource();
      s.buffer = buf;
      s.connect(konteks.destination);
      kapan = Math.max(kapan, konteks.currentTime + (sumber.length ? 0.02 : PENYANGGA));
      s.start(kapan);
      if (!sumber.length) mulai();
      kapan += buf.duration;
      sumber.push(s);
    }
    function tuntas() {
      clearTimeout(batasUnduh);
      if (usai || !sumber.length) return sumber.length > 0;
      return new Promise(function (ok) {
        setTimeout(function () { ok(true); }, Math.max(0, kapan - konteks.currentTime) * 1000 + 80);
      });
    }
    return konteks.resume().then(function () { return KeluhAPI.suaraSahut(sid, kendali.signal); }).then(function (res) {
      var pembaca = res.body.getReader();
      return (function baca() {
        return pembaca.read().then(function (p) {
          if (p.done || usai) return null;
          jadwalkan(p.value);
          return baca();
        });
      })();
    }).then(tuntas, tuntas); // putus di tengah: yang sudah terjadwal tetap selesai diputar
  }

  // r = { text, voice: ada suara yang dialirkan, sesi, clips: [nama rekaman] } -> Promise yang selesai sesudah balasannya terdengar/terbaca
  // mulai() dipanggil sekali, tepat saat balasannya mulai terdengar (atau terbaca, bila tanpa suara)
  function sahut(r, mulai) {
    siapkanSahut();
    var batal = false, hentikan = [], sudah = false;
    var tandai = function () { if (!sudah && mulai) mulai(); sudah = true; };
    aktif.push(function () { batal = true; pemutar.pause(); hentikan.forEach(function (f) { f(); }); });
    if (r.voice) {
      return putarAlir(r.sesi, hentikan, tandai).then(function (terdengar) {
        if (terdengar || batal) return null;
        tandai();
        return bacaSendiri(r.text);
      });
    }
    return Promise.all((r.clips || []).map(muat)).then(function (urls) {
      if (batal) return null;
      tandai();
      return urls.length && urls.every(Boolean) ? putarUrut(urls) : bacaSendiri(r.text);
    });
  }

  // ---- "Pesan untukmu": kartu hanya menampilkan ringkasan; balasan lengkapnya didengar, suaranya menyusul ----
  var BATAS_PESAN = 90000; // ms; lewat dari ini suara dianggap tidak datang

  // -> Promise<{ suara: Promise<Blob|null> } | null>, begitu pesannya tersusun. Tidak pernah ditolak: kegagalan suara tidak menahan hasil.
  function siapkanPesan(sid) {
    var mulai = Date.now(), berhenti = false;
    aktif.push(function () { berhenti = true; });
    return new Promise(function (kirimTeks) {
      var kirimSuara, terkirim = false, adaTeks = false;
      var suara = new Promise(function (r) { kirimSuara = r; });
      // Kartu baru dikirim setelah suaranya siap (atau pasti gagal), jadi tulisan dan suara muncul bersamaan;
      // selama itu tanda menunggu tetap tampil.
      function teks(v) {
        if (v && (v.sentences || []).length) adaTeks = true;
      }
      function selesai(blob) {
        kirimSuara(blob);
        if (terkirim) return;
        terkirim = true;
        kirimTeks(adaTeks || blob ? { suara: suara } : null);
      }
      function lagi() {
        if (berhenti || Date.now() - mulai > BATAS_PESAN) return selesai(null);
        setTimeout(cek, 800); // ±75/menit, masih di bawah batas Nginx
      }
      function cek() {
        KeluhAPI.suara(sid).then(function (v) {
          teks(v);
          if (v.status === 'writing' || v.status === 'speaking') return lagi();
          if (v.status === 'ready') return KeluhAPI.audioSuara(sid).then(selesai, function () { selesai(null); });
          selesai(null);
        }, function (e) { if (e.status === 404) selesai(null); else lagi(); });
      }
      setTimeout(cek, 200);
    });
  }

  // Pemutar pesan suara. Isi pesannya sengaja tidak ditulis di kartu.
  function kartuSuara(pesan) {
    var k = el('div', 'flex flex-col gap-gutter-sm');
    var catatan = el('p', LEMAH);
    catatan.setAttribute('aria-live', 'polite');
    catatan.appendChild(nuvoTunggu('headphone', 'Suaranya menyusul sebentar lagi', true));
    k.appendChild(catatan);
    pesan.suara.then(function (blob) {
      if (!blob) {
        cukup();
        catatan.textContent = 'Suaranya sedang tidak tersedia, jadi kali ini ringkasannya saja.';
        return;
      }
      pasangPemutar(k, catatan, blob);
    });
    return k;
  }

  function pasangPemutar(k, catatan, blob) {
    var url = URL.createObjectURL(blob), audio = new Audio(url);
    audio.playbackRate = lajuSuara();
    var b = tombol(TOMBOL, 'Dengarkan pesan', function () {
      if (!audio.paused) return audio.pause();
      diam();
      audio.currentTime = 0;
      audio.playbackRate = lajuSuara();
      audio.play().catch(function () {});
    });
    audio.onplay = function () { b.textContent = 'Berhenti'; };
    audio.onpause = audio.onended = function () { b.textContent = 'Dengarkan lagi'; };
    var sinkronLaju = function () { audio.playbackRate = lajuSuara(); };
    document.addEventListener('keluh-suara', sinkronLaju);
    aktif.push(function () { document.removeEventListener('keluh-suara', sinkronLaju); audio.pause(); URL.revokeObjectURL(url); });
    catatan.replaceWith(b);
    // putar otomatis hanya bila kartunya masih di layar; bila browser menahan, tombolnya tetap ada
    sesudahSapaan(function () {
      if (!k.isConnected) return;
      utama = audio;
      audio.playbackRate = lajuSuara();
      audio.play().catch(function () {});
    });
  }

  document.addEventListener('keluh-suara', function () {
    var l = lajuSuara();
    if (sapaan) sapaan.playbackRate = l;
    if (pemutar) pemutar.playbackRate = l;
    if (utama) utama.playbackRate = l;
  });

  // Ringkasan yang disimpan di riwayat perangkat (tanpa audio, tanpa ID sesi).
  function ringkas(analisis, rf) {
    var r = rf.reframe, m = rf.mirror, krisis = !!(analisis.crisis || rf.crisis);
    var temuan = r.findings || []; // tanpa LLM, temuan dari pola tidak punya kalimat reframe
    var utama = temuan.filter(function (f) { return f.reframe; })[0] || temuan[0];
    return {
      t: Date.now(),
      krisis: krisis,
      dukungan: krisis ? rf.support || analisis.support : null,
      kutipan: krisis || !utama ? '' : utama.quote,
      ringkasan: krisis ? '' : r.summary,
      inti: krisis ? r.summary : utama ? utama.reframe || utama.explanation : m.insight,
      langkah: r.small_step,
      tanya: r.reflection_question,
      temuan: krisis ? [] : temuan.map(function (f) { return { nama: f.name, kutipan: f.quote, penjelasan: f.explanation, sudut: f.reframe }; }),
      skor: m.final, tingkat: m.final_level, suara: m.vocal, kata: m.text, catatan: m.insight,
      perasaan: krisis ? [] : (r.feelings || []).slice(0, 2),
      topik: krisis ? [] : (r.topics || []).slice(0, 2),
      cadangan: r.source === 'fallback'
    };
  }

  // "Kedengarannya kamu lagi capek dan cemas." Menamai perasaan membantu meredakannya.
  function namaPerasaan(p) {
    if (!p || !p.length) return '';
    return 'Kedengarannya kamu lagi ' + p.join(' dan ') + '.';
  }

  // satu bagian = satu subjudul + paling banyak beberapa kalimat pendek
  function bagian(judul, isi, cls) {
    var b = el('section', 'flex flex-col gap-gutter-xs' + (cls ? ' ' + cls : ''));
    b.appendChild(el('h3', JUDUL, judul));
    isi.forEach(function (t) { if (t) b.appendChild(el('p', BACA, t)); });
    return b;
  }

  // tanya singkat: sesi ini kerasa membantu nggak? Jawaban hanya di HP ini (statistik), tidak dikirim ke server.
  var PILIH_NILAI = [
    { r: 0, teks: 'Belum ngebantu' },
    { r: 1, teks: 'Lumayan' },
    { r: 2, teks: 'Ngebantu banget' }
  ];
  var NILAI_SOFT = 'self-start rounded-full px-gutter-md py-gutter-sm font-label text-label-lg bg-light-surface-container-low dark:bg-dark-surface-container-low text-light-on-surface dark:text-dark-on-surface';
  function kartuNilai(t) {
    var b = el('section', 'flex flex-col gap-gutter-sm');
    b.appendChild(el('h3', JUDUL, 'Sesi ini kerasa ngebantu nggak?'));
    var baris = el('div', 'flex flex-wrap gap-gutter-sm');
    var semua = [];
    PILIH_NILAI.forEach(function (n) {
      var bt = tombol(NILAI_SOFT, n.teks, function () {
        nilaiMomen(t, n.r);
        semua.forEach(function (x) { x.disabled = true; });
        bt.className = TOMBOL; // yang dipilih jadi menonjol
        b.appendChild(el('p', LEMAH, 'Makasih, catatanmu kesimpen di HP ini aja.'));
      });
      semua.push(bt);
      baris.appendChild(bt);
    });
    b.appendChild(baris);
    return b;
  }

  // sid & pesan diberikan hanya untuk hasil baru: tombol hapus dari server & pesan suara. Riwayat lama tampil tanpa itu.
  function kartu(h, sid, pesan) {
    var k = el('article', 'kartu-hasil w-full flex flex-col gap-gutter-lg text-left');
    if (h.krisis) k.appendChild(kartuDukungan(h.dukungan));
    var nuvo = h.krisis || h.skor >= 67 ? 'memeluk' : h.skor >= 40 ? 'menyemangati' : 'lega';
    var kepala = el('header', 'flex items-center gap-gutter-sm');
    var img = el('img', 'w-14 h-14 shrink-0');
    img.src = '/maskot/' + nuvo + '.webp';
    img.alt = '';
    kepala.appendChild(img);
    if (!h.krisis) kepala.appendChild(el('h2', 'font-headline text-headline-md text-pretty', 'Makasih udah cerita.'));
    k.appendChild(kepala);
    if (h.krisis) {
      if (h.inti) k.appendChild(el('p', BACA, h.inti));
      if (sid) k.appendChild(tombolHapus(sid));
      return k;
    }
    // Di depan hanya tiga hal: yang ditangkap, sudut pandang lain, satu langkah kecil. Selebihnya dibuka kalau mau.
    k.appendChild(bagian('Yang aku tangkap', [namaPerasaan(h.perasaan), h.ringkasan || h.inti]));
    // pola hanya di hasil baru, dan hanya bila cerita ini ikut membentuknya (riwayat lama bisa sudah usang)
    var p = sid && pola().filter(function (x) { return (h.topik || []).indexOf(x.topik) >= 0 && (h.perasaan || []).indexOf(x.perasaan) >= 0; })[0];
    if (p) {
      var bp = bagian('Pola yang mulai kelihatan', [kalimatPola(p)]);
      k.appendChild(bp);
    }
    var sudut = h.temuan.filter(function (f) { return f.sudut; })[0];
    if (sudut) k.appendChild(bagian('Coba lihat dari sisi lain', [sudut.sudut]));
    if (h.langkah) k.appendChild(bagian('Satu langkah kecil, kalau kamu mau', [h.langkah], KOTAK_LANGKAH));
    // Keluh teman dengar, bukan pengganti psikolog: bila terbaca berat, tunjukkan jalannya tanpa menakut-nakuti
    if (h.skor >= 67) k.appendChild(bagian('Kalau beratnya nggak kunjung reda', ['Ngobrol sama psikolog atau konselor bisa bantu banget. Healing119 gratis: telepon 119 ext 8 atau chat di healing119.id.']));
    if (pesan) {
      k.appendChild(kartuSuara(pesan));
    } else {
      if (sid) cukup(); // hasil baru tanpa pesan suara
    }

    var d = el('details', 'border-t border-light-outline-variant dark:border-dark-outline-variant pt-gutter-sm');
    d.appendChild(el('summary', 'cursor-pointer font-label text-label-lg py-gutter-xs', 'Lihat selengkapnya'));
    var isi = el('div', 'flex flex-col gap-gutter-lg pt-gutter-md pb-gutter-sm');
    if (h.tanya) isi.appendChild(bagian('Buat direnungkan pelan-pelan', [h.tanya]));
    h.temuan.forEach(function (f) {
      var b = bagian('Pola pikir yang mungkin muncul: ' + f.nama, ['Kamu bilang, “' + f.kutipan + '”', f.penjelasan]);
      if (f !== sudut && f.sudut) b.appendChild(el('p', BACA, 'Sisi lainnya: ' + f.sudut));
      isi.appendChild(b);
    });
    // Angka skor sengaja tidak ditampilkan: terasa seperti vonis dan model suaranya lemah untuk suara Indonesia.
    // Skornya tetap dipakai diam-diam: maskot Nuvo, saran Healing119 (>= 67), dan statistik suasana hati.
    if (h.cadangan) isi.appendChild(el('p', LEMAH, 'Kali ini Nuvo cuma bisa membaca ceritamu sekilas. Coba lagi nanti ya.'));
    d.appendChild(isi);
    if (isi.childNodes.length) k.appendChild(d); // tanpa isi tambahan, tidak perlu "Lihat selengkapnya"
    if (sid) k.appendChild(kartuNilai(h.t)); // tanya "membantu nggak?" hanya di hasil baru, bukan riwayat
    if (sid) k.appendChild(tombolHapus(sid));
    return k;
  }

  function tombolHapus(sid) {
    var b = tombol(TAUTAN, 'Hapus cerita ini dari server', function () {
      b.disabled = true;
      KeluhAPI.akhiri(sid).then(function () { b.textContent = 'Sudah dihapus dari server'; }, function (e) {
        if (e.status === 404) b.textContent = 'Sudah dihapus dari server';
        else { b.disabled = false; b.textContent = 'Gagal menghapus, coba lagi'; }
      });
    });
    return b;
  }

  function henti() {
    aktif.splice(0).forEach(function (f) { f(); });
    if (window.speechSynthesis) window.speechSynthesis.cancel();
  }

  window.KeluhHasil = {
    kartu: kartu, siapkanPesan: siapkanPesan, kartuDukungan: kartuDukungan, ringkas: ringkas, henti: henti,
    momen: momen, catatMomen: catatMomen, hapusMomen: hapusMomen, pola: pola, kalimatPola: kalimatPola, nuvoTunggu: nuvoTunggu, sapa: sapa, diam: diam,
    siapkanSahut: siapkanSahut, sahut: sahut
  };
})();
