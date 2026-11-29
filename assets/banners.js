/* Per Ankh: one layered banner per member title. Static hand-written SVG, no user input inside. */
(function () {
  var ORDER = ['المؤسس', 'حارس بيت الحياة', 'كبير الكتبة', 'لوحة الكاتب', 'ريشة ماعت', 'الجعران الذهبي', 'وردة اللوتس'];
  var KEY = { 'المؤسس': 'founder', 'حارس بيت الحياة': 'guard', 'كبير الكتبة': 'chief', 'لوحة الكاتب': 'palette', 'ريشة ماعت': 'maat', 'الجعران الذهبي': 'scarab', 'وردة اللوتس': 'lotus' };
  var G = '#e0bd73', G2 = '#f6dd9a', GD = '#8f6a28';
  // shared gold gradients (ids are unique per banner via the suffix s)
  function defs(s) {
    return '<defs><linearGradient id="gold' + s + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff0bf"/><stop offset=".45" stop-color="#e0bd73"/><stop offset="1" stop-color="#8f6a28"/></linearGradient>' +
      '<radialGradient id="glow' + s + '"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".95"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient></defs>';
  }
  function star(x, y, r, cls) {
    var p = [], i, a, rr;
    for (i = 0; i < 10; i++) { a = Math.PI / 5 * i - Math.PI / 2; rr = i % 2 ? r * 0.42 : r; p.push((x + rr * Math.cos(a)).toFixed(1) + ',' + (y + rr * Math.sin(a)).toFixed(1)); }
    return '<polygon class="' + (cls || '') + '" points="' + p.join(' ') + '" fill="' + G2 + '"/>';
  }
  function lotus(x, y, s, op, id) {
    var o = '<g transform="translate(' + x + ' ' + y + ') scale(' + s + ')" opacity="' + op + '">';
    [-60, -30, 60, 30, 0].forEach(function (a) { o += '<ellipse cx="0" cy="-17" rx="7.5" ry="19" transform="rotate(' + a + ')" fill="url(#gold' + id + ')" stroke="#5a3f12" stroke-opacity=".5" stroke-width=".8"/>'; });
    return o + '<path d="M-24 4q24 13 48 0" stroke="#5a3f12" stroke-opacity=".5" fill="none" stroke-width="1.5"/></g>';
  }
  var ART = {
    founder: function (s) {
      var bg = '<defs><linearGradient id="bf' + s + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#02050f"/><stop offset=".55" stop-color="#1b1446"/><stop offset="1" stop-color="#7a3d6a"/></linearGradient><radialGradient id="nb' + s + '"><stop offset="0" stop-color="#7fe0ff" stop-opacity=".5"/><stop offset="1" stop-color="#7fe0ff" stop-opacity="0"/></radialGradient></defs><rect width="600" height="120" fill="url(#bf' + s + ')"/>' +
        '<ellipse class="tb-aurora" cx="160" cy="30" rx="190" ry="34" fill="url(#nb' + s + ')"/><ellipse class="tb-aurora tb-aurora2" cx="450" cy="46" rx="170" ry="30" fill="#c79bff" opacity=".13"/>';
      var mid = '<g class="tb-skydrift">';
      for (var i = 0; i < 46; i++) { var x = (i * 97) % 640 - 20, y = (i * 53) % 116 + 2, r = (i % 4 === 0) ? 1.9 : 1.1; mid += '<circle class="tb-tw tb-tw' + (i % 3) + '" cx="' + x + '" cy="' + y + '" r="' + r + '" fill="#fff6d8"/><circle class="tb-tw tb-tw' + ((i + 1) % 3) + '" cx="' + (x + 640) + '" cy="' + y + '" r="' + r + '" fill="#fff6d8"/>'; }
      mid += '</g><g fill="none" stroke="' + G2 + '" stroke-opacity=".35" stroke-width="1"><ellipse cx="300" cy="64" rx="150" ry="40"/><ellipse cx="300" cy="64" rx="96" ry="26"/></g>' +
        '<path class="tb-shoot" d="M0 0L-46 18" stroke="#fff6d8" stroke-width="2" stroke-linecap="round"/><path class="tb-shoot tb-shoot2" d="M0 0L-38 14" stroke="#bfe9ff" stroke-width="1.6" stroke-linecap="round"/>';
      var emb = defs(s) + '<circle cx="300" cy="64" r="72" fill="url(#glow' + s + ')" opacity=".4" class="tb-pulse"/>' +
        '<g class="tb-orbit" style="transform-origin:300px 64px"><g fill="' + G2 + '"><path d="M450 64l7 -9l7 9l-7 9z"/><path d="M150 64l6 -8l6 8l-6 8z"/></g><circle cx="300" cy="24" r="4.5" fill="#7fe0ff"/></g>' +
        '<g class="tb-orbit tb-orbit2" style="transform-origin:300px 64px"><circle cx="396" cy="64" r="3.6" fill="#ffd1f0"/><path d="M204 64l5 -7l5 7l-5 7z" fill="#bfe9ff"/></g>' +
        '<g transform="translate(300 64)"><circle r="30" fill="#0a1230" stroke="url(#gold' + s + ')" stroke-width="3.2"/><g fill="none" stroke="url(#gold' + s + ')" stroke-width="4" stroke-linecap="round"><ellipse cx="0" cy="-10" rx="8" ry="10"/><path d="M0 0v22M-12 9h24"/></g></g>';
      return [bg, mid, emb];
    },
    lotus: function (s) {
      var bg = '<defs><linearGradient id="bl' + s + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a2a44"/><stop offset=".6" stop-color="#0a4a58"/><stop offset="1" stop-color="#0b6a68"/></linearGradient></defs><rect width="600" height="120" fill="url(#bl' + s + ')"/><circle cx="300" cy="50" r="90" fill="#9be7d6" fill-opacity=".1"/>';
      var mid = '<g class="tb-drift" fill="none" stroke="' + G2 + '" stroke-width="1.6">';
      for (var i = 0; i < 5; i++) mid += '<path stroke-opacity="' + (0.55 - i * 0.08) + '" d="M-100 ' + (76 + i * 10) + ' q25 -7 50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0 t50 0"/>';
      var emb = defs(s) + '<circle cx="300" cy="60" r="60" fill="url(#glow' + s + ')" opacity=".35"/>' + '<g stroke="#2f7a5a" stroke-width="3" fill="none"><path d="M300 76v44M110 80v40M500 82v38"/></g>' + lotus(110, 78, 1.1, .9, s) + lotus(500, 80, 1.05, .9, s) + lotus(300, 72, 1.7, 1, s);
      return [bg, mid + '</g>', emb];
    },
    scarab: function (s) {
      var bg = '<defs><linearGradient id="bs' + s + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1830"/><stop offset=".6" stop-color="#4a2f26"/><stop offset="1" stop-color="#b57a2b"/></linearGradient></defs><rect width="600" height="120" fill="url(#bs' + s + ')"/>';
      var mid = '<g class="tb-spin" style="transform-origin:300px 64px">';
      for (var i = 0; i < 28; i++) { var a = i * Math.PI / 14, r2 = i % 2 ? 66 : 82; mid += '<line x1="' + (300 + 42 * Math.cos(a)).toFixed(1) + '" y1="' + (64 + 42 * Math.sin(a)).toFixed(1) + '" x2="' + (300 + r2 * Math.cos(a)).toFixed(1) + '" y2="' + (64 + r2 * Math.sin(a)).toFixed(1) + '" stroke="' + G2 + '" stroke-opacity=".5" stroke-width="2.2" stroke-linecap="round"/>'; }
      mid += '</g>';
      var emb = defs(s) + '<circle cx="300" cy="64" r="78" fill="url(#glow' + s + ')" class="tb-pulse"/><circle cx="300" cy="64" r="36" fill="url(#gold' + s + ')"/>' +
        '<g fill="url(#gold' + s + ')" stroke="#4a3010" stroke-opacity=".6" stroke-width="1.4"><path d="M252 98q-72 -4 -142 -46q72 6 142 32z"/><path d="M348 98q72 -4 142 -46q-72 6 -142 32z"/></g>' +
        '<g stroke="#4a3010" stroke-opacity=".5" stroke-width="1.2"><path d="M240 90q-60 -8 -108 -34M230 84q-50 -10 -88 -30M348 90q60 -8 108 -34"/></g>' +
        '<g fill="#0c1a30" stroke="url(#gold' + s + ')" stroke-width="2.4"><ellipse cx="300" cy="70" rx="16" ry="21"/><circle cx="300" cy="47" r="8"/></g><path d="M300 52v38M284 68q16 7 32 0" stroke="' + G + '" stroke-width="1.8" fill="none"/>' +
        '<g stroke="' + G + '" stroke-width="2.4" fill="none" stroke-linecap="round"><path d="M285 62l-15 -9M285 72l-17 3M286 83l-14 11M315 62l15 -9M315 72l17 3M314 83l14 11"/></g>';
      return [bg, mid, emb];
    },
    maat: function (s) {
      var bg = '<defs><linearGradient id="bm' + s + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#12306a"/><stop offset="1" stop-color="#0a1830"/></linearGradient></defs><rect width="600" height="120" fill="url(#bm' + s + ')"/>';
      var mid = '<g fill="none" stroke="' + G + '" stroke-opacity=".22" stroke-width="1.5">';
      for (var j = -1; j < 13; j++) mid += '<path d="M' + (j * 50) + ' 116a25 25 0 0 1 50 0"/><path d="M' + (j * 50 + 25) + ' 96a25 25 0 0 1 50 0"/>';
      mid += '</g>';
      function feather(x, sc, op, cls) {
        var f = '<g class="' + cls + '" transform="translate(' + x + ' 60) scale(' + sc + ')" opacity="' + op + '"><path d="M0 -54C-24 -36 -24 24 0 54C24 24 24 -36 0 -54z" fill="url(#gold' + s + ')" stroke="#5a3f12" stroke-opacity=".5" stroke-width="1"/><path d="M-1 -52V60" stroke="#5a3f12" stroke-width="2.6"/><g stroke="#5a3f12" stroke-opacity=".55" stroke-width="1.2">';
        for (var k = -40; k <= 40; k += 9) f += '<path d="M0 ' + k + 'l-16 -8M0 ' + k + 'l16 -8"/>';
        return f + '</g></g>';
      }
      var emb = defs(s) + '<ellipse cx="300" cy="60" rx="74" ry="60" fill="url(#glow' + s + ')" opacity=".45" class="tb-pulse"/>' + feather(300, 1.2, 1, 'tb-sway') + feather(140, .66, .55, 'tb-sway2') + feather(460, .66, .55, 'tb-sway2');
      return [bg, mid, emb];
    },
    palette: function (s) {
      var bg = '<defs><linearGradient id="bp' + s + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#33281a"/><stop offset="1" stop-color="#14202e"/></linearGradient></defs><rect width="600" height="120" fill="url(#bp' + s + ')"/>';
      var mid = '<g stroke="' + G + '" stroke-opacity=".18" stroke-width="1"><path d="M0 28h600M0 58h600M0 88h600"/></g><g fill="' + G + '" fill-opacity=".14" font-family="PerAnkhHiero,Noto Sans Egyptian Hieroglyphs,serif" font-size="26"><text x="40" y="52">𓏞</text><text x="520" y="86">𓂋</text><text x="110" y="100">𓈖</text><text x="450" y="40">𓏏</text></g>';
      var emb = defs(s) + '<ellipse cx="300" cy="64" rx="130" ry="46" fill="url(#glow' + s + ')" opacity=".3"/>' +
        '<g stroke="url(#gold' + s + ')" stroke-width="4" stroke-linecap="round"><path d="M196 24L396 98"/><path d="M212 14L408 84"/></g>' +
        '<g transform="translate(300 64) rotate(-4)"><rect x="-114" y="-14" width="228" height="36" rx="6" fill="#0a0f18" opacity=".5"/><rect x="-114" y="-19" width="228" height="36" rx="6" fill="url(#gold' + s + ')" stroke="#f6dd9a" stroke-width="1.2"/><rect x="-98" y="-8" width="134" height="13" rx="6.5" fill="#3d2812"/><circle cx="62" cy="-1" r="9.5" fill="#b13a22"/><circle cx="90" cy="-1" r="9.5" fill="#101418"/><circle cx="62" cy="-3" r="3" fill="#fff" opacity=".25"/></g>' +
        '<path d="M486 40q20 -2 20 16v22q0 10 -20 10q-20 0 -20 -10v-22q0 -18 20 -16z" fill="none" stroke="url(#gold' + s + ')" stroke-width="3"/><path d="M472 52h28" stroke="' + G + '" stroke-width="2"/>';
      return [bg, mid, emb];
    },
    chief: function (s) {
      var bg = '<defs><linearGradient id="bc' + s + '" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6f5220"/><stop offset=".5" stop-color="#d7b56a"/><stop offset="1" stop-color="#6f5220"/></linearGradient></defs><rect width="600" height="120" fill="url(#bc' + s + ')"/>';
      var mid = '<g fill="none" stroke="#2f230b" stroke-opacity=".5" stroke-width="2.2">';
      [66, 176, 424, 534].forEach(function (x) { mid += '<rect x="' + (x - 32) + '" y="26" width="64" height="62" rx="31"/><path d="M' + (x - 14) + ' 88v9M' + (x + 14) + ' 88v9M' + (x - 22) + ' 97h44"/><circle cx="' + x + '" cy="57" r="5" fill="#2f230b"/>'; });
      mid += '</g>';
      var emb = defs(s) + '<ellipse cx="300" cy="62" rx="110" ry="50" fill="url(#glow' + s + ')" opacity=".6" class="tb-pulse"/><g transform="translate(300 62)"><rect x="-74" y="-16" width="148" height="44" rx="22" fill="#000" opacity=".25"/><rect x="-74" y="-22" width="148" height="44" rx="22" fill="#fbecc0" stroke="#2f230b" stroke-width="3"/><ellipse cx="-74" cy="0" rx="10" ry="22" fill="#e3c57a" stroke="#2f230b" stroke-width="3"/><ellipse cx="74" cy="0" rx="10" ry="22" fill="#e3c57a" stroke="#2f230b" stroke-width="3"/><g stroke="#2f230b" stroke-opacity=".7" stroke-width="2"><path d="M-44 -10h88M-50 0h100M-44 10h88"/></g><path d="M-22 28h44" stroke="#a8321f" stroke-width="5" stroke-linecap="round"/><circle cx="0" cy="28" r="7" fill="#a8321f" stroke="#2f230b" stroke-width="2"/></g>';
      return [bg, mid, emb];
    },
    guard: function (s) {
      var bg = '<defs><linearGradient id="bg' + s + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#040c1e"/><stop offset="1" stop-color="#0e2a52"/></linearGradient></defs><rect width="600" height="120" fill="url(#bg' + s + ')"/>';
      var mid = '';
      for (var r = 0; r < 2; r++) for (var c = 0; c < 15; c++) { if (c > 4 && c < 9) continue; mid += star(18 + c * 43 + (r ? 21 : 0), 20 + r * 66, r ? 6 : 8, 'tb-tw tb-tw' + ((c + r) % 3)); }
      var emb = defs(s) + '<ellipse cx="300" cy="60" rx="100" ry="58" fill="url(#glow' + s + ')" opacity=".5" class="tb-pulse"/>' +
        '<g fill="url(#gold' + s + ')" stroke="#4a3010" stroke-opacity=".6" stroke-width="1.2"><path d="M262 60q-62 -26 -128 -6q62 4 128 24z"/><path d="M338 60q62 -26 128 -6q-62 4 -128 24z"/></g><g stroke="#4a3010" stroke-opacity=".5"><path d="M250 62q-50 -14 -100 -6M248 68q-46 -6 -90 0M350 62q50 -14 100 -6M352 68q46 -6 90 0"/></g>' +
        '<g transform="translate(300 60)"><path d="M-46 0q46 -36 92 0q-46 36 -92 0z" fill="#0a1a33" stroke="url(#gold' + s + ')" stroke-width="3.4"/><circle cx="0" cy="0" r="14" fill="url(#gold' + s + ')"/><circle cx="0" cy="0" r="6" fill="#040c1e"/><circle cx="-4" cy="-4" r="2.4" fill="#fff" opacity=".7"/><path d="M-8 14q-8 24 -26 26M12 14q4 16 20 20" stroke="url(#gold' + s + ')" stroke-width="3.4" fill="none" stroke-linecap="round"/></g>';
      return [bg, mid, emb];
    }
  };
  function plainArt(s) {
    return ['<defs><linearGradient id="bn' + s + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#173759"/><stop offset="1" stop-color="#0a1a2e"/></linearGradient></defs><rect width="600" height="120" fill="url(#bn' + s + ')"/>',
      '<g stroke="' + G + '" stroke-opacity=".22" stroke-width="2"><path d="M0 26h600M0 94h600"/></g>',
      defs(s) + '<g fill="none" stroke="url(#gold' + s + ')" stroke-width="3.2" stroke-linecap="round"><ellipse cx="300" cy="46" rx="10" ry="12"/><path d="M300 58v34M282 70h36"/></g>'];
  }
  function top(titles) {
    for (var i = 0; i < ORDER.length; i++) if (titles && titles.indexOf(ORDER[i]) > -1) return ORDER[i];
    return null;
  }
  // Founder badge: exclusive to one profile id. Shown only when the id matches; the title text from the database is ignored for everyone else.
  var FOUNDER_ID = 'f43d4acc-0abb-46c9-8860-a9a0fac48113';
  window.paFounderId = FOUNDER_ID;
  window.paTitlesFor = function (id, titles) { return (titles || []).filter(function (t) { return t !== 'المؤسس' || id === FOUNDER_ID; }); };
  window.paFounderBadge = function (id, compact) {
    if (id !== FOUNDER_ID) return null;
    var b = document.createElement('span');
    b.className = 'pa-fb' + (compact ? ' pa-fb-s' : '');
    b.setAttribute('role', 'img'); b.setAttribute('aria-label', 'المؤسس');
    b.innerHTML = '<svg class="pa-fb-ic" viewBox="0 0 64 40" aria-hidden="true"><defs><linearGradient id="pafbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff2c4"/><stop offset=".5" stop-color="#e2bd68"/><stop offset="1" stop-color="#8a6224"/></linearGradient></defs>' +
      '<g fill="url(#pafbg)" stroke="#5a3f12" stroke-width=".8" stroke-opacity=".6"><path d="M32 22C26 22 20 18 6 17c4 5 9 8 16 9-5 1-9 3-12 6 8-1 14-2 22-1z"/><path d="M32 22c6 0 12-4 26-5-4 5-9 8-16 9 5 1 9 3 12 6-8-1-14-2-22-1z"/><circle cx="32" cy="17" r="8"/></g><circle cx="32" cy="17" r="3.2" fill="#7a3cff"/><circle cx="31" cy="16" r="1" fill="#fff" opacity=".8"/></svg><span class="pa-fb-tx">المؤسس</span>';
    return b;
  };
  var uid = 0;
  function svgWrap(inner) { return '<svg viewBox="0 0 600 120" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">' + inner + '</svg>'; }
  // Founder's own cover image (his design, shown as-is). Animated overlay is a preview variant: add ?fx=1 to the URL, or set COVER_FX = true.
  var COVER = '/assets/founder-cover.jpg?v=3', COVER_FX = true;
  function coverBanner(fx) {
    var d = document.createElement('div');
    d.className = 'tb tb-cover' + (fx ? ' tb-cover-fx' : '');
    d.setAttribute('aria-hidden', 'true');
        var st = document.createElement('div'); st.className = 'tbc-stage';
    var im = document.createElement('img'); im.className = 'tbc-img'; im.src = COVER; im.alt = ''; 
    st.append(im);
    if (fx) st.insertAdjacentHTML('beforeend', '<div class="tbc-fx"><i class="tbc-glow"></i><u class="tbc-st" style="left:8%;top:10%;animation-delay:-0.0s;animation-duration:5.0s"></u><u class="tbc-st" style="left:22%;top:6%;animation-delay:-1.7s;animation-duration:6.0s"></u><u class="tbc-st" style="left:33%;top:22%;animation-delay:-3.4s;animation-duration:7.0s"></u><u class="tbc-st" style="left:44%;top:5%;animation-delay:-5.1s;animation-duration:8.0s"></u><u class="tbc-st" style="left:58%;top:9%;animation-delay:-6.8s;animation-duration:5.0s"></u><u class="tbc-st" style="left:70%;top:6%;animation-delay:-1.5s;animation-duration:6.0s"></u><u class="tbc-st" style="left:81%;top:16%;animation-delay:-3.2s;animation-duration:7.0s"></u><u class="tbc-st" style="left:92%;top:8%;animation-delay:-4.9s;animation-duration:8.0s"></u><u class="tbc-st" style="left:14%;top:34%;animation-delay:-6.6s;animation-duration:5.0s"></u><u class="tbc-st" style="left:90%;top:38%;animation-delay:-1.3s;animation-duration:6.0s"></u><u class="tbc-st" style="left:26%;top:50%;animation-delay:-3.0s;animation-duration:7.0s"></u><u class="tbc-st" style="left:76%;top:48%;animation-delay:-4.7s;animation-duration:8.0s"></u></div>');
    d.append(st);
    return d;
  }
  // Cover for every member except the founder: original night-sky art, golden medallion (member photo) and plaque (member name). Swap MEMBER_COVER for new art with the same layout.
  var MEMBER_COVER = '/assets/member-cover/cover.webp?v=2';
  function memberCover(title) {
    var d = document.createElement('div');
    d.className = 'tb tb-cover tb-cover-member';
    d.setAttribute('aria-hidden', 'true');
    var st = document.createElement('div'); st.className = 'tbc-stage';
    var im = document.createElement('img'); im.className = 'tbc-img'; im.src = MEMBER_COVER; im.alt = '';
    st.append(im);
    if (title) { var tt = document.createElement('div'); tt.className = 'tbc-title'; tt.textContent = title; st.append(tt); }
    d.append(st);
    return d;
  }
  // Put the member's uploaded photo inside the cover's golden medallion (position measured on the image, in % so it holds at every width).
  window.paCoverPhoto = function (banner, url) {
    if (!banner || !banner.classList || !banner.classList.contains('tb-cover')) return;
    var st = banner.querySelector('.tbc-stage'); if (!st) return;
    var old = st.querySelector('.tbc-photo'); if (old) old.remove();
    if (banner.classList.contains('tb-cover-member') && window.paAv) url = window.paAv.src(url, []);
    else if (!url || typeof url !== 'string' || (window.paAv && window.paAv.isBuiltin(url)) || !/^(https?:|\/)/.test(url)) return;
    if (!url) return;
    var w = document.createElement('div'); w.className = 'tbc-photo';
    var im = document.createElement('img'); im.alt = ''; im.src = url;
    im.onerror = function () { w.remove(); };
    w.append(im); st.append(w);
  };
  // Live display name on the black marble plate (the image itself has no name). Auto-fits the plate width.
  function fitName(box) {
    var sp = box.firstChild; if (!sp) return;
    box.style.setProperty('--fit', 1);
    var w = sp.scrollWidth, bw = box.clientWidth;
    if (w > bw && w > 0) box.style.setProperty('--fit', Math.max(0.28, bw / w * 0.98).toFixed(3));
  }
  window.paCoverName = function (banner, name) {
    if (!banner || !banner.classList || !banner.classList.contains('tb-cover')) return;
    var st = banner.querySelector('.tbc-stage'); if (!st) return;
    var box = st.querySelector('.tbc-name');
    name = (name || '').toString().trim().slice(0, 60);
    if (!name) { if (box) box.remove(); return; }
    if (!box) { box = document.createElement('div'); box.className = 'tbc-name'; box.append(document.createElement('span')); st.append(box); }
    box.firstChild.textContent = name; box.classList.toggle('tbc-ar', /[\u0600-\u06FF]/.test(name)); box.setAttribute('role', 'img'); box.setAttribute('aria-label', name);
    fitName(box);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { fitName(box); });
    window.addEventListener('load', function () { fitName(box); }, { once: true });
    [300, 900, 2200].forEach(function (ms) { setTimeout(function () { if (box.isConnected) fitName(box); }, ms); });
    if (window.ResizeObserver && !box._ro) { box._ro = new ResizeObserver(function () { fitName(box); }); box._ro.observe(box); }
  };
  window.paSetCoverNames = function (name) { document.querySelectorAll('.tb-cover').forEach(function (b) { window.paCoverName(b, name); }); };
  window.paBanner = function (titles, mini) {
    var t = top(titles), k = t ? KEY[t] : 'none', s = 'x' + (++uid);
    if (k === 'founder' && !mini) return coverBanner(COVER_FX || /[?&]fx=1/.test(location.search));
    if (!mini) return memberCover(t);
    var parts = t ? ART[k](s) : plainArt(s);
    var d = document.createElement('div');
    d.className = 'tb tb-' + k + (mini ? ' tb-mini' : '');
    d.setAttribute('aria-hidden', 'true');
    d.innerHTML = '<div class="tb-l tb-l1">' + svgWrap(parts[0]) + '</div><div class="tb-l tb-l2">' + svgWrap(parts[1]) + '</div><div class="tb-l tb-l3">' + svgWrap(parts[2]) + '</div><div class="tb-shine"></div>';
    if (t && !mini) { var l = document.createElement('span'); l.className = 'tb-label'; l.textContent = t; d.append(l); }
    return d;
  };
  // 3D tilt + parallax for a card; respects reduced motion, light on phones
  window.paTilt = function (card) {
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var raf = 0, x = 0, y = 0;
    function apply() { raf = 0; card.style.setProperty('--px', x.toFixed(3)); card.style.setProperty('--py', y.toFixed(3)); card.style.transform = 'perspective(900px) rotateX(' + (-y * 4).toFixed(2) + 'deg) rotateY(' + (x * 5).toFixed(2) + 'deg)'; }
    function move(e) {
      var p = e.touches ? e.touches[0] : e, r = card.getBoundingClientRect();
      x = Math.max(-1, Math.min(1, ((p.clientX - r.left) / r.width - .5) * 2));
      y = Math.max(-1, Math.min(1, ((p.clientY - r.top) / r.height - .5) * 2));
      if (!raf) raf = requestAnimationFrame(apply);
    }
    function leave() { x = 0; y = 0; if (!raf) raf = requestAnimationFrame(apply); }
    card.classList.add('tilt');
    card.addEventListener('pointermove', move);
    card.addEventListener('pointerleave', leave);
    card.addEventListener('pointerup', function (e) { if (e.pointerType !== 'mouse') leave(); });
    card.addEventListener('pointercancel', leave);
  };
  // founder-only moving halo around a photo ring: orbiting stars and drifting shapes
  window.paFx = function (ring, titles) {
    if (!ring) return;
    var old = ring.querySelector('.fx-orbits'); if (old) old.remove();
    ring.classList.remove('fx-on');
    if (!titles || titles.indexOf('المؤسس') < 0) return;
    ring.classList.add('fx-on');
    var w = document.createElement('span'); w.className = 'fx-orbits'; w.setAttribute('aria-hidden', 'true');
    w.innerHTML = '<i class="fx-o fx-o1"><b></b></i><i class="fx-o fx-o2"><b></b></i><i class="fx-o fx-o3"><b></b></i><u class="fx-d fx-d1"></u><u class="fx-d fx-d2"></u><u class="fx-d fx-d3"></u>';
    ring.append(w);
  };
  window.paTopTitle = top;
})();
