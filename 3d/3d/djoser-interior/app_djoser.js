/* هرم زوسر — المقطع الرأسي
   الأرقام كما في بطاقة «ما يثبته المصدر»؛ والمقياس واحد في المشهد كله.
   المقطع يمر شرق-غرب في محور الهرم، والكاميرا من الجنوب ترى الداخل. */
(function () {
  'use strict';

  /* مولّد أرقام ببذرة ثابتة: الرسم نفسه في كل تحميل، فيمكن فحصه ومقارنته */
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  var RND = mulberry32(20261212);

  var stage = document.getElementById('stage');
  var canvas = document.getElementById('gl');

  var IN = { planeZ: 0, base: 121, baseNS: 109.2, hgt: 60, steps: 6, topW: 26,
             shaftW: 7, shaftTop: 10, shaftBot: -18,
             chW: 3.3, chH: 4, cavW: 10.4, cavBot: -24, rock: -40 };

  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.localClippingEnabled = true;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  if ('outputColorSpace' in renderer) renderer.outputColorSpace = THREE.SRGBColorSpace;
  else if ('outputEncoding' in renderer) renderer.outputEncoding = THREE.sRGBEncoding;

  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(40, 1, 0.4, 4000);
  var clip = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
  var clipped = [clip];

  function cvs(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  function mkTex(c, rep) {
    var t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = rep ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    if ('colorSpace' in t) t.colorSpace = THREE.SRGBColorSpace;   /* النسيج مرسوم بألوان sRGB */
    t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    return t;
  }

  /* ---------- نسيج وجه القطع: الدورات بمقياسها، وكل بلاطة بدرجتها ---------- */
  var FW = 121, FH = 100;                       /* ما يغطيه النسيج بالأمتار: x -60.5..60.5 ، y -40..60 */
  var faceTex = (function () {
    var W = 512, H = 424, c = cvs(W, H), g = c.getContext('2d'), i;
    function X(v) { return (v + 60.5) / FW * W; }
    function Y(v) { return (60 - v) / FH * H; }
    /* الحجر المقطوع: حُبيبات ووشوشة سطح فقط. المداميك صارت هندسة، فلم يبقَ نمط يتكرر */
    g.fillStyle = '#c9a877'; g.fillRect(0, 0, W, H);
    for (i = 0; i < 5000; i++) {
      var t = RND();
      g.fillStyle = t < .5 ? 'rgba(255,246,220,.10)' : 'rgba(84,62,30,.11)';
      g.fillRect(RND() * W, RND() * H, 1.6, 1.6);
    }
    for (i = 0; i < 40; i++) {                   /* بقع وشوشة كبيرة، تكسر الاستواء */
      var rx = RND() * W, ry = RND() * H, rr = 6 + RND() * 40;
      var rg = g.createRadialGradient(rx, ry, 0, rx, ry, rr);
      var dark = RND() < .55;
      rg.addColorStop(0, dark ? 'rgba(96,72,38,.10)' : 'rgba(255,246,222,.09)');
      rg.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = rg; g.beginPath(); g.arc(rx, ry, rr, 0, 6.3); g.fill();
    }
    var lg = g.createLinearGradient(0, 0, W * .85, H);   /* ضوء من أعلى اليسار */
    lg.addColorStop(0, 'rgba(255,248,224,.16)'); lg.addColorStop(.5, 'rgba(255,248,224,.01)');
    lg.addColorStop(1, 'rgba(22,14,4,.20)');
    g.fillStyle = lg; g.fillRect(0, 0, W, H);
    var t = mkTex(c, false);
    t.repeat.set(1 / FW, 1 / FH); t.offset.set(0.5, 0.4);
    return t;
  })();

  /* ---------- نسيج الصخر ---------- */
  var rockTex = (function () {
    var W = 1936, H = 640, c = cvs(W, H), g = c.getContext('2d'), i;
    function Y(v) { return (0 - v) / 40 * H; }
    g.fillStyle = '#4a4032'; g.fillRect(0, 0, W, H);
    /* طبقات بألوان مختلفة لا بخطوط: هذا ما يجعل الصخر صخرًا لا لوحًا */
    var bands = [[-1.5, 2.2, '#5b503c'], [-4.2, 3.4, '#443a2c'], [-8.0, 5.0, '#564a37'],
                 [-13.5, 4.2, '#3e352a'], [-18.0, 6.5, '#514734'], [-25.0, 5.5, '#453b2d'],
                 [-31.0, 6.0, '#574c39'], [-37.5, 5.0, '#3c332a']];
    for (i = 0; i < bands.length; i++) {
      var top = bands[i][0], hh = bands[i][1];
      g.beginPath();
      g.moveTo(0, Y(top));
      for (var x = 0; x <= W; x += 20) g.lineTo(x, Y(top) + Math.sin(x * .012 + i * 1.7) * 3.2);
      for (var x2 = W; x2 >= 0; x2 -= 20) g.lineTo(x2, Y(top - hh) + Math.sin(x2 * .009 + i) * 4.4);
      g.closePath(); g.fillStyle = bands[i][2]; g.fill();
      g.strokeStyle = 'rgba(22,16,9,.30)'; g.lineWidth = 1.2; g.stroke();
    }
    for (i = 0; i < 14000; i++) {                /* حُبيبات */
      g.fillStyle = RND() < .5 ? 'rgba(28,20,11,.20)' : 'rgba(210,188,150,.13)';
      g.fillRect(RND() * W, RND() * H, 4.4, 3.2);
    }
    for (i = 0; i < 190; i++) {                  /* حصى بظلّه */
      var px = RND() * W, py = RND() * H, rr = 3.2 + RND() * 8.4;
      g.beginPath(); g.ellipse(px + 2.4, py + 2.8, rr, rr * .7, 0, 0, 6.3);
      g.fillStyle = 'rgba(14,10,5,.28)'; g.fill();
      g.beginPath(); g.ellipse(px, py, rr, rr * .7, 0, 0, 6.3);
      g.fillStyle = RND() < .5 ? 'rgba(196,176,140,.42)' : 'rgba(70,58,40,.55)'; g.fill();
    }
    var lg = g.createLinearGradient(0, 0, 0, H);
    lg.addColorStop(0, 'rgba(255,236,196,.10)'); lg.addColorStop(.55, 'rgba(0,0,0,0)');
    lg.addColorStop(1, 'rgba(6,4,2,.5)');
    g.fillStyle = lg; g.fillRect(0, 0, W, H);
    var sh2 = g.createLinearGradient(0, Y(0), 0, Y(-2.6));
    sh2.addColorStop(0, 'rgba(8,5,2,.62)'); sh2.addColorStop(1, 'rgba(8,5,2,0)');
    g.fillStyle = sh2; g.fillRect(0, Y(0), W, Y(-2.6) - Y(0));
    var t = mkTex(c, false);
    t.repeat.set(1 / FW, 1 / 40); t.offset.set(0.5, 1.0);
    return t;
  })();

  /* ---------- نسيج الجرانيت ---------- */
  var graniteTex = (function () {
    var S = 128, c = cvs(S, S), g = c.getContext('2d'), i;
    g.fillStyle = '#9b6d5a'; g.fillRect(0, 0, S, S);
    for (i = 0; i < 3400; i++) {
      var r = RND();
      g.fillStyle = r < .32 ? 'rgba(232,203,186,.62)' : (r < .66 ? 'rgba(58,42,32,.52)' : 'rgba(140,96,80,.55)');
      g.fillRect(RND() * S, RND() * S, 1.7, 1.7);
    }
    /* بلّورات أكبر: فلسبار وردي وكوارتز رمادي وميكا سوداء */
    for (i = 0; i < 190; i++) {
      var cx = RND() * S, cy2 = RND() * S, rr = 2.4 + RND() * 4.6, r2 = RND();
      g.fillStyle = r2 < .34 ? 'rgba(226,178,158,.55)' : (r2 < .68 ? 'rgba(196,186,178,.45)' : 'rgba(40,28,22,.55)');
      g.beginPath(); g.ellipse(cx, cy2, rr, rr * (.5 + RND() * .5), RND() * 3.1, 0, 6.3); g.fill();
    }
    var t = mkTex(c, true);
    t.repeat.set(1 / 2.2, 1 / 2.2);
    return t;
  })();

  /* ---------- عمق البئر: عتمة تزيد بالنزول ---------- */
  var shaftTex = (function () {
    var W = 64, H = 256, c = cvs(W, H), g = c.getContext('2d'), i;
    var lg = g.createLinearGradient(0, 0, 0, H);
    lg.addColorStop(0, '#9c7a45'); lg.addColorStop(.1, '#6a4f2c');
    lg.addColorStop(.42, '#2a2014'); lg.addColorStop(.78, '#100c07'); lg.addColorStop(1, '#050403');
    g.fillStyle = lg; g.fillRect(0, 0, W, H);
    for (i = 0; i < 26; i++) {
      var y = 6 + RND() * (H - 12);
      g.strokeStyle = 'rgba(14,9,4,' + (.3 + RND() * .35).toFixed(2) + ')';
      g.lineWidth = .8 + RND() * 1.6;
      g.beginPath();
      for (var x = 0; x <= W; x += 8) {
        var yy = y + Math.sin(x * .18 + i) * 1.6;
        if (x === 0) g.moveTo(x, yy); else g.lineTo(x, yy);
      }
      g.stroke();
    }
    for (i = 0; i < 900; i++) {
      g.fillStyle = RND() < .5 ? 'rgba(255,238,200,.06)' : 'rgba(0,0,0,.10)';
      g.fillRect(RND() * W, RND() * H, 1.5, 1.5);
    }
    return mkTex(c, false);
  })();

  var M = {
    face: new THREE.MeshStandardMaterial({ map: faceTex, roughness: .96, metalness: 0, side: THREE.DoubleSide }),
    rock: new THREE.MeshStandardMaterial({ map: rockTex, roughness: 1, metalness: 0, side: THREE.DoubleSide }),
    granite: new THREE.MeshStandardMaterial({ map: graniteTex, roughness: .42, metalness: .12, color: 0xbf8e78, emissive: 0x1c0b05, emissiveIntensity: .45, side: THREE.DoubleSide }),
    shell: new THREE.MeshStandardMaterial({ color: 0xc7a878, roughness: .95, metalness: 0, side: THREE.DoubleSide, clippingPlanes: clipped }),
    dark: new THREE.MeshBasicMaterial({ color: 0x0c0a07, side: THREE.DoubleSide }),
    shaft: new THREE.MeshBasicMaterial({ map: shaftTex, side: THREE.DoubleSide }),
    shaftLit: new THREE.MeshBasicMaterial({ map: shaftTex, color: 0xffd9a6, side: THREE.DoubleSide }),
    shaftDark: new THREE.MeshBasicMaterial({ map: shaftTex, color: 0x4a4238, side: THREE.DoubleSide })
  };

  var root = new THREE.Group(); scene.add(root);
  scene.add(new THREE.HemisphereLight(0xfff1d4, 0x16324a, 1.5));
  var d1 = new THREE.DirectionalLight(0xfff4dc, 3.5); d1.position.set(-70, 105, 85); scene.add(d1);
  d1.target.position.set(0, 14, 0); scene.add(d1.target);
  d1.castShadow = true;
  d1.shadow.mapSize.set(2048, 2048);
  d1.shadow.bias = -0.0004;
  d1.shadow.normalBias = 0.16;
  var sc = d1.shadow.camera;
  sc.left = -68; sc.right = 68; sc.top = 68; sc.bottom = -68; sc.near = 60; sc.far = 330;
  sc.updateProjectionMatrix();
  var d4 = new THREE.DirectionalLight(0xffd9a0, .55); d4.position.set(-90, 45, 60); scene.add(d4);
  var d2 = new THREE.DirectionalLight(0x8fc6ff, .85); d2.position.set(80, 40, -70); scene.add(d2);

  /* ---------- الكتلة: ست مراحل ---------- */
  var stepH = IN.hgt / IN.steps, HW = IN.base / 2, STEPS = [], i;
  for (i = 0; i < IN.steps; i++) STEPS.push(HW - i * (HW - IN.topW / 2) / (IN.steps - 1));

  var edgeMat = new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: .45, clippingPlanes: clipped });
  var shellGroup = new THREE.Group(); root.add(shellGroup);
  for (i = 0; i < IN.steps; i++) {
    var bw = 2 * STEPS[i], bd = 12;
    var b = new THREE.Mesh(new THREE.BoxGeometry(bw, stepH, bd), M.shell);
    b.position.set(0, i * stepH + stepH / 2, 0);
    b.castShadow = true; b.receiveShadow = true; shellGroup.add(b);
    var e = new THREE.LineSegments(new THREE.EdgesGeometry(b.geometry), edgeMat);
    e.position.copy(b.position); shellGroup.add(e);
  }

  /* ---------- تدرّج على وجه كل بلاطة: ضوء على حدها الأعلى وظل في أسفلها ---------- */
  var blockAO = (function () {
    var c = cvs(8, 128), g = c.getContext('2d');
    var lg = g.createLinearGradient(0, 0, 0, 128);
    lg.addColorStop(0, '#fffdf6');
    lg.addColorStop(.04, '#fdf6e4');
    lg.addColorStop(.14, '#f6e8c6');
    lg.addColorStop(.5, '#e6d0a2');
    lg.addColorStop(.86, '#c9ae7f');
    lg.addColorStop(1, '#a98d61');
    g.fillStyle = lg; g.fillRect(0, 0, 8, 128);
    for (var i = 0; i < 900; i++) {
      g.fillStyle = RND() < .5 ? 'rgba(255,250,235,.10)' : 'rgba(70,52,26,.10)';
      g.fillRect(RND() * 8, RND() * 128, 1, 1);
    }
    return mkTex(c, false);
  })();

  /* ---------- المداميك: بلاطات حقيقية بدل نسيج يتكرر ---------- */
  var blockMesh = (function () {
    var courseH = 1.0, blockW = 3.0, baseD = 0.72;
    var list = [], s, ci, y, x, off, w, cx, halfW;
    for (s = 0; s < IN.steps; s++) {
      halfW = STEPS[s];
      ci = 0;
      for (y = (s === 0 ? -0.02 : s * stepH); y < (s + 1) * stepH - 1e-6; y += courseH, ci++) {
        off = (ci % 2) ? blockW / 2 : 0;
        for (x = -halfW + off; x < halfW - 1e-6; x += blockW) {
          w = Math.min(blockW, halfW - x);
          if (w < 0.45) continue;
          cx = x + w / 2;
          /* فراغ فم البئر: لا بلاطة تدخل فيه */
          if (y < IN.shaftTop && Math.abs(cx) < IN.shaftW / 2 + w / 2 - 0.2) continue;
          list.push({ x: cx, y: y + courseH / 2, w: w, d: baseD * (0.35 + 0.65 * RND()), t: RND(), t2: RND(), top: (y + courseH >= (s + 1) * stepH - 1e-6) });
        }
      }
    }
    var geo = new THREE.BoxGeometry(1, 1, 1);
    var mat = new THREE.MeshStandardMaterial({ map: blockAO, roughness: .93, metalness: 0, color: 0xffffff });
    var m = new THREE.InstancedMesh(geo, mat, list.length);
    var mx = new THREE.Matrix4(), q = new THREE.Quaternion(), pos = new THREE.Vector3(), scl = new THREE.Vector3();
    var col = new THREE.Color(), base = new THREE.Color(0xf6d9a6);
    for (var k = 0; k < list.length; k++) {
      var it = list[k];
      /* فاصل ملاط رقيق بين البلاطات، وبروز متفاوت قليلًا */
      scl.set(Math.max(.2, it.w - .045), courseH - .042, it.d);
      pos.set(it.x, it.y, IN.planeZ + .12 + it.d / 2);
      mx.compose(pos, q, scl); m.setMatrixAt(k, mx);
      /* كل بلاطة بدرجتها: هذا ما يجعل الحجر حجرًا، والدرجات مثبّتة بالبذرة */
      var v = (it.t - .5) * .19;
      col.copy(base).multiplyScalar(1 + v);
      col.offsetHSL((it.t2 - .5) * .014, (it.t2 - .5) * .05, 0);
      if (it.top) col.multiplyScalar(1.10);
      col.multiplyScalar(1.03 - 0.19 * ((it.x + 60.5) / 121));
      col.multiplyScalar(1 + 0.085 * (it.y / IN.hgt));
      m.setColorAt(k, col);
    }
    m.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
    m.castShadow = true; m.receiveShadow = true;
    m.renderOrder = 2;
    root.add(m);
    return m;
  })();

  /* ---------- ظل المصطبة وخط الضوء على حدّها: يفصل الكتل بعضها عن بعض ---------- */
  var lipTex = (function () {
    var c = cvs(4, 128), g = c.getContext('2d');
    var lg = g.createLinearGradient(0, 0, 0, 128);
    lg.addColorStop(0, 'rgba(26,16,6,.5)');
    lg.addColorStop(.4, 'rgba(26,16,6,.18)');
    lg.addColorStop(1, 'rgba(24,14,4,0)');
    g.fillStyle = lg; g.fillRect(0, 0, 4, 128);
    return mkTex(c, false);
  })();
  var lipLineTex = (function () {
    var c = cvs(4, 16), g = c.getContext('2d');
    var lg = g.createLinearGradient(0, 0, 0, 16);
    lg.addColorStop(0, 'rgba(255,244,214,.62)');
    lg.addColorStop(1, 'rgba(255,232,192,0)');
    g.fillStyle = lg; g.fillRect(0, 0, 4, 16);
    return mkTex(c, false);
  })();
  (function () {
    var lipMat = new THREE.MeshBasicMaterial({ map: lipTex, transparent: true, depthWrite: false });
    var lineMat = new THREE.MeshBasicMaterial({ map: lipLineTex, transparent: true, depthWrite: false });
    for (var si = 1; si < IN.steps; si++) {
      var topY = si * stepH, w = 2 * STEPS[si];
      var lip = new THREE.Mesh(new THREE.PlaneGeometry(w, 1.5), lipMat);
      lip.position.set(0, topY - 0.75, IN.planeZ + 1.06); lip.renderOrder = 4; root.add(lip);
      var ln = new THREE.Mesh(new THREE.PlaneGeometry(w, 0.26), lineMat);
      ln.position.set(0, topY + 0.07, IN.planeZ + 1.07); ln.renderOrder = 4; root.add(ln);
    }
  })();

  /* ---------- وجه القطع ---------- */
  var stencilMesh = null, bedrockMesh = null, voidMeshes = [], shaftGroup = null;
  var voidMat = new THREE.MeshBasicMaterial({ color: 0x0b0906, side: THREE.DoubleSide });
  function shadeVoid(poly) {
    var s = new THREE.Shape(); s.moveTo(poly[0][0], poly[0][1]);
    for (var k = 1; k < poly.length; k++) s.lineTo(poly[k][0], poly[k][1]);
    s.closePath();
    var m = new THREE.Mesh(new THREE.ShapeGeometry(s), voidMat);
    m.position.z = IN.planeZ + 0.02; root.add(m); voidMeshes.push(m);
    var pts = [];
    for (var q = 0; q < poly.length; q++) pts.push(new THREE.Vector3(poly[q][0], poly[q][1], IN.planeZ + 0.14));
    var ol = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts),
      new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: .5 }));
    root.add(ol); voidMeshes.push(ol);
    return m;
  }
  function rect(x0, x1, y0, y1) { return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]; }

  (function () {
    var sh = new THREE.Shape();
    sh.moveTo(-HW, 0);
    sh.lineTo(-IN.shaftW / 2, 0);
    sh.lineTo(-IN.shaftW / 2, IN.shaftTop);
    sh.lineTo(IN.shaftW / 2, IN.shaftTop);
    sh.lineTo(IN.shaftW / 2, 0);
    sh.lineTo(HW, 0);
    for (i = 1; i <= IN.steps - 1; i++) { sh.lineTo(STEPS[i - 1], i * stepH); sh.lineTo(STEPS[i], i * stepH); }
    sh.lineTo(STEPS[IN.steps - 1], IN.hgt);
    sh.lineTo(-STEPS[IN.steps - 1], IN.hgt);
    for (i = IN.steps - 1; i >= 1; i--) { sh.lineTo(-STEPS[i], i * stepH); sh.lineTo(-STEPS[i - 1], i * stepH); }
    sh.lineTo(-HW, 0); sh.closePath();
    stencilMesh = new THREE.Mesh(new THREE.ShapeGeometry(sh), M.face);
    stencilMesh.position.z = IN.planeZ + 0.1; stencilMesh.renderOrder = 3;
    root.add(stencilMesh);

    var bd = new THREE.Shape();
    bd.moveTo(-HW, 0);
    bd.lineTo(-IN.shaftW / 2, 0);
    bd.lineTo(-IN.shaftW / 2, IN.shaftBot);
    bd.lineTo(-IN.cavW / 2, IN.shaftBot); bd.lineTo(-IN.cavW / 2, IN.cavBot);
    bd.lineTo(IN.cavW / 2, IN.cavBot); bd.lineTo(IN.cavW / 2, IN.shaftBot);
    bd.lineTo(IN.shaftW / 2, IN.shaftBot); bd.lineTo(IN.shaftW / 2, 0);
    bd.lineTo(HW, 0); bd.lineTo(HW, IN.rock); bd.lineTo(-HW, IN.rock); bd.closePath();
    bedrockMesh = new THREE.Mesh(new THREE.ShapeGeometry(bd), M.rock);
    var csh = new THREE.Mesh(new THREE.PlaneGeometry(IN.base, 2.4), new THREE.MeshBasicMaterial({ map: lipTex, transparent: true, depthWrite: false, opacity: .95 }));
    csh.position.set(0, -1.2, IN.planeZ + 1.08); csh.renderOrder = 5; root.add(csh);
    bedrockMesh.position.z = IN.planeZ + 0.1; bedrockMesh.renderOrder = 3;
    root.add(bedrockMesh);

    /* كتلة الجرانيت حول الحجرة */
    var cv = new THREE.Shape();
    cv.moveTo(-IN.cavW / 2, IN.shaftBot + 0.3); cv.lineTo(IN.cavW / 2, IN.shaftBot + 0.3);
    cv.lineTo(IN.cavW / 2, IN.cavBot); cv.lineTo(-IN.cavW / 2, IN.cavBot); cv.closePath();
    var chp = new THREE.Path();
    chp.moveTo(-IN.chW / 2, IN.shaftBot); chp.lineTo(IN.chW / 2, IN.shaftBot);
    chp.lineTo(IN.chW / 2, IN.shaftBot - IN.chH); chp.lineTo(-IN.chW / 2, IN.shaftBot - IN.chH); chp.closePath();
    cv.holes.push(chp);
    var cavMesh = new THREE.Mesh(new THREE.ShapeGeometry(cv), M.granite);
    cavMesh.position.z = IN.planeZ + 0.14; cavMesh.renderOrder = 3; root.add(cavMesh);
    /* حرف الكتلة العُلوي وحده يلمع: الضوء الهابط من البئر، ولا إطار حول الكتلة */
    (function () {
      var L = 64, lc = cvs(8, L), lgc = lc.getContext('2d');
      var lg = lgc.createLinearGradient(0, 0, 0, L);
      lg.addColorStop(0, 'rgba(255,214,170,0)'); lg.addColorStop(.55, 'rgba(255,206,158,.35)');
      lg.addColorStop(1, 'rgba(255,222,186,.8)');
      lgc.fillStyle = lg; lgc.fillRect(0, 0, 8, L);
      var gl = new THREE.Mesh(new THREE.PlaneGeometry(IN.cavW, 0.45),
        new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(lc), transparent: true, depthWrite: false }));
      gl.position.set(0, IN.shaftBot + 0.02, IN.planeZ + 0.20); gl.renderOrder = 4; root.add(gl);
    })();
    /* حدّ الكتلة: خط رقيق داكن كما يُرسم حدّ مادة مختلفة في مقطع، لا إطارًا لامعًا */
    var cpts = [
      new THREE.Vector3(-IN.cavW / 2, IN.shaftBot + 0.3, IN.planeZ + 0.19),
      new THREE.Vector3(IN.cavW / 2, IN.shaftBot + 0.3, IN.planeZ + 0.19),
      new THREE.Vector3(IN.cavW / 2, IN.cavBot, IN.planeZ + 0.19),
      new THREE.Vector3(-IN.cavW / 2, IN.cavBot, IN.planeZ + 0.19)];
    root.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(cpts),
      new THREE.LineBasicMaterial({ color: 0x2b1a12, transparent: true, opacity: .55 })));
    /* ظل الكتلة على الصخر تحتها: تجلس في الحجر ولا تُلصق عليه */
    (function () {
      var S = 128, sc = cvs(8, S), sg = sc.getContext('2d');
      var lg = sg.createLinearGradient(0, 0, 0, S);
      lg.addColorStop(0, 'rgba(0,0,0,.55)'); lg.addColorStop(1, 'rgba(0,0,0,0)');
      sg.fillStyle = lg; sg.fillRect(0, 0, 8, S);
      var sh = new THREE.Mesh(new THREE.PlaneGeometry(IN.cavW, 1.5),
        new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false }));
      sh.position.set(0, IN.cavBot - 0.72, IN.planeZ + 0.16); sh.renderOrder = 4; root.add(sh);
    })();
    /* تدرّج على وجه القطع: الكتلة داكنة عند قاعدتها، مضاءة عند حرفها */
    (function () {
      var G = 256, gc = cvs(8, G), gg = gc.getContext('2d');
      var lg = gg.createLinearGradient(0, 0, 0, G);
      lg.addColorStop(0, '#ffffff'); lg.addColorStop(.38, '#f0e6dc');
      lg.addColorStop(.74, '#a89486'); lg.addColorStop(1, '#6f5b4f');
      gg.fillStyle = lg; gg.fillRect(0, 0, 8, G);
      var gh = cvs(G, 8), ghg = gh.getContext('2d');
      var hg = ghg.createLinearGradient(0, 0, G, 0);
      hg.addColorStop(0, '#b9b1aa'); hg.addColorStop(.5, '#ffffff'); hg.addColorStop(1, '#b9b1aa');
      ghg.fillStyle = hg; ghg.fillRect(0, 0, G, 8);
      gg.globalCompositeOperation = 'multiply'; gg.drawImage(gh, 0, 0, 8, G);
      var gt = new THREE.CanvasTexture(gc);
      gt.colorSpace = THREE.SRGBColorSpace;
      var shade = new THREE.Mesh(new THREE.ShapeGeometry(cv),
        new THREE.MeshBasicMaterial({ map: gt, blending: THREE.MultiplyBlending, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
      shade.position.z = IN.planeZ + 0.18; shade.renderOrder = 4; root.add(shade);
    })();

    /* جوف الحجرة: جدار مقابل وجداران جانبيان وأرض، فيُقرأ تجويفًا لا مستطيلًا أسود */
    (function () {
      var cw = IN.chW, chh = IN.chH, cy = IN.shaftBot - chh / 2, cd = cw * 1.5;
      /* الجدران: تدرّج لا لون مسطّح، فالضوء يدخل من فم البئر ويخبو إلى العمق */
      function grad(w, h, stops, horiz) {
        var c = cvs(horiz ? 64 : 4, horiz ? 4 : 64), g = c.getContext('2d');
        var lg = horiz ? g.createLinearGradient(0, 0, 64, 0) : g.createLinearGradient(0, 0, 0, 64);
        for (var i = 0; i < stops.length; i++) lg.addColorStop(stops[i][0], stops[i][1]);
        g.fillStyle = lg; g.fillRect(0, 0, horiz ? 64 : 4, horiz ? 4 : 64);
        var t = new THREE.CanvasTexture(c);
        if ('colorSpace' in t) t.colorSpace = THREE.SRGBColorSpace;
        return t;
      }
      var wallTex = grad(0, 0, [[0, '#2a1f17'], [.55, '#18110c'], [1, '#0b0806']], true);
      var back = new THREE.Mesh(new THREE.PlaneGeometry(cw + .5, chh + .5),
        new THREE.MeshBasicMaterial({ map: grad(0, 0, [[0, '#171009'], [1, '#070504']], false), side: THREE.DoubleSide }));
      back.position.set(0, cy, IN.planeZ - cd); root.add(back);
      var wallL = new THREE.Mesh(new THREE.PlaneGeometry(cd + .3, chh + .5),
        new THREE.MeshBasicMaterial({ map: wallTex, side: THREE.DoubleSide }));
      wallL.rotation.y = Math.PI / 2; wallL.position.set(-cw / 2, cy, IN.planeZ - cd / 2); root.add(wallL);
      var wallR = new THREE.Mesh(new THREE.PlaneGeometry(cd + .3, chh + .5),
        new THREE.MeshBasicMaterial({ map: grad(0, 0, [[0, '#0d0907'], [1, '#060403']], true), side: THREE.DoubleSide }));
      wallR.rotation.y = -Math.PI / 2; wallR.position.set(cw / 2, cy, IN.planeZ - cd / 2); root.add(wallR);
      /* الأرض: بقعة ضوء تحت فم البئر ثم عتمة نحو الحائط المقابل */
      var floor = new THREE.Mesh(new THREE.PlaneGeometry(cw + .5, cd + .3),
        new THREE.MeshBasicMaterial({ map: grad(0, 0, [[0, '#4a3524'], [.35, '#2c2016'], [1, '#100b08']], false), side: THREE.DoubleSide }));
      floor.rotation.x = -Math.PI / 2; floor.position.set(0, IN.shaftBot - chh, IN.planeZ - cd / 2); root.add(floor);
      var ceil = new THREE.Mesh(new THREE.PlaneGeometry(cw + .5, cd + .3),
        new THREE.MeshBasicMaterial({ map: grad(0, 0, [[0, '#0a0705'], [1, '#050303']], false), side: THREE.DoubleSide }));
      ceil.rotation.x = Math.PI / 2; ceil.position.set(0, IN.shaftBot, IN.planeZ - cd / 2); root.add(ceil);
      /* خطوط الزوايا: الحرف هو ما يجعل الجوف يُقرأ جوفًا */
      var edgeMat = new THREE.LineBasicMaterial({ color: 0x6b4c33, transparent: true, opacity: .5 });
      [[-cw / 2, IN.shaftBot - chh], [cw / 2, IN.shaftBot - chh], [-cw / 2, IN.shaftBot], [cw / 2, IN.shaftBot]].forEach(function (p) {
        var pts = [new THREE.Vector3(p[0], p[1], IN.planeZ - cd), new THREE.Vector3(p[0], p[1], IN.planeZ - 0.02)];
        root.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), edgeMat));
      });
      /* ضوء فم البئر: خط رقيق تحت سقف الحجرة، لا مساحة فاتحة */
      var glow = new THREE.Mesh(new THREE.PlaneGeometry(cw, .16),
        new THREE.MeshBasicMaterial({ color: 0xffc98a, transparent: true, opacity: .55, depthWrite: false }));
      glow.position.set(0, IN.shaftBot - .1, IN.planeZ + .19); glow.renderOrder = 5; root.add(glow);
    })();

    /* البئر: جدار مقابل وجداران جانبيان، فيقرأ عمقًا لا مستطيلًا */
    shaftGroup = new THREE.Group(); root.add(shaftGroup);
    var back = new THREE.Mesh(new THREE.PlaneGeometry(IN.shaftW, IN.shaftTop - IN.shaftBot + 1.6), M.shaft);
    back.position.set(0, (IN.shaftTop + IN.shaftBot - 1.6) / 2, -IN.shaftW / 2); shaftGroup.add(back);
    var sideA = new THREE.Mesh(new THREE.PlaneGeometry(IN.shaftW / 2, IN.shaftTop - IN.shaftBot + 1.6), M.shaftLit);
    sideA.rotation.y = -Math.PI / 2; sideA.position.set(-IN.shaftW / 2, (IN.shaftTop + IN.shaftBot - 1.6) / 2, -IN.shaftW / 4);
    shaftGroup.add(sideA);
    var sideB = new THREE.Mesh(new THREE.PlaneGeometry(IN.shaftW / 2, IN.shaftTop - IN.shaftBot + 1.6), M.shaftDark);
    sideB.rotation.y = Math.PI / 2; sideB.position.set(IN.shaftW / 2, (IN.shaftTop + IN.shaftBot - 1.6) / 2, -IN.shaftW / 4);
    shaftGroup.add(sideB);
    /* فم البئر: ظل رقيق على وجه القطع يصل الفم بالعمق */
    var mouth = new THREE.Mesh(new THREE.PlaneGeometry(IN.shaftW, 1.2),
      new THREE.MeshBasicMaterial({ color: 0x241a0e, transparent: true, opacity: .55 }));
    mouth.position.set(0, IN.shaftTop - 0.4, IN.planeZ + 0.12); root.add(mouth);
  })();

  /* ================= الممرات الشرقية: مقطع شمال-جنوب وشريط أفقي ================= */
  /* الأطوال من لاوير ١٩٣٩، المجلد الثالث (Compléments)، كل رقم بصفحته المطبوعة:
     VI نحو ٣٠ م (ص ١٢)، VII ٣٠٫٣٠ (ص ٢٤)، VIII نحو ٣٠ (ص ٢٨)، IX نحو ٣٠ (ص ٢٨)،
     X ٢٩٫٢٠ (ص ٣١)، XI ٣١ (ص ٣٤). والممرات I–V في المجلد الأول، وليس في هذا المجلد. */
  var GAL = [
    { n: 'VI',  len: 30.0,  txt: 'نحو ٣٠ م' },
    { n: 'VII', len: 30.30, txt: '٣٠٫٣ م' },
    { n: 'VIII', len: 30.0, txt: '٣٠ م' },
    { n: 'IX',  len: 30.0,  txt: '٣٠ م' },
    { n: 'X',   len: 29.20, txt: '٢٩٫٢ م' },
    { n: 'XI',  len: 31.0,  txt: '٣١ م' }
  ];
  var GAL_Y = -215;                       /* الرسم كله تحت المقطع الرئيسي، في مساحته */

  var galTexts = [];          /* لم يبق نص مرسوم في نسيج: كل نص عربي صار عنصرًا حيًا */
  var galDom = [];            /* {o: نقطة الارتساء في المشهد، el: العنصر، big: حجم أكبر} */
  var stripGroup = null, gbNarrow = null;   /* الشريط يُخفى على الهاتف، ويُعرض جدولًا في التسمية */
  function galText(str, size, color, weight) {
    var d = document.createElement('div');
    d.className = /^[IVXLC]+$/.test(str) ? 'gt lat' : 'gt';
    d.textContent = str;
    if (color) d.style.color = color;
    if (weight) d.style.fontWeight = weight;
    stage.appendChild(d);
    var o = new THREE.Object3D();
    galDom.push({ o: o, el: d, size: size });
    return o;
  }
  function galRect(w, h, color, op) {
    return new THREE.Mesh(new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: color, transparent: op !== undefined, opacity: op === undefined ? 1 : op, depthWrite: false }));
  }
  function galDashed(x0, x1, y, color, dash, gap, th) {
    var g = new THREE.Group(), x = x0;
    while (x < x1) {
      var w = Math.min(dash, x1 - x);
      var r = galRect(w, th, color, .85);
      r.position.set(x + w / 2, y, 0.02); g.add(r);
      x += dash + gap;
    }
    return g;
  }

  var galGroup = new THREE.Group();
  galGroup.position.set(0, GAL_Y, 0);
  root.add(galGroup);

  (function () {
    var X0 = -66, SP = 22, base = 0, bot = -32;
    /* المقطع: منسوب القاعدة والآبار الستة */
    var baseLine = galRect(140, 0.5, 0xd3b485);
    baseLine.position.set(0, base, 0.01); galGroup.add(baseLine);
    var l = galText('منسوب القاعدة', 3.0, '#a9b7c5', 400);
    l.position.set(44, base + 6.6, 0.03); galGroup.add(l);
    galDom[galDom.length - 1].big = true;
    for (var i = 0; i < 6; i++) {
      var x = X0 + i * SP + 6;
      var sh = galRect(3.6, base - bot, 0x3a2c19, .95);
      sh.position.set(x, (base + bot) / 2, 0.01); galGroup.add(sh);
      var nm = galText(GAL[i].n, 3.2, '#f0d79d');
      nm.position.set(x - 1.6, base + 2.6, 0.03); galGroup.add(nm);
      galDom[galDom.length - 1].align = 'r'; galDom[galDom.length - 1].gap = -5;
      /* جذع الممر: يُرى من طرفه في المقطع، فيُرسم مختصرًا ليبين الاتجاه لا الطول */
      var sp = new THREE.Shape();
      sp.moveTo(0, 0.2); sp.lineTo(12, -1.3); sp.lineTo(12, 2.1); sp.lineTo(0, 3.0); sp.closePath();
      var stub = new THREE.Mesh(new THREE.ShapeGeometry(sp),
        new THREE.MeshBasicMaterial({ color: 0x9c8258, side: THREE.DoubleSide }));
      stub.position.set(x + 1.8, bot + 0.2, 0.01); galGroup.add(stub);
      var roofPts = [new THREE.Vector3(x + 1.8, bot + 3.2, 0.03), new THREE.Vector3(x + 13.8, bot + 2.3, 0.03)];
      galGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(roofPts),
        new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: .8 })));
      var flA = bot + 0.4, flB = bot - 1.1;
      if (i === 3) flB = bot - 2.6;
      var floorPts = [new THREE.Vector3(x + 1.8, flA, 0.03), new THREE.Vector3(x + 13.8, flB, 0.03)];
      galGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(floorPts),
        new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: i === 3 ? .95 : .55 })));
    }
    galGroup.add(galDashed(X0 - 2, 64, bot - 1.7, 0x55c4b5, 2.4, 1.8, 0.35));
    var dl = galText('أكثر من ٣٢ م تحت منسوب القاعدة', 3.0, '#55c4b5', 400);
    dl.position.set(22, bot - 7.4, 0.03); galGroup.add(dl);
    galDom[galDom.length - 1].big = true;
    var cave1 = galText('التباعد بين الآبار تخطيطي في هذا الرسم؛ المقطع يحمل العمق فقط', 2.7, '#a9b7c5', 400);
    galDom[galDom.length - 1].big = true;
    cave1.position.set(0, bot - 11.0, 0.03); galGroup.add(cave1);

    /* السطر بين الرسمين: الممرات I–V ليست في هذا المجلد */
    var gapLine = galText('الممرات من الأول إلى الخامس ليست في هذا المجلد، ولا نعرض لها أرقامًا', 3.4, '#f0d79d', 600);
    gapLine.position.set(0, bot - 17.6, 0.03); galGroup.add(gapLine);
    galDom[galDom.length - 1].big = true;

    /* الشريط: الأطوال الحقيقية من واجهة البئر الغربية */
    stripGroup = new THREE.Group(); galGroup.add(stripGroup);
    gbNarrow = { x0: -73, x1: 67, y0: GAL_Y + bot - 3, y1: GAL_Y + base + 7 };
    var sx = X0, sy = bot - 29;
    var westLine = galRect(0.35, 40, 0x55c4b5, .7);
    westLine.position.set(sx, sy - 1, 0.02); stripGroup.add(westLine);
    var wl = galText('الواجهة الغربية للآبار', 2.7, '#55c4b5', 400);
    wl.position.set(sx + 1, sy + 4.6, 0.03); stripGroup.add(wl);
    galDom[galDom.length - 1].big = true;
    galDom[galDom.length - 1].align = 'l'; galDom[galDom.length - 1].gap = 6;
    for (var k = 0; k < 6; k++) {
      var y = sy - k * 5.0;
      var bar = galRect(GAL[k].len, 2.6, 0x8b7454, .95);
      bar.position.set(sx + GAL[k].len / 2, y, 0.01); stripGroup.add(bar);
      var edge = galRect(GAL[k].len, 0.18, 0xd8b56b, .8);
      edge.position.set(sx + GAL[k].len / 2, y + 1.25, 0.03); stripGroup.add(edge);
      var nmr = galText(GAL[k].n, 3.0, '#f0d79d');
      nmr.position.set(sx, y, 0.03); stripGroup.add(nmr);
      galDom[galDom.length - 1].big = true;
      galDom[galDom.length - 1].align = 'r'; galDom[galDom.length - 1].gap = -9;
      var val = galText(GAL[k].txt, 3.0, '#e8dfc9', 400);
      val.position.set(sx + GAL[k].len, y, 0.03); stripGroup.add(val);
      galDom[galDom.length - 1].big = true;
      galDom[galDom.length - 1].align = 'l'; galDom[galDom.length - 1].gap = 20;
    }
    var cave2 = galText('المقطع يلقى الممرات رأسيًا، فالجذوع مختصرة لتبيّن الاتجاه لا الطول', 2.7, '#a9b7c5', 400);
    galDom[galDom.length - 1].big = true;
    cave2.position.set(0, sy - 6 * 5.0 - 4.2, 0.03); stripGroup.add(cave2);
  })();

  /* ---------- الأسماء ---------- */
  var LABELS = [
    { p: [3.6, 6], t: 'البئر المركزي', m: true, v: ['full'], beside: true, gap: 26, side: 1 },
    { p: [1.65, -20], t: 'الحجرة الملكية', m: true, v: ['full', 'chambers'], beside: true, gap: 26, side: 1 },
    { p: [3.6, -9], t: 'البئر المركزي', m: true, v: ['chambers'], beside: true, gap: 26, side: 1 },
    { p: [44, 25], t: 'ست مراحل', m: true, v: ['full'], beside: true, side: 1 },
    { p: [-40, -32], t: 'الصخر', s: true, v: ['full'] }
  ];

  var lblEls = LABELS.map(function (L) {
    var d = document.createElement('div');
    d.className = 'lbl' + (L.s ? ' sch' : '');
    d.textContent = L.t;
    stage.appendChild(d);
    return d;
  });
  var leadEls = LABELS.map(function () {
    var d = document.createElement('div'); d.className = 'lead';
    stage.appendChild(d); return d;
  });

  /* ---------- الكاميرا: الإطار يُحسب من الحدود، فيملأ المسرح ---------- */
  var gb = (function () {
    var box = new THREE.Box3().setFromObject(galGroup);
    return { x0: box.min.x - 20, x1: box.max.x + 22, y0: box.min.y - 7, y1: box.max.y + 6 };
  })();
  var VIEWS = {
    full:      { b: { x0: -61, x1: 61, y0: -40.5, y1: 60.5 }, fit: .95, az: 0.13, el: 0.105 },
    chambers:  { b: { x0: -8, x1: 8, y0: -27, y1: 6 }, fit: .97, az: 0.12, el: 0.03 },
    galleries: { b: gb, fit: .99, az: 0.04, el: 0.03 }
  };
  var vq = new URLSearchParams(location.search).get('view') || 'full';
  if (!VIEWS[vq]) vq = 'full';

  var cam = { az: 0, el: 0, dist: 200, tx: 0, ty: 0, drag: null };
  function place() {
    camera.position.set(
      cam.tx + Math.sin(cam.az) * Math.cos(cam.el) * cam.dist,
      cam.ty + Math.sin(cam.el) * cam.dist,
      Math.cos(cam.az) * Math.cos(cam.el) * cam.dist);
    camera.lookAt(cam.tx, cam.ty, 0);
  }
  function sizeGalText() { /* النص صار DOM، فحجمه من CSS لا من مقياس في المشهد */ }
  function resize() {
    var w = stage.clientWidth, h = stage.clientHeight;
    if (stripGroup) stripGroup.visible = w >= 620;
    sizeGalText();
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  var _v = new THREE.Vector3();
  function ndcMax(B) {
    var m = 0;
    for (var ix = 0; ix < 2; ix++) for (var iy = 0; iy < 2; iy++) {
      _v.set(ix ? B.x1 : B.x0, iy ? B.y1 : B.y0, 0).project(camera);
      m = Math.max(m, Math.abs(_v.x), Math.abs(_v.y));
    }
    return m;
  }
  /* الإطار يُحسب من إسقاط حدود الرسم نفسه، فيملأ المسرح من غير شريط فارغ */
  function fitCam(v) {
    var V = VIEWS[v] || VIEWS.full;
    var B = (v === 'galleries' && stage.clientWidth < 620 && gbNarrow) ? gbNarrow : V.b;
    var t = Math.tan(40 * Math.PI / 360), asp = stage.clientWidth / Math.max(stage.clientHeight, 1);
    cam.az = V.az; cam.el = V.el;
    cam.tx = (B.x0 + B.x1) / 2; cam.ty = (B.y0 + B.y1) / 2;
    cam.dist = Math.max(((B.y1 - B.y0) / 2) / t, ((B.x1 - B.x0) / 2) / (t * asp)) * 1.15;
    place();
    for (var k = 0; k < 5; k++) {
      var m = ndcMax(B);
      if (!(m > 1e-4)) break;
      cam.dist *= m / V.fit;
      place();
    }
  }

  var v3 = new THREE.Vector3();
  function project(x, y, z) {
    v3.set(x, y, z).project(camera);
    return { x: (v3.x * .5 + .5) * stage.clientWidth, y: (-v3.y * .5 + .5) * stage.clientHeight, z: v3.z };
  }
  var showLabels = true, narrowSel = -1, tap = null;
  var galcap = document.getElementById('galcap');
  var dot = document.createElement('div'); dot.className = 'dot'; stage.appendChild(dot);
  var hint = document.createElement('div'); hint.className = 'hint';
  hint.textContent = 'اضغط على الرسمة لعرض بقية الأسماء';
  stage.parentNode.insertBefore(hint, stage.nextSibling);
  function allowed(i) {
    return showLabels && LABELS[i].v.indexOf(vq) >= 0;
  }
  function onScreen(i, W2, H2) {
    var q = project(LABELS[i].p[0], LABELS[i].p[1], LABELS[i].p[2]);
    return isFinite(q.x) && q.z <= 1 && q.x > 24 && q.x < W2 - 24 && q.y > 24 && q.y < H2 - 24;
  }
  /* على الهاتف: لافتة واحدة تتبع الكادر، والدوس يلف على الأربعة */
  function narrowStep(dir, W2, H2) {
    var n = LABELS.length, cur = narrowSel;
    for (var k = 1; k <= n; k++) {
      var j = ((cur < 0 ? -1 : cur) + dir * k % n + n) % n;
      if (!allowed(j)) continue;
      if (onScreen(j, W2, H2)) { narrowSel = j; return; }
    }
    for (var k2 = 1; k2 <= n; k2++) {
      var j2 = ((cur < 0 ? -1 : cur) + dir * k2 % n + n) % n;
      if (allowed(j2)) { narrowSel = j2; return; }
    }
  }
  function drawLabels() {
    var isNarrow = stage.clientWidth < 620, shown = false;
    var W2 = stage.clientWidth, H2 = stage.clientHeight;
    if (isNarrow) {
      var okCur = narrowSel >= 0 && allowed(narrowSel) && onScreen(narrowSel, W2, H2);
      if (!okCur) {
        narrowSel = -1;
        for (var k1 = 0; k1 < LABELS.length; k1++) {
          if (allowed(k1) && onScreen(k1, W2, H2)) { narrowSel = k1; break; }
        }
        if (narrowSel < 0) for (var k2 = 0; k2 < LABELS.length; k2++) {
          if (allowed(k2)) { narrowSel = k2; break; }
        }
      }
    }
    var items = [];
    for (var i = 0; i < LABELS.length; i++) {
      var el = lblEls[i], lead = leadEls[i];
      if (!allowed(i) || (isNarrow && i !== narrowSel)) { el.style.display = 'none'; lead.style.display = 'none'; continue; }
      var q = project(LABELS[i].p[0], LABELS[i].p[1], LABELS[i].p[2]);
      var off = !isFinite(q.x) || !isFinite(q.y) || q.z > 1 || q.x < 20 || q.x > W2 - 20 || q.y < 20 || q.y > H2 - 20;
      if (off) {
        if (!isNarrow) { el.style.display = 'none'; lead.style.display = 'none'; continue; }
        q = { x: Math.max(26, Math.min(W2 - 26, q.x || W2 / 2)), y: Math.max(26, Math.min(H2 - 26, q.y || H2 / 2)), z: 0, off: true };
      }
      el.style.display = 'block';
      var pw = el.offsetWidth || 120, ph = el.offsetHeight || 20;
      var beside = isNarrow || LABELS[i].beside || q.y < H2 * 0.52;
      var gap = LABELS[i].gap || 18;
      var side = LABELS[i].side || (q.x < W2 / 2 ? 1 : -1);
      if (side > 0 && q.x + 18 + pw > W2 - 6) side = -1;
      if (side < 0 && q.x - 18 - pw < 6) side = 1;
      var px = beside ? q.x + side * (gap + pw / 2) : q.x;
      var py = beside ? q.y - 4 : q.y - (ph / 2 + 12);
      items.push({ i: i, q: q, pw: pw, ph: ph, px: px, py: py, beside: beside, side: side, off: !!q.off });
    }
    items.sort(function (a, b) { return a.py - b.py; });
    var placed = [];
    for (var k = 0; k < items.length; k++) {
      var it = items[k], guard = 0;
      var clash = function () {
        for (var m = 0; m < placed.length; m++) {
          var o = placed[m];
          if (Math.abs(it.px - o.px) < (it.pw + o.pw) / 2 + 6 &&
              Math.abs(it.py - o.py) < (it.ph + o.ph) / 2 + 6) return true;
        }
        return false;
      };
      while (clash() && guard++ < 12) it.py += it.ph + 6;
      it.px = Math.max(it.pw / 2 + 6, Math.min(W2 - it.pw / 2 - 6, it.px));
      it.py = Math.max(it.ph / 2 + 6, Math.min(H2 - it.ph / 2 - 6, it.py));
      placed.push(it);
    }
    for (var n = 0; n < items.length; n++) {
      var it2 = items[n], el2 = lblEls[it2.i], lead2 = leadEls[it2.i];
      el2.style.left = it2.px + 'px';
      el2.style.top = it2.py + 'px';
      if (it2.off) { lead2.style.display = 'none'; continue; }
      var ex = it2.beside ? it2.px - it2.side * (it2.pw / 2 + 2) : it2.px;
      var ey = it2.beside ? it2.py : it2.py + it2.ph / 2 + 2;
      var dx = ex - it2.q.x, dy = ey - it2.q.y, len = Math.sqrt(dx * dx + dy * dy);
      if (len > 8) {
        lead2.style.display = 'block';
        lead2.style.width = len.toFixed(1) + 'px';
        lead2.style.left = it2.q.x + 'px';
        lead2.style.top = it2.q.y + 'px';
        lead2.style.transform = 'rotate(' + Math.atan2(dy, dx).toFixed(4) + 'rad)';
      } else lead2.style.display = 'none';
      if (isNarrow) { shown = true; dot.style.left = it2.q.x + 'px'; dot.style.top = it2.q.y + 'px'; }
    }
    dot.style.display = shown ? 'block' : 'none';
  }
  function drawGalText() {
    var on = vq === 'galleries', narrow = stage.clientWidth < 620;
    if (galcap) galcap.style.display = (on && narrow) ? 'block' : 'none';
    for (var i = 0; i < galDom.length; i++) {
      var it = galDom[i], el = it.el;
      if (!on || (narrow && it.big)) { el.style.display = 'none'; continue; }
      it.o.getWorldPosition(v3);
      var q = project(v3.x, v3.y, v3.z);
      if (!isFinite(q.x) || !isFinite(q.y) || q.z > 1) { el.style.display = 'none'; continue; }
      el.style.display = 'block';
      el.style.left = (q.x + (it.gap || 0)).toFixed(1) + 'px';
      el.style.top = q.y.toFixed(1) + 'px';
      var tf = it.align === 'r' ? 'translate(-100%,-50%)' : it.align === 'l' ? 'translate(0,-50%)' : 'translate(-50%,-50%)';
      if (it.tf !== tf) { el.style.transform = tf; it.tf = tf; }
    }
  }
  function render() { renderer.render(scene, camera); drawLabels(); drawGalText(); }
  function tick() { render(); }

  /* ---------- تفاعل مباشر بلا تنعيم ---------- */
  canvas.addEventListener('pointerdown', function (e) {
    cam.drag = { x: e.clientX, y: e.clientY };
    tap = { x: e.clientX, y: e.clientY };
    canvas.classList.add('drag');
    canvas.setPointerCapture && canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', function (e) {
    if (!cam.drag) return;
    cam.az -= (e.clientX - cam.drag.x) * 0.006;
    cam.el = Math.max(-0.25, Math.min(1.0, cam.el + (e.clientY - cam.drag.y) * 0.004));
    cam.drag = { x: e.clientX, y: e.clientY };
    place(); render();
  });
  window.addEventListener('pointerup', function (e) {
    cam.drag = null; canvas.classList.remove('drag');
    if (tap && stage.clientWidth < 620 &&
        Math.abs(e.clientX - tap.x) < 8 && Math.abs(e.clientY - tap.y) < 8) {
      var r = stage.getBoundingClientRect();
      pick(e.clientX - r.left, e.clientY - r.top);
    }
    tap = null;
  });
  canvas.addEventListener('wheel', function (e) {
    e.preventDefault();
    cam.dist = Math.max(40, Math.min(900, cam.dist * (1 + Math.sign(e.deltaY) * 0.08)));
    place(); render();
  }, { passive: false });
  function refit() { fitCam(vq); }
  window.addEventListener('resize', function () { resize(); refit(); place(); render(); });

  function pick(mx, my) {
    var W2 = stage.clientWidth, H2 = stage.clientHeight, best = -1, bd = 44;
    for (var i = 0; i < LABELS.length; i++) {
      if (!allowed(i)) continue;
      var q = project(LABELS[i].p[0], LABELS[i].p[1], LABELS[i].p[2]);
      var d = Math.hypot(q.x - mx, q.y - my);
      if (d < bd) { bd = d; best = i; }
    }
    if (best >= 0) narrowSel = best; else narrowStep(1, W2, H2);
    render();
  }

  /* ---------- أزرار ---------- */
  document.getElementById('bLbl').onclick = function () {
    showLabels = !showLabels;
    this.setAttribute('aria-pressed', showLabels);
    render();
  };
  var shellOn = true;
  document.getElementById('bShell').onclick = function () {
    shellOn = !shellOn;
    shellGroup.visible = shellOn;
    this.setAttribute('aria-pressed', shellOn);
    render();
  };
  function setView(v) {
    vq = v; narrowSel = -1;
    stage.classList.toggle('tall', v === 'galleries');
    fitCam(v);
    var bs = document.querySelectorAll('[data-view]');
    for (var i = 0; i < bs.length; i++) bs[i].setAttribute('aria-pressed', bs[i].getAttribute('data-view') === v);
    place(); render();
  }
  var vb = document.querySelectorAll('[data-view]');
  for (var vi = 0; vi < vb.length; vi++) {
    vb[vi].onclick = (function (v) { return function () { setView(v); }; })(vb[vi].getAttribute('data-view'));
    vb[vi].setAttribute('aria-pressed', vb[vi].getAttribute('data-view') === vq);
  }
  document.getElementById('bReset').onclick = function () { setView('full'); };

  stage.classList.toggle('tall', vq === 'galleries');
  resize(); fitCam(vq); place(); render(); tick();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { resize(); fitCam(vq); place(); render(); });
})();
