/* بر عنخ: اقتراحات العضو وردود الإدارة — العضو يشوف اقتراحه ويرى أن الرد وصله.
   البيانات في جدول suggestions، والرد في admin_reply. القراءة محمية بـ RLS:
   العضو يقرأ اقتراحاته فقط، والإدارة تقرأ الكل وتكتب الرد. */
(function () {
  'use strict';
  var URL = 'https://cmhxfkkxlijjvjgvqctj.supabase.co';
  var KEY = 'sb_publishable_iTQCxO9-vnDJIiksePF5Hg_yrQbcsFA';
  var STATUS = {
    new: 'وصلنا اقتراحك',
    reviewing: 'قيد المراجعة',
    implemented: 'تم تنفيذه',
    closed: 'مغلق'
  };

  function esc(t) {
    return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function arDate(iso) {
    try {
      return new Date(iso).toLocaleDateString('ar-EG', { year: 'numeric', month: 'long', day: 'numeric' });
    } catch (e) { return ''; }
  }

  function render(host, rows) {
    host.replaceChildren();
    if (!rows || !rows.length) return;
    var title = document.createElement('h4');
    title.className = 'my-sug-title';
    title.textContent = 'اقتراحاتك وردودنا عليها';
    host.append(title);
    rows.forEach(function (r) {
      var card = document.createElement('div');
      card.className = 'my-sug';
      var head = document.createElement('div');
      head.className = 'my-sug-head';
      var subj = document.createElement('b');
      subj.textContent = r.subject || 'اقتراح';
      var badge = document.createElement('span');
      badge.className = 'my-sug-badge';
      badge.textContent = STATUS[r.status] || r.status || '';
      head.append(subj, badge);
      var body = document.createElement('p');
      body.className = 'my-sug-body';
      body.textContent = r.body || '';
      var meta = document.createElement('div');
      meta.className = 'my-sug-meta';
      meta.textContent = 'أرسلته في ' + arDate(r.created_at);
      card.append(head, body, meta);
      if (r.admin_reply) {
        var rep = document.createElement('div');
        rep.className = 'my-sug-reply';
        var who = document.createElement('b');
        who.textContent = 'رد إدارة بر عنخ';
        var when = document.createElement('span');
        when.className = 'my-sug-meta';
        when.textContent = r.replied_at ? ' · ' + arDate(r.replied_at) : '';
        var txt = document.createElement('p');
        txt.textContent = r.admin_reply;
        rep.append(who, when, txt);
        card.append(rep);
      } else {
        var wait = document.createElement('div');
        wait.className = 'my-sug-wait';
        wait.textContent = 'وصلنا اقتراحك، ولم يُكتب الرد بعد. سيظهر هنا فور كتابته.';
        card.append(wait);
      }
      host.append(card);
    });
  }

  function start() {
    var host = document.getElementById('mySuggestions');
    if (!host || !window.supabase || !window.supabase.createClient) return;
    var sb = window.supabase.createClient(URL, KEY);
    function load(user) {
      if (!user) { host.replaceChildren(); return; }
      sb.from('suggestions')
        .select('id,subject,body,status,created_at,admin_reply,replied_at')
        .eq('user_id', user.id)
        .order('created_at', { ascending: false })
        .then(function (r) { if (!r.error) render(host, r.data); });
    }
    sb.auth.getSession().then(function (a) {
      load(a && a.data && a.data.session && a.data.session.user);
    });
    sb.auth.onAuthStateChange(function (_e, session) { load(session && session.user); });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else { start(); }
})();
