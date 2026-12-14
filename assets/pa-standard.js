/* ============================================================================
   Per Ankh — pa-standard.js
   سلوك النظام الواحد، مستخرج من صفحة نارمر: فتح/إغلاق الكل · فتح قسم من اللينك ·
   بطاقة المرجع تفتح في مكانها بلا انتقال · تكبير الصورة · زر صوت لكل قسم.
   ملف واحد لكل الموقع. مفيش نسخة جوّه أي صفحة.
   ========================================================================== */
(function () {
  var SEC = 'details.acc, details.pa-sec';
  var secs = function () { return Array.prototype.slice.call(document.querySelectorAll(SEC)); };
  var calm = function () { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };

  /* ---------------------------------------------- فتح الكل / إغلاق الكل */
  function wireTools() {
    var all = document.querySelectorAll('[data-pa="all"], #all');
    var none = document.querySelectorAll('[data-pa="none"], #none');
    Array.prototype.forEach.call(all, function (b) {
      b.addEventListener('click', function () { secs().forEach(function (d) { d.open = true; }); });
    });
    Array.prototype.forEach.call(none, function (b) {
      b.addEventListener('click', function () { secs().forEach(function (d) { d.open = false; }); });
    });
  }

  /* -------------------------------------- فتح قسم بعينه من اللينك (#id) */
  function openTarget(id) {
    var el = id && document.getElementById(id);
    if (!el) return;
    var d = el.closest(SEC);
    if (d) d.open = true;
    var y = el.getBoundingClientRect().top + window.pageYOffset - 70;
    window.scrollTo({ top: y, behavior: calm() ? 'auto' : 'smooth' });
  }

  /* ---------------------------------- بطاقة المرجع: تفتح في مكانها، بلا قفز */
  function sheet() {
    var sh = document.getElementById('csheet');
    if (sh) return sh;
    sh = document.createElement('div');
    sh.id = 'csheet';
    sh.dir = 'rtl';
    sh.setAttribute('role', 'dialog');
    sh.setAttribute('aria-label', 'بطاقة المصدر');
    document.body.appendChild(sh);
    return sh;
  }
  function hideSheet() { var s = document.getElementById('csheet'); if (s) s.classList.remove('on'); }

  function refCard(a) {
    var id = (a.getAttribute('href') || '').slice(1);
    var li = document.getElementById(id);
    if (!li) return false;
    var link = li.querySelector('a[href^="http"]');
    var clone = li.cloneNode(true);
    var cl = clone.querySelector('a');
    if (cl) cl.remove();
    var txt = (clone.textContent || '').replace(/\s+/g, ' ').replace(/[:\s—–-]+$/, '').trim();
    var sh = sheet();
    sh.innerHTML = '';
    var x = document.createElement('button');
    x.type = 'button'; x.textContent = 'إغلاق';
    x.addEventListener('click', hideSheet);
    var h = document.createElement('h4');
    h.textContent = 'المصدر ' + (a.textContent || '').trim();
    var body = document.createElement('div');
    body.dir = 'rtl';
    body.textContent = txt;
    sh.appendChild(x); sh.appendChild(h); sh.appendChild(body);
    if (link) {
      var go = document.createElement('a');
      go.className = 'go'; go.href = link.href; go.target = '_blank'; go.rel = 'noopener';
      go.textContent = 'فتح المصدر';
      sh.appendChild(go);
    }
    var inList = document.createElement('a');
    inList.className = 'go'; inList.href = '#' + id;
    inList.textContent = 'في قائمة المراجع';
    inList.addEventListener('click', function (e) {
      e.preventDefault(); hideSheet();
      var r = document.getElementById('refs');
      if (r && r.tagName === 'DETAILS') r.open = true;
      openTarget(id);
    });
    sh.appendChild(inList);
    sh.classList.add('on');
    return true;
  }

  function wireClicks() {
    document.addEventListener('click', function (e) {
      var t = e.target;
      /* بطاقة مرجع */
      var ref = t.closest && t.closest('sup a[href^="#r"], sup a[href^="#ref"], a.cn[href^="#r"]');
      if (ref && !ref.closest('#refs')) {
        if (refCard(ref)) { e.preventDefault(); e.stopPropagation(); }
        return;
      }
      if (!t.closest || !t.closest('#csheet')) hideSheet();
      /* لينك داخلي: يفتح القسم اللي جواه */
      var a = t.closest && t.closest('a[href^="#"]');
      if (a && !a.closest('#csheet') && a.getAttribute('href').length > 1) {
        var id = a.getAttribute('href').slice(1);
        if (document.getElementById(id)) { e.preventDefault(); openTarget(id); }
      }
    }, true);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') hideSheet(); });
  }

  /* ------------------------------------------------------ تكبير الصورة */
  function wireLightbox() {
    var d = document.getElementById('lb');
    if (!d || !d.showModal) return;
    var im = d.querySelector('img'), cap = d.querySelector('p');
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (t.tagName === 'IMG' && t.closest('.fig, .pa-photo')) {
        im.src = t.currentSrc || t.src; im.alt = t.alt || '';
        var f = t.closest('figure');
        var c = f && f.querySelector('figcaption');
        cap.textContent = c ? c.innerText : '';
        d.showModal();
      } else if (t === d || (t.tagName === 'BUTTON' && d.contains(t))) d.close();
    });
  }

  /* --------------------------------------- زر صوت لكل قسم (لو الصوت موجود) */
  function wireAudio() {
    if (!document.getElementById('au')) return;               /* مفيش مشغّل = مفيش أزرار */
    var ICON = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15a1 1 0 001.5.86l12-7.5a1 1 0 000-1.72l-12-7.5A1 1 0 007 4.5z"/></svg>';
    secs().forEach(function (d) {
      var key = d.getAttribute('data-audio') || d.id;
      if (!key) return;
      var body = d.querySelector('.body, .pa-sec-body');
      if (!body) return;
      /* لو القسم فيه زرار صوت بأي شكل، منحقنش حاجة: الزرار بيقول اسمه بنفسه */
      if (document.querySelector('.lbtn, .pa-listen')) return;   /* الصفحة عندها زرار صوت أو حالة «قريبًا» — منحقنش */
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'lbtn';
      b.setAttribute('data-s', key);
      var t = d.querySelector('.pa-sec-t, .t, summary');
      b.setAttribute('data-title', t ? (t.textContent || '').replace(/\s+/g, ' ').trim() : key);
      b.innerHTML = ICON + '<span>استمع لهذا القسم</span> <small>صوت اصطناعي</small>';
      body.insertBefore(b, body.firstChild);
      /* الزرار يظهر لما الملف يرجع ٢٠٠ بس — مش وعد، وملف */
      var probe = b.getAttribute('data-src') || (location.pathname.replace(/[^/]*$/, '') + 'audio/' + key + '-1.mp3');
      fetch(probe, {method:'HEAD'}).then(function(r){ if(!r.ok) b.remove(); }).catch(function(){ b.remove(); });
    });
  }

  function init() {
    wireTools(); wireClicks(); wireLightbox(); wireAudio();
    if (location.hash) setTimeout(function () { openTarget(location.hash.slice(1)); }, 60);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
