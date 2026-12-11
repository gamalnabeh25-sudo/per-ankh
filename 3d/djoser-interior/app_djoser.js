/* هرم زوسر — المقطع الرأسي
   كل الأرقام بالبوصة كما نشرها بتری (1883)، والمقياس واحد في المشهد كله.
   W. M. F. Petrie, The Pyramids and Temples of Gizeh (1883). */
(function () {
  'use strict';

  var stage = document.getElementById('stage');
  var canvas = document.getElementById('gl');

  /* ---------- الأرقام (بالمتر) ----------
     القاعدة والارتفاع من المصادر المطبوعة؛ البئر والحجرة من لوحة لوير XXI ومقياسها المطبوع 0.005. */
  var IN = {
    plane: 0,
    base: 121, baseNS: 109.2, hgt: 60, steps: 6, topW: 26,
    shaftW: 7, shaftTop: 10, shaftBot: -18,
    chW: 3.3, chH: 4, cavW: 10.4, cavBot: -24, rock: -40
  };

  /* ---------- المشهد ---------- */
  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.localClippingEnabled = true;
  if ('outputColorSpace' in renderer) renderer.outputColorSpace = THREE.SRGBColorSpace;
  else if ('outputEncoding' in renderer) renderer.outputEncoding = THREE.sRGBEncoding;

  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(40, 1, 0.5, 6000);

  var clip = new THREE.Plane(new THREE.Vector3(0, 0, -1), IN.plane);   /* يُبقي الشمالي، والكاميرا من الجنوب ترى الداخل */
  var clipped = [clip];

  var M = {
    stone: new THREE.MeshStandardMaterial({ color: 0xe0cfab, emissive: 0x3a2c18, emissiveIntensity: .38, roughness: .93, side: THREE.DoubleSide, clippingPlanes: clipped }),
    granite: new THREE.MeshStandardMaterial({ color: 0xb08a76, emissive: 0x35281a, emissiveIntensity: .38, roughness: .74, side: THREE.DoubleSide, clippingPlanes: clipped }),
    rock: new THREE.MeshStandardMaterial({ color: 0xc3b8a3, emissive: 0x8d7f65, emissiveIntensity: .95, roughness: 1, side: THREE.DoubleSide, clippingPlanes: clipped }),
    sch: new THREE.MeshStandardMaterial({ color: 0x55c4b5, roughness: .9, transparent: true, opacity: .38, side: THREE.DoubleSide, clippingPlanes: clipped }),
    shell: new THREE.MeshStandardMaterial({ color: 0xd3b485, emissive: 0xb98f4a, emissiveIntensity: .5, roughness: 1, transparent: true, opacity: .24, side: THREE.DoubleSide, depthWrite: false, clippingPlanes: clipped })
  };

  /* تهشير وجه القطع */
  var hatchCanvas = document.createElement('canvas');
  hatchCanvas.width = hatchCanvas.height = 32;
  (function (g) {
    g.fillStyle = '#d3b485'; g.fillRect(0, 0, 32, 32);          /* حجر دافئ، لا زجاج */
    g.strokeStyle = 'rgba(66,50,26,0.8)'; g.lineWidth = 6;      /* خط حبر واحد في البلاطة */
    for (var i = -32; i <= 32; i += 32) { g.beginPath(); g.moveTo(i, 32); g.lineTo(i + 32, 0); g.stroke(); }
  })(hatchCanvas.getContext('2d'));
  /* دور التهشير بالبوصة: يُضبط ليقرأ الخط خطًّا على عرض الشاشة، لا نسيجًا */
  function hatchPeriod() { return stage.clientWidth < 620 ? 6 : 4; }
  function hatchMat() {
    var t = new THREE.CanvasTexture(hatchCanvas);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(1 / hatchPeriod(), 1 / hatchPeriod());
    t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    return new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide });
  }

  var root = new THREE.Group(); scene.add(root);
  scene.add(new THREE.HemisphereLight(0xf6e7c4, 0x0b1a2a, 1.9));
  var d1 = new THREE.DirectionalLight(0xfff3d6, 1.5); d1.position.set(-5000, 7000, 6000); scene.add(d1);
  var d3 = new THREE.DirectionalLight(0xffffff, .45); d3.position.set(0, -4000, 6000); scene.add(d3);
  var d2 = new THREE.DirectionalLight(0x9ad2ff, .55); d2.position.set(5000, 2500, -5000); scene.add(d2);
  var d4 = new THREE.DirectionalLight(0xffe2b4, .85); d4.position.set(-6000, 3000, 3500); scene.add(d4);  /* يقرّب الوجه الغربي من وجه القطع */

  /* ---------- بناء ---------- */
  function slab(w, h, d, mat, x, y, z) {
    var m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z); root.add(m); return m;
  }
  var stepH = IN.hgt / IN.steps, HW = IN.base / 2, STEPS = [], i;
  for (i = 0; i < IN.steps; i++) STEPS.push(HW - i * (HW - IN.topW / 2) / (IN.steps - 1));

  /* الكتلة: ست مراحل، كل مرحلة صندوق حجري */
  var edgeMat = new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: .5, clippingPlanes: clipped });
  for (i = 0; i < IN.steps; i++) {
    var bw = 2 * STEPS[i], bd = 2 * STEPS[i] * (IN.baseNS / IN.base);
    var b = new THREE.Mesh(new THREE.BoxGeometry(bw, stepH, bd), M.shell);
    b.position.set(0, i * stepH + stepH / 2, 0); root.add(b);
    var e = new THREE.LineSegments(new THREE.EdgesGeometry(b.geometry), edgeMat);
    e.position.copy(b.position); root.add(e);
  }
  var edges = { material: edgeMat };

  /* ---------- وجه القطع ---------- */
  var stencilMesh = null, bedrockMesh = null, voidMeshes = [];
  var voidMat = new THREE.MeshBasicMaterial({ color: 0x241c10, side: THREE.DoubleSide });
  function shadeVoid(poly) {
    var s = new THREE.Shape(); s.moveTo(poly[0][0], poly[0][1]);
    for (var k = 1; k < poly.length; k++) s.lineTo(poly[k][0], poly[k][1]);
    s.closePath();
    var m = new THREE.Mesh(new THREE.ShapeGeometry(s), voidMat);
    m.position.z = IN.plane + 0.02; root.add(m); voidMeshes.push(m);
    /* حد رقيق حول الفراغ: يفصل الحجرة عن الصخر من غير أن يدّعي سماكة جدار */
    var pts = [];
    for (var q = 0; q < poly.length; q++) pts.push(new THREE.Vector3(poly[q][0], poly[q][1], IN.plane + 0.14));
    var ol = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts),
      new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: .5 }));
    root.add(ol); voidMeshes.push(ol);
    return m;
  }
  function rect(x0, x1, y0, y1) { return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]; }

  (function () {
    /* الكتلة المتدرجة: الحد يتبع الدورات، لا مثلثًا نظيفًا */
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
    stencilMesh = new THREE.Mesh(new THREE.ShapeGeometry(sh), hatchMat());
    stencilMesh.position.z = IN.plane + 0.1; stencilMesh.renderOrder = 3;
    root.add(stencilMesh);

    /* شريط الصخر: يحمل البئر والحجرات، وأفواهها مفتوحة على حدّه الأعلى */
    var bd = new THREE.Shape();
    bd.moveTo(-HW, 0);
    bd.lineTo(-IN.shaftW / 2, 0);
    bd.lineTo(-IN.shaftW / 2, IN.shaftBot);
    bd.lineTo(-IN.cavW / 2, IN.shaftBot); bd.lineTo(-IN.cavW / 2, IN.cavBot);
    bd.lineTo(IN.cavW / 2, IN.cavBot); bd.lineTo(IN.cavW / 2, IN.shaftBot);
    bd.lineTo(IN.shaftW / 2, IN.shaftBot); bd.lineTo(IN.shaftW / 2, 0);
    bd.lineTo(HW, 0); bd.lineTo(HW, IN.rock); bd.lineTo(-HW, IN.rock); bd.closePath();
    function hole(x0, x1, y0, y1) {
      var p = new THREE.Path(); p.moveTo(x0, y0); p.lineTo(x1, y0); p.lineTo(x1, y1); p.lineTo(x0, y1); p.closePath();
      bd.holes.push(p);
    }
    /* كتلة الجرانيت حول الحجرة: عرضها مقروء من اللوحة، والحجرة جوّ فيها */
    var cv = new THREE.Shape();
    cv.moveTo(-IN.cavW / 2, IN.shaftBot); cv.lineTo(IN.cavW / 2, IN.shaftBot);
    cv.lineTo(IN.cavW / 2, IN.cavBot); cv.lineTo(-IN.cavW / 2, IN.cavBot); cv.closePath();
    var chp = new THREE.Path();
    chp.moveTo(-IN.chW / 2, IN.shaftBot); chp.lineTo(IN.chW / 2, IN.shaftBot);
    chp.lineTo(IN.chW / 2, IN.shaftBot - IN.chH); chp.lineTo(-IN.chW / 2, IN.shaftBot - IN.chH); chp.closePath();
    cv.holes.push(chp);
    var cavMesh = new THREE.Mesh(new THREE.ShapeGeometry(cv),
      new THREE.MeshBasicMaterial({ map: hatchMat().map, color: 0xc08a72, side: THREE.DoubleSide }));
    cavMesh.position.z = IN.plane + 0.1; cavMesh.renderOrder = 3; root.add(cavMesh);
    var cpts = [
      new THREE.Vector3(-IN.cavW / 2, IN.shaftBot, IN.plane + 0.14),
      new THREE.Vector3(IN.cavW / 2, IN.shaftBot, IN.plane + 0.14),
      new THREE.Vector3(IN.cavW / 2, IN.cavBot, IN.plane + 0.14),
      new THREE.Vector3(-IN.cavW / 2, IN.cavBot, IN.plane + 0.14)];
    var cavEdge = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(cpts),
      new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: .6 }));
    root.add(cavEdge);

    bedrockMesh = new THREE.Mesh(new THREE.ShapeGeometry(bd), new THREE.MeshBasicMaterial({ map: hatchMat().map, color: 0x977f5c, side: THREE.DoubleSide }));
    bedrockMesh.position.z = IN.plane + 0.1; bedrockMesh.renderOrder = 3;
    root.add(bedrockMesh);

    shadeVoid(rect(-IN.shaftW / 2, IN.shaftW / 2, IN.shaftBot, IN.shaftTop));
    shadeVoid(rect(-IN.chW / 2, IN.chW / 2, IN.shaftBot - IN.chH, IN.shaftBot));
  })();

  /* ---------- الأسماء ---------- */
  var LABELS = [
    { p: [0, 5, 0.7], t: 'البئر المركزي', m: true, v: ['full', 'chambers'] },
    { p: [0, -20, 0.7], off: [-96, 44], t: 'الحجرة الملكية', m: true, v: ['full', 'chambers'] },
    { p: [38, 25, 0.7], t: 'ست مراحل', m: true, v: ['full'] },
    { p: [-46, -34, 0.7], t: 'الصخر', s: true, v: ['full'] }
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

  /* ---------- الكاميرا ---------- */
  var VIEWS = {
    full:      { az: 0.26, el: 0.03, dist: 252, tx: 0, ty: 20, tz: 0 },
    chambers:  { az: 0.10, el: 0.03, dist: 118, tx: 0, ty: -4, tz: 0 },
    galleries: { az: 0.10, el: 0.03, dist: 100, tx: -19, ty: -24, tz: 0 }
  };

  var vq = new URLSearchParams(location.search).get('view') || 'full';
  if (stencilMesh) stencilMesh.visible = true;
  if (bedrockMesh) bedrockMesh.visible = true;
  voidMeshes.forEach(function (m) { m.visible = true; });
  /* على 390 يبقى جسم الهرم كله في الإطار في كل مشهد */
  function homeFor(v) {
    var H = VIEWS[v] || VIEWS.full;
    if (stage.clientWidth < 620) {
      if (v === 'full')      H = { az: 0.24, el: 0.03, dist: 258, tx: 0, ty: 18, tz: 0 };
      if (v === 'chambers')  H = { az: 0.18, el: 0.04, dist: 150, tx: 0, ty: -4, tz: 0 };
      if (v === 'galleries') H = { az: 0.18, el: 0.04, dist: 128, tx: -21, ty: -24, tz: 0 };
    }
    return H;
  }
  /* في مشهد الحجرات على 390 يُخفَّف جسم الهرم ليبقى الإطار كاملًا والحجرات هي الموضوع */
  function ghost() {
    var ch = vq === 'chambers', nw = stage.clientWidth < 620;
    M.shell.opacity = 0.97;   /* المقطع الكامل: جسم حجري مصمت */
    edges.material.opacity = 0.5;
  }
  var HOME = homeFor(vq);
  ghost();
  var cam = { az: HOME.az, el: HOME.el, dist: HOME.dist, target: new THREE.Vector3(HOME.tx || 0, HOME.ty, HOME.tz), drag: null };
  function place() {
    camera.position.set(
      cam.target.x + Math.sin(cam.az) * Math.cos(cam.el) * cam.dist,
      cam.target.y + Math.sin(cam.el) * cam.dist,
      cam.target.z + Math.cos(cam.az) * Math.cos(cam.el) * cam.dist);
    camera.lookAt(cam.target);
  }
  function resize() {
    var w = stage.clientWidth, h = stage.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  }

  var v3 = new THREE.Vector3();
  function project(x, y, z) {
    v3.set(x, y, z).project(camera);
    return { x: (v3.x * .5 + .5) * stage.clientWidth, y: (-v3.y * .5 + .5) * stage.clientHeight, z: v3.z };
  }
  var showLabels = true, narrowSel = -1, tap = null;
  var dot = document.createElement('div'); dot.className = 'dot'; stage.appendChild(dot);
  var hint = document.createElement('div'); hint.className = 'hint';
  hint.textContent = 'اضغط على النموذج لعرض اسم الجزء';
  stage.parentNode.insertBefore(hint, stage.nextSibling);
  /* على الشاشة الضيقة اسم واحد في المرة: اسم الجزء المختار فقط */
  function allowed(i) {
    return showLabels && LABELS[i].v.indexOf(vq) >= 0 && (stage.clientWidth >= 620 || LABELS[i].m);
  }
  function drawLabels() {
    var isNarrow = stage.clientWidth < 620, shown = false;
    var W2 = stage.clientWidth, H2 = stage.clientHeight;
    if (isNarrow && (narrowSel < 0 || !allowed(narrowSel))) {
      narrowSel = -1; var bd = 1e12;
      for (var j = 0; j < LABELS.length; j++) {
        if (!allowed(j)) continue;
        var L0 = LABELS[j];
        var d0 = Math.hypot(L0.p[0] - camera.position.x, L0.p[1] - camera.position.y, L0.p[2] - camera.position.z);
        if (d0 < bd) { bd = d0; narrowSel = j; }
      }
    }
    if (isNarrow) {
      var pref = { full: 0, chambers: 1, galleries: 2 }[vq];
      if (pref !== undefined && allowed(pref)) narrowSel = pref;
    }
    var items = [];
    for (var i = 0; i < LABELS.length; i++) {
      var el = lblEls[i], lead = leadEls[i];
      if (!allowed(i) || (isNarrow && i !== narrowSel)) { el.style.display = 'none'; lead.style.display = 'none'; continue; }
      var q = project(LABELS[i].p[0], LABELS[i].p[1], LABELS[i].p[2]);
      if (!isFinite(q.x) || !isFinite(q.y) || q.z > 1 || q.x < 20 || q.x > W2 - 20 || q.y < 20 || q.y > H2 - 20) {
        el.style.display = 'none'; lead.style.display = 'none'; continue;
      }
      el.style.display = 'block';
      var pw = el.offsetWidth || 120, ph = el.offsetHeight || 20;
      var beside = isNarrow || q.y < H2 * 0.52;
      var side = q.x < W2 / 2 ? 1 : -1;
      if (side > 0 && q.x + 18 + pw > W2 - 6) side = -1;
      if (side < 0 && q.x - 18 - pw < 6) side = 1;
      var px = beside ? q.x + side * (18 + pw / 2) : q.x;
      var py = beside ? q.y - 4 : q.y - (ph / 2 + 12);
      items.push({ i: i, q: q, pw: pw, ph: ph, px: px, py: py, beside: beside, side: side, off: LABELS[i].off });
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
      if (it2.off) { it2.px += it2.off[0]; it2.py += it2.off[1]; }   /* إزاحة يدوية للوسم، الخط يبقى على الحجرة */
      el2.style.left = it2.px + 'px';
      el2.style.top = it2.py + 'px';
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
  function render() { renderer.render(scene, camera); drawLabels(); }
  function tick() { requestAnimationFrame(tick); render(); }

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
    cam.el = Math.max(-0.3, Math.min(1.2, cam.el + (e.clientY - cam.drag.y) * 0.004));
    cam.drag = { x: e.clientX, y: e.clientY };
    place();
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
    cam.dist = Math.max(3000, Math.min(26000, cam.dist * (1 + Math.sign(e.deltaY) * 0.08)));
    place();
  }, { passive: false });
  window.addEventListener('resize', function () { resize(); place(); render(); });

  /* ---------- أزرار ---------- */
  document.getElementById('bLbl').onclick = function () {
    showLabels = !showLabels;
    this.setAttribute('aria-pressed', showLabels);
    render();
  };
  var shellOn = true;
  document.getElementById('bShell').onclick = function () {
    shellOn = !shellOn;
    shell.visible = shellOn; edges.visible = shellOn;
    this.setAttribute('aria-pressed', shellOn);
    render();
  };
  function hatchZoom(v) {
    var per = (v === 'full') ? hatchPeriod() : (stage.clientWidth < 620 ? 2.8 : 1.7);
    if (stencilMesh && stencilMesh.material.map) stencilMesh.material.map.repeat.set(1 / per, 1 / per);
    if (bedrockMesh && bedrockMesh.material.map) bedrockMesh.material.map.repeat.set(1 / per, 1 / per);
  }
  function setView(v) {
    hatchZoom(v);
    vq = v; HOME = homeFor(v); narrowSel = -1; ghost();
    if (stencilMesh) stencilMesh.visible = (v === 'full');
    if (bedrockMesh) bedrockMesh.visible = (v === 'full');
    voidMeshes.forEach(function (m) { m.visible = (v === 'full'); });
    cam.az = HOME.az; cam.el = HOME.el; cam.dist = HOME.dist;
    cam.target.set(HOME.tx || 0, HOME.ty, HOME.tz);
    var bs = document.querySelectorAll('[data-view]');
    for (var i = 0; i < bs.length; i++) bs[i].setAttribute('aria-pressed', bs[i].getAttribute('data-view') === v);
    place(); render();
  }
  var vb = document.querySelectorAll('[data-view]');
  for (var vi = 0; vi < vb.length; vi++) {
    vb[vi].onclick = (function (v) { return function () { setView(v); }; })(vb[vi].getAttribute('data-view'));
    vb[vi].setAttribute('aria-pressed', vb[vi].getAttribute('data-view') === vq);
  }
  document.getElementById('bReset').onclick = function () {
    cam.az = HOME.az; cam.el = HOME.el; cam.dist = HOME.dist;
    cam.target.set(HOME.tx || 0, HOME.ty, HOME.tz);
    place(); render();
  };

  resize(); place(); render(); tick();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { render(); });
})();
