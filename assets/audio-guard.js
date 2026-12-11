/* Per Ankh · audio guard.
   A listen control is rendered only when its mp3 actually exists.
   Fail closed: every .lbtn and the player bar start hidden, and are
   revealed only after a HEAD request for that section's audio file
   comes back OK. No page can show a dead player. */
(function () {
  var st = document.createElement('style');
  st.textContent = '.lbtn:not(.aud-ok),.pl:not(.aud-ok){display:none!important}';
  (document.head || document.documentElement).appendChild(st);

  function audioDir() {
    return location.pathname.replace(/[^\/]*$/, '') + 'audio/';
  }
  function probe(url) {
    return fetch(url, { method: 'HEAD', cache: 'no-store' })
      .then(function (r) { return r.ok; })
      .catch(function () { return false; });
  }
  function run() {
    var btns = Array.prototype.slice.call(document.querySelectorAll('.lbtn'));
    if (!btns.length) return;
    var base = audioDir(), first = false;
    btns.forEach(function (b) {
      if (b.disabled || b.getAttribute('aria-disabled') === 'true') return;
      var k = b.getAttribute('data-s');
      if (!k) return;
      probe(base + encodeURIComponent(k) + '-1.mp3').then(function (ok) {
        if (!ok) return;
        b.classList.add('aud-ok');
        if (!first) {
          first = true;
          var pl = document.getElementById('pl');
          if (pl) pl.classList.add('aud-ok');
        }
      });
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', run);
  } else {
    run();
  }
})();
