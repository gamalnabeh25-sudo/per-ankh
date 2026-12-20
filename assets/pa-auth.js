/* بر عنخ — حساب المستخدم على كل صفحة.
 *
 * المشكلة التي بُني من أجلها: زرار «حسابي» في صفحات المواقع والملوك كان
 * <a href="/?account=1"> — يدوس عليه الزائر فيرجع للرئيسية ويخرج من الصفحة
 * التي كان يقرأها. والحساب أصلًا غير موجود على تلك الصفحات.
 *
 * ما يفعله هذا الملف:
 *   1. يقرأ الجلسة من supabase (نفس مشروع الموقع، والجلسة محفوظة في
 *      localStorage على نفس الدومين، فتستمر وانت تنتقل بين الصفحات).
 *   2. يرسم الاسم في #paAcc إذا كان مسجلًا، و«حسابي» إذا لم يكن.
 *   3. يفتح مودال الدخول في نفس الصفحة — بلا انتقال ولا تغيير في الـURL.
 *
 * لا يبني نسخة ثانية من منطق الحساب: يستخدم نفس مشروع supabase ونفس
 * publishable key الموجودين في page-community.js.
 */
(function () {
  'use strict';

  var SUPABASE_URL = 'https://cmhxfkkxlijjvjgvqctj.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_iTQCxO9-vnDJIiksePF5Hg_yrQbcsFA';
  var SB_SRC = '/assets/vendor/supabase.min.js';

  var acc = document.getElementById('paAcc');
  if (!acc) return;

  var sb = null;
  var user = null;

  function loadSb(cb) {
    if (window.supabase && window.supabase.createClient) return cb();
    var s = document.createElement('script');
    s.src = SB_SRC;
    s.onload = cb;
    s.onerror = function () { cb(new Error('supabase failed to load')); };
    document.head.appendChild(s);
  }

  function paint() {
    if (!user) {
      acc.textContent = acc.getAttribute('data-ar') || 'حسابي';
      acc.setAttribute('aria-label', 'فتح حساب المستخدم');
      return;
    }
    var name = user.user_metadata && user.user_metadata.display_name
      ? user.user_metadata.display_name
      : (user.email || '').split('@')[0];
    acc.textContent = name || 'حسابي';
    acc.setAttribute('aria-label', 'حسابي: ' + (user.email || ''));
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
      '<div style="background:#0d1a24;border:1px solid #b9985c;border-radius:14px;'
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
    d.addEventListener('click', function (e) { if (e.target === d) close(); });
    d.querySelector('#paAuthClose').addEventListener('click', close);
    return d;
  }

  function close() {
    var d = document.getElementById('paAuthModal');
    if (d) d.style.display = 'none';
  }

  function body() {
    var b = document.getElementById('paAuthBody');
    if (user) {
      b.innerHTML = '<p style="margin:0 0 14px">مسجل الدخول باسم <strong></strong></p>'
        + '<button type="button" id="paAuthOut" style="background:#b9985c;color:#14100a;'
        + 'border:0;border-radius:8px;padding:10px 16px;font:inherit;cursor:pointer">'
        + 'تسجيل الخروج</button>';
      b.querySelector('strong').textContent = user.email || '';
      b.querySelector('#paAuthOut').addEventListener('click', function () {
        sb.auth.signOut().then(function () { user = null; paint(); body(); });
      });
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
      + '<button type="button" id="paAuthGo" style="background:#b9985c;color:#14100a;border:0;'
      + 'border-radius:8px;padding:10px 18px;font:inherit;cursor:pointer">تسجيل الدخول</button>'
      + '<p id="paAuthMsg" style="color:#e0a3a3;margin:12px 0 0;min-height:1.2em"></p>';
    var go = function () {
      var email = b.querySelector('#paAuthEmail').value.trim();
      var pass = b.querySelector('#paAuthPass').value;
      var msg = b.querySelector('#paAuthMsg');
      if (!email || !pass) { msg.textContent = 'اكتب البريد وكلمة المرور.'; return; }
      msg.textContent = 'جارٍ الدخول…';
      sb.auth.signInWithPassword({ email: email, password: pass }).then(function (r) {
        if (r.error) { msg.textContent = r.error.message; return; }
        user = r.data.user; paint(); body();
      });
    };
    b.querySelector('#paAuthGo').addEventListener('click', go);
    b.querySelector('#paAuthPass').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') go();
    });
  }

  acc.addEventListener('click', function (e) {
    e.preventDefault();
    var d = modal();
    body();
    d.style.display = 'flex';
    var f = d.querySelector('#paAuthEmail');
    if (f) f.focus();
  });

  loadSb(function (err) {
    if (err || !window.supabase || !window.supabase.createClient) return;
    sb = window.supabase.createClient(SUPABASE_URL, SUPABASE_KEY);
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
