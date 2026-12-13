/* الهرم الأكبر — المقطع الرأسي: الممرات والحجرات
   كل رقم من صفحة مطبوعة من بيترى ١٨٨٣، والمقياس واحد في المشهد كله.
   المحور x شمالًا من مركز الهرم، و y فوق مستوى الرصيف (قاعدة الهرم)، بالمتر. */
(function () {
  'use strict';
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  var RND = mulberry32(20261213);
  var stage = document.getElementById('stage');
  var canvas = document.getElementById('gl');

  /* ---------- الهندسة: بيترى ١٨٨٣، جدول ص٩٥ (بالبوصة) ---------- */
  var IN26 = 0.0254;
  function m(v) { return v * IN26; }
  var P = {
    halfBase: m(4534.4),        /* نصف القاعدة 9068.8 بوصة (ص٣٩) */
    apex: m(4534.4) * Math.tan(51.8444 * Math.PI / 180),   /* الزاوية ٥١°٥٠′٤٠″ (ص٤٢) */
    entrance: [m(4010.0), m(668.2)],
    junction: [m(3016.3), m(179.9)],
    descEnd:  [m(306),    m(-1181)],
    subN:     [m(-40),    m(-1178)],
    subRoof:  [m(-203),   m(-1056)],
    subS:     [m(-366),   m(-1219)],
    subSEnd:  [m(-1012),  m(-1213)],
    ascEnd:   [m(1626.8), m(852.6)],
    qN:       [m(102.0),  m(834.4)],
    qRoof:    [m(3.0),    m(1078.7)],
    galS:     [m(-61.7),  m(1689.0)],
    stepTop:  [m(-4),     m(1694.1)],
    antN:     [m(-113.7), m(1692.6)],
    antS:     [m(-229.8), m(1841.5)],
    kFloor:   [m(-330.9), m(1692.8)],
    kRoof:    m(1921.6)
  };
  P.kS = m(-537.0);            /* الجدار الجنوبي للحجرة الملكية (ص٨٣) */
  P.qS = P.qN[0] - m(226.47);  /* طول حجرة الملكة ٢٢٦٫٤٧ بوصة (ص٦٦) */
  P.qWall = P.qN[1] + m(184.47);  /* ارتفاع الجدران ١٨٤٫٤٧ بوصة (ص٦٦) */
  P.kH = P.kRoof - P.kFloor[1];
  P.passH = m(47.3);
  P.galH = m(340);             /* نصف الارتفاع ١٦٧–١٧٢ بوصة (ص٧٤) */
  P.galTop = P.galS[1] + P.galH;

  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.localClippingEnabled = true;
  if ('outputColorSpace' in renderer) renderer.outputColorSpace = THREE.SRGBColorSpace;
  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(40, 1, 0.4, 4000);
  var clip = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);

  function cvs(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  function mkTex(c, rep) {
    var t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = rep ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    if ('colorSpace' in t) t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    return t;
  }
  var root = new THREE.Group(); scene.add(root);
  var amb = new THREE.AmbientLight(0xfff3dd, 1.25); scene.add(amb);
  var sun = new THREE.DirectionalLight(0xffe9c4, 1.5); sun.position.set(-60, 120, 90); scene.add(sun);
  var fill = new THREE.DirectionalLight(0x9fd0e8, 0.45); fill.position.set(70, 20, 60); scene.add(fill);

  /* ---------- نسيج وجه القطع: مداميك فوق الرصيف، وصخر تحته ---------- */
  var FX0 = -P.halfBase - 1, FX1 = P.halfBase + 1, FY0 = m(-1260), FY1 = P.apex + 1;
  var FW = FX1 - FX0, FH = FY1 - FY0;
  var faceTex = (function () {
    var W = 1024, H = Math.round(1024 * FH / FW), c = cvs(W, H), g = c.getContext('2d'), i;
    function X(v) { return (v - FX0) / FW * W; }
    function Y(v) { return (FY1 - v) / FH * H; }
    /* الصخر تحت الرصيف */
    g.fillStyle = '#4a4032'; g.fillRect(0, 0, W, H);
    var bands = [[-1, 2.4, '#5b503c'], [-4.6, 3.6, '#443a2c'], [-9.2, 5.2, '#564a37'],
                 [-15.5, 4.4, '#3e352a'], [-21.0, 6.6, '#514734'], [-27.5, 5.6, '#453b2d'], [-33.0, 6.4, '#574c39']];
    for (i = 0; i < bands.length; i++) {
      g.beginPath();
      var top = bands[i][0], hh = bands[i][1];
      g.moveTo(0, Y(top));
      for (var x = 0; x <= W; x += 24) g.lineTo(x, Y(top) + Math.sin(x * .013 + i * 1.7) * 4);
      for (var x2 = W; x2 >= 0; x2 -= 24) g.lineTo(x2, Y(top - hh) + Math.sin(x2 * .01 + i) * 5);
      g.closePath(); g.fillStyle = bands[i][2]; g.fill();
      g.strokeStyle = 'rgba(22,16,9,.28)'; g.lineWidth = 1.4; g.stroke();
    }
    for (i = 0; i < 9000; i++) {
      g.fillStyle = RND() < .5 ? 'rgba(28,20,11,.18)' : 'rgba(210,188,150,.11)';
      g.fillRect(RND() * W, RND() * H, 5, 3.4);
    }
    /* الحجر فوق الرصيف: مداميك أفقية، سمكها للرسم لا للقياس */
    var y = 0, ch = 1.35, k = 0;
    while (y < FY1) {
      var yy = Y(y), yh = Y(y + ch) ;
      g.fillStyle = (k % 2) ? '#cfae7d' : '#d6b684';
      g.fillRect(0, yh, W, yy - yh);
      g.fillStyle = 'rgba(90,66,32,.22)'; g.fillRect(0, yy - 1.6, W, 1.6);
      /* فواصل رأسية متفاوتة */
      var step = 3.4 + (k % 3) * 1.1, xo = ((k * 1.7) % 1) * step;
      for (var x3 = xo; x3 < FW; x3 += step) {
        g.fillStyle = 'rgba(90,66,32,.16)'; g.fillRect(X(FX0 + x3), yh, 1.4, yy - yh);
      }
      y += ch; ch = Math.max(0.9, ch - 0.035); k++;
    }
    for (i = 0; i < 12000; i++) {
      var px = RND() * W, py = RND() * Y(0);
      g.fillStyle = RND() < .5 ? 'rgba(255,246,220,.10)' : 'rgba(84,62,30,.10)';
      g.fillRect(px, py, 2.2, 2.2);
    }
    /* خط الرصيف */
    g.fillStyle = 'rgba(20,12,4,.5)'; g.fillRect(0, Y(0) - 1.2, W, 2.4);
    var lg = g.createLinearGradient(0, 0, W * .8, H);
    lg.addColorStop(0, 'rgba(255,248,224,.10)'); lg.addColorStop(1, 'rgba(22,14,4,.22)');
    g.fillStyle = lg; g.fillRect(0, 0, W, H);
    var t = mkTex(c, false);
    t.repeat.set(1 / FW, 1 / FH); t.offset.set(-FX0 / FW, -FY0 / FH);
    return t;
  })();

  var graniteTex = (function () {
    var S = 160, c = cvs(S, S), g = c.getContext('2d'), i;
    g.fillStyle = '#8d5a4a'; g.fillRect(0, 0, S, S);
    for (i = 0; i < 5200; i++) {
      var r = RND();
      g.fillStyle = r < .34 ? 'rgba(38,26,22,.55)' : (r < .68 ? 'rgba(198,150,132,.5)' : 'rgba(120,84,72,.45)');
      g.fillRect(RND() * S, RND() * S, 1 + RND() * 2.4, 1 + RND() * 2.4);
    }
    return mkTex(c, true);
  })();

  var limestoneTex = (function () {
    var S = 160, c = cvs(S, S), g = c.getContext('2d'), i;
    g.fillStyle = '#d9c39a'; g.fillRect(0, 0, S, S);
    for (i = 0; i < 4200; i++) {
      g.fillStyle = RND() < .5 ? 'rgba(255,250,232,.22)' : 'rgba(120,96,58,.16)';
      g.fillRect(RND() * S, RND() * S, 2, 2);
    }
    for (i = 0; i < 26; i++) {
      var rx = RND() * S, ry = RND() * S, rr = 4 + RND() * 16;
      var rg = g.createRadialGradient(rx, ry, 0, rx, ry, rr);
      rg.addColorStop(0, RND() < .5 ? 'rgba(160,130,86,.18)' : 'rgba(255,248,226,.16)');
      rg.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = rg; g.beginPath(); g.arc(rx, ry, rr, 0, 6.3); g.fill();
    }
    return mkTex(c, true);
  })();
  var rockTex = (function () {
    var S = 160, c = cvs(S, S), g = c.getContext('2d'), i;
    g.fillStyle = '#574c3b'; g.fillRect(0, 0, S, S);
    for (i = 0; i < 5200; i++) {
      g.fillStyle = RND() < .5 ? 'rgba(28,20,11,.28)' : 'rgba(200,180,146,.16)';
      g.fillRect(RND() * S, RND() * S, 3, 2);
    }
    for (i = 0; i < 60; i++) {
      var rx = RND() * S, ry = RND() * S, rr = 3 + RND() * 10;
      g.beginPath(); g.ellipse(rx, ry, rr, rr * .7, 0, 0, 6.3);
      g.fillStyle = RND() < .5 ? 'rgba(24,17,9,.35)' : 'rgba(180,160,128,.22)'; g.fill();
    }
    return mkTex(c, true);
  })();

  /* ---------- كتلة الهرم: أربعة أوجه تُقطع عند مستوى المقطع ---------- */
  var stoneMat = new THREE.MeshStandardMaterial({
    map: mkTex((function () {
      var c = cvs(256, 256), g = c.getContext('2d');
      g.fillStyle = '#d9bd8e'; g.fillRect(0, 0, 256, 256);
      for (var i = 0; i < 900; i++) {
        g.fillStyle = RND() < .5 ? 'rgba(255,250,232,.16)' : 'rgba(96,72,38,.13)';
        g.fillRect(RND() * 256, RND() * 256, 2, 2);
      }
      return c;
    })(), true),
    roughness: .95, metalness: 0, color: 0xffffff, side: THREE.DoubleSide
  });
  stoneMat.map.repeat.set(.09, .09);
  stoneMat.clippingPlanes = [clip];

  (function () {
    var H = P.halfBase, A = P.apex, v = [];
    function tri(a, b, c) { v.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); }
    tri([0, A, 0], [-H, 0, -H], [H, 0, -H]);      /* الشمال */
    tri([0, A, 0], [H, 0, H], [-H, 0, H]);        /* الجنوب */
    tri([0, A, 0], [H, 0, -H], [H, 0, H]);        /* الشرق */
    tri([0, A, 0], [-H, 0, H], [-H, 0, -H]);      /* الغرب */
    var geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    geo.computeVertexNormals();
    var uvs = [];
    for (var i = 0; i < v.length / 3; i++) uvs.push(v[i * 3] * .09, v[i * 3 + 1] * .09);
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    root.add(new THREE.Mesh(geo, stoneMat));
  })();

  /* ---------- وجه القطع: مثلث الهرم بمقياسه ---------- */
  var faceMesh = (function () {
    var s = new THREE.Shape();
    s.moveTo(-P.halfBase, m(-1270)); s.lineTo(P.halfBase, m(-1270));
    s.lineTo(P.halfBase, 0); s.lineTo(0, P.apex); s.lineTo(-P.halfBase, 0);
    s.closePath();
    function hole(pts) {
      var h = new THREE.Path(); h.moveTo(pts[0][0], pts[0][1]);
      for (var i = 1; i < pts.length; i++) h.lineTo(pts[i][0], pts[i][1]);
      h.closePath(); s.holes.push(h);
    }
    hole(rectP(P.kFloor[0], P.kS, P.kFloor[1], P.kRoof));
    hole(rectP(P.antN[0], P.antS[0], P.antN[1], P.antS[1]));
    hole(rectP(P.subN[0], P.subS[0], P.subS[1], P.subRoof[1]));
    hole([[P.qN[0], P.qN[1]], [P.qN[0], P.qWall], [P.qRoof[0], P.qRoof[1]], [P.qS, P.qWall], [P.qS, P.qN[1]]]);
    var mm = new THREE.Mesh(new THREE.ShapeGeometry(s),
      new THREE.MeshBasicMaterial({ map: faceTex }));
    mm.position.z = 0.1; mm.renderOrder = 3; root.add(mm);
    return mm;
  })();

  /* حدّ الفتحات: خط رقيق يقول إن الحجرة مقطوعة لا مرسومة على الوجه */
  function outline(pts, z, col, op) {
    var v = [];
    for (var i = 0; i < pts.length; i++) v.push(new THREE.Vector3(pts[i][0], pts[i][1], z));
    root.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(v),
      new THREE.LineBasicMaterial({ color: col || 0xf0d79d, transparent: true, opacity: op === undefined ? .45 : op })));
  }
  outline(rectP(P.kFloor[0], P.kS, P.kFloor[1], P.kRoof), 0.12);
  outline(rectP(P.antN[0], P.antS[0], P.antN[1], P.antS[1]), 0.12);
  outline(rectP(P.subN[0], P.subS[0], P.subS[1], P.subRoof[1]), 0.12);
  outline([[P.qN[0], P.qN[1]], [P.qN[0], P.qWall], [P.qRoof[0], P.qRoof[1]], [P.qS, P.qWall], [P.qS, P.qN[1]]], 0.12);

  /* ---------- أدوات الرسم على وجه القطع ---------- */
  var voidMat = new THREE.MeshBasicMaterial({ color: 0x171009, side: THREE.DoubleSide });
  var edgeMat = new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: .45 });
  function poly(pts, z, close) {
    var s = new THREE.Shape(); s.moveTo(pts[0][0], pts[0][1]);
    for (var i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]);
    s.closePath();
    var mm = new THREE.Mesh(new THREE.ShapeGeometry(s), voidMat);
    mm.position.z = z; mm.renderOrder = 4; root.add(mm);
    var v = [];
    for (var k = 0; k < pts.length; k++) v.push(new THREE.Vector3(pts[k][0], pts[k][1], z + .06));
    if (close !== false) root.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(v), edgeMat));
    return mm;
  }
  /* ممر: شريط بسماكة h حول المحور من A إلى B */
  function band(A, B, h) {
    var dx = B[0] - A[0], dy = B[1] - A[1], L = Math.hypot(dx, dy);
    var nx = -dy / L * h / 2, ny = dx / L * h / 2;
    return [[A[0] + nx, A[1] + ny], [B[0] + nx, B[1] + ny], [B[0] - nx, B[1] - ny], [A[0] - nx, A[1] - ny]];
  }
  function rectP(x0, x1, y0, y1) { return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]; }

  /* ---------- تجاويف الممرات (من جدول ص٩٥) ---------- */
  poly(band(P.entrance, P.descEnd, P.passH), 0.14);          /* الممر الهابط */
  poly(band(P.junction, P.ascEnd, P.passH), 0.14);           /* الممر الصاعد */
  /* الممر الكبير: ارتفاعه رأسي (١٦٧–١٧٢ بوصة نصف ارتفاع، ص٧٤) لا عمودي على الميل */
  poly([[P.ascEnd[0], P.ascEnd[1]], [P.galS[0], P.galS[1]],
        [P.galS[0], P.galS[1] + P.galH], [P.ascEnd[0], P.ascEnd[1] + P.galH]], 0.14);
  poly(band([P.ascEnd[0], P.qN[1] + P.passH / 2], [P.qN[0], P.qN[1] + P.passH / 2], P.passH), 0.14); /* ممر الملكة: أرضيته منسوب أرضية الحجرة */
  poly(band([P.subS[0], P.subS[1]], [P.subSEnd[0], P.subSEnd[1]], P.passH), 0.14);  /* الممر الجنوبي تحت الأرض */
  poly(band([P.descEnd[0], P.descEnd[1]], [P.subN[0], P.subN[1]], P.passH), 0.14);  /* الوصلة تحت الأرض */
  /* الحجرة تحت الأرض: سقفها منسوبها في الجدول، وأرضها منسوب ممراتها */

  /* ---------- حجرات مجوّفة: جدار خلفي وجانبان وأرض وسقف ---------- */
  function gradTex(stops, horiz) {
    var c = cvs(horiz ? 64 : 4, horiz ? 4 : 64), g = c.getContext('2d');
    var lg = horiz ? g.createLinearGradient(0, 0, 64, 0) : g.createLinearGradient(0, 0, 0, 64);
    for (var i = 0; i < stops.length; i++) lg.addColorStop(stops[i][0], stops[i][1]);
    g.fillStyle = lg; g.fillRect(0, 0, horiz ? 64 : 4, horiz ? 4 : 64);
    var t = new THREE.CanvasTexture(c);
    if ('colorSpace' in t) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }
  function texClone(t, rx, ry) {
    var c = t.clone(); c.needsUpdate = true;
    c.wrapS = c.wrapT = THREE.RepeatWrapping; c.repeat.set(rx, ry);
    return c;
  }
  /* حجرة مجوّفة: الجدار المقابل والجانبان والأرض والسقف، فيُقرأ تجويفًا لا مستطيلًا أسود */
  function room(x0, x1, y0, y1, depth, tex, opt) {
    opt = opt || {};
    var w = Math.abs(x1 - x0), h = y1 - y0, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    var g = new THREE.Group(); root.add(g);
    function mt(rx, ry, tint) {
      return new THREE.MeshBasicMaterial({ map: texClone(tex, rx, ry), color: tint, side: THREE.DoubleSide });
    }
    var back = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mt(w / 2.4, h / 2.4, 0x8c8378));
    back.position.set(cx, cy, -depth); g.add(back);
    var sl = new THREE.Mesh(new THREE.PlaneGeometry(depth, h), mt(depth / 2.4, h / 2.4, 0x6e665c));
    sl.rotation.y = Math.PI / 2; sl.position.set(x0, cy, -depth / 2); g.add(sl);
    var sr = new THREE.Mesh(new THREE.PlaneGeometry(depth, h), mt(depth / 2.4, h / 2.4, 0x5d564e));
    sr.rotation.y = -Math.PI / 2; sr.position.set(x1, cy, -depth / 2); g.add(sr);
    var fl = new THREE.Mesh(new THREE.PlaneGeometry(w, depth), mt(w / 2.4, depth / 2.4, 0xd8c9ae));
    fl.rotation.x = -Math.PI / 2; fl.position.set(cx, y0, -depth / 2); g.add(fl);
    var ce = new THREE.Mesh(new THREE.PlaneGeometry(w, depth), mt(w / 2.4, depth / 2.4, 0x4e4a43));
    ce.rotation.x = Math.PI / 2; ce.position.set(cx, y1, -depth / 2); g.add(ce);
    if (opt.gable) {
      var ax = opt.gable[0], ay = opt.gable[1];
      function quad(xa, ya, xb, yb, tint) {
        var g2 = new THREE.BufferGeometry();
        var vv = [xa, ya, 0, xb, yb, 0, xb, yb, -depth, xa, ya, 0, xb, yb, -depth, xa, ya, -depth];
        g2.setAttribute('position', new THREE.Float32BufferAttribute(vv, 3));
        g2.computeVertexNormals();
        g2.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], 2));
        var mm2 = new THREE.Mesh(g2, new THREE.MeshBasicMaterial({ map: texClone(tex, Math.hypot(xb - xa, yb - ya) / 2.4, depth / 2.4), color: tint, side: THREE.DoubleSide }));
        g.add(mm2);
      }
      quad(x0, y1, ax, ay, 0x6e665c);
      quad(x1, y1, ax, ay, 0x585049);
    }
    var em = new THREE.LineBasicMaterial({ color: 0x1a1410, transparent: true, opacity: .5 });
    [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].forEach(function (pt) {
      g.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(
        [new THREE.Vector3(pt[0], pt[1], -depth), new THREE.Vector3(pt[0], pt[1], -0.02)]), em));
    });
    return g;
  }

  /* ---------- الحجرة الملكية: جرانيت، وسقفها تسع بلاطات ---------- */
  var kDepth = 5.4;
  room(P.kFloor[0], P.kS, P.kFloor[1], P.kRoof, kDepth, graniteTex);
  (function () {
    var cw = Math.abs(P.kS - P.kFloor[0]);
    var cof = new THREE.Mesh(new THREE.BoxGeometry(2.28, 1.05, .98),
      new THREE.MeshBasicMaterial({ map: texClone(graniteTex, 1.6, .8), color: 0xe0c3ad }));
    cof.position.set(P.kFloor[0] - cw * .30, P.kFloor[1] + .53, -1.7); root.add(cof);
    var m9 = new THREE.LineBasicMaterial({ color: 0x140f0a, transparent: true, opacity: .5 });
    for (var i = 1; i < 9; i++) {
      var xx = P.kFloor[0] + (P.kS - P.kFloor[0]) * i / 9;
      root.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(
        [new THREE.Vector3(xx, P.kRoof - .03, -0.05), new THREE.Vector3(xx, P.kRoof - .03, -kDepth)]), m9));
    }
    var hh = .76, y = P.kRoof;
    var beamMat = new THREE.MeshBasicMaterial({ map: texClone(graniteTex, 1.2, .3), color: 0xe6d3bd });
    for (var k = 0; k < 5; k++) {
      poly(rectP(P.kFloor[0] + .1, P.kS - .1, y + .19, y + hh - .03), 0.2);
      var bm = new THREE.Mesh(new THREE.BoxGeometry(cw - .2, .17, kDepth * .8), beamMat);
      bm.position.set((P.kFloor[0] + P.kS) / 2, y + .085, -kDepth * .4); root.add(bm);
      y += hh;
    }
    /* بقعة ضوء على أرض الحجرة عند مدخلها: الضوء يأتي من الممر لا من السقف */
    (function () {
      var gc = cvs(64, 64), gg = gc.getContext('2d');
      var rg = gg.createRadialGradient(32, 32, 2, 32, 32, 32);
      rg.addColorStop(0, 'rgba(255,226,186,.5)'); rg.addColorStop(1, 'rgba(255,226,186,0)');
      gg.fillStyle = rg; gg.fillRect(0, 0, 64, 64);
      var gm = new THREE.Mesh(new THREE.PlaneGeometry(cw * .8, kDepth * .7),
        new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(gc), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
      gm.rotation.x = -Math.PI / 2; gm.position.set((P.kFloor[0] + P.kS) / 2, P.kFloor[1] + .02, -kDepth * .35);
      root.add(gm);
    })();
    P.relTop = y;
  })();

  /* ---------- بيت الصفائح وحجرة الملكة والحجرة تحت الأرض ---------- */
  room(P.antN[0], P.antS[0], P.antN[1], P.antS[1], 2.6, graniteTex);
  room(P.qN[0], P.qS, P.qN[1], P.qWall, 3.8, limestoneTex, { gable: [P.qRoof[0], P.qRoof[1]] });
  room(P.subN[0], P.subS[0], P.subS[1], P.subRoof[1], 4.2, rockTex);

  /* ---------- المسلكان: خطوط بزوايا مقاسة، ممتدة هندسيًا إلى الوجه ---------- */
  var chanMat = new THREE.LineDashedMaterial({ color: 0x55c4b5, dashSize: 1.6, gapSize: 1.4, transparent: true, opacity: .8 });
  function channel(x0, y0, angDeg, dir, half) {
    var a = angDeg * Math.PI / 180;
    var pts = [new THREE.Vector3(x0, y0, 0.2)];
    var xx = x0 + dir * 4, yy = y0 + Math.tan(a) * 4;
    pts.push(new THREE.Vector3(xx, yy, 0.2));
    /* يقطع وجه الهرم عند x = ±(half - y/tan) */
    var lo = 0, hi = 140, k, mx, my;
    for (k = 0; k < 40; k++) {
      mx = x0 + dir * (lo + hi) / 2; my = y0 + Math.tan(a) * (lo + hi) / 2;
      if (Math.abs(mx) < half - my / Math.tan(51.8444 * Math.PI / 180)) lo = (lo + hi) / 2; else hi = (lo + hi) / 2;
    }
    pts.push(new THREE.Vector3(x0 + dir * lo, y0 + Math.tan(a) * lo, 0.2));
    var ln = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), chanMat);
    ln.computeLineDistances(); ln.renderOrder = 5; root.add(ln);
  }
  channel(P.kFloor[0], P.kRoof - .5, 31.55, 1, P.halfBase);        /* شمالي ٣١°٣٣′ (ص٨٣) */
  channel(P.kS, P.kRoof - .5, 45.23, -1, P.halfBase);              /* جنوبي ٤٥°١٣′ (ص٨٣) */
  channel(P.qN[0], P.qWall - .6, 37.47, 1, P.halfBase);            /* شمالي الملكة ٣٧°٢٨′ (ص٧١) */
  channel(P.qS, P.qWall - .6, 38.47, -1, P.halfBase);              /* جنوبي الملكة ٣٨°٢٨′ (ص٧١) */

  /* ---------- الأسماء ---------- */
  var LABELS = [
    { p: [P.entrance[0] - 7, P.entrance[1] + 4], t: 'مدخل الهرم', m: true, v: ['full'] },
    { p: [55, -6.4], t: 'الممر الهابط', m: false, v: ['full'] },
    { p: [60, 12], t: 'الممر الصاعد', m: false, v: ['full'] },
    { p: [22, 34], t: 'الممر الكبير', m: true, v: ['full'] },
    { p: [(P.kFloor[0] + P.kS) / 2, P.kFloor[1] + P.kH * .5], t: 'الحجرة الملكية', m: true, v: ['full', 'king'] },
    { p: [P.qRoof[0], P.qRoof[1] + .8], t: 'حجرة الملكة', m: false, v: ['full', 'queen'] },
    { p: [-4, -28], t: 'الحجرة تحت الأرض', m: false, v: ['full'] },
    { p: [(P.antN[0] + P.antS[0]) / 2, 44.6], t: 'بيت الصفائح', m: false, v: ['king'] },
    { p: [(P.kFloor[0] + P.kS) / 2, P.kRoof + 2.1], t: 'حجرات تخفيف الضغط الخمس', m: true, v: ['king'] },
    { p: [P.kFloor[0] - 2.2, P.kFloor[1] + .5], t: 'تابوت جرانيت', m: false, v: ['king'] }
  ];


  var lblEls = LABELS.map(function (L) {
    var d = document.createElement('div'); d.className = 'lbl'; d.textContent = L.t;
    stage.appendChild(d); return d;
  });
  var leadEls = LABELS.map(function () {
    var d = document.createElement('div'); d.className = 'lead'; stage.appendChild(d); return d;
  });
  var dot = document.createElement('div'); dot.className = 'dot'; stage.appendChild(dot);
  var hint = document.createElement('div'); hint.className = 'hint';
  hint.textContent = 'اضغط على النموذج لعرض اسم الجزء';
  stage.parentNode.insertBefore(hint, stage.nextSibling);

  var VIEWS = {
    full:  { b: { x0: -P.halfBase - 2, x1: P.halfBase + 2, y0: m(-1270), y1: P.apex + 2 }, fit: .95, az: 0.10, el: 0.06 },
    king:  { b: { x0: -17.5, x1: -3.5, y0: 41.2, y1: 54.5 }, fit: .96, az: 0.14, el: 0.05 },
    queen: { b: { x0: -7.5, x1: 7.5, y0: 18.6, y1: 31 }, fit: .96, az: 0.14, el: 0.05 }
  };
  var vq = new URLSearchParams(location.search).get('view') || 'full';
  if (!VIEWS[vq]) vq = 'full';
  var cam = { az: 0, el: 0, dist: 300, tx: 0, ty: 0, drag: null };
  function place() {
    camera.position.set(
      cam.tx + Math.sin(cam.az) * Math.cos(cam.el) * cam.dist,
      cam.ty + Math.sin(cam.el) * cam.dist,
      Math.cos(cam.az) * Math.cos(cam.el) * cam.dist);
    camera.lookAt(cam.tx, cam.ty, 0);
  }
  var _v = new THREE.Vector3();
  function ndcMax(B) {
    var mx = 0;
    for (var ix = 0; ix < 2; ix++) for (var iy = 0; iy < 2; iy++) {
      _v.set(ix ? B.x1 : B.x0, iy ? B.y1 : B.y0, 0).project(camera);
      mx = Math.max(mx, Math.abs(_v.x), Math.abs(_v.y));
    }
    return mx;
  }
  function fitCam(v) {
    var V = VIEWS[v] || VIEWS.full, B = V.b;
    if (v === 'full' && stage.clientWidth < 620) B = { x0: -52, x1: 104, y0: m(-1270), y1: 66 };
    var t = Math.tan(40 * Math.PI / 360), asp = stage.clientWidth / Math.max(stage.clientHeight, 1);
    cam.az = V.az; cam.el = V.el;
    cam.tx = (B.x0 + B.x1) / 2; cam.ty = (B.y0 + B.y1) / 2;
    cam.dist = Math.max(((B.y1 - B.y0) / 2) / t, ((B.x1 - B.x0) / 2) / (t * asp)) * 1.15;
    place();
    for (var k = 0; k < 6; k++) {
      var mm = ndcMax(B);
      if (!(mm > 1e-4)) break;
      cam.dist *= mm / V.fit;
      place();
    }
  }
  var v3 = new THREE.Vector3();
  function project(x, y, z) {
    v3.set(x, y, z).project(camera);
    return { x: (v3.x * .5 + .5) * stage.clientWidth, y: (-v3.y * .5 + .5) * stage.clientHeight, z: v3.z };
  }
  var showLabels = true, narrowSel = -1, tap = null;
  function allowed(i) {
    return showLabels && LABELS[i].v.indexOf(vq) >= 0 && (stage.clientWidth >= 620 || LABELS[i].m);
  }
  function drawLabels() {
    var isNarrow = stage.clientWidth < 620, W2 = stage.clientWidth, H2 = stage.clientHeight;
    if (isNarrow) {
      for (var k1 = 0; k1 < LABELS.length; k1++) {
        if (!allowed(k1) || !LABELS[k1].m) continue;
        var q1 = project(LABELS[k1].p[0], LABELS[k1].p[1], 0.2);
        if (q1.x > 24 && q1.x < W2 - 24 && q1.y > 24 && q1.y < H2 - 24) { narrowSel = k1; break; }
      }
    }
    var items = [];
    for (var i = 0; i < LABELS.length; i++) {
      var el = lblEls[i], lead = leadEls[i];
      if (!allowed(i) || (isNarrow && i !== narrowSel)) { el.style.display = 'none'; lead.style.display = 'none'; continue; }
      var q = project(LABELS[i].p[0], LABELS[i].p[1], 0.2);
      if (!isFinite(q.x) || q.z > 1 || q.x < 16 || q.x > W2 - 16 || q.y < 16 || q.y > H2 - 16) {
        el.style.display = 'none'; lead.style.display = 'none'; continue;
      }
      el.style.display = 'block';
      var pw = el.offsetWidth || 120, ph = el.offsetHeight || 20;
      var side = q.x < W2 / 2 ? 1 : -1, gap = 24;
      if (side > 0 && q.x + gap + pw > W2 - 6) side = -1;
      if (side < 0 && q.x - gap - pw < 6) side = 1;
      items.push({ i: i, q: q, pw: pw, ph: ph, px: q.x + side * (gap + pw / 2), py: q.y - 4, side: side });
    }
    items.sort(function (a, b) { return a.py - b.py; });
    var placed = [];
    for (var k = 0; k < items.length; k++) {
      var it = items[k], guard = 0;
      function clash() {
        for (var mm = 0; mm < placed.length; mm++) {
          var o = placed[mm];
          if (Math.abs(it.px - o.px) < (it.pw + o.pw) / 2 + 6 && Math.abs(it.py - o.py) < (it.ph + o.ph) / 2 + 6) return true;
        }
        return false;
      }
      while (clash() && guard++ < 12) it.py += it.ph + 6;
      it.px = Math.max(it.pw / 2 + 6, Math.min(W2 - it.pw / 2 - 6, it.px));
      it.py = Math.max(it.ph / 2 + 6, Math.min(H2 - it.ph / 2 - 6, it.py));
      placed.push(it);
    }
    for (var n = 0; n < items.length; n++) {
      var it2 = items[n], el2 = lblEls[it2.i], lead2 = leadEls[it2.i];
      el2.style.left = it2.px + 'px'; el2.style.top = it2.py + 'px';
      var ex = it2.px - it2.side * (it2.pw / 2 + 2), dx = ex - it2.q.x, dy = it2.py - it2.q.y;
      lead2.style.display = 'block';
      lead2.style.left = it2.q.x + 'px'; lead2.style.top = it2.q.y + 'px';
      lead2.style.width = Math.hypot(dx, dy) + 'px';
      lead2.style.transform = 'rotate(' + Math.atan2(dy, dx) + 'rad)';
    }
  }
  function render() { renderer.render(scene, camera); drawLabels(); }
  function resize() {
    var w = stage.clientWidth, h = stage.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(h, 1); camera.updateProjectionMatrix();
  }
  canvas.addEventListener('pointerdown', function (e) {
    cam.drag = { x: e.clientX, y: e.clientY }; tap = { x: e.clientX, y: e.clientY };
    canvas.classList.add('drag');
    if (canvas.setPointerCapture) canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', function (e) {
    if (!cam.drag) return;
    cam.az -= (e.clientX - cam.drag.x) * 0.006;
    cam.el = Math.max(-0.22, Math.min(0.9, cam.el + (e.clientY - cam.drag.y) * 0.004));
    cam.drag = { x: e.clientX, y: e.clientY };
    place(); render();
  });
  window.addEventListener('pointerup', function (e) {
    cam.drag = null; canvas.classList.remove('drag');
    if (tap && stage.clientWidth < 620 && Math.abs(e.clientX - tap.x) < 8 && Math.abs(e.clientY - tap.y) < 8) {
      var r = stage.getBoundingClientRect(); pick(e.clientX - r.left, e.clientY - r.top);
    }
    tap = null;
  });
  canvas.addEventListener('wheel', function (e) {
    e.preventDefault();
    cam.dist = Math.max(4, Math.min(900, cam.dist * (1 + Math.sign(e.deltaY) * 0.08)));
    place(); render();
  }, { passive: false });
  function pick(mx, my) {
    var best = -1, bd = 1e9;
    for (var i = 0; i < LABELS.length; i++) {
      if (!allowed(i)) continue;
      var q = project(LABELS[i].p[0], LABELS[i].p[1], 0.2);
      var d = Math.hypot(q.x - mx, q.y - my);
      if (d < bd) { bd = d; best = i; }
    }
    if (best >= 0) { narrowSel = best; render(); }
  }
  document.getElementById('bLbl').onclick = function () {
    showLabels = !showLabels; this.setAttribute('aria-pressed', showLabels); render();
  };
  var shellOn = true, massMeshes = [];
  root.children.forEach(function (c) { if (c.material === stoneMat) massMeshes.push(c); });
  document.getElementById('bShell').onclick = function () {
    shellOn = !shellOn;
    massMeshes.forEach(function (c) { c.visible = shellOn; });
    this.setAttribute('aria-pressed', shellOn); render();
  };
  function setView(v) {
    vq = v; narrowSel = -1; fitCam(v);
    var bs = document.querySelectorAll('[data-view]');
    for (var i = 0; i < bs.length; i++) bs[i].setAttribute('aria-pressed', bs[i].getAttribute('data-view') === v);
    place(); render();
  }
  var vb = document.querySelectorAll('[data-view]');
  for (var vi = 0; vi < vb.length; vi++) {
    vb[vi].onclick = (function (v) { return function () { setView(v); }; })(vb[vi].getAttribute('data-view'));
    vb[vi].setAttribute('aria-pressed', vb[vi].getAttribute('data-view') === vq);
  }
  document.getElementById('bReset').onclick = function () { fitCam(vq); place(); render(); };
  window.addEventListener('resize', function () { resize(); fitCam(vq); place(); render(); });
  resize(); fitCam(vq); place(); render();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { resize(); fitCam(vq); place(); render(); });
})();
