/* بر عنخ — سكربت الشل الموحد. ملف واحد لكل الصفحات.
   كل عنصر بيتشيك قبل استخدامه: الصفحة اللي مفيهاش #paNote أو #paCrumb متكسرش. */
(function () {
  var K = 'perAnkhLanguage';
  var h = document.getElementById('pash'), nav = document.getElementById('panav'),
      mb = document.getElementById('paMenu'), lb = document.getElementById('paLang'),
      note = document.getElementById('paNote'), crumb = document.getElementById('paCrumb');
  if (!h) return;
  function closeM() { if (nav) nav.classList.remove('open'); if (mb) mb.setAttribute('aria-expanded', 'false'); }
  if (mb && nav) {
    mb.addEventListener('click', function (e) { e.stopPropagation(); var o = nav.classList.toggle('open'); mb.setAttribute('aria-expanded', String(o)); });
    nav.addEventListener('click', function (e) { if (e.target.closest('a')) closeM(); });
    document.addEventListener('click', function (e) { if (!h.contains(e.target)) closeM(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeM(); });
  }
  var hasEn = document.documentElement.getAttribute('data-en') === '1';
  function setL(l) {
    var en = l === 'en';
    h.setAttribute('dir', en ? 'ltr' : 'rtl');
    if (crumb) crumb.setAttribute('dir', en ? 'ltr' : 'rtl');
    if (lb) lb.textContent = en ? 'AR' : 'EN';
    document.querySelectorAll('#pash [data-ar]').forEach(function (a) { a.textContent = en ? a.dataset.en : a.dataset.ar; });
    if (note) note.hidden = !en;
  }
  if (!hasEn) { if (lb) lb.hidden = true; if (note) note.hidden = true; }
  var cur = 'ar';
  if (hasEn) { try { cur = localStorage.getItem(K) === 'en' ? 'en' : 'ar'; } catch (e) {} }
  setL(cur);
  if (lb) lb.addEventListener('click', function () {
    cur = cur === 'ar' ? 'en' : 'ar';
    try { localStorage.setItem(K, cur); } catch (e) {}
    setL(cur);
  });
  /* تعليم رابط القسم الحالي في القائمة */
  var here = location.pathname.replace(/index\.html$/, '');
  document.querySelectorAll('#panav a').forEach(function (a) {
    try {
      var u = new URL(a.href, location.href);
      if (u.pathname.replace(/index\.html$/, '') === here) a.classList.add('active');
    } catch (e) {}
  });
})();
