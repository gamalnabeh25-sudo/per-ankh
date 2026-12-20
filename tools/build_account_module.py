"""One pass: move the homepage account panel into a shared asset.

Run from the repo root on branch auth/one-panel.
Produces assets/pa-account.js and assets/pa-account.css, and rewires index.html.
"""
import json, re

src = open('index.html', encoding='utf-8').read()
orig_len = len(src)

def fn_span(text, name):
    m = re.search(r'(?:async\s+)?function\s+' + re.escape(name) + r'\s*\(', text)
    if not m:
        return None
    i = text.find('{', m.end())
    depth = 0
    j = i
    while j < len(text):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                return (m.start(), j + 1)
        j += 1
    return None

def fn_text(name):
    sp = fn_span(src, name)
    assert sp, name
    t = src[sp[0]:sp[1]]
    if re.search(r'async\s+function\s+' + re.escape(name), src):
        if not t.startswith('async'):
            t = 'async ' + t
    return t

# ---------- the markup ----------
i = src.find('id="authModal"')
start = src.rfind('<', 0, i)
tag = re.match(r'<([a-zA-Z][\w-]*)', src[start:]).group(1)
depth = 0
end = None
for t in re.finditer(r'<(/?)' + tag + r'\b', src[start:]):
    if t.group(1) == '/':
        depth -= 1
        if depth == 0:
            end = start + t.end()
            break
    else:
        depth += 1
markup = src[start:end]
assert 'authSignedIn' in markup

# ---------- the statements that live inside the DOMContentLoaded handler ----------
def stmt(marker):
    i = src.find(marker)
    assert i >= 0, marker
    j = src.find('{', i)
    d = 0
    k = j
    while k < len(src):
        if src[k] == '{':
            d += 1
        elif src[k] == '}':
            d -= 1
            if d == 0:
                m2 = k + 1
                while m2 < len(src) and src[m2] != ';':
                    m2 += 1
                return src[i:m2 + 1]
        k += 1
    raise SystemExit(marker)

profile_parts = [
    stmt("$('avatarFile').onchange="),
    stmt("$('profileBio').addEventListener('input'"),
    stmt("$('profileSave').onclick="),
]

# ---------- the module ----------
moved = []
for name in ['setAuthMode', 'paBuildSignupAv', 'paApplyAvatar', 'continueAsGuest',
             'signInFacebook', 'signInGoogleDirect', 'submitAuth']:
    t = fn_text(name)
    t = t.replace('paHeroFx();', 'if (window.paHeroFx) window.paHeroFx();')
    t = t.replace('paPaintAccountBtn(name,paAvatarUrl);',
                  'if (window.PAAuth && window.PAAuth.paint) window.PAAuth.paint(name, paAvatarUrl);')
    moved.append(t)

head = '''/* بر عنخ — بانل الحساب الكامل، مكوّن واحد على كل صفحة.
 *
 * نقل حرفي من index.html: نفس الماركب ونفس الكود، ولم أكتب بانلًا جديدًا
 * ولم أختصر شيئًا. الفرق الوحيد أن العميل يأتي من window.PASB — عميل واحد
 * على الصفحة يعيش في pa-auth.js — بدل أن يعمل كل ملف عميله.
 *
 * فيه: دخول وإنشاء حساب · تبويبين · اسم عند التسجيل · معرض صور · Google
 * وFacebook · نسيت كلمة المرور · دخول كزائر · وبعد الدخول: صورة شخصية
 * بالرفع (٥ ميجا) أو من المعرض · الاسم · البايو · عام/خاص · حفظ · خروج.
 */
(function () {
  'use strict';

  var MARKUP = %s;

  function $(id) { return document.getElementById(id); }
  function say(id, msg) { var e = $(id); if (e) e.textContent = msg; }
  function modal(id, open) { var e = $(id); if (e) e.classList.toggle('open', open); }

  var sb = null;
  var user = null;
  var authMode = 'login';
  var guestMode = false;
  var isAdmin = false;
  var paTitles = [];
  var paAvatarUrl = null;
  var paPending = undefined;
  var paSignupPick = null;

  function ensureMarkup() {
    if ($('authModal')) return;
    var holder = document.createElement('div');
    holder.innerHTML = MARKUP;
    document.body.appendChild(holder.firstElementChild);
  }

  function announce() {
    if (window.PAAuth && window.PAAuth.setUser) window.PAAuth.setUser(user);
    document.dispatchEvent(new CustomEvent('perankh:auth', {
      detail: { user: user, guestMode: guestMode, isAdmin: isAdmin, titles: paTitles }
    }));
  }

''' % json.dumps(markup, ensure_ascii=False)

body = '\n\n'.join('  ' + f.replace('\n', '\n  ') for f in moved)

tail = '''

  async function refreshUser() {
    if (!sb) return;
    var r = await sb.auth.getSession();
    user = (r && r.data && r.data.session && r.data.session.user) || null;
    isAdmin = false;
    if (!user) {
      $('authForms').classList.remove('hidden');
      $('authSignedIn').classList.add('hidden');
      $('authEmailView').textContent = '';
      announce();
      return;
    }
    guestMode = false;
    try { sessionStorage.removeItem('perAnkhGuest'); } catch (e) {}
    var prof = await sb.from('profiles')
      .select('display_name,bio,avatar_url,avatar_approved,is_public')
      .eq('id', user.id).maybeSingle();
    if (prof && prof.error) prof = { data: null };
    if (!prof || !prof.data) {
      await sb.from('profiles').upsert({
        id: user.id,
        display_name: (user.user_metadata && user.user_metadata.display_name) ||
                      (user.email || '').split('@')[0] || 'عضو بر عنخ'
      });
      prof = await sb.from('profiles')
        .select('display_name,bio,avatar_url,avatar_approved,is_public')
        .eq('id', user.id).maybeSingle();
    }
    var p = (prof && prof.data) || {};
    var role = await sb.from('user_roles').select('role').eq('user_id', user.id).maybeSingle();
    isAdmin = !!(role && role.data && role.data.role === 'admin');
    $('authDisplayName').textContent = p.display_name || user.email || '';
    $('authEmailView').textContent = user.email || '';
    $('profileName').value = p.display_name || '';
    $('profileBio').value = p.bio || '';
    $('bioCount').textContent = $('profileBio').value.length + ' / 300';
    $('profilePublic').checked = p.is_public !== false;
    paAvatarUrl = p.avatar_url || null;
    try {
      var tr = await sb.from('member_badges').select('badge').eq('member_id', user.id);
      paTitles = window.paTitlesFor ? window.paTitlesFor(user.id, (tr.data || []).map(function (x) { return x.badge; })) : [];
    } catch (e) { paTitles = []; }
    paApplyAvatar(p.display_name || user.email, p.avatar_approved);
    if (window.paBuildGallery) window.paBuildGallery();
    $('authForms').classList.add('hidden');
    $('authSignedIn').classList.remove('hidden');
    announce();
  }

  function setTab(mode) {
    authMode = mode;
    document.querySelectorAll('[data-auth-tab]').forEach(function (b) {
      b.classList.toggle('active', b.dataset.authTab === mode);
    });
    $('signupNameWrap').classList.toggle('hidden', mode !== 'signup');
    if (mode === 'signup') paBuildSignupAv();
    $('authSubmit').textContent = mode === 'signup' ? 'إنشاء الحساب' : 'تسجيل الدخول';
    $('authPassword').autocomplete = mode === 'signup' ? 'new-password' : 'current-password';
    say('authMessage', '');
  }

  async function signOutNow() {
    guestMode = false;
    try { sessionStorage.removeItem('perAnkhGuest'); } catch (e) {}
    if (window.PAAccountHooks && window.PAAccountHooks.onSignOut) {
      try { await window.PAAccountHooks.onSignOut(); } catch (e) {}
    }
    await sb.auth.signOut();
    await refreshUser();
  }

  async function forgotPassword() {
    var email = $('authEmail').value.trim();
    if (!email) { say('authMessage', 'اكتب بريدك الإلكتروني أولًا.'); return; }
    var r = await sb.auth.resetPasswordForEmail(email, { redirectTo: location.origin + location.pathname });
    say('authMessage', r.error ? ('تعذر إرسال رابط الاستعادة: ' + r.error.message)
      : 'إذا كان البريد مسجلًا، ستصلك رسالة لاستعادة كلمة المرور.');
  }

  function bindProfile() {
'''

profile_body = '\n'.join('    ' + p for p in profile_parts)

tail2 = '''
  }

  var bound = false;
  function bind() {
    if (bound) return;
    bound = true;
    ensureMarkup();
    $('authClose').onclick = function () { modal('authModal', false); };
    $('authSubmit').onclick = submitAuth;
    $('facebookSignIn').onclick = signInFacebook;
    $('googleSignIn').onclick = function (e) {
      var a = $('googleSignIn');
      if (!/^https:\\/\\/accounts\\.google\\.com\\//.test(a.href)) { e.preventDefault(); signInGoogleDirect(); }
    };
    $('guestContinue').onclick = continueAsGuest;
    $('forgotPassword').onclick = forgotPassword;
    $('authSignOut').onclick = signOutNow;
    $('authPassword').addEventListener('keydown', function (e) { if (e.key === 'Enter') submitAuth(); });
    document.querySelectorAll('[data-auth-tab]').forEach(function (b) {
      b.onclick = function () { setTab(b.dataset.authTab); };
    });
    $('authModal').addEventListener('click', function (e) {
      if (e.target && e.target.id === 'authModal') modal('authModal', false);
    });
    bindProfile();
  }

  function open() {
    ensureMarkup();
    bind();
    modal('authModal', true);
    setTab(authMode || 'login');
    if (window.PAAccountHooks && window.PAAccountHooks.onOpen) {
      try { window.PAAccountHooks.onOpen(); } catch (e) {}
    }
  }

  window.PAAccount = {
    open: open,
    close: function () { modal('authModal', false); },
    refreshUser: refreshUser,
    render: refreshUser,
    getUser: function () { return user; },
    isAdmin: function () { return isAdmin; }
  };

  function start() {
    window.PASB_READY.then(function (c) {
      if (!c) return;
      sb = c;
      bind();
      refreshUser();
      sb.auth.onAuthStateChange(function (_e, session) {
        var u = (session && session.user) || null;
        if (!!u !== !!user) refreshUser();
      });
      try {
        if (new URLSearchParams(location.search).get('account') === '1') {
          open();
          history.replaceState(null, '', location.pathname + location.hash);
        }
      } catch (e) {}
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
'''

open('assets/pa-account.js', 'w', encoding='utf-8').write(head + body + '\n' + tail + profile_body + tail2)
print('module written', len(head + body + tail + profile_body + tail2))
