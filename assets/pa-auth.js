/* بر عنخ — عميل الحساب الوحيد على الصفحة + زرار «حسابي» في الهيدر.
 *
 * هذا الملف مسؤول عن شيئين فقط:
 *   1. عميل supabase الوحيد على الصفحة (window.PASB / window.PASB_READY).
 *   2. زرار الهيدر: يرسم الاسم والأفاتار، ويفتح بانل الحساب الكامل في مكانه.
 *
 * البانل نفسه ليس هنا: هو assets/pa-account.js — المكوّن الكامل المنقول من
 * الرئيسية (دخول · حساب جديد · Google · نسيت كلمة المرور · زائر · صورة ·
 * بايو · عام/خاص · حفظ · خروج). لا يوجد بانل مختصر ولا fallback.
 *
 * عميل واحد فقط: عميلان على نفس مفتاح التخزين يجدّدان نفس الـrefresh token
 * ويلغيان بعضهما فتقع الجلسة.
 */
(function () {
  'use strict';

  var SUPABASE_URL = 'https://cmhxfkkxlijjvjgvqctj.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_iTQCxO9-vnDJIiksePF5Hg_yrQbcsFA';
  var SB_SRC = '/assets/vendor/supabase.min.js';
  var GOLD = '#b9985c';

  /* ---------- عميل واحد للصفحة كلها ---------- */
  if (!window.PASB_READY) {
    window.PASB = window.PASB || null;
    window.PASB_READY = new Promise(function (resolve) {
      function make() {
        var lib = window.supabase;
        var build = lib && lib.createClient;
        if (typeof build !== 'function') { resolve(null); return; }
        if (!window.PASB) {
          try { window.PASB = build.call(lib, SUPABASE_URL, SUPABASE_KEY); }
          catch (e) { window.PASB = null; }
        }
        try { window.dispatchEvent(new Event('pa:sb-ready')); } catch (e) {}
        resolve(window.PASB);
      }
      if (window.supabase) { make(); return; }
      var s = document.createElement('script');
      s.src = SB_SRC;
      s.onload = make;
      s.onerror = function () { resolve(null); };
      document.head.appendChild(s);
    });
  }

  var acc = document.getElementById('paAcc');
  var sb = null;
  var user = null;

  function displayName() {
    if (!user) return '';
    var m = user.user_metadata || {};
    return m.display_name || m.full_name || m.name || (user.email || '').split('@')[0] || '';
  }

  function avatarUrl() {
    var m = (user && user.user_metadata) || {};
    return m.avatar_url || m.picture || '';
  }

  function initials() {
    var n = displayName().trim();
    if (!n) return '؟';
    var parts = n.split(/\s+/);
    return (parts[0][0] || '') + (parts.length > 1 ? parts[parts.length - 1][0] || '' : '');
  }

  function closeMenu() {}

  function openPanel() {
    closeMenu();
    if (window.PAAccount && window.PAAccount.open) { window.PAAccount.open(); return; }
    /* الموديول لم يُحمّل بعد: ننتظر العميل ثم نفتح */
    if (window.PASB_READY) window.PASB_READY.then(function () {
      if (window.PAAccount && window.PAAccount.open) window.PAAccount.open();
    });
  }

  

  

  /* الرسم في الهيدر. البانل بينده هذه الدالة بعد أي تغيير في الحساب. */
  function paint(name, url) {
    if (!acc) return;
    closeMenu();
    if (!user) {
      acc.textContent = acc.getAttribute('data-ar') || 'حسابي';
      acc.setAttribute('aria-label', 'فتح حساب المستخدم');
      acc.setAttribute('aria-expanded', 'false');
      acc.removeAttribute('aria-haspopup');
      return;
    }
    var label = name || displayName();
    acc.textContent = '';
    acc.setAttribute('aria-label', 'حسابي: ' + (user.email || label));
    acc.setAttribute('aria-haspopup', 'true');
    acc.setAttribute('aria-expanded', 'false');
    acc.style.display = 'inline-flex';
    acc.style.alignItems = 'center';
    acc.style.gap = '7px';

    var av = document.createElement('span');
    av.setAttribute('aria-hidden', 'true');
    av.style.cssText = 'width:22px;height:22px;border-radius:50%;overflow:hidden;flex:0 0 auto;'
      + 'display:inline-flex;align-items:center;justify-content:center;background:#725832;'
      + 'color:#fff5df;font-size:10px;line-height:1';
    var u = url || avatarUrl();
    if (u && window.paAv && window.paAv.src) {
      var img = document.createElement('img');
      img.src = window.paAv.src(u);
      img.alt = '';
      img.style.cssText = 'width:100%;height:100%;object-fit:cover;display:block';
      img.onerror = function () { av.textContent = initials(); };
      av.appendChild(img);
    } else {
      av.textContent = initials();
    }

    var nm = document.createElement('span');
    nm.textContent = label;
    nm.style.cssText = 'max-width:9em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap';

    var car = document.createElement('span');
    car.setAttribute('aria-hidden', 'true');
    car.textContent = '▾';
    car.style.cssText = 'font-size:10px;opacity:.85';

    acc.appendChild(av);
    acc.appendChild(nm);
    acc.appendChild(car);
  }

  window.PAAuth = {
    paint: paint,
    setUser: function (u) { user = u || null; paint(); },
    getUser: function () { return user; }
  };

  if (acc) {
    acc.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      openPanel();
    });
    document.addEventListener('click', function (e) {
      var m = document.getElementById('paAccMenu');
      if (!m) return;
      if (m.contains(e.target) || acc.contains(e.target)) return;
      closeMenu();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeMenu();
    });
    window.addEventListener('resize', closeMenu);
    window.addEventListener('scroll', closeMenu, { passive: true });
  }

  /* الحالة تصل من البانل عبر perankh:auth، والجلسة تُقرأ مرة عند الإقلاع. */
  document.addEventListener('perankh:auth', function (e) {
    var u = e.detail && e.detail.user;
    user = u || null;
    paint();
  });

  window.PASB_READY.then(function (client) {
    if (!client) return;
    sb = client;
    function readSession(attempt) {
      sb.auth.getSession().then(function (r) {
        var u = (r.data && r.data.session && r.data.session.user) || null;
        if (u) { if (u !== user) { user = u; paint(); } return; }
        /* الجلسة قد تُستعاد بعد لحظة من تحميل الصفحة: محاولة تانية قبل ما نقول «حسابي» */
        if (attempt < 2) setTimeout(function () { readSession(attempt + 1); }, 1200);
        else if (user) { user = null; paint(); }
      });
    }
    readSession(0);
    sb.auth.onAuthStateChange(function (_e, session) {
      var u = (session && session.user) || null;
      if (u !== user) { user = u; paint(); }
    });
  });
})();
