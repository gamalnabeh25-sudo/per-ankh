/* بر عنخ — عميل الحساب الوحيد على الصفحة + زرار «حسابي» في الهيدر.
 *
 * مسؤول عن شيئين فقط:
 *   1. عميل supabase الوحيد على الصفحة (window.PASB / window.PASB_READY).
 *   2. زرار الهيدر: يرسم الاسم والأفاتار، والدوس يفتح بانل الحساب الكامل
 *      في نفس الصفحة — بلا انتقال ولا دخول تاني.
 *
 * البانل نفسه في assets/pa-account.js: المكوّن الكامل المنقول من الرئيسية.
 * لا بانل مختصر هنا ولا fallback.
 */
(function () {
  'use strict';

  var SUPABASE_URL = 'https://cmhxfkkxlijjvjgvqctj.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_iTQCxO9-vnDJIiksePF5Hg_yrQbcsFA';
  var SB_SRC = '/assets/vendor/supabase.min.js';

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

  function initials() {
    var n = displayName().trim();
    if (!n) return '؟';
    var parts = n.split(/\s+/);
    return (parts[0][0] || '') + (parts.length > 1 ? parts[parts.length - 1][0] || '' : '');
  }

  function openPanel() {
    if (window.PAAccount && window.PAAccount.open) { window.PAAccount.open(); return; }
    if (window.PASB_READY) window.PASB_READY.then(function () {
      if (window.PAAccount && window.PAAccount.open) window.PAAccount.open();
    });
  }

  function paint(name, url) {
    if (!acc) return;
    if (!user) {
      acc.textContent = acc.getAttribute('data-ar') || 'حسابي';
      acc.setAttribute('aria-label', 'فتح حساب المستخدم');
      return;
    }
    var label = name || displayName();
    acc.textContent = '';
    acc.setAttribute('aria-label', 'حسابي: ' + (user.email || label));
    acc.style.display = 'inline-flex';
    acc.style.alignItems = 'center';
    acc.style.gap = '7px';

    var av = document.createElement('span');
    av.setAttribute('aria-hidden', 'true');
    av.style.cssText = 'width:22px;height:22px;border-radius:50%;overflow:hidden;flex:0 0 auto;'
      + 'display:inline-flex;align-items:center;justify-content:center;background:#725832;'
      + 'color:#fff5df;font-size:10px;line-height:1';
    var u = url || (user.user_metadata && (user.user_metadata.avatar_url || user.user_metadata.picture));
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

  /* لو البانل عرّف المستخدم قبل هذا الملف، نتبنّاه */
  if (window.__paPendingUser !== undefined) {
    user = window.__paPendingUser || null;
    paint();
  }

  if (acc) {
    acc.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      openPanel();
    });
  }

  document.addEventListener('perankh:auth', function (e) {
    /* حدث من غير detail.user مش رأي في المستخدم — بيتجاهل.
       الرئيسية كانت بتبعت حدث فاضي، فكان بيمسح المستخدم ويرجّع «حسابي». */
    if (!e.detail || !('user' in e.detail)) return;
    user = e.detail.user || null;
    paint();
  });

  window.PASB_READY.then(function (client) {
    if (!client) return;
    sb = client;
    function readSession(attempt) {
      sb.auth.getSession().then(function (r) {
        var u = (r.data && r.data.session && r.data.session.user) || null;
        if (u) { if (u !== user) { user = u; paint(); } return; }
        if (attempt < 6) setTimeout(function () { readSession(attempt + 1); }, 800);
        /* لا نمسح مستخدما عرفه البانل: getSession قد ترجع null لحظة،
           ومسحها هنا هو اللي كان بيرجع الهيدر لحسابي على الرئيسية. */
        else if (!user) paint();
      });
    }
    readSession(0);
    sb.auth.onAuthStateChange(function (_e, session) {
      var u = (session && session.user) || null;
      if (u !== user) { user = u; paint(); }
    });
  });
})();
