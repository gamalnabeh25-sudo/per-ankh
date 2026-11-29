/* Per Ankh: built-in avatars (v2). 63 round gold-rimmed badges in /assets/avatars/<tier>-<n>.webp.
   Stored value in profiles.avatar_url is the text "builtin:<tier>-<n>". No letters, no photos of people. */
(function () {
  var TIERS = [
    { key: 'lotus', title: 'وردة اللوتس', rule: 'أول مشاركة معتمدة', count: 9, free: true },
    { key: 'scarab', title: 'الجعران الذهبي', rule: '5 ردود معتمدة', count: 9 },
    { key: 'maat', title: 'ريشة ماعت', rule: 'أول مقال معتمد', count: 18 },
    { key: 'palette', title: 'لوحة الكاتب', rule: '5 مقالات معتمدة', count: 9 },
    { key: 'chief', title: 'كبير الكتبة', rule: '500 نقطة', count: 9 },
    { key: 'guard', title: 'حارس بيت الحياة', rule: '2000 نقطة و30 يوم نشاط', count: 9 }
  ];
  var BYTITLE = {}, BYKEY = {};
  TIERS.forEach(function (t) { BYTITLE[t.title] = t.key; BYKEY[t.key] = t; });
  BYTITLE['المؤسس'] = 'guard';
  var V = '1';
  function file(tier, n) {
    var t = BYKEY[tier] || BYKEY.lotus;
    n = ((+n || 0) % t.count + t.count) % t.count;
    return '/assets/avatars/' + t.key + '-' + n + '.webp?v=' + V;
  }
  function top(titles) {
    var ord = ['المؤسس', 'حارس بيت الحياة', 'كبير الكتبة', 'لوحة الكاتب', 'ريشة ماعت', 'الجعران الذهبي', 'وردة اللوتس'];
    for (var i = 0; i < ord.length; i++) if (titles && titles.indexOf(ord[i]) > -1) return ord[i];
    return null;
  }
  window.paAv = {
    tiers: TIERS,
    svg: file, /* kept for older callers: returns the image URL */
    file: file,
    isBuiltin: function (u) {
      var m = typeof u === 'string' && /^builtin:(lotus|scarab|maat|palette|chief|guard)-([0-9]{1,2})$/.exec(u);
      return !!m && +m[2] < BYKEY[m[1]].count;
    },
    /* url: stored avatar_url; titles: array of title strings (may be empty) */
    src: function (url, titles) {
      if (window.paAv.isBuiltin(url)) { var m = url.slice(8).split('-'); return file(m[0], m[1]); }
      if (url && /^(https?:|data:|\/)/.test(url)) return url;
      var t = top(titles);
      return file(t ? BYTITLE[t] : 'lotus', 0);
    },
    value: function (tier, n) { return 'builtin:' + tier + '-' + n; },
    random: function () { return 'builtin:lotus-' + Math.floor(Math.random() * BYKEY.lotus.count); }
  };
})();
