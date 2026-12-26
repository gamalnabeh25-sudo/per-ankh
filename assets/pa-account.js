/* بر عنخ — بانل الحساب الكامل، مكوّن واحد على كل صفحة.
 *
 * نقل حرفي من index.html: نفس الماركب ونفس الكود، ولم أكتب بانلًا جديدًا
 * ولم أختصر شيئًا. الفرق الوحيد أن العميل يأتي من window.PASB — عميل واحد
 * على الصفحة يعيش في pa-auth.js — بدل أن يعمل كل ملف عميله.
 *
 * فيه: دخول وإنشاء حساب · تبويبين · اسم عند التسجيل · معرض صور · Google
 * وFacebook · نسيت كلمة المرور · دخول كزائر · وبعد الدخول: صورة شخصية
 * بالرفع (5 ميجا) أو من المعرض · الاسم · البايو · عام/خاص · حفظ · خروج.
 */
(function () {
  'use strict';

  var MARKUP = "<div aria-labelledby=\"authTitle\" aria-modal=\"true\" class=\"auth-modal\" id=\"authModal\" role=\"dialog\"><div class=\"auth-card\"><div class=\"auth-head\"><h2 id=\"authTitle\">حساب بر عنخ</h2><button class=\"modal-x\" id=\"authClose\">إغلاق ✕</button></div><div id=\"authForms\"><div class=\"auth-tabs\"><button class=\"active\" data-auth-tab=\"login\">دخول</button><button data-auth-tab=\"signup\">حساب جديد</button></div><a class=\"auth-google\" id=\"googleSignIn\" href=\"#\" rel=\"noopener noreferrer\" referrerpolicy=\"no-referrer\" style=\"text-decoration:none;box-sizing:border-box\"><span aria-hidden=\"true\">G</span> المتابعة باستخدام Google</a><button class=\"auth-google hidden\" id=\"facebookSignIn\" type=\"button\" style=\"margin-top:8px\"><span aria-hidden=\"true\" style=\"color:#1877f2\">f</span> المتابعة باستخدام Facebook</button><div class=\"auth-divider\"><span>أو بالبريد الإلكتروني</span></div><div class=\"hidden\" id=\"signupNameWrap\"><label for=\"authName\">الاسم المعروض</label><input autocomplete=\"name\" id=\"authName\" placeholder=\"اسمك\"/><div class=\"su-av\"><span class=\"su-av-t\">اختر صورتك (تقدر تغيّرها بعدين)</span><div class=\"su-av-g\" id=\"signupAvGrid\" role=\"radiogroup\" aria-label=\"اختيار صورة الحساب\"></div></div></div><label for=\"authEmail\">البريد الإلكتروني</label><input autocomplete=\"email\" id=\"authEmail\" placeholder=\"name@example.com\" type=\"email\"/><label for=\"authPassword\">كلمة المرور</label><input autocomplete=\"current-password\" id=\"authPassword\" minlength=\"8\" placeholder=\"8 أحرف على الأقل\" type=\"password\"/><button class=\"auth-submit\" id=\"authSubmit\">تسجيل الدخول</button><div class=\"auth-links\"><button id=\"forgotPassword\">نسيت كلمة المرور؟</button></div><div class=\"auth-divider\"><span>أو بدون حساب</span></div><button class=\"auth-guest\" id=\"guestContinue\" type=\"button\">الدخول كزائر</button></div><div class=\"hidden\" id=\"authSignedIn\"><div class=\"acc-hero\"><input accept=\"image/jpeg,image/png,image/webp\" class=\"acc-file\" id=\"avatarFile\" type=\"file\"><div class=\"acc-name\" id=\"authDisplayName\"></div><div class=\"acc-mail\" id=\"authEmailView\"></div><div class=\"acc-hint\" id=\"avatarStatus\" aria-live=\"polite\"></div><details class=\"avg-box\" open hidden><summary>معرض الصور الجاهزة</summary><div id=\"avGallery\"></div></details></div><div class=\"auth-profile acc-form\" id=\"authProfile\"><label class=\"acc-l\" for=\"profileName\">الاسم المعروض</label><input autocomplete=\"name\" id=\"profileName\" maxlength=\"40\" placeholder=\"اسمك\" type=\"text\"><label class=\"acc-l\" for=\"profileBio\">نبذة قصيرة <span class=\"acc-count\" id=\"bioCount\">0 / 300</span></label><textarea id=\"profileBio\" maxlength=\"300\" placeholder=\"سطر أو سطران عنك وعن اهتمامك بالحضارة المصرية\"></textarea><div class=\"acc-switch-row\"><div><b>ملفي عام</b><small>يظهر اسمي ونشاطي للزوار وفي لوحة الصدارة. عند إيقافه يبقى ملفي خاصًا.</small></div><span class=\"acc-switch\"><input aria-label=\"ملفي عام\" id=\"profilePublic\" type=\"checkbox\"><span class=\"acc-knob\"></span></span></div><button class=\"acc-save\" id=\"profileSave\" type=\"button\">حفظ التغييرات</button></div><div class=\"acc-orn\" aria-hidden=\"true\"><span>𓋹</span></div><div class=\"acc-links\"><a class=\"acc-link\" href=\"/community/me/\">صفحة حسابي ونشاطي</a><button class=\"acc-out\" id=\"authSignOut\" type=\"button\">تسجيل الخروج</button></div></div><div aria-live=\"polite\" class=\"auth-message\" id=\"authMessage\"></div></div></div";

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
    /* الهيدر قد لا يكون عرّف نفسه بعد — نخزّن الحالة له */
    window.__paPendingUser = user;
    if (window.PAAuth && window.PAAuth.setUser) window.PAAuth.setUser(user);
    document.dispatchEvent(new CustomEvent('perankh:auth', {
      detail: { user: user, guestMode: guestMode, isAdmin: isAdmin, titles: paTitles }
    }));
  }

  function setAuthMode(mode){authMode=mode;document.querySelectorAll('[data-auth-tab]').forEach(b=>b.classList.toggle('active',b.dataset.authTab===mode));$('signupNameWrap').classList.toggle('hidden',mode!=='signup');if(mode==='signup')paBuildSignupAv();$('authSubmit').textContent=mode==='signup'?'إنشاء الحساب':'تسجيل الدخول';$('authPassword').autocomplete=mode==='signup'?'new-password':'current-password';say('authMessage','')}

  function paBuildSignupAv(){const g=$('signupAvGrid');if(!g||g.dataset.b)return;g.dataset.b='1';if(!paSignupPick)paSignupPick=window.paAv.random();for(let n=0;n<9;n++){const v=window.paAv.value('lotus',n);const b=document.createElement('button');b.type='button';b.className='su-av-b';b.dataset.v=v;b.setAttribute('role','radio');b.setAttribute('aria-label','صورة '+(n+1));const im=document.createElement('img');im.alt='';im.width=56;im.height=56;im.src=window.paAv.src(v);b.append(im);b.onclick=()=>{paSignupPick=v;g.querySelectorAll('.su-av-b').forEach(x=>{const on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-checked',on)})};if(v===paSignupPick){b.classList.add('on');b.setAttribute('aria-checked','true')}g.append(b)}}

  /* الغلاف: نفس paHeroFx القديمة، بس هنا في الملف المشترك عشان تشتغل على كل صفحة
     مش على الرئيسية بس، وتقرأ paTitles بتاع البانل نفسه مش متغير تاني. */
  function paHeroFx() {
    var h = document.querySelector('.acc-hero');
    if (!h || !window.paBanner) return;
    var o = h.querySelector(':scope>.tb');
    if (o) o.remove();
    h.classList.add('has-tb');
    h.classList.toggle('founder', paTitles.indexOf('المؤسس') > -1);
    var bn = window.paBanner(paTitles);
    if (!bn) return;
    h.prepend(bn);
    if (window.paCoverPhoto) window.paCoverPhoto(bn, paPending !== undefined ? paPending : paAvatarUrl);
    if (window.paCoverName) window.paCoverName(bn, ($('profileName') || {}).value);
    if (window.paFx) window.paFx(h.querySelector('.acc-ring'), paTitles);
    /* الغلاف هو الصورة الوحيدة: الدوس عليه يفتح اختيار الصورة */
    bn.style.cursor = 'pointer';
    bn.setAttribute('title', 'تغيير الصورة');
    bn.setAttribute('role', 'button');
    bn.setAttribute('tabindex', '0');
    bn.addEventListener('click', function () { var f = $('avatarFile'); if (f) f.click(); });
    bn.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); var f = $('avatarFile'); if (f) f.click(); } });
  }
  window.paHeroFx = paHeroFx;

  function paApplyAvatar(name,approved){if (window.paHeroFx) window.paHeroFx();if (window.PAAuth && window.PAAuth.paint) window.PAAuth.paint(name, paAvatarUrl);const pv=$('avatarPreview');if(pv){pv.src=window.paAv.src(paPending!==undefined?paPending:paAvatarUrl,paTitles);pv.classList.remove('hidden')}const st=$('avatarStatus');const u=paAvatarUrl;if(!u){st.textContent='صورتك الآن شعار لقبك. اختر من المعرض أو ارفع صورتك.'}else if(window.paAv.isBuiltin(u)){st.textContent='صورة من معرض بر عنخ.'}else{st.textContent=approved?'':'صورتك بانتظار موافقة إدارة الموقع.'}}

  function continueAsGuest(){guestMode=true;sessionStorage.setItem('perAnkhGuest','1');modal('authModal',false);refreshUser();}

  async function signInFacebook(){say('authMessage','جارٍ تحويلك إلى Facebook...');const {error}=await sb.auth.signInWithOAuth({provider:'facebook',options:{redirectTo:location.origin+location.pathname,scopes:'email,public_profile'}});if(error)say('authMessage','تعذر بدء تسجيل Facebook: '+error.message)}

  async function signInGoogleDirect(){try{if(!window.crypto||!crypto.subtle)return signInGoogle();say('authMessage','جارٍ تحويلك إلى Google...');const rnd=()=>Array.from(crypto.getRandomValues(new Uint8Array(16))).map(x=>x.toString(16).padStart(2,'0')).join('');const raw=rnd(),st=rnd();const hashed=await paSha256Hex(raw);sessionStorage.setItem('pa_g_raw',raw);sessionStorage.setItem('pa_g_state',st);sessionStorage.setItem('pa_g_back',location.pathname+location.search.replace(/([?&])account=1&?/,'$1'));const p=new URLSearchParams({client_id:GSI_CLIENT_ID,redirect_uri:location.origin+'/google-return.html',response_type:'id_token',scope:'openid email profile',nonce:hashed,state:st,prompt:'select_account'});location.href='https://accounts.google.com/o/oauth2/v2/auth?'+p}catch(e){signInGoogle()}}

  async function submitAuth(){const email=$('authEmail').value.trim(),password=$('authPassword').value;if(!email||!password){say('authMessage','أدخل البريد الإلكتروني وكلمة المرور.');return}say('authMessage','جارٍ تنفيذ الطلب...');let result;if(authMode==='signup'){const name=$('authName').value.trim();result=await sb.auth.signUp({email,password,options:{data:{display_name:name}}});if(!result.error&&result.data.user){const uid=result.data.user.id;try{localStorage.setItem('paSignupAv',paSignupPick||'')}catch(e){}await sb.from('profiles').upsert({id:uid,display_name:name||email.split('@')[0],avatar_url:paSignupPick||null});say('authMessage',result.data.session?'تم إنشاء الحساب وتسجيل الدخول.':'تم إنشاء الحساب. راجع بريدك لتأكيده ثم سجّل الدخول.')}}else{result=await sb.auth.signInWithPassword({email,password});if(!result.error)say('authMessage','تم تسجيل الدخول بنجاح.')}if(result?.error)say('authMessage','تعذر إتمام العملية: '+result.error.message);await refreshUser()}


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
    /* كل قراءات البروفايل جوه try، و announce() في finally:
       الهيدر بياخد المستخدم من announce()، فلازم تنفّذ حتى لو قراءة وقعت.
       قبل كده أي استعلام يرمي كان بيسيب الهيدر على «حسابي» للأبد. */
    try {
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
      var shownName = p.display_name || '';
      $('authDisplayName').textContent = shownName || user.email || '';
      /* لو الاسم وقع على الإيميل، مانطبعوش مرتين */
      $('authEmailView').textContent = shownName ? (user.email || '') : '';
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
      if (window.paBuildGallery) { window.paBuildGallery(); } else { paBuildGalleryLocal(); }
      /* صندوق بحدود وفاضي بيبان مكسور أكتر من غيابه: لو المعرض مافيهوش ولا صورة، الصندوق مايترسمش */
      var gHost = $('avGallery'), gBox = gHost ? gHost.closest('details') : null;
      if (gBox) gBox.hidden = !(gHost && gHost.children.length);
      $('authForms').classList.add('hidden');
      $('authSignedIn').classList.remove('hidden');
    } catch (e) {
      try { console.warn('pa-account: profile read failed:', (e && e.message) || e); } catch (_) {}
      var fb = $('authDisplayName');
      if (fb) fb.textContent = user.email || '';
      var ev = $('authEmailView');
      if (ev) ev.textContent = '';
      $('authForms').classList.add('hidden');
      $('authSignedIn').classList.remove('hidden');
    } finally {
      announce();
    }
  }

  /* معرض الصور الجاهزة: الكود ده كان عايش في index.html بس، فكل صفحة تانية
     كانت بتفتح صندوق «معرض الصور الجاهزة» بحدوده وفاضي تمامًا (0 صورة).
     اتنقل هنا عشان يبقى مكوّن واحد على كل الصفحات زي باقي البانل، وبيقرأ
     paTitles و paPending بتوع المودال نفسه — يعني الاختيار بيمشي على نفس
     زرار «حفظ التغييرات» من غير أي مسار تاني. */
  function paBuildGalleryLocal() {
    var host = $('avGallery');
    if (!host || !window.paAv || !window.paAv.tiers) return;
    host.replaceChildren();
    var have = {};
    (paTitles || []).forEach(function (t) { have[t] = 1; });
    var tabs = document.createElement('div');
    tabs.className = 'avg-tabs';
    var grid = document.createElement('div');
    grid.className = 'avg-grid';
    function mark() {
      grid.querySelectorAll('.avg-it').forEach(function (b) {
        b.classList.toggle('on', b.dataset.v === (paPending !== undefined ? paPending : paAvatarUrl));
      });
    }
    function pick(v, src) {
      paPending = v;
      var f = $('avatarFile');
      if (f) f.value = '';
      var pv = $('avatarPreview');
      if (pv) pv.src = src;
      paApplyAvatar(($('profileName') || {}).value, true);
      say('avatarStatus', 'اضغط «حفظ التغييرات» لتثبيت اختيارك.');
      mark();
    }
    function show(k) {
      tabs.querySelectorAll('button').forEach(function (b) { b.classList.toggle('on', b.dataset.k === k); });
      grid.replaceChildren();
      var t = window.paAv.tiers.filter(function (x) { return x.key === k; })[0];
      if (!t) return;
      for (var n = 0; n < t.count; n++) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'avg-it';
        b.dataset.v = window.paAv.value(k, n);
        b.setAttribute('aria-label', t.title + ' ' + (n + 1));
        var im = document.createElement('img');
        im.alt = '';
        im.loading = 'lazy';
        im.src = window.paAv.svg(k, n);
        b.append(im);
        b.onclick = (function (v, sc) { return function () { pick(v, sc); }; })(b.dataset.v, im.src);
        grid.append(b);
      }
      mark();
    }
    window.paAv.tiers.forEach(function (t) {
      var b = document.createElement('button');
      b.type = 'button';
      b.dataset.k = t.key;
      b.textContent = t.title;
      b.onclick = function () { window.paGalTab = t.key; show(t.key); };
      tabs.append(b);
    });
    var reset = document.createElement('button');
    reset.type = 'button';
    reset.className = 'avg-reset';
    reset.textContent = 'العودة إلى الشعار الافتراضي';
    reset.onclick = function () {
      paPending = null;
      var pv = $('avatarPreview');
      if (pv) pv.src = window.paAv.src(null, paTitles);
      paApplyAvatar(($('profileName') || {}).value, true);
      say('avatarStatus', 'اضغط «حفظ التغييرات» لتثبيت اختيارك.');
      mark();
    };
    host.append(tabs, grid, reset);
    var first = window.paAv.tiers.slice().reverse().filter(function (t) { return have[t.title]; })[0] || window.paAv.tiers[0];
    show(window.paGalTab && window.paAv.tiers.some(function (t) { return t.key === window.paGalTab; }) ? window.paGalTab : first.key);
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
    $('avatarFile').onchange=()=>{const f=$('avatarFile').files[0];if(f){paPending=undefined;if($('avatarPreview'))$('avatarPreview').src=URL.createObjectURL(f);$('avatarStatus').textContent='ستُرفع الصورة عند الضغط على «حفظ التغييرات».'}};
    $('profileBio').addEventListener('input',()=>{$('bioCount').textContent=$('profileBio').value.length+' / 300'});
    $('profileSave').onclick=async()=>{if(!user)return;say('authMessage','جارٍ الحفظ...');const bio=$('profileBio').value.trim(),isPub=$('profilePublic').checked;const nm=($('profileName').value||'').trim().slice(0,40);if(nm.length<2){say('authMessage','الاسم المعروض حرفان على الأقل.');return}const {error}=await sb.from('profiles').update({bio:bio,is_public:isPub,display_name:nm}).eq('id',user.id);if(error){say('authMessage','تعذر الحفظ: '+error.message);return}if(paPending!==undefined&&!$('avatarFile').files[0]){const nv=paPending;if(nv===null||window.paAv.isBuiltin(nv)){const r2=await sb.from('profiles').update({avatar_url:nv}).eq('id',user.id);if(r2.error){say('authMessage','تعذر حفظ الصورة: '+r2.error.message);return}paAvatarUrl=nv;paPending=undefined;paApplyAvatar(nm,true);window.paSetCoverNames&&window.paSetCoverNames(nm);say('authMessage','تم تغيير صورتك.');return}else{say('authMessage','تعذر حفظ الصورة، اختر صورة أخرى.');return}}const f=$('avatarFile').files[0];if(f){paPending=undefined;if(f.size>5242880){say('authMessage','الصورة أكبر من 5 ميجابايت.');return}if(!/^image\/(jpeg|png|webp)$/.test(f.type)){say('authMessage','الصيغ المسموحة: jpg أو png أو webp.');return}const path=user.id+'/avatar';const up=await sb.storage.from('avatars').upload(path,f,{upsert:true,contentType:f.type});if(up.error){say('authMessage','تعذر رفع الصورة: '+up.error.message);return}const pub=sb.storage.from('avatars').getPublicUrl(path);await sb.from('profiles').update({avatar_url:pub.data.publicUrl,avatar_approved:paTitles.includes('المؤسس')}).eq('id',user.id);paAvatarUrl=pub.data.publicUrl;paHeroFx();if($('avatarPreview')){$('avatarPreview').src=pub.data.publicUrl;$('avatarPreview').classList.remove('hidden');}$('avatarStatus').textContent=paTitles.includes('المؤسس')?'':'صورتك بانتظار موافقة إدارة الموقع.'}$('avatarFile').value='';say('authMessage','تم حفظ ملفك.');window.paSetCoverNames&&window.paSetCoverNames(nm)};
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
      if (!/^https:\/\/accounts\.google\.com\//.test(a.href)) { e.preventDefault(); signInGoogleDirect(); }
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
      /* المستمع قبل أول قراءة: جلسة توصل متأخرة لازم تلاقي حد سامع */
      sb.auth.onAuthStateChange(function (_e, session) {
        var u = (session && session.user) || null;
        if (!!u !== !!user) refreshUser();
      });
      refreshUser();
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

/* PWA: the manifest link, the theme colour and the service worker.
 *
 * One place, because the site is 300 pages and a head tag copied into each of them is a
 * tag that drifts: 294 carry the favicon line today and six do not. This file is on all
 * 300, so the tags are added here and the worker is registered after load.
 *
 * Both blocks are feature-checked and silent on failure: a browser without service
 * workers loses nothing, and a failed registration must never break the account panel.
 */
(function () {
  var head = document.head || document.getElementsByTagName('head')[0];
  if (head) {
    if (!head.querySelector('link[rel="manifest"]')) {
      var l = document.createElement('link');
      l.rel = 'manifest';
      l.href = '/manifest.webmanifest';
      head.appendChild(l);
    }
    if (!head.querySelector('meta[name="theme-color"]')) {
      var m = document.createElement('meta');
      m.name = 'theme-color';
      m.content = '#071321';
      head.appendChild(m);
    }
  }
  if (!('serviceWorker' in navigator)) return;
  function reg() {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {});
  }
  if (document.readyState === 'complete') reg();
  else window.addEventListener('load', reg);
})();
