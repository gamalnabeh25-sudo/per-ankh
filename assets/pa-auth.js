/* بر عنخ — عميل الحساب الوحيد على الصفحة + زرار «حسابي».
 *
 * المشكلة التي بُني من أجلها: زرار «حسابي» كان <a href="/?account=1">، يدوس
 * عليه الزائر فيرجع للرئيسية ويخرج من الصفحة التي كان يقرأها.
 *
 * والخطأ الثاني الذي أصلحه هذا الملف: كل سكربت كان بيعمل عميل supabase بتاعه.
 * عميلين على نفس الصفحة بيتشاركوا نفس مفتاح التخزين sb-<ref>-auth-token،
 * وكل واحد بيجدّد الـrefresh token فيلغي بتاع التاني، والجلسة بتقع.
 * الآن: عميل واحد، يتعمل هنا مرة واحدة، ويتشارك عبر window.PASB
 * و window.PASB_READY. أي سكربت تاني لازم يستخدمهم بدل ما يعمل عميل جديد.
 *
 * ما يفعله:
 *   1. يعمل عميل supabase مرة واحدة ويعرضه.
 *   2. غير مسجل: «حسابي» في #paAcc، والدوس يفتح مودال الدخول في نفس الصفحة.
 *   3. مسجل: أفاتار + الاسم + ▾، والدوس يفتح منيو (حسابي · خروج).
 *   4. الخروج مش بيتنادى لوحده أبدًا — بس من زرار «خروج» وبعد تأكيد.
 */
(function () {
  'use strict';

  var SUPABASE_URL = 'https://cmhxfkkxlijjvjgvqctj.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_iTQCxO9-vnDJIiksePF5Hg_yrQbcsFA';
  var SB_SRC = '/assets/vendor/supabase.min.js';
  var GOLD = '#b9985c';
  var INK = '#14100a';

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
  if (!acc) return;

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

  function paint() {
    if (!acc) return;
    closeMenu();
    if (!user) {
      acc.textContent = acc.getAttribute('data-ar') || 'حسابي';
      acc.setAttribute('aria-label', 'فتح حساب المستخدم');
      acc.setAttribute('aria-expanded', 'false');
      acc.removeAttribute('aria-haspopup');
      return;
    }
    var name = displayName();
    acc.textContent = '';
    acc.setAttribute('aria-label', 'حسابي: ' + (user.email || name));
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
    var url = avatarUrl();
    if (url) {
      var img = document.createElement('img');
      img.src = url;
      img.alt = '';
      img.style.cssText = 'width:100%;height:100%;object-fit:cover;display:block';
      img.onerror = function () { av.textContent = initials(); };
      av.appendChild(img);
    } else {
      av.textContent = initials();
    }

    var nm = document.createElement('span');
    nm.textContent = name;
    nm.style.cssText = 'max-width:9em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap';

    var car = document.createElement('span');
    car.setAttribute('aria-hidden', 'true');
    car.textContent = '▾';
    car.style.cssText = 'font-size:10px;opacity:.85';

    acc.appendChild(av);
    acc.appendChild(nm);
    acc.appendChild(car);
  }

  function closeMenu() {
    var m = document.getElementById('paAccMenu');
    if (m) m.parentNode.removeChild(m);
    if (acc) acc.setAttribute('aria-expanded', 'false');
  }

  function menu() {
    var old = document.getElementById('paAccMenu');
    if (old) { closeMenu(); return null; }
    var m = document.createElement('div');
    m.id = 'paAccMenu';
    m.setAttribute('role', 'menu');
    m.style.cssText = 'position:fixed;z-index:10000;min-width:150px;background:#0d1a24;'
      + 'border:1px solid ' + GOLD + ';border-radius:10px;padding:6px;'
      + 'box-shadow:0 10px 28px rgba(0,0,0,.45);direction:rtl;text-align:right;'
      + 'font-family:inherit;font-size:14px';
    var items = [
      { id: 'paAccMe', label: 'حسابي', fn: openAccount },
      { id: 'paAccOut', label: 'خروج', fn: signOut }
    ];
    items.forEach(function (it) {
      var b = document.createElement('button');
      b.type = 'button';
      b.id = it.id;
      b.setAttribute('role', 'menuitem');
      b.textContent = it.label;
      b.style.cssText = 'display:block;width:100%;text-align:right;background:none;border:0;'
        + 'color:#e8eef2;font:inherit;padding:9px 10px;border-radius:7px;cursor:pointer';
      b.addEventListener('mouseenter', function () { b.style.background = '#16283a'; });
      b.addEventListener('mouseleave', function () { b.style.background = 'none'; });
      b.addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); it.fn(); });
      m.appendChild(b);
    });
    document.body.appendChild(m);
    var r = acc.getBoundingClientRect();
    var mw = m.offsetWidth;
    var left = Math.max(8, Math.min(r.right - mw, window.innerWidth - mw - 8));
    m.style.top = (r.bottom + 6) + 'px';
    m.style.left = left + 'px';
    acc.setAttribute('aria-expanded', 'true');
    return m;
  }

  /* الخروج: بس من هنا، وبس بعد تأكيد. لا استدعاء ضمني في أي مكان. */
  function signOut() {
    closeMenu();
    if (!sb) return;
    var ok = true;
    try { ok = window.confirm('تسجيل الخروج من حساب بر عنخ؟'); } catch (e) { ok = true; }
    if (!ok) return;
    sb.auth.signOut().then(function () { user = null; paint(); closeModal(); });
  }

  function modal() {
    var old = document.getElementById('paAuthModal');
    if (old) return old;
    var d = document.createElement('div');
    d.id = 'paAuthModal';
    d.setAttribute('role', 'dialog');
    d.setAttribute('aria-modal', 'true');
    d.setAttribute('aria-label', 'حساب بر عنخ');
    d.style.cssText = 'position:fixed;inset:0;z-index:9999;display:none;align-items:center;'
      + 'justify-content:center;background:rgba(4,10,16,.78);padding:16px';
    d.innerHTML =
      '<div style="background:#0d1a24;border:1px solid ' + GOLD + ';border-radius:14px;'
      + 'max-width:420px;width:100%;padding:22px;color:#e8eef2;font-family:inherit;'
      + 'direction:rtl;text-align:right">'
      + '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px">'
      + '<strong style="font-size:1.05rem">حساب بر عنخ</strong>'
      + '<button type="button" id="paAuthClose" aria-label="إغلاق" '
      + 'style="background:none;border:0;color:#b9c6cf;font-size:1.4rem;cursor:pointer">✕</button>'
      + '</div>'
      + '<div id="paAuthBody"></div>'
      + '</div>';
    document.body.appendChild(d);
    d.addEventListener('click', function (e) { if (e.target === d) closeModal(); });
    d.querySelector('#paAuthClose').addEventListener('click', closeModal);
    return d;
  }

  function closeModal() {
    var d = document.getElementById('paAuthModal');
    if (d) d.style.display = 'none';
  }

  function openAccount() {
    closeMenu();
    var d = modal();
    body();
    d.style.display = 'flex';
  }

  function body() {
    var b = document.getElementById('paAuthBody');
    if (!b) return;
    if (user) {
      b.innerHTML = '<p style="margin:0 0 14px">مسجل الدخول باسم <strong></strong></p>'
        + '<button type="button" id="paAuthOut" style="background:' + GOLD + ';color:' + INK + ';'
        + 'border:0;border-radius:8px;padding:10px 16px;font:inherit;cursor:pointer">'
        + 'تسجيل الخروج</button>';
      b.querySelector('strong').textContent = user.email || displayName() || '';
      b.querySelector('#paAuthOut').addEventListener('click', signOut);
      return;
    }
    b.innerHTML =
      '<label style="display:block;margin-bottom:6px">البريد الإلكتروني</label>'
      + '<input id="paAuthEmail" type="email" autocomplete="email" dir="ltr" '
      + 'style="width:100%;box-sizing:border-box;padding:10px;border-radius:8px;'
      + 'border:1px solid #3a4a56;background:#0a141c;color:#e8eef2;font:inherit;margin-bottom:12px">'
      + '<label style="display:block;margin-bottom:6px">كلمة المرور</label>'
      + '<input id="paAuthPass" type="password" autocomplete="current-password" dir="ltr" '
      + 'style="width:100%;box-sizing:border-box;padding:10px;border-radius:8px;'
      + 'border:1px solid #3a4a56;background:#0a141c;color:#e8eef2;font:inherit;margin-bottom:14px">'
      + '<button type="button" id="paAuthGo" style="background:' + GOLD + ';color:' + INK + ';border:0;'
      + 'border-radius:8px;padding:10px 18px;font:inherit;cursor:pointer">تسجيل الدخول</button>'
      + '<p id="paAuthMsg" style="color:#e0a3a3;margin:12px 0 0;min-height:1.2em"></p>';
    var go = function () {
      var email = b.querySelector('#paAuthEmail').value.trim();
      var pass = b.querySelector('#paAuthPass').value;
      var msg = b.querySelector('#paAuthMsg');
      if (!email || !pass) { msg.textContent = 'اكتب البريد وكلمة المرور.'; return; }
      if (!sb) { msg.textContent = 'الحساب مش متاح دلوقتي. جرّب تحديث الصفحة.'; return; }
      msg.textContent = 'جارٍ الدخول…';
      sb.auth.signInWithPassword({ email: email, password: pass }).then(function (r) {
        if (r.error) { msg.textContent = r.error.message; return; }
        user = r.data.user; paint(); closeModal();
      });
    };
    b.querySelector('#paAuthGo').addEventListener('click', go);
    b.querySelector('#paAuthPass').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') go();
    });
  }

  acc.addEventListener('click', function (e) {
    e.preventDefault();
    e.stopPropagation();
    if (user) { menu(); return; }
    openAccount();
    var f = document.querySelector('#paAuthEmail');
    if (f) f.focus();
  });

  document.addEventListener('click', function (e) {
    var m = document.getElementById('paAccMenu');
    if (!m) return;
    if (m.contains(e.target) || acc.contains(e.target)) return;
    closeMenu();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    closeMenu();
    closeModal();
  });

  window.addEventListener('resize', closeMenu);
  window.addEventListener('scroll', closeMenu, { passive: true });

  window.PASB_READY.then(function (client) {
    if (!client) return;
    sb = client;
    sb.auth.getSession().then(function (r) {
      user = (r.data && r.data.session && r.data.session.user) || null;
      paint();
    });
    sb.auth.onAuthStateChange(function (_e, session) {
      user = (session && session.user) || null;
      paint();
    });
  });
})();
