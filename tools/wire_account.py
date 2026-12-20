"""One pass, part 2: shared CSS, index.html rewire, page tags, pa-auth.js header."""
import glob, re

src = open('index.html', encoding='utf-8').read()
orig = len(src)

# ---------------- 1. shared CSS ----------------
blocks = []
i = 0
n = len(src)
while i < n:
    j = src.find('{', i)
    if j < 0:
        break
    sel = src[i:j]
    if '}' in sel:
        i = j + 1
        continue
    depth = 0
    k = j
    while k < n:
        if src[k] == '{':
            depth += 1
        elif src[k] == '}':
            depth -= 1
            if depth == 0:
                break
        k += 1
    blocks.append((i, k + 1, sel))
    i = k + 1

pat = re.compile(r'(\.auth-[a-z-]+|\.acc-[a-z-]+|\.avg-box|\.su-av[a-z-]*|\.av-gallery|\.bio-[a-z]+|\.modal-x|signupAvGrid|authName|\.hidden\b)')
out, seen = [], set()
for (a, c, sel) in blocks:
    tail = sel.split('}')[-1].strip()
    if not pat.search(tail):
        continue
    text = src[a:c].strip()
    key = text[:120]
    if key in seen:
        continue
    seen.add(key)
    out.append(text)

css = ('/* بر عنخ — ستايل بانل الحساب المشترك. منقول حرفيًا من index.html،\n'
       '   عشان البانل يبان واحد على كل صفحة مش بس على الرئيسية. */\n'
       + '\n'.join(out) + '\n'
       + '''
/* قياسات داخل البانل نفسه فقط — كارت المؤسس في الرئيسية له قياسه ولا يُلمس */
#authModal .acc-hero{display:flex;flex-direction:column;align-items:center;gap:8px;margin:6px 0 14px}
#authModal .acc-ring{position:relative;width:104px;height:104px;flex:0 0 auto}
#authModal .acc-photo{width:104px;height:104px;border-radius:50%;object-fit:cover;display:block;background:#0a141c}
#authModal .acc-file{display:none}
#authModal .acc-cam{position:absolute;inset:auto 0 0 auto;width:34px;height:34px;border-radius:50%;
  display:flex;align-items:center;justify-content:center;background:#b9985c;color:#14100a;cursor:pointer}
#authModal .acc-cam svg{width:18px;height:18px;display:block}
#authModal .acc-name{font-weight:700;font-size:1.05rem}
#authModal .acc-mail{font-size:.85rem;opacity:.8;direction:ltr}
#authModal .acc-hint{font-size:.8rem;opacity:.75;text-align:center}
#authModal .avg-box{width:100%}
#authModal #avGallery,#authModal #signupAvGrid{display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
#authModal #avGallery img,#authModal #signupAvGrid img{width:44px;height:44px;border-radius:50%;object-fit:cover}
.hidden{display:none!important}
''')
open('assets/pa-account.css', 'w', encoding='utf-8').write(css)
print('css written', len(css), 'bytes,', len(out), 'rules')

# ---------------- 2. index.html rewire ----------------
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

s = src
# markup
i = s.find('id="authModal"')
start = s.rfind('<', 0, i)
tag = re.match(r'<([a-zA-Z][\w-]*)', s[start:]).group(1)
depth = 0
end = None
for t in re.finditer(r'<(/?)' + tag + r'\b', s[start:]):
    if t.group(1) == '/':
        depth -= 1
        if depth == 0:
            end = start + t.end()
            break
    else:
        depth += 1
s = s[:start] + s[end:]

# functions
for name in ['setAuthMode', 'paBuildSignupAv', 'paApplyAvatar', 'continueAsGuest',
             'signInFacebook', 'signInGoogleDirect', 'submitAuth']:
    sp = fn_span(s, name)
    assert sp, name
    s = s[:sp[0]] + s[sp[1]:]

# refreshUser -> page version
sp = fn_span(s, 'refreshUser')
assert sp
new_refresh = (
 "async function refreshUser(){if(!sb)return;const {data}=await sb.auth.getSession();"
 "user=data.session?.user||null;isAdmin=false;if(user){guestMode=false;try{sessionStorage.removeItem('perAnkhGuest')}catch(e){}}"
 "if(window.PAAccount){await window.PAAccount.render();isAdmin=window.PAAccount.isAdmin()}"
 "if(user){$('communityAccount').innerHTML='<div class=\"community-hint\">تم تسجيل الدخول باسم '+safe((user.user_metadata&&user.user_metadata.display_name)||user.email)+'</div>';"
 "$('openAdmin').classList.toggle('hidden',!isAdmin);await Promise.all([loadFavorites(),loadPublicComments()])}"
 "else{$('communityAccount').innerHTML=guestMode?'<p class=\"community-hint\">أنت تتصفح بر عنخ كزائر. سجّل الدخول لفتح المميزات الشخصية وحفظ نشاطك.</p><button class=\"community-btn\" id=\"communityLogin\">تسجيل الدخول / إنشاء حساب</button>':'<p class=\"community-hint\">سجّل الدخول لمتابعة تعليقاتك واقتراحاتك.</p><button class=\"community-btn\" id=\"communityLogin\">تسجيل الدخول / إنشاء حساب</button>';"
 "var cl=$('communityLogin');if(cl)cl.addEventListener('click',function(){window.PAAccount&&window.PAAccount.open()});$('openAdmin').classList.add('hidden');"
 "$('favoritesList').innerHTML='<div class=\"community-hint\">'+(guestMode?'المفضلة والحفظ متاحان بعد تسجيل الدخول.':'سجّل الدخول لعرض مفضلتك.')+'</div>'}"
 "document.dispatchEvent(new CustomEvent('perankh:auth'));}"
)
s = s[:sp[0]] + new_refresh + s[sp[1]:]

# the DOMContentLoaded handler
marker = "document.addEventListener('DOMContentLoaded',async()=>{"
h0 = s.find(marker)
assert h0 > 0
i = s.find('{', h0)
depth = 0
j = i
while j < len(s):
    if s[j] == '{':
        depth += 1
    elif s[j] == '}':
        depth -= 1
        if depth == 0:
            break
    j += 1
close = s.find(')', j)
new_handler = (
 "document.addEventListener('DOMContentLoaded',async()=>{"
 "if(!window.PASB&&window.PASB_READY){await window.PASB_READY}sb=window.PASB;if(!sb)return;"
 "$('adminClose').onclick=()=>modal('adminShell',false);"
 "paInAppNote();paGoogleArm();paGoogleResume();initSignupNudge();"
 "let sendAnalytics;"
 "window.PAAccountHooks={onSignOut:async()=>{if(sendAnalytics){try{await sendAnalytics('logout')}catch(e){}}},"
 "onOpen:()=>{try{paGoogleArm();paGoogleResume()}catch(e){}}};"
 "$('addFavorite').onclick=addFavorite;$('sendComment').onclick=sendComment;$('sendSuggestion').onclick=sendSuggestion;"
 "$('openAdmin').onclick=async()=>{modal('adminShell',true);await adminLoad()};"
 "document.querySelectorAll('[data-admin-tab]').forEach(b=>b.onclick=()=>{adminTab=b.dataset.adminTab;document.querySelectorAll('[data-admin-tab]').forEach(x=>x.classList.toggle('active',x===b));adminRenderTab()});"
 "$('adminShell').addEventListener('click',e=>{if(e.target.id==='adminShell')modal('adminShell',false)});"
 "sb.auth.onAuthStateChange((event)=>setTimeout(()=>{refreshUser();if(event==='SIGNED_IN'&&sendAnalytics)sendAnalytics('login')},0));"
 "await refreshUser();});"
)
s = s[:h0] + new_handler + s[close + 1:]

# homepage header: the account button becomes the shared slot
s = s.replace('<button aria-label="فتح حساب المستخدم" class="account-nav" id="accountOpen" type="button">حسابي</button>',
              '<button aria-label="فتح حساب المستخدم" class="account-nav" id="paAcc" data-ar="حسابي" type="button">حسابي</button>', 1)
s = s.replace('#accountOpen', '#paAcc')

# load the module
auth_tag = '<script src="/assets/pa-auth.js" defer></script>'
if auth_tag in s:
    s = s.replace(auth_tag, auth_tag + '\n<script src="/assets/pa-account.js?v=2" defer></script>', 1)
if 'pa-account.css' not in s:
    s = s.replace('</head>', '<link rel="stylesheet" href="/assets/pa-account.css?v=1">\n</head>', 1)
if 'assets/avatars.js' not in s:
    s = s.replace(auth_tag, '<script src="/assets/avatars.js?v=4"></script>\n' + auth_tag, 1)

open('index.html', 'w', encoding='utf-8').write(s)
print('index.html %d -> %d (%+d)' % (orig, len(s), len(s) - orig))
print('  authModal:', s.count('id="authModal"'), '| submitAuth:', s.count('function submitAuth'),
      '| paAcc:', s.count('id="paAcc"'), '| accountOpen:', s.count('accountOpen'))
