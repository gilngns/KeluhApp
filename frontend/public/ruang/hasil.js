// Kartu hasil di ruang curhat: sudut pandang lain, rem jeda belanja, dukungan krisis, dan "Pesan untukmu".
// Semua teks dari pengguna/AI dipasang lewat textContent (tidak pernah innerHTML).
// API: window.KeluhHasil
(function () {
  var MOMEN = 'keluh-app.momen.v1'; // hanya waktu, skor, durasi, dan jeda: dipakai statistik di perangkat ini
  var TEKS = 'font-body text-body-md text-light-on-surface dark:text-dark-on-surface';
  var LEMAH = 'font-label text-label-sm font-normal text-light-on-surface-variant dark:text-dark-on-surface-variant';
  var KOTAK = 'rounded-md bg-light-surface-container-low dark:bg-dark-surface-container-low px-gutter-md py-gutter-sm flex flex-col gap-gutter-xs';
  var TOMBOL = 'self-start rounded-full px-gutter-md py-gutter-sm font-label text-label-lg bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary';
  var TAUTAN = 'self-start inline-flex items-center gap-gutter-xs font-label text-label-sm text-light-secondary dark:text-dark-secondary hover:opacity-80';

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
  function nuvoTunggu(gambar, label, kecil) {
    var k = el('span', 'nuvo-tunggu' + (kecil ? ' nuvo-kecil' : ''));
    k.setAttribute('role', 'status');
    var img = el('img');
    img.alt = '';
    var titik = el('span', 'nuvo-titik');
    titik.setAttribute('aria-hidden', 'true');
    for (var i = 0; i < 3; i++) titik.appendChild(el('i'));
    var suara = el('span', 'sr-only');
    k.appendChild(img);
    k.appendChild(titik);
    k.appendChild(suara);
    k.pose = function (g, l) {
      img.src = '/maskot/' + g + '.webp';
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
  function catatMomen(t, final, durasi) {
    var m = { t: t, final: Math.round(final) };
    if (durasi) m.d = Math.round(durasi);
    simpanMomen(momen().concat(m));
  }
  function tandaiJeda(t) {
    simpanMomen(momen().map(function (m) { if (m.t === t) m.paused = true; return m; }));
    document.dispatchEvent(new CustomEvent('keluh-momen'));
  }
  function hapusMomen() {
    try { localStorage.removeItem(MOMEN); } catch (e) { /* tidak ada */ }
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
  function tombolBaca(teks) {
    if (!suaraLokal()) return null;
    return tombol(TAUTAN, 'Bacakan', function () {
      var synth = window.speechSynthesis, v = suaraLokal();
      if (synth.speaking) return synth.cancel();
      if (!v) return;
      var u = new SpeechSynthesisUtterance(teks);
      u.voice = v;
      u.lang = v.lang;
      u.rate = 0.95;
      synth.speak(u);
    });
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

  // ---- rem jeda belanja: timer hanya ada di layar, tidak ada data keuangan ----
  function kartuJeda(rem, t) {
    var k = el('div', 'rounded-md border-2 border-light-secondary dark:border-dark-secondary px-gutter-md py-gutter-sm flex flex-col gap-gutter-sm');
    k.appendChild(el('h3', 'font-headline text-headline-md', 'Rem jeda belanja'));
    if (rem.trigger) k.appendChild(el('p', TEKS, 'Yang mungkin memicu: ' + rem.trigger));
    k.appendChild(el('p', TEKS, 'Coba ini dulu: ' + rem.alternative));
    var status = el('p', 'font-headline text-headline-lg tabular-nums hidden');
    var tanya = el('p', TEKS + ' hidden');
    tanya.setAttribute('aria-live', 'polite');
    var mulai = tombol(TOMBOL, 'Mulai jeda ' + rem.pause_minutes + ' menit', function () {
      var total = rem.pause_minutes * 60000, akhir = Date.now() + total;
      mulai.classList.add('hidden');
      status.classList.remove('hidden');
      tanya.classList.remove('hidden');
      function detak() {
        var sisa = Math.max(0, akhir - Date.now()), d = Math.ceil(sisa / 1000);
        status.textContent = Math.floor(d / 60) + ':' + String(d % 60).padStart(2, '0');
        var q = rem.questions[Math.floor((total - sisa) / 60000) % rem.questions.length];
        if (tanya.textContent !== q) tanya.textContent = q;
        if (!sisa) {
          clearInterval(id);
          status.textContent = 'Jeda selesai';
          tanya.textContent = 'Kalau kamu masih ingin membelinya, tidak apa-apa. Yang penting keputusan itu datang darimu.';
          tandaiJeda(t);
        }
      }
      var id = setInterval(detak, 500);
      aktif.push(function () { clearInterval(id); });
      detak();
    });
    k.appendChild(status);
    k.appendChild(tanya);
    k.appendChild(mulai);
    return k;
  }

  // ---- sapaan selagi diproses: rekaman tetap (dibuat sekali dengan ElevenLabs) ----
  // Satu sapaan langsung (dua variasi bergantian); bila balasan belum juga siap, satu lagi sesudah jeda.
  var JEDA_SAPAAN = 7000; // ms sesudah sapaan pertama selesai
  var sapaan = null, utama = null, giliran = 0, jeda = null;
  function putarSapaan(nama) {
    sapaan = new Audio('/suara/' + nama + '.mp3');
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
  function siapkanSahut() {
    ['hai', 'hai-lagi', 'panggil', 'kabar', 'boleh', 'dengerin', 'siapa', 'makasih', 'sedih', 'kesal', 'cemas', 'capek', 'senang',
      'terus', 'lanjut'].forEach(function (n) {
      if (klip[n]) return;
      klip[n] = new Audio('/suara/' + n + '.mp3');
      klip[n].preload = 'auto';
    });
  }
  // r = { text, clip } -> Promise yang selesai sesudah sahutannya terdengar/terbaca
  function sahut(r) {
    siapkanSahut();
    var a = r.clip && klip[r.clip];
    var baca = Math.min(4000, 800 + r.text.length * 50); // tanpa suara, tulisannya tetap sempat terbaca
    return new Promise(function (selesai) {
      if (!a) return setTimeout(selesai, baca);
      a.onended = a.onerror = a.onpause = function () { setTimeout(selesai, 0); };
      a.currentTime = 0;
      a.play().catch(function () { setTimeout(selesai, baca); });
      aktif.push(function () { a.pause(); });
    });
  }

  // ---- "Pesan untukmu": kartu hanya menampilkan ringkasan; balasan lengkapnya didengar, suaranya menyusul ----
  var BATAS_PESAN = 90000; // ms; lewat dari ini suara dianggap tidak datang

  // -> Promise<{ suara: Promise<Blob|null> } | null>, begitu pesannya tersusun. Tidak pernah ditolak: kegagalan suara tidak menahan hasil.
  function siapkanPesan(sid) {
    var mulai = Date.now(), berhenti = false;
    aktif.push(function () { berhenti = true; });
    return new Promise(function (kirimTeks) {
      var kirimSuara, terkirim = false;
      var suara = new Promise(function (r) { kirimSuara = r; });
      function teks(v) {
        if (terkirim || !v || !(v.sentences || []).length) return;
        terkirim = true;
        kirimTeks({ suara: suara });
      }
      function selesai(blob) {
        kirimSuara(blob);
        if (!terkirim) kirimTeks(null);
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
    var b = tombol(TOMBOL, 'Dengarkan pesan', function () {
      if (!audio.paused) return audio.pause();
      diam();
      audio.currentTime = 0;
      audio.play().catch(function () {});
    });
    audio.onplay = function () { b.textContent = 'Berhenti'; };
    audio.onpause = audio.onended = function () { b.textContent = 'Dengarkan lagi'; };
    aktif.push(function () { audio.pause(); URL.revokeObjectURL(url); });
    catatan.replaceWith(b);
    // putar otomatis hanya bila kartunya masih di layar; bila browser menahan, tombolnya tetap ada
    sesudahSapaan(function () {
      if (!k.isConnected) return;
      utama = audio;
      audio.play().catch(function () {});
    });
  }

  // Ringkasan yang disimpan di riwayat perangkat (tanpa audio, tanpa ID sesi).
  function ringkas(analisis, rf) {
    var r = rf.reframe, m = rf.mirror, krisis = !!(analisis.crisis || rf.crisis);
    var temuan = r.findings || []; // tanpa LLM, temuan dari pola tidak punya kalimat reframe
    var utama = temuan.filter(function (f) { return f.reframe; })[0] || temuan[0];
    return {
      t: Date.now(),
      belanja: /belanja|checkout|check out|keranjang|beli|shopee|tokopedia|lazada|diskon|paylater|jajan/i.test((analisis.transcript || {}).text || ''),
      krisis: krisis,
      dukungan: krisis ? rf.support || analisis.support : null,
      kutipan: krisis || !utama ? '' : utama.quote,
      ringkasan: krisis ? '' : r.summary,
      inti: krisis ? r.summary : utama ? utama.reframe || utama.explanation : m.insight,
      langkah: r.small_step,
      tanya: r.reflection_question,
      temuan: krisis ? [] : temuan.map(function (f) { return { nama: f.name, kutipan: f.quote, penjelasan: f.explanation, sudut: f.reframe }; }),
      skor: m.final, tingkat: m.final_level, suara: m.vocal, kata: m.text, catatan: m.insight,
      jeda: !krisis && m.shield.active ? m.shield : null,
      cadangan: r.source === 'fallback'
    };
  }

  // sid & pesan diberikan hanya untuk hasil baru: tombol hapus dari server & pesan suara. Riwayat lama tampil tanpa itu.
  function kartu(h, sid, pesan) {
    var k = el('div', 'w-full flex flex-col gap-gutter-sm');
    if (h.krisis) k.appendChild(kartuDukungan(h.dukungan));
    var nuvo = h.krisis || h.skor >= 67 ? 'memeluk' : h.skor >= 40 ? 'menyemangati' : 'lega';
    var img = el('img', 'w-16 h-16 self-start');
    img.src = '/maskot/' + nuvo + '.webp';
    img.alt = '';
    k.appendChild(img);
    if (h.krisis) {
      if (h.inti) k.appendChild(el('p', 'font-headline text-headline-md text-pretty', h.inti));
      if (sid) k.appendChild(tombolHapus(sid));
      return k;
    }
    // Yang tampil di depan hanya ringkasan (dan rem belanja bila ada soal belanja). Selebihnya di "Lihat selengkapnya".
    k.appendChild(el('p', 'font-headline text-headline-md text-pretty', h.ringkasan || h.inti));
    if (pesan) {
      k.appendChild(kartuSuara(pesan));
    } else {
      if (sid) cukup(); // hasil baru tanpa pesan suara
      var baca = tombolBaca(h.ringkasan || h.inti);
      if (baca) k.appendChild(baca);
    }
    if (h.jeda && h.belanja) k.appendChild(kartuJeda(h.jeda, h.t));

    var d = el('details', KOTAK);
    d.appendChild(el('summary', 'cursor-pointer font-label text-label-lg', 'Lihat selengkapnya'));
    if (h.kutipan) d.appendChild(el('p', LEMAH, 'Kamu bilang, “' + h.kutipan + '”'));
    if (h.inti && h.temuan.length) d.appendChild(el('p', TEKS, 'Sudut lain: ' + h.inti));
    if (h.langkah) d.appendChild(el('p', TEKS, 'Satu langkah kecil: ' + h.langkah));
    if (h.tanya) d.appendChild(el('p', TEKS, h.tanya));
    h.temuan.forEach(function (f) {
      var b = el('div', 'border-t border-light-outline-variant dark:border-dark-outline-variant pt-gutter-sm flex flex-col gap-gutter-xs');
      b.appendChild(el('p', 'font-label text-label-lg', f.nama));
      b.appendChild(el('p', LEMAH, '“' + f.kutipan + '”'));
      if (f.penjelasan) b.appendChild(el('p', TEKS, f.penjelasan));
      d.appendChild(b);
    });
    d.appendChild(el('p', TEKS, 'Skor stres ' + Math.round(h.skor) + ' dari 100 (' + h.tingkat + ')' + (h.suara === null || h.suara === undefined
      ? '.' : ': nada suara ' + Math.round(h.suara) + ', isi kata ' + Math.round(h.kata) + '.')));
    if (h.catatan) d.appendChild(el('p', TEKS, h.catatan));
    if (h.jeda && !h.belanja) d.appendChild(kartuJeda(h.jeda, h.t));
    if (h.cadangan) d.appendChild(el('p', LEMAH, 'Model bahasa sedang tidak tersedia, jadi kali ini dibaca dengan pencocokan pola sederhana.'));
    d.appendChild(el('p', LEMAH, 'Skor suara hanya sinyal pendukung dan ini bukan diagnosis.'));
    k.appendChild(d);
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
    momen: momen, catatMomen: catatMomen, hapusMomen: hapusMomen, nuvoTunggu: nuvoTunggu, sapa: sapa, diam: diam,
    siapkanSahut: siapkanSahut, sahut: sahut
  };
})();
