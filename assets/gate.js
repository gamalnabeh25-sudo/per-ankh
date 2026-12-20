/* Per Ankh — بوابة الميزات للمسجلين (soft gate)
   ترسم شارة قفل صغيرة على الميزات المخصّصة للمسجلين، وتنقل الزائر إلى /?account=1 عند الضغط،
   وتخفي الشارات بعد تسجيل الدخول، وترسل نتيجة تمرين الأكاديمية إلى award_quiz_points. */
(function () {
  var SUPA_URL = 'https://cmhxfkkxlijjvjgvqctj.supabase.co';
  var SUPA_KEY = 'sb_publishable_iTQCxO9-vnDJIiksePF5Hg_yrQbcsFA';
  var REF = 'cmhxfkkxlijjvjgvqctj';
  var TOKEN_KEY = 'sb-' + REF + '-auth-token';
  var TARGETS = ['#digital-lab', '#interactive-lab', '#academy-courses', '#hiero-academy'];
  var state = { known: false, member: false, client: null, drawn: false };

  function client() {
    if (state.client) return state.client;
    try { if (typeof sb !== 'undefined' && sb && sb.auth) { state.client = sb; return sb; } } catch (e) {}
    if (window.__paGateSb) { state.client = window.__paGateSb; return state.client; }
    if (window.supabase && window.supabase.createClient) {
      try {
        window.__paGateSb = window.supabase.createClient(SUPA_URL, SUPA_KEY);
        state.client = window.__paGateSb;
        return state.client;
      } catch (e) {}
    }
    return null;
  }

  /* الصفحة اللي بتطلب مكتبة الحسابات لازم يكون عندها المكتبة.
     لو اللينك موجود والمكتبة مش موجودة، ده عطل — مش صفحة من غير مكتبة. */
  function libraryExpected() {
    try {
      return !!document.querySelector('script[src*="supabase"], link[rel="preload"][href*="supabase"]');
    } catch (e) { return false; }
  }

  /* على الصفحات التي لا تُحمّل مكتبة الحسابات، نكتفي بوجود جلسة محفوظة في هذا الجهاز. */
  function storedSession() {
    try {
      var raw = localStorage.getItem(TOKEN_KEY);
      if (!raw) return false;
      var v = JSON.parse(raw);
      if (Array.isArray(v)) v = v[v.length - 1];
      if (!v || typeof v !== 'object') return false;
      if (v.refresh_token) return true;
      if (v.expires_at && v.expires_at * 1000 < Date.now()) return false;
      return !!v.access_token;
    } catch (e) { return false; }
  }

  function resolve() {
    var c = client();
    if (c && c.auth && c.auth.getSession) {
      try {
        c.auth.getSession().then(function (r) {
          state.member = !!(r && r.data && r.data.session);
          state.known = true;
          apply();
        }).catch(function () {
          state.member = storedSession();
          state.known = true;
          apply();
        });
        return;
      } catch (e) {}
    }
    if (libraryExpected()) {
      // The page names the library and it is not there: the gate cannot know who the
      // visitor is, so it must not guess. A stored session is not proof of membership
      // on a page that was supposed to verify it.
      state.member = false;
      state.known = true;
      state.broken = true;
      apply();
      return;
    }
    state.member = storedSession();
    state.known = true;
    apply();
  }

  function chip(inline) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'pa-gate-chip' + (inline ? ' pa-gate-inline' : '');
    b.setAttribute('aria-label', 'ميزة للمسجلين فقط. اضغط لإنشاء حساب أو تسجيل الدخول.');
    b.title = 'ميزة للمسجلين: أنشئ حسابًا مجانيًا أو سجّل الدخول لفتحها.';
    b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<rect x="4.2" y="10.4" width="15.6" height="9.6" rx="2.2"></rect>' +
      '<path d="M7.8 10.4V7.9a4.2 4.2 0 0 1 8.4 0v2.5"></path>' +
      '<circle cx="12" cy="15.2" r="1.35" fill="currentColor" stroke="none"></circle></svg>' +
      '<span>للمسجلين</span>';
    b.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      location.href = '/?account=1';
    });
    return b;
  }

  function panel(label) {
    var w = document.createElement('div');
    w.className = 'pa-lock-panel';
    w.setAttribute('role', 'region');
    var card = document.createElement('div');
    card.className = 'pa-lock-card';
    card.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<rect x="4.2" y="10.4" width="15.6" height="9.6" rx="2.2"></rect>' +
      '<path d="M7.8 10.4V7.9a4.2 4.2 0 0 1 8.4 0v2.5"></path>' +
      '<circle cx="12" cy="15.2" r="1.35" fill="currentColor" stroke="none"></circle></svg>' +
      '<strong></strong><p>هذا القسم مفتوح للأعضاء المسجلين. التسجيل مجاني ويحفظ تقدمك على حسابك من أي جهاز.</p>';
    card.querySelector('strong').textContent = label;
    var a = document.createElement('a');
    a.className = 'pa-lock-btn';
    a.href = '/?account=1';
    a.textContent = 'سجّل الدخول أو أنشئ حسابًا';
    card.appendChild(a);
    w.appendChild(card);
    return w;
  }

  function lockSections(locked) {
    TARGETS.forEach(function (sel) {
      var host = document.querySelector(sel);
      if (!host) return;
      host.classList.add('pa-gate-host');
      var existing = host.querySelector(':scope > .pa-lock-panel');
      if (locked) {
        host.classList.add('pa-locked');
        if (!existing) {
          var h = host.querySelector('h2, h3');
          host.insertBefore(panel(h ? h.textContent.trim().slice(0, 60) : 'قسم للمسجلين'), host.firstChild);
        }
        Array.prototype.forEach.call(host.children, function (c) {
          if (!c.classList.contains('pa-lock-panel')) { c.setAttribute('inert', ''); c.setAttribute('aria-hidden', 'true'); }
        });
      } else {
        host.classList.remove('pa-locked');
        if (existing) existing.remove();
        Array.prototype.forEach.call(host.children, function (c) { c.removeAttribute('inert'); c.removeAttribute('aria-hidden'); });
      }
    });
  }

  function draw() {
    if (state.drawn) return;
    state.drawn = true;
    /* لا شارة «للمسجلين» على شريط الاستماع ولا في المشغّل: الصوت مفتوح. */
  }

  function apply() {
    state.drawn = false;
    draw();
    if (state.broken && !state.said) {
      state.said = true;
      try {
        var n = document.createElement('p');
        n.className = 'pa-gate-broken';
        n.setAttribute('role', 'status');
        n.textContent = 'تعذر تحميل مكتبة الحسابات، فمش قادرين نتأكد من تسجيل الدخول. حدّث الصفحة، ولو المشكلة كملت قوللنا.';
        (document.querySelector('main') || document.body).appendChild(n);
      } catch (e) {}
    }
    document.documentElement.classList.toggle('pa-member', !!state.member);
    lockSections(!state.member);
    if (state.known) document.dispatchEvent(new CustomEvent('perankh:gate'));
  }

  /* الصوت مفتوح للزائر غير المسجل: التعليق جزء من محتوى الصفحة، لا ميزة أعضاء.
     البوابة باقية على الأقسام الأربعة (المعمل الرقمي، المعمل التفاعلي، أكاديمية بر عنخ،
     أكاديمية الهيروغليفية) وعلى نقاط الاختبارات، وليس على الاستماع. */

  function awardQuiz(correct, total) {
    if (!state.member) return false;
    var c = client();
    if (!c || !c.rpc) return false;
    try {
      var p = c.rpc('award_quiz_points', { p_correct: correct, p_total: total });
      if (p && p.catch) p.catch(function () {});
      return true;
    } catch (e) { return false; }
  }

  window.PA_GATE = {
    isMember: function () { return !!state.member; },
    ready: function () { return !!state.known; },
    awardQuiz: awardQuiz,
    client: client,
    refresh: resolve
  };

  function boot() { lockSections(!storedSession()); resolve(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
  document.addEventListener('perankh:auth', function () { resolve(); });
  window.addEventListener('load', function () {
    setTimeout(function () { if (!state.known) resolve(); else apply(); }, 1200);
  });
})();
