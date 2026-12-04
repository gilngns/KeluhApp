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

  // ---- "Pesan untukmu": ditunggu SEBELUM kartu ditampilkan, jadi teks & suara hadir bersamaan dengan hasil ----
  var BATAS_PESAN = 90000; // ms; lewat dari ini kartu tetap tampil tanpa pesan

  // -> Promise<{ teks, blob } | null>. Tidak pernah ditolak: kegagalan suara tidak boleh menahan hasil.
  function siapkanPesan(sid) {
    var mulai = Date.now();
    return new Promise(function (resolve) {
      function lagi() {
        if (Date.now() - mulai > BATAS_PESAN) return resolve(null);
        setTimeout(cek, 1500); // cukup jarang untuk batas Nginx
      }
      function cek() {
        KeluhAPI.suara(sid).then(function (v) {
          if (v.status === 'writing' || v.status === 'speaking') return lagi();
          var teks = (v.sentences || []).map(function (s) { return s.text; }).join(' ');
          if (v.status === 'ready') {
            return KeluhAPI.audioSuara(sid).then(function (blob) { resolve({ teks: teks, blob: blob }); },
              function () { resolve({ teks: teks, blob: null }); });
          }
          resolve(v.status === 'text_only' ? { teks: teks, blob: null } : null);
        }, function (e) { if (e.status === 404) resolve(null); else lagi(); });
      }
      setTimeout(cek, 300);
    });
  }

  function kartuPesan(pesan) {
    var k = el('div', KOTAK);
    k.appendChild(el('h3', 'font-label text-label-lg', 'Pesan untukmu'));
    k.appendChild(el('p', TEKS, pesan.teks));
    if (!pesan.blob) {
      k.appendChild(el('p', LEMAH, 'Suaranya sedang tidak tersedia, jadi pesannya dalam bentuk tulisan dulu.'));
      return k;
    }
    var url = URL.createObjectURL(pesan.blob), audio = new Audio(url);
    var b = tombol(TOMBOL, 'Dengarkan pesan', function () {
      if (!audio.paused) return audio.pause();
      audio.currentTime = 0;
      audio.play().catch(function () {});
    });
    audio.onplay = function () { b.textContent = 'Berhenti'; };
    audio.onpause = audio.onended = function () { b.textContent = 'Dengarkan lagi'; };
    aktif.push(function () { audio.pause(); URL.revokeObjectURL(url); });
    k.appendChild(b);
    audio.play().catch(function () {}); // bila browser menahan putar otomatis, tombolnya tetap ada
    return k;
  }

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
    if (h.ringkasan) {
      var ringkasan = el('div', KOTAK);
      ringkasan.appendChild(el('h3', 'font-label text-label-lg', 'Ringkasan ceritamu'));
      ringkasan.appendChild(el('p', TEKS, h.ringkasan));
      k.appendChild(ringkasan);
    }
    if (h.kutipan) k.appendChild(el('p', LEMAH, 'Kamu bilang, “' + h.kutipan + '”'));
    if (h.inti) k.appendChild(el('p', 'font-headline text-headline-md text-pretty', h.inti));
    if (h.krisis) {
      if (sid) k.appendChild(tombolHapus(sid));
      return k;
    }
    if (h.langkah) k.appendChild(el('p', TEKS, 'Satu langkah kecil: ' + h.langkah));
    if (h.tanya) k.appendChild(el('p', TEKS, h.tanya));
    var baca = tombolBaca([h.ringkasan, h.inti, h.langkah, h.tanya].filter(Boolean).join(' '));
    if (baca) k.appendChild(baca);
    if (pesan && pesan.teks) k.appendChild(kartuPesan(pesan));
    if (h.jeda) k.appendChild(kartuJeda(h.jeda, h.t));

    var d = el('details', KOTAK);
    d.appendChild(el('summary', 'cursor-pointer font-label text-label-lg', 'Lihat rincian · skor stres ' + Math.round(h.skor) + ' dari 100 (' + h.tingkat + ')'));
    d.appendChild(el('p', TEKS, h.suara === null || h.suara === undefined
      ? 'Isi kata: ' + Math.round(h.kata) + ' dari 100.'
      : 'Nada suara: ' + Math.round(h.suara) + ' · isi kata: ' + Math.round(h.kata) + ' (skor akhir 20% suara, 80% kata).'));
    if (h.catatan) d.appendChild(el('p', TEKS, h.catatan));
    h.temuan.forEach(function (f) {
      var b = el('div', 'border-t border-light-outline-variant dark:border-dark-outline-variant pt-gutter-sm flex flex-col gap-gutter-xs');
      b.appendChild(el('p', 'font-label text-label-lg', f.nama));
      b.appendChild(el('p', LEMAH, '“' + f.kutipan + '”'));
      if (f.penjelasan) b.appendChild(el('p', TEKS, f.penjelasan));
      if (f.sudut) b.appendChild(el('p', TEKS, 'Sudut lain: ' + f.sudut));
      d.appendChild(b);
    });
    d.appendChild(el('p', LEMAH, 'Skor suara hanya sinyal pendukung dan ini bukan diagnosis.'));
    k.appendChild(d);
    if (h.cadangan) k.appendChild(el('p', LEMAH, 'Model bahasa sedang tidak tersedia, jadi kali ini dibaca dengan pencocokan pola sederhana.'));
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
    momen: momen, catatMomen: catatMomen, hapusMomen: hapusMomen
  };
})();
