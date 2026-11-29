/* مجتمع بر عنخ — منطق صفحات المركز (الكتابة للأعضاء المسجلين، القراءة للجميع) */
(function () {
  'use strict';

  var SUPABASE_URL = 'https://cmhxfkkxlijjvjgvqctj.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_iTQCxO9-vnDJIiksePF5Hg_yrQbcsFA';
  var SB_SRC = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.119.0/dist/umd/supabase.min.js';
  var TOPICS = ['ملوك', 'مواقع أثرية', 'عصور وأسر', 'معتقدات', 'عام'];
  var NUDGE_SESSION_KEY = 'perAnkhCoNudged'; // مرة واحدة في الجلسة، بعد دقيقة من الدخول

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var d = document.createElement(tag);
    if (cls) d.className = cls;
    if (text != null) d.textContent = text;
    return d;
  }
  function qp(k) { return new URLSearchParams(location.search).get(k); }
  function fmtDate(t) { try { return new Date(t).toLocaleDateString('ar-EG'); } catch (e) { return ''; } }

  var sb = null;
  var currentUser = null;
  var currentName = '';

  function loadAuth() {
    return sb.auth.getSession().then(function (r) {
      currentUser = (r && r.data && r.data.session && r.data.session.user) || null;
      if (!currentUser) return;
      return sb.from('profiles').select('display_name').eq('id', currentUser.id).maybeSingle()
        .then(function (p) {
          currentName = (p && p.data && p.data.display_name)
            || (currentUser.user_metadata && currentUser.user_metadata.display_name)
            || currentUser.email || 'عضو بر عنخ';
        });
    }).catch(function () { currentUser = null; });
  }

  function srvErr(r, fallback) {
    var m = (r && r.error && r.error.message) || '';
    return /[\u0600-\u06FF]/.test(m) ? m : fallback;
  }
  function say(id, text, ok) {
    var m = $(id); if (!m) return;
    m.textContent = text || '';
    m.className = 'co-msg ' + (ok ? 'ok' : 'err');
  }

  /* لوحة دعوة التسجيل — تظهر للزائر في أماكن الكتابة */
  function registerPanel(why) {
    var box = el('div', 'co-register');
    box.append(el('h3', null, 'انضم إلى مجتمع بر عنخ'));
    box.append(el('p', null, why || 'الكتابة في المجتمع متاحة للأعضاء المسجلين. التسجيل مجاني ويستغرق دقيقة.'));
    var a = el('a', 'co-btn', 'تسجيل الدخول / إنشاء حساب');
    a.href = '/?account=1';
    box.append(a);
    return box;
  }

  /* شريط دعوة لطيف: يظهر بعد دقيقة تقريبًا من كل دخول للموقع (جلسة جديدة).
     إغلاقه لا يخفيه لأيام — يعود في الزيارة التالية، ولا قمع عند أي إجراء مقفل. */
  function maybeNudge() {
    if (currentUser) return;
    var shown = false;
    try { shown = sessionStorage.getItem(NUDGE_SESSION_KEY) === '1'; } catch (e) {}
    if (shown) return;
    setTimeout(function () {
      if (currentUser) return;
      try { sessionStorage.setItem(NUDGE_SESSION_KEY, '1'); } catch (e) {}
      var bar = el('div', 'co-nudge');
      bar.setAttribute('role', 'note');
      var txt = el('span', null, 'سجّل حسابًا مجانيًا لتكتب مقالات، تفتح مناقشات، وتحفظ نشاطك في المجتمع.');
      var a = el('a', 'co-btn co-ghost', 'إنشاء حساب');
      a.href = '/?account=1';
      var x = el('button', 'co-nudge-x', 'لاحقًا');
      x.type = 'button';
      x.addEventListener('click', function () { bar.remove(); });
      bar.append(txt, a, x);
      var main = document.querySelector('main.wrap') || document.body;
      main.insertBefore(bar, main.firstChild);
    }, 60000);
  }

  function memberLink(memberId, name) {
    var a = el('a', null, name || 'عضو');
    a.href = '/community/member/?id=' + encodeURIComponent(memberId);
    var fb = window.paFounderBadge && window.paFounderBadge(memberId, true);
    if (!fb) return a;
    var w = el('span', 'pa-name-wrap'); w.append(a, fb); return w;
  }

  function articleRow(a) {
    var item = el('a', 'co-item');
    item.href = '/community/article/?id=' + a.id;
    item.append(el('h3', null, a.title));
    var snippet = (a.body || '').slice(0, 140);
    item.append(el('p', null, snippet + (a.body && a.body.length > 140 ? '…' : '')));
    var meta = el('div', 'co-meta');
    meta.append(el('span', 'co-chip', a.topic || 'عام'));
    meta.append(memberLink(a.member_id, a.author_name));
    meta.append(el('span', null, fmtDate(a.created_at)));
    item.append(meta);
    return item;
  }

  function discussionRow(d) {
    var item = el('a', 'co-item');
    item.href = '/community/discussion/?id=' + d.id;
    item.append(el('h3', null, d.title));
    var snippet = (d.body || '').slice(0, 140);
    item.append(el('p', null, snippet + (d.body && d.body.length > 140 ? '…' : '')));
    var meta = el('div', 'co-meta');
    meta.append(memberLink(d.member_id, d.author_name));
    meta.append(el('span', null, fmtDate(d.created_at)));
    item.append(meta);
    return item;
  }

  var PAGE_PREFIX = { kings: 'الملوك', sites: 'المواقع الأثرية', eras: 'العصور', sections: 'الأقسام' };
  function pageLinkFromId(pid) {
    var i = pid.indexOf('-');
    return i > 0 ? '/' + pid.slice(0, i) + '/' + pid.slice(i + 1) + '/' : '/';
  }
  function pageTitleFromId(pid) {
    var i = pid.indexOf('-');
    if (i <= 0) return pid;
    var kind = PAGE_PREFIX[pid.slice(0, i)] || pid.slice(0, i);
    return kind + ' · ' + pid.slice(i + 1).replace(/-/g, ' ');
  }

  /* حوار داخل الصفحة بدل prompt/confirm (يعمل جيدًا على الموبايل) */
  function paDialog(opts, cb) {
    var back = document.createElement('div'); back.className = 'pa-dlg-back';
    var box = document.createElement('div'); box.className = 'pa-dlg'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true');
    var p = document.createElement('p'); p.textContent = opts.text; box.appendChild(p);
    var ta = null;
    if (opts.input) { ta = document.createElement('textarea'); ta.maxLength = opts.max || 500; ta.placeholder = opts.placeholder || ''; box.appendChild(ta); }
    var row = document.createElement('div'); row.className = 'pa-dlg-row';
    var ok = document.createElement('button'); ok.type = 'button'; ok.className = 'pa-dlg-ok'; ok.textContent = opts.ok || 'تأكيد';
    var no = document.createElement('button'); no.type = 'button'; no.textContent = opts.cancel || 'إلغاء';
    row.append(ok, no); box.appendChild(row); back.appendChild(box); document.body.appendChild(back);
    function done(v) { document.removeEventListener('keydown', onKey); back.remove(); cb(v); }
    function onKey(e) { if (e.key === 'Escape') done(null); }
    document.addEventListener('keydown', onKey);
    ok.addEventListener('click', function () { done(ta ? ta.value : true); });
    no.addEventListener('click', function () { done(null); });
    back.addEventListener('click', function (e) { if (e.target === back) done(null); });
    (ta || ok).focus();
  }
  function askLogin(text) { paDialog({ text: text, ok: 'تسجيل الدخول', cancel: 'لاحقًا' }, function (v) { if (v) location.href = '/?account=1'; }); }

  function reportButton(targetType, targetId) {
    var b = el('button', 'co-report', 'إبلاغ');
    b.type = 'button';
    b.addEventListener('click', function () {
      if (!currentUser) {
        askLogin('الإبلاغ عن المحتوى متاح للأعضاء المسجلين. هل تريد تسجيل الدخول؟');
        return;
      }
      paDialog({ text: 'ما سبب الإبلاغ عن هذا المحتوى؟', input: true, max: 500, ok: 'إرسال البلاغ' }, function (reason) {
        if (!reason || reason.trim().length < 3) return;
        sb.rpc('report_community_content', {
          p_target_type: targetType, p_target_id: String(targetId),
          p_reason: reason.trim()
        }).then(function (r) {
          say('coMsg', r.error ? 'تعذر إرسال البلاغ. جرّب لاحقًا.' : 'وصل بلاغك لإدارة الموقع. شكرًا.', !r.error);
        }).catch(function () { say('coMsg', 'تعذر إرسال البلاغ. جرّب لاحقًا.', false); });
      });
    });
    return b;
  }

  /* ---------- الصفحات ---------- */

  function pageHub() {
    /* علامة القفل على أقسام الأعضاء للزائر (تختفي بعد التسجيل) */
    if (!currentUser) {
      document.querySelectorAll('.co-actions a.co-btn').forEach(function (a) {
        if (/leaderboard/.test(a.getAttribute('href') || '')) return;
        if (a.querySelector('.co-lock')) return;
        var c = el('span', 'co-lock');
        c.innerHTML = '<svg viewBox="0 0 24 24" width="11" height="11" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2" fill="currentColor"/><path d="M8 11V7a4 4 0 0 1 8 0v4" fill="none" stroke="currentColor" stroke-width="2.4"/></svg>';
        c.title = 'للأعضاء المسجلين';
        a.appendChild(c);
      });
    }
    var arts = $('coArticles'), discs = $('coDiscussions'), liked = $('coLiked');
    sb.from('community_articles').select('id,title,body,topic,author_name,member_id,created_at')
      .eq('status', 'approved').order('created_at', { ascending: false }).limit(5)
      .then(function (r) {
        arts.replaceChildren();
        if (!r.data || !r.data.length) { arts.append(el('div', 'co-empty', 'لا توجد مقالات منشورة بعد. كن أول من يكتب!')); return; }
        r.data.forEach(function (a) { arts.append(articleRow(a)); });
      });
    sb.from('community_discussions').select('id,title,body,author_name,member_id,created_at')
      .eq('status', 'approved').order('created_at', { ascending: false }).limit(5)
      .then(function (r) {
        discs.replaceChildren();
        if (!r.data || !r.data.length) { discs.append(el('div', 'co-empty', 'لا توجد مناقشات بعد. افتح أول نقاش!')); return; }
        r.data.forEach(function (d) { discs.append(discussionRow(d)); });
      });
    sb.from('page_like_counts').select('page_id,likes')
      .order('likes', { ascending: false }).limit(5)
      .then(function (r) {
        liked.replaceChildren();
        var rows = (r.data || []).filter(function (x) { return x.likes > 0; });
        if (!rows.length) { liked.append(el('div', 'co-empty', 'لا توجد إعجابات بعد.')); return; }
        var list = el('div', 'co-list');
        rows.forEach(function (x) {
          var a = el('a', 'co-item');
          a.href = pageLinkFromId(x.page_id);
          a.append(el('h3', null, pageTitleFromId(x.page_id)));
          a.append(el('p', null, x.likes + ' إعجاب'));
          list.append(a);
        });
        liked.append(list);
      });
  }

  function pageArticles() {
    var host = $('coList');
    sb.from('community_articles').select('id,title,body,topic,author_name,member_id,created_at')
      .eq('status', 'approved').order('created_at', { ascending: false }).limit(50)
      .then(function (r) {
        host.replaceChildren();
        if (!r.data || !r.data.length) { host.append(el('div', 'co-empty', 'لا توجد مقالات منشورة بعد.')); return; }
        r.data.forEach(function (a) { host.append(articleRow(a)); });
      });
  }

  function pageDiscussions() {
    var host = $('coList');
    sb.from('community_discussions').select('id,title,body,author_name,member_id,created_at')
      .eq('status', 'approved').order('created_at', { ascending: false }).limit(50)
      .then(function (r) {
        host.replaceChildren();
        if (!r.data || !r.data.length) { host.append(el('div', 'co-empty', 'لا توجد مناقشات منشورة بعد.')); return; }
        r.data.forEach(function (d) { host.append(discussionRow(d)); });
      });
  }

  /* بوابة الكتابة: الزائر يرى دعوة تسجيل بدل النموذج */
  function gateWrite(form, why) {
    if (currentUser) return true;
    form.replaceChildren(registerPanel(why));
    return false;
  }

  function pageWrite() {
    var form = $('coForm');
    var sel = $('coTopic');
    if (!gateWrite(form, 'كتابة المقالات متاحة للأعضاء المسجلين. سجّل حسابك المجاني وشارك معرفتك.')) return;
    TOPICS.forEach(function (t) { sel.append(el('option', null, t)); });
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var title = $('coTitle').value.trim(),
          body = $('coBody').value.trim(), topic = $('coTopic').value;
      say('coMsg', '', true);
      sb.rpc('submit_community_article', {
        p_title: title, p_body: body, p_topic: topic
      }).then(function (r) {
        if (r.error) return say('coMsg', srvErr(r, 'تعذر إرسال المقال. جرّب مرة أخرى.'), false);
        $('coTitle').value = ''; $('coBody').value = '';
        say('coMsg', 'وصل مقالك وسيظهر بعد مراجعة إدارة الموقع. شكرًا لمشاركتك!', true);
      }).catch(function () { say('coMsg', 'تعذر إرسال المقال. جرّب مرة أخرى.', false); });
    });
  }

  function pageNewDiscussion() {
    var form = $('coForm');
    if (!gateWrite(form, 'فتح المناقشات متاح للأعضاء المسجلين. سجّل حسابك المجاني وابدأ الحوار.')) return;
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var title = $('coTitle').value.trim(), body = $('coBody').value.trim();
      say('coMsg', '', true);
      sb.rpc('start_community_discussion', {
        p_title: title, p_body: body
      }).then(function (r) {
        if (r.error) return say('coMsg', srvErr(r, 'تعذر فتح المناقشة. جرّب مرة أخرى.'), false);
        $('coTitle').value = ''; $('coBody').value = '';
        say('coMsg', 'وصلت مناقشتك وستظهر بعد المراجعة. شكرًا!', true);
      }).catch(function () { say('coMsg', 'تعذر فتح المناقشة. جرّب مرة أخرى.', false); });
    });
  }

  function pageArticle() {
    var id = qp('id'), host = $('coArticle');
    if (!id) { host.append(el('div', 'co-empty', 'رابط غير صالح.')); return; }
    sb.from('community_articles').select('id,title,body,topic,author_name,member_id,created_at')
      .eq('id', id).eq('status', 'approved').maybeSingle()
      .then(function (r) {
        host.replaceChildren();
        if (!r.data) { host.append(el('div', 'co-empty', 'هذا المقال غير موجود أو لم يُنشر بعد.')); return; }
        var a = r.data;
        document.title = a.title + ' | مجتمع بر عنخ';
        var head = el('div', 'co-article');
        head.append(el('h1', null, a.title));
        var meta = el('div', 'co-meta');
        meta.append(el('span', 'co-chip', a.topic || 'عام'));
        meta.append(document.createTextNode('بقلم '));
        meta.append(memberLink(a.member_id, a.author_name));
        meta.append(el('span', null, fmtDate(a.created_at)));
        meta.append(reportButton('article', a.id));
        head.append(meta);
        head.append(el('div', 'co-body-text', a.body));
        host.append(head);
      });
  }

  function pageDiscussion() {
    var id = qp('id'), host = $('coArticle'), repliesHost = $('coReplies');
    if (!id) { host.append(el('div', 'co-empty', 'رابط غير صالح.')); return; }
    sb.from('community_discussions').select('id,title,body,author_name,member_id,created_at')
      .eq('id', id).eq('status', 'approved').maybeSingle()
      .then(function (r) {
        host.replaceChildren();
        if (!r.data) { host.append(el('div', 'co-empty', 'هذه المناقشة غير موجودة أو لم تُنشر بعد.')); return; }
        var d = r.data;
        document.title = d.title + ' | مجتمع بر عنخ';
        var head = el('div', 'co-article');
        head.append(el('h1', null, d.title));
        var meta = el('div', 'co-meta');
        meta.append(document.createTextNode('فتحها '));
        meta.append(memberLink(d.member_id, d.author_name));
        meta.append(el('span', null, fmtDate(d.created_at)));
        meta.append(reportButton('discussion', d.id));
        head.append(meta);
        head.append(el('div', 'co-body-text', d.body));
        host.append(head);
        loadReplies(d.id);
      });

    function loadReplies(did) {
      sb.from('community_replies').select('id,body,author_name,member_id,created_at')
        .eq('discussion_id', did).eq('status', 'approved').order('created_at', { ascending: true }).limit(100)
        .then(function (r) {
          repliesHost.replaceChildren();
          if (!r.data || !r.data.length) { repliesHost.append(el('div', 'co-empty', 'لا توجد ردود بعد.')); return; }
          r.data.forEach(function (rep) {
            var row = el('div', 'co-reply');
            var meta = el('div', 'co-meta');
            meta.append(memberLink(rep.member_id, rep.author_name));
            meta.append(el('span', null, fmtDate(rep.created_at)));
            meta.append(reportButton('reply', rep.id));
            row.append(meta);
            row.append(el('p', null, rep.body));
            repliesHost.append(row);
          });
        });
    }

    var form = $('coForm');
    if (!gateWrite(form, 'الرد على المناقشات متاح للأعضاء المسجلين.')) return;
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var body = $('coBody').value.trim();
      say('coMsg', '', true);
      sb.rpc('reply_to_discussion', {
        p_discussion_id: id, p_body: body
      }).then(function (r) {
        if (r.error) return say('coMsg', srvErr(r, 'تعذر إرسال الرد. جرّب مرة أخرى.'), false);
        $('coBody').value = '';
        say('coMsg', 'وصل ردك وسيظهر بعد المراجعة.', true);
      }).catch(function () { say('coMsg', 'تعذر إرسال الرد. جرّب مرة أخرى.', false); });
    });
  }

  function pageLeaderboard() {
    var host = $('coBoard');
    var mode = 'general';
    var tabs = $('coBoardTabs');
    if (tabs) {
      tabs.querySelectorAll('button').forEach(function (b) {
        b.addEventListener('click', function () {
          mode = b.dataset.board;
          tabs.querySelectorAll('button').forEach(function (x) { x.classList.toggle('co-tab-on', x === b); });
          load();
        });
      });
    }
    function draw(r) {
      host.replaceChildren();
      var empty = mode === 'quiz' ? 'لا توجد نقاط اختبارات بعد.' : (mode === 'daily' ? 'لا نقاط اليوم بعد. كن أول من يظهر!' : mode === 'weekly' ? 'لا نقاط هذا الأسبوع بعد.' : 'لا توجد نقاط بعد. كن أول من يدخل اللوحة!');
      if (!r.data || !r.data.length) { host.append(el('div', 'co-empty', empty)); return; }
      r.data.forEach(function (row, i) {
        if (row.badges) row.badges = window.paTitlesFor ? window.paTitlesFor(row.member_id, row.badges) : row.badges;
        var item = el('div', 'co-item co-board-row');
        var rank = el('span', 'lb-rank' + (i < 3 ? ' lb-r' + (i + 1) : ''), String(i + 1));
        item.append(rank);
        item.dataset.mid = row.member_id;
        if (window.paBanner && row.badges && row.badges.length) item.prepend(window.paBanner(row.badges, true));
        var lav = el('img', 'lb-av'); lav.alt = '';
        lav.src = window.paAv.src(row.avatar_url, row.badges || []);
        lav.dataset.raw = row.avatar_url || '';
        lav.onerror = function () { lav.onerror = null; lav.src = window.paAv.src(null, row.badges || []); };
        item.append(lav);
        var mid = el('div', 'co-board-mid');
        var name = el('h3', null, row.display_name || 'عضو');
        var lfb = window.paFounderBadge && window.paFounderBadge(row.member_id, true);
        if (lfb) { var lw = el('span', 'pa-name-wrap'); lw.append(name, lfb); mid.append(lw); } else mid.append(name);
        if (row.badges && row.badges.length) {
          var bs = el('div', 'co-meta');
          row.badges.forEach(function (b) { if (b === 'المؤسس') return; bs.append(el('span', 'co-chip co-badge', b)); });
          mid.append(bs);
        }
        item.append(mid);
        item.append(el('span', 'co-points', (mode === 'quiz' ? row.quiz_points : row.points) + ' نقطة'));
        item.addEventListener('click', function () { location.href = '/community/member/?id=' + row.member_id; });
        host.append(item);
      });
      if (window.paBanner && mode !== 'general' && r.data.length) {
        var ids = r.data.map(function (x) { return x.member_id; });
        sb.from('member_badges').select('member_id,badge').in('member_id', ids).then(function (br) {
          var by = {};
          (br.data || []).forEach(function (b) { (by[b.member_id] = by[b.member_id] || []).push(b.badge); });
          host.querySelectorAll('.co-board-row').forEach(function (it) {
            var t = by[it.dataset.mid];
            if (t && !it.querySelector('.tb')) it.prepend(window.paBanner(t, true));
            var li = it.querySelector('.lb-av'); if (t && li && !li.dataset.raw) li.src = window.paAv.src(null, t);
          });
        }).catch(function () {});
      }
    }
    function load() {
      if (mode === 'quiz') {
        sb.from('community_quiz_leaderboard').select('member_id,display_name,avatar_url,quiz_points')
          .then(draw).catch(function () {});
      } else if (mode === 'daily' || mode === 'weekly') {
        sb.from(mode === 'daily' ? 'community_leaderboard_daily' : 'community_leaderboard_weekly').select('member_id,display_name,avatar_url,points')
          .then(draw).catch(function () {});
      } else {
        sb.from('community_leaderboard').select('member_id,display_name,avatar_url,points,badges')
          .then(draw).catch(function () {});
      }
    }
    load();
    setInterval(load, 60000); // تحديث كل دقيقة
  }

  function pageMember() {
    var id = qp('id'), host = $('coProfile'), arts = $('coArticles'), discs = $('coDiscussions'), reps = $('coReplies');
    if (!id) { host.append(el('div', 'co-empty', 'رابط غير صالح.')); return; }
    sb.from('community_members_public').select('id,display_name,bio,avatar_url,created_at').eq('id', id).maybeSingle()
      .then(function (r) {
        host.replaceChildren();
        if (!r.data) { host.append(el('div', 'co-empty', 'هذا العضو غير موجود أو ملفه خاص.')); return; }
        var m = r.data;
        document.title = m.display_name + ' | مجتمع بر عنخ';
        var head = el('div', 'co-profile-head tbh');
        var mBan = window.paBanner ? window.paBanner([]) : null;
        if (mBan) head.append(mBan);
        if (mBan) { if (window.paCoverPhoto) window.paCoverPhoto(mBan, m.avatar_url); if (window.paCoverName) window.paCoverName(mBan, m.display_name); }
        if (window.paTilt) window.paTilt(head);
        var mTitles = [];
        var mring = el('div', 'tb-ring'), mimg = el('img', 'acc-photo'); mimg.alt = '';
        function mset() { mimg.src = window.paAv.src(m.avatar_url, mTitles); }
        mimg.onerror = function () { mimg.onerror = null; mimg.src = window.paAv.src(null, mTitles); };
        mset(); mring.append(mimg);
        var mid = el('div', 'tb-ident'); mid.append(mring, el('h1', 'tb-name', m.display_name));
        var after = el('div', 'tb-after');
        var mfb = window.paFounderBadge && window.paFounderBadge(id, false); if (mfb) after.append(mfb);
        if (m.bio) after.append(el('p', 'co-bio', m.bio));
        after.append(el('span', 'co-hint', 'عضو منذ ' + fmtDate(m.created_at)));
        head.append(mid, after);
        sb.from('member_badges').select('badge,awarded_at').eq('member_id', id)
          .then(function (br) {
            if (br.data && br.data.length) {
              mTitles = window.paTitlesFor(id, br.data.map(function (b) { return b.badge; })); mset(); if (window.paFx) window.paFx(mring, mTitles);
              if (window.paBanner && mBan) { var nb2 = window.paBanner(mTitles); mBan.replaceWith(nb2); mBan = nb2; if (window.paCoverPhoto) window.paCoverPhoto(nb2, m.avatar_url); if (window.paCoverName) window.paCoverName(nb2, m.display_name); }
              var bs = el('div', 'co-meta co-badges');
              mTitles.forEach(function (b) { if (b === 'المؤسس') return; bs.append(el('span', 'co-chip co-badge', b)); });
              after.append(bs);
            }
          });
        host.append(head);
      });
    sb.from('community_articles').select('id,title,body,topic,author_name,member_id,created_at')
      .eq('member_id', id).eq('status', 'approved').order('created_at', { ascending: false }).limit(20)
      .then(function (r) {
        arts.replaceChildren();
        if (!r.data || !r.data.length) { arts.append(el('div', 'co-empty', 'لا مقالات منشورة.')); return; }
        r.data.forEach(function (a) { arts.append(articleRow(a)); });
      });
    sb.from('community_discussions').select('id,title,body,author_name,member_id,created_at')
      .eq('member_id', id).eq('status', 'approved').order('created_at', { ascending: false }).limit(20)
      .then(function (r) {
        discs.replaceChildren();
        if (!r.data || !r.data.length) { discs.append(el('div', 'co-empty', 'لا مناقشات منشورة.')); return; }
        r.data.forEach(function (d) { discs.append(discussionRow(d)); });
      });
    sb.from('community_replies').select('id,body,discussion_id,created_at')
      .eq('member_id', id).eq('status', 'approved').order('created_at', { ascending: false }).limit(20)
      .then(function (r) {
        reps.replaceChildren();
        if (!r.data || !r.data.length) { reps.append(el('div', 'co-empty', 'لا ردود منشورة.')); return; }
        var list = el('div', 'co-list');
        r.data.forEach(function (rep) {
          var row = el('a', 'co-item');
          row.href = '/community/discussion/?id=' + rep.discussion_id;
          row.append(el('p', null, rep.body.slice(0, 160)));
          row.append(el('span', 'co-hint', fmtDate(rep.created_at)));
          list.append(row);
        });
        reps.append(list);
      });
  }

  /* نشاطي: للعضو المسجل — مساهماته وحالتها، وإعدادات الملف في صفحة الحساب */
  function pageMe() {
    var host = $('coProfile'), arts = $('coArticles'), discs = $('coDiscussions'), reps = $('coReplies');
    var rlist = $('coReading');
    if (!currentUser) {
      host.replaceChildren(registerPanel('صفحة "نشاطي" تعرض مساهماتك وحالة مراجعتها، وهي متاحة بعد تسجيل الدخول.'));
      [arts, discs, reps, rlist].forEach(function (h) { if (h) h.replaceChildren(el('div', 'co-empty', 'سجّل الدخول لعرض نشاطك.')); });
      return;
    }
    var uid = currentUser.id;
    document.title = 'نشاطي | مجتمع بر عنخ';
    var head = el('div', 'me-card tbh');
    var meTitles = [], meAvUrl = null;
    var ring = el('div', 'tb-ring');
    var av = el('img', 'acc-photo'); av.alt = '';
    function setAv() { av.src = window.paAv.src(meAvUrl, meTitles); }
    av.onerror = function () { av.onerror = null; av.src = window.paAv.src(null, meTitles); };
    setAv();
    ring.append(av);
    var body = el('div', 'me-body tb-after');
    var ident = el('div', 'tb-ident');
    ident.append(ring, el('h1', 'tb-name', currentName));
    var sub = el('p', 'me-sub', 'نشاطك في مجتمع بر عنخ: مساهماتك وحالة مراجعتها وقائمة قراءتك.');
    var stats = el('div', 'me-stats');
    var acts = el('div', 'me-actions');
    var edit = el('a', 'co-btn', 'تعديل حسابي'); edit.href = '/?account=1';
    var pub = el('a', 'co-btn co-ghost', 'ملفي العام'); pub.href = '/community/member/?id=' + uid;
    var priv = el('label', 'me-priv');
    var privTxt = el('span'); privTxt.append('ملفي: ');
    var privState = el('b', null, '...'); privTxt.append(privState);
    var sw = el('span', 'acc-switch');
    var swIn = el('input'); swIn.type = 'checkbox'; swIn.disabled = true; swIn.setAttribute('aria-label', 'ملفي عام');
    sw.append(swIn, el('span', 'acc-knob'));
    priv.append(privTxt, sw);
    function paintPriv() { privState.textContent = swIn.checked ? 'عام' : 'خاص'; }
    swIn.addEventListener('change', function () {
      var want = swIn.checked; swIn.disabled = true;
      sb.from('profiles').update({ is_public: want }).eq('id', uid).then(function (r) {
        if (r.error) swIn.checked = !want;
        swIn.disabled = false; paintPriv();
      }).catch(function () { swIn.checked = !want; swIn.disabled = false; paintPriv(); });
    });
    acts.append(edit, pub, priv);
    body.append(sub, stats, acts);
    var meBan = window.paBanner ? window.paBanner([]) : null;
    if (meBan) head.prepend(meBan);
    if (meBan) { if (window.paCoverPhoto) window.paCoverPhoto(meBan, null); if (window.paCoverName) window.paCoverName(meBan, currentName); }
    head.append(ident, body);
    var gear = el('button', 'me-gear'); gear.type = 'button'; gear.setAttribute('aria-label', 'إعدادات حسابي'); gear.setAttribute('aria-expanded', 'false');
    gear.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.5 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3h0a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5h0a1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9v0a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>';
    gear.addEventListener('click', function (e) { e.stopPropagation(); var o = head.classList.toggle('me-open'); gear.setAttribute('aria-expanded', o ? 'true' : 'false'); });
    document.addEventListener('click', function (e) { if (head.classList.contains('me-open') && !acts.contains(e.target)) { head.classList.remove('me-open'); gear.setAttribute('aria-expanded', 'false'); } });
    head.append(gear);
    host.replaceChildren(head);
    if (window.paTilt) window.paTilt(head);
    sb.from('profiles').select('avatar_url,is_public').eq('id', uid).maybeSingle().then(function (r) {
      if (r.data) {
        meAvUrl = r.data.avatar_url || null; setAv(); if (window.paCoverPhoto && meBan) window.paCoverPhoto(meBan, meAvUrl);
        swIn.checked = r.data.is_public !== false; swIn.disabled = false; paintPriv();
      }
    }).catch(function () {});
    sb.from('member_points').select('points').eq('member_id', uid).maybeSingle().then(function (r) {
      var s = el('span', 'me-stat'); s.append(el('b', null, String((r.data && r.data.points) || 0)), 'نقطة');
      stats.prepend(s);
    }).catch(function () {});
    sb.from('member_badges').select('badge').eq('member_id', uid).then(function (r) {
      var okT = window.paTitlesFor(uid, (r.data || []).map(function (b) { return b.badge; }));
      okT.forEach(function (b) { if (b === 'المؤسس') { var sfb = window.paFounderBadge(uid, true); if (sfb) stats.append(sfb); return; } stats.append(el('span', 'me-stat me-badge', b)); });
      meTitles = okT; setAv(); if (window.paFx) window.paFx(ring, meTitles);
      if (window.paBanner && okT.length) { var nb = window.paBanner(okT); if (meBan && meBan.parentNode) meBan.replaceWith(nb); meBan = nb; if (window.paCoverPhoto) window.paCoverPhoto(nb, meAvUrl); if (window.paCoverName) window.paCoverName(nb, currentName); }
    }).catch(function () {});

    function fill(dst, rows, empty, make) {
      dst.replaceChildren();
      if (!rows || !rows.length) { dst.append(el('div', 'co-empty', empty)); return; }
      rows.forEach(function (row) { dst.append(make(row)); });
    }
    function withStatus(node, st) {
      var chip = el('span', 'co-chip', st === 'approved' ? 'منشور' : st === 'rejected' ? 'مرفوض' : 'قيد المراجعة');
      node.querySelector('.co-meta, h3').append(chip);
      return node;
    }
    sb.from('community_articles').select('id,title,body,topic,author_name,member_id,created_at,status')
      .eq('member_id', uid).order('created_at', { ascending: false }).limit(20)
      .then(function (r) { fill(arts, r.data, 'لم ترسل مقالات بعد.', function (a) { return withStatus(articleRow(a), a.status); }); });
    sb.from('community_discussions').select('id,title,body,author_name,member_id,created_at,status')
      .eq('member_id', uid).order('created_at', { ascending: false }).limit(20)
      .then(function (r) { fill(discs, r.data, 'لم تفتح مناقشات بعد.', function (d) { return withStatus(discussionRow(d), d.status); }); });
    sb.from('community_replies').select('id,body,discussion_id,created_at,status')
      .eq('member_id', uid).order('created_at', { ascending: false }).limit(20)
      .then(function (r) {
        fill(reps, r.data, 'لم تكتب ردودًا بعد.', function (rep) {
          var row = el('a', 'co-item');
          row.href = '/community/discussion/?id=' + rep.discussion_id;
          var h = el('h3', null, 'رد على مناقشة');
          h.append(el('span', 'co-chip', rep.status === 'approved' ? 'منشور' : rep.status === 'rejected' ? 'مرفوض' : 'قيد المراجعة'));
          row.append(h);
          row.append(el('p', null, rep.body.slice(0, 160)));
          row.append(el('span', 'co-hint', fmtDate(rep.created_at)));
          return row;
        });
      });


    /* قائمة قراءتي: الصفحات المحفوظة وملاحظاتي الخاصة */
    function loadReading() {
      if (!rlist) return;
      sb.from('member_reading_list').select('page_id,note,saved_at')
        .eq('member_id', uid).order('saved_at', { ascending: false }).limit(50)
        .then(function (r) {
          rlist.replaceChildren();
          if (r.error || !r.data || !r.data.length) {
            rlist.append(el('div', 'co-empty', 'لم تحفظ صفحات بعد. زر «☆ حفظ» أسفل أي صفحة يضيفها هنا.'));
            return;
          }
          r.data.forEach(function (it) {
            var row = el('div', 'co-item co-reading-row');
            var a = el('a', null, pageTitleFromId(it.page_id));
            a.href = pageLinkFromId(it.page_id);
            var h = el('h3'); h.append(a);
            row.append(h);
            if (it.note) row.append(el('p', 'co-note', it.note));
            var meta = el('div', 'co-meta');
            meta.append(el('span', null, fmtDate(it.saved_at)));
            var rm = el('button', 'co-report', 'إزالة');
            rm.type = 'button';
            rm.addEventListener('click', function () {
              sb.rpc('remove_reading_item', { p_page_id: it.page_id }).then(loadReading).catch(loadReading);
            });
            meta.append(rm);
            row.append(meta);
            rlist.append(row);
          });
        })
        .catch(function () {});
    }
    loadReading();
  }

  function boot() {
    if (!window.supabase || !window.supabase.createClient) {
      var s = document.createElement('script');
      s.src = SB_SRC; s.crossOrigin = 'anonymous'; s.onload = boot;
      document.head.appendChild(s);
      return;
    }
    sb = window.supabase.createClient(SUPABASE_URL, SUPABASE_KEY);
    var page = document.body.dataset.cpage;
    loadAuth().then(function () {
      if (page === 'hub') pageHub();
      else if (page === 'articles') pageArticles();
      else if (page === 'write') pageWrite();
      else if (page === 'article') pageArticle();
      else if (page === 'discussions') pageDiscussions();
      else if (page === 'new-discussion') pageNewDiscussion();
      else if (page === 'discussion') pageDiscussion();
      else if (page === 'member') pageMember();
      else if (page === 'me') pageMe();
      else if (page === 'leaderboard') pageLeaderboard();
      if (page !== 'me' && page !== 'write' && page !== 'new-discussion') maybeNudge();
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
