// Live caption under the voice bar: centred, shows words the moment they are recognised.
// New words get a quick glow; words already shown stay plain. When the line is wider than the box it
// slides left so the newest words stay in view (edges fade via a CSS mask). Speed follows speaking rate.
// API: KeluhCaption.update(fullTranscript), KeluhCaption.clear()
(function () {
  var box = document.getElementById('caption');
  if (!box) return;
  var track = box.querySelector('.caption-track');
  var spans = [];   // one <span class="word"> per word, in order
  var stamps = [];  // arrival times of new words, for the speaking rate
  var EDGE = 48;    // keep the newest word clear of the faded right edge

  // <= 1 word/s -> 320ms, >= 4 words/s -> 120ms
  function duration(now) {
    stamps = stamps.filter(function (t) { return now - t < 1500; });
    var k = Math.max(0, Math.min(1, (stamps.length / 1.5 - 1) / 3));
    return Math.round(320 - k * 200);
  }

  function update(text) {
    var next = String(text || '').trim().split(/\s+/).filter(Boolean);
    var now = performance.now();

    // Speech engines keep revising the last words: change their text in place (no re-animation = no flicker).
    for (var i = 0; i < Math.min(spans.length, next.length); i++) {
      if (spans[i].textContent !== next[i]) spans[i].textContent = next[i];
    }
    while (spans.length > next.length) spans.pop().remove();
    for (var j = spans.length; j < next.length; j++) {
      var el = document.createElement('span');
      el.className = 'word new';
      el.textContent = next[j];
      el.addEventListener('animationend', function () { this.classList.remove('new'); });
      track.appendChild(el);
      spans.push(el);
      stamps.push(now);
    }
    box.style.setProperty('--dur', duration(now) + 'ms');

    // Centred while it fits; once longer, shift left so the end of the sentence stays visible.
    var overflow = track.scrollWidth - box.clientWidth + EDGE;
    track.style.transform = overflow > 0 ? 'translateX(' + -(overflow / 2) + 'px)' : 'translateX(0)';
  }

  function clear() {
    spans.forEach(function (s) { s.remove(); });
    spans = [];
    stamps = [];
    track.style.transform = 'translateX(0)';
  }

  window.KeluhCaption = { update: update, clear: clear };
})();
