/* بر عنخ · قاعة المقارنة — أربع كتل على مقياس واحد: زوسر، المنحني، خوفو، أبو سمبل
   كل رقم على الشاشة مربوط بمصدره المطبوع، ويُفتح بالدوس عليه.
   الموديلات هندسية من المقاسات المنشورة، لا ملفات جاهزة. */
(function () {
  'use strict';

  var STAGE = document.getElementById('stage');
  var CANVAS_HOST = document.getElementById('cv');
  var SRCCARD = document.getElementById('srccard');
  var SRCTXT = document.getElementById('srctext');
  var SRCCLOSE = document.getElementById('srcclose');
  var HINT = document.getElementById('hint');
  var MOTION = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var NARROW = function () { return window.innerWidth < 620; };

  /* ---------- المقاسات: كل رقم هنا مأخوذ من صفحة مطبوعة ---------- */
  var DZ = { base: 121, ns: 109.2, hgt: 60, steps: 6, topW: 26 };
  var KH = { base: 230.35, hgt: 146.59 };
  var BENT = { base: 7459 * 0.0254, bend: 1857 * 0.0254, height: 4134 * 0.0254, upperBase: (7459 - 1301.1 - 1288.7) * 0.0254 };
  var HUMAN = 1.7;
  var GAP = 40;

  var dzX = 0;
  var bentX = DZ.base / 2 + GAP + BENT.base / 2;
  var khX = bentX + BENT.base / 2 + GAP + KH.base / 2;

  /* أبو سمبل: واجهة المعبد الكبير. المقاسات من عدنان البني كما تنقلها صفحة الموقع،
     والتماثيل والإزاحة من تقرير VBB المنشور في Monumentum XVII. */
  var AS = { w: 38, h: 33, depth: 63, col: 20, lift: 65, shift: 208 };
  var asX0 = khX + KH.base / 2 + GAP + AS.w / 2;
  var asX1 = asX0 + AS.shift;
  var humX = dzX - DZ.base / 2 - 1.6;
  var humZ = DZ.ns / 2 + 1.6;

  var SRC = {
    dzBase: 'قاعدة هرم زوسر ١٢١ × ١٠٩٫٢ م، والكتلة من ست مراحل. المصدر: تيسا ديكنسون، A Landscape and Materials-based Approach to Royal Mortuary Architecture in Early Third Millennium BC Egypt، ٢٠١٤، ص144–146، نقلًا عن لوير ١٩٣٦أ.',
    dzH: 'ارتفاع هرم زوسر ٦٠ م. المصدر: ديكنسون ٢٠١٤، ص144–146، نقلًا عن لوير ١٩٣٦أ؛ وكريم لوير، La pyramide à degrés III، القاهرة ١٩٣٩، ص39–40.',
    khBase: 'متوسط أضلاع قاعدة هرم خوفو ٩٠٦٨٫٨ بوصة = ٢٣٠٫٣٥ م. المصدر: و. م. فلندرز بيترى، The Pyramids and Temples of Gizeh، لندن ١٨٨٣، ص39.',
    khH: '١٤٦٫٥٩ م، محسوبة من القاعدة وزاوية الوجه الشمالي ٥١ درجة و٥٠ دقيقة و٤٠ ثانية، وليست قياسًا مباشرًا؛ خطوات الحساب أسفل المشهد. المصدر: بيترى ١٨٨٣، ص42.',
    bentBase: 'متوسط أضلاع قاعدة الهرم المنحني في مسح بيترى: ٧٤٥٩ بوصة، أي ١٨٩٫٤٦ م. المصدر: بيترى، موسم في مصر ١٨٨٧، ص٢٨، فقرة ٤١.',
    bentH: 'ارتفاع الهرم المنحني نحو ١٠٥ م (٤١٣٤ بوصة)، منه ٤٧٫١٧ م حتى تغيّر الميل (١٨٥٧ بوصة). هذه تقديرات حسبها بيترى من مسحه، لا قياسات ارتفاع مباشرة. المصدر: موسم في مصر ١٨٨٧، ص٣٠، فقرة ٤٣.',
    bentBend: 'تغيّر الميل على ارتفاع نحو ٤٧٫١٧ م (١٨٥٧ بوصة). ارتفاع محسوب من زاويتَي الوجهين الشمالي والشرقي والمسافتين الأفقيتين. المصدر: بيترى، موسم في مصر ١٨٨٧، ص٣٠، فقرة ٤٣.',
    asFace: 'الواجهة ٣٨ م عرضًا و٣٣ م ارتفاعًا، والمعبد يدخل في الصخر ٦٣ م. المصدر: عدنان البني، مدخل «أبو سمبل»؛ وتسمية صورة في أرشيف اليونسكو تعطي ١١٠ قدمًا ارتفاعًا و١٢٧ قدمًا عرضًا (نحو ٣٣٫٥ × ٣٨٫٧ م). الرقمان ليسا قياسًا أجرته القاعة.',
    asCol: 'التماثيل الأربعة الجالسة على الواجهة، كل واحد نحو ٢٠ م ارتفاعًا. المصدر: «The Salvage of the Abu Simbel Temples»، Monumentum XVII (ICOMOS)، ص٤.',
    asLift: 'المعبد الكبير رُفع ٦٥ م رأسيًا عند إعادة بنائه، والصغير ٦٧ م. المصدر: Monumentum XVII، ص٢٠، نقلًا عن تقرير VBB النهائي.',
    asShift: 'النقل الأفقي للمعبدين ٢٠٨ م تقريبًا إلى الشمال الغربي، والاتجاهات وبُعد المعبدين عن بعضهما بقي كما كان. المصدر: Monumentum XVII، ص٢٠.',
    asRock: 'الكتلة الصخرية تحت الموضع الجديد شكل تخطيطي فقط: الغرض إظهار أن المعبد صار على ارتفاع ٦٥ م، وليس إعادة بناء للجرف الأصلي ولا للهضبة. لا مصدر هندسي لشكلها، فلا تُقرأ كمقاس.',
    hum: '١٧٠ سم: علامة قياس بشرية موضوعة في المشهد، ولا تمثّل شخصًا بعينه، وليست قياسًا أثريًا فلا مصدر لها.'
  };

  /* ---------- الأرقام على الشاشة ---------- */
  var LABELS = [
    { id: 'khBase', mon: 'kh', txt: '٢٣٠٫٣٥ م', src: SRC.khBase, off: [0, 30], anchor: function () { return [khX, 0.6, KH.base / 2]; } },
    { id: 'khH', mon: 'kh', txt: '١٤٦٫٥٩ م', src: SRC.khH, off: [66, -6], anchor: function () { return [khX, KH.hgt, 0]; } },
    { id: 'dzBase', mon: 'dz', txt: '١٢١ × ١٠٩٫٢ م', src: SRC.dzBase, off: [0, 30], anchor: function () { return [dzX, 0.6, DZ.ns / 2]; } },
    { id: 'dzH', mon: 'dz', txt: '٦٠ م', src: SRC.dzH, off: [-58, -4], anchor: function () { return [dzX, DZ.hgt, 0]; } },
    { id: 'bentBase', mon: 'bent', txt: '١٨٩٫٤٦ م', src: SRC.bentBase, off: [0, 27], anchor: function () { return [bentX, 0.6, BENT.base / 2]; } },
    { id: 'bentH', mon: 'bent', txt: '١٠٥ م', src: SRC.bentH, off: [-24, -22], anchor: function () { return [bentX, BENT.height, 0]; } },
    { id: 'bentBend', mon: 'bent', txt: '٤٧٫١٧ م', src: SRC.bentBend, off: [6, 15], anchor: function () { return [bentX, BENT.bend, BENT.upperBase / 2]; } },
    { id: 'asFace', mon: 'as', txt: '٣٨ × ٣٣ م', src: SRC.asFace, off: [0, -30], anchor: function () { return [asX0, AS.h, AS.depth / 2]; }, minPx: 0.6 },
    { id: 'asCol', mon: 'as', txt: '٢٠ م', src: SRC.asCol, off: [-46, -6], anchor: function () { return [asX0, AS.col, AS.depth / 2 + 3]; }, minPx: 0.6 },
    { id: 'asLift', mon: 'as', txt: '٦٥ م', src: SRC.asLift, off: [34, 0], anchor: function () { return [asX1 + AS.w * 0.95 + 8, AS.lift / 2, 0]; }, minPx: 0.6 },
    { id: 'asShift', mon: 'as', txt: '٢٠٨ م', src: SRC.asShift, off: [0, 26], anchor: function () { return [(asX0 + asX1) / 2, 0.6, AS.depth / 2 + 8]; }, minPx: 0.6 },
    { id: 'asRock', mon: 'as', txt: 'تخطيطي', src: SRC.asRock, off: [0, 22], anchor: function () { return [asX1, AS.lift * 0.55, AS.depth * 0.62]; }, minPx: 0.6 },
    { id: 'hum' , mon: 'hum', txt: '١٧٠ سم', src: SRC.hum, off: [0, -20], anchor: function () { return [humX, HUMAN, humZ]; }, minPx: 8 }
  ];

  function fail(why) {
    var fb = document.getElementById('fb');
    if (fb) { fb.hidden = false; }
    var st = document.getElementById('stagewrap');
    if (st) { st.classList.add('nogl'); }
    if (why) { var e = document.getElementById('fberr'); if (e) { e.textContent = why; } }
  }

  function boot() {
    if (!window.THREE) { fail('لم تُحمّل مكتبة الرسم.'); return; }
    var THREE = window.THREE;
    var renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'low-power' });
    } catch (e) { fail(''); return; }
    if (!renderer || !renderer.getContext()) { fail(''); return; }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    CANVAS_HOST.appendChild(renderer.domElement);

    var scene = new THREE.Scene();
    scene.background = new THREE.Color(0x071321);
    scene.fog = new THREE.Fog(0x071321, 1400, 2600);

    var cam = new THREE.OrthographicCamera(-100, 100, 100, -100, 1, 6000);
    var target = new THREE.Vector3(khX / 2, 60, 0);
    var az = 0.42, el = 0.20, radius = 240;

    /* ---------- الأرض ---------- */
    var ground = new THREE.Mesh(
      new THREE.PlaneGeometry(9000, 9000),
      new THREE.MeshLambertMaterial({ color: 0x3b3122 })
    );
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(khX / 2, -0.02, 0);
    scene.add(ground);

    /* شبكة قياس كل ٥٠ م: علامة مسافة، لا ادّعاء أثري */
    var gpts = [], g = 50, x, z, lim = 800;
    for (x = -lim; x <= lim; x += g) { gpts.push(x, 0.01, -lim, x, 0.01, lim); }
    for (z = -lim; z <= lim; z += g) { gpts.push(-lim, 0.01, z, lim, 0.01, z); }
    var gg = new THREE.BufferGeometry();
    gg.setAttribute('position', new THREE.Float32BufferAttribute(gpts, 3));
    var grid = new THREE.LineSegments(gg, new THREE.LineBasicMaterial({ color: 0x1e4256, transparent: true, opacity: 0.30 }));
    grid.position.set(khX / 2, 0, 0);
    scene.add(grid);

    /* ---------- خط القاعدة: إطار بالقاعدة الموثقة، علامة لا بناء ---------- */
    function baseOutline(w, d, x, z) {
      var g2 = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(x - w / 2, 0.14, z - d / 2), new THREE.Vector3(x + w / 2, 0.14, z - d / 2),
        new THREE.Vector3(x + w / 2, 0.14, z + d / 2), new THREE.Vector3(x - w / 2, 0.14, z + d / 2),
        new THREE.Vector3(x - w / 2, 0.14, z - d / 2)
      ]);
      scene.add(new THREE.Line(g2, new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: 0.95 })));
    }

    /* ---------- الإضاءة ---------- */
    scene.add(new THREE.AmbientLight(0x9db2c6, 0.78));
    var d1 = new THREE.DirectionalLight(0xffd9a0, 0.9); d1.position.set(-320, 380, 260); scene.add(d1);
    var d2 = new THREE.DirectionalLight(0x55c4b5, 0.10); d2.position.set(420, 160, -380); scene.add(d2);

    /* ---------- زوسر: ست درجات، قاعدة ١٢١ × ١٠٩٫٢، ارتفاع ٦٠ ---------- */
    var dzMat = new THREE.MeshLambertMaterial({ color: 0xc7a878 });
    var dzMat2 = new THREE.MeshLambertMaterial({ color: 0xb99668 });
    var stepH = DZ.hgt / DZ.steps;
    for (var i = 0; i < DZ.steps; i++) {
      var w = DZ.base - (DZ.base - DZ.topW) * (i / DZ.steps);
      var d = w * (DZ.ns / DZ.base);
      var m = new THREE.Mesh(new THREE.BoxGeometry(w, stepH, d), i % 2 ? dzMat2 : dzMat);
      m.position.set(dzX, i * stepH + stepH / 2, 0);
      scene.add(m);
    }

    /* ---------- خوفو: قاعدة ٢٣٠٫٣٥، ارتفاع ١٤٦٫٥٩ ---------- */
    var khR = KH.base / Math.SQRT2;
    var khufu = new THREE.Mesh(
      new THREE.ConeGeometry(khR, KH.hgt, 4, 1),
      new THREE.MeshLambertMaterial({ color: 0xd8c9a8 })
    );
    khufu.rotation.y = Math.PI / 4;
    khufu.position.set(khX, KH.hgt / 2, 0);
    scene.add(khufu);

    /* غلاف مبسط؛ مربع عند القاعدة وعند تغيّر الميل، بارتداد يساوي متوسط الجانبين في ص٣٠. */
    var ring = new THREE.MeshLambertMaterial({ color: 0xc5a775 });
    function bentPart(bottom, top, lo, hi) {
      var part = new THREE.Mesh(new THREE.CylinderGeometry(top / Math.SQRT2, bottom / Math.SQRT2,
        hi - lo, 4, 1, true), ring);
      part.rotation.y = Math.PI / 4;
      part.position.set(bentX, (hi + lo) / 2, 0);
      scene.add(part);
    }
    bentPart(BENT.base, BENT.upperBase, 0, BENT.bend);
    bentPart(BENT.upperBase, 0, BENT.bend, BENT.height);

    /* ---------- أبو سمبل: الواجهة في موضعها الأصلي، ومثلها مرفوعة ٦٥ م ومزاحة ٢٠٨ م ---------- */
    var asMat = new THREE.MeshLambertMaterial({ color: 0xcfae7c });
    var asMat2 = new THREE.MeshLambertMaterial({ color: 0xb08a56 });
    function templeBlock(cx, baseY) {
      var m = new THREE.Mesh(new THREE.BoxGeometry(AS.w, AS.h, AS.depth), asMat);
      m.position.set(cx, baseY + AS.h / 2, 0);
      scene.add(m);
      var colW = AS.w * 0.13, gap = (AS.w - colW * 4) / 5, k;
      for (k = 0; k < 4; k++) {
        var bx = cx - AS.w / 2 + gap * (k + 1) + colW * (k + 0.5);
        var c = new THREE.Mesh(new THREE.BoxGeometry(colW, AS.col, colW * 0.8), asMat2);
        c.position.set(bx, baseY + AS.col / 2, AS.depth / 2 + colW * 0.4);
        scene.add(c);
      }
    }
    templeBlock(asX0, 0);
    templeBlock(asX1, AS.lift);

    /* الكتلة الصخرية تحت الموضع الجديد: تخطيطية، بحدود مرسومة لا بكسوة */
    var rockGeo = new THREE.BoxGeometry(AS.w * 1.9, AS.lift, AS.depth * 1.25);
    var rock = new THREE.Mesh(rockGeo, new THREE.MeshLambertMaterial({ color: 0x6b5a3f, transparent: true, opacity: 0.5 }));
    rock.position.set(asX1, AS.lift / 2, 0);
    scene.add(rock);
    var rockEdges = new THREE.LineSegments(new THREE.EdgesGeometry(rockGeo),
      new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: 0.5 }));
    rockEdges.position.copy(rock.position);
    scene.add(rockEdges);

    /* سهمان: الرأسي ٦٥ م، والأفقي ٢٠٨ م. يظهران في إطار أبو سمبل وحده،
       وفي الإطار الشامل خط طويل بلا لافتة يُقرأ خطأ. */
    var asGuides = [];
    var guideMat = new THREE.LineBasicMaterial({ color: 0x55c4b5, transparent: true, opacity: 0.9 });
    var tipMat = new THREE.MeshBasicMaterial({ color: 0x55c4b5 });
    function guideLine(pts, tipAt, tipDir) {
      var g3 = new THREE.BufferGeometry().setFromPoints(pts);
      var ln = new THREE.Line(g3, guideMat);
      scene.add(ln); asGuides.push(ln);
      var a = pts[0], b = pts[pts.length - 1];
      [a, b].forEach(function (p2) {
        var dot = new THREE.Mesh(new THREE.SphereGeometry(1.6, 10, 8), tipMat);
        dot.position.copy(p2);
        scene.add(dot); asGuides.push(dot);
      });
      if (tipAt) {
        var cone = new THREE.Mesh(new THREE.ConeGeometry(3, 8, 12), tipMat);
        cone.position.copy(tipAt);
        if (tipDir === 'x') cone.rotation.z = -Math.PI / 2;
        scene.add(cone); asGuides.push(cone);
      }
    }
    var gz = AS.depth / 2 + 8;
    guideLine([new THREE.Vector3(asX0, 0.6, gz), new THREE.Vector3(asX1 - 3, 0.6, gz)], new THREE.Vector3(asX1, 0.6, gz), 'x');
    guideLine([new THREE.Vector3(asX1 + AS.w * 0.95 + 8, 0.4, 0), new THREE.Vector3(asX1 + AS.w * 0.95 + 8, AS.lift - 3, 0)], new THREE.Vector3(asX1 + AS.w * 0.95 + 8, AS.lift, 0), 'y');
    guideLine([new THREE.Vector3(asX0, 0.4, gz), new THREE.Vector3(asX0, AS.h, gz)]);

    function contactShadow(w, d, x, z) {
      var c = document.createElement('canvas');
      c.width = c.height = 128;
      var g2 = c.getContext('2d');
      var rg = g2.createRadialGradient(64, 64, 6, 64, 64, 64);
      rg.addColorStop(0, 'rgba(0,0,0,.55)');
      rg.addColorStop(.65, 'rgba(0,0,0,.28)');
      rg.addColorStop(1, 'rgba(0,0,0,0)');
      g2.fillStyle = rg; g2.fillRect(0, 0, 128, 128);
      var t = new THREE.CanvasTexture(c);
      t.colorSpace = THREE.SRGBColorSpace;
      var m = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.35, d * 1.35),
        new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false }));
      m.rotation.x = -Math.PI / 2;
      m.position.set(x, 0.02, z);
      scene.add(m);
    }
    contactShadow(DZ.base, DZ.ns, dzX, 0);
    contactShadow(KH.base, KH.base, khX, 0);
    contactShadow(BENT.base, BENT.base, bentX, 0);
    baseOutline(BENT.base, BENT.base, bentX, 0);
    baseOutline(DZ.base, DZ.ns, dzX, 0);
    baseOutline(KH.base, KH.base, khX, 0);
    contactShadow(AS.w, AS.depth, asX0, 0);
    baseOutline(AS.w, AS.depth, asX0, 0);

    /* ---------- علامة المقياس البشري: ١٧٠ سم ---------- */
    function humanTexture() {
      var c = document.createElement('canvas');
      c.width = 60; c.height = 200;
      var x = c.getContext('2d');
      x.clearRect(0, 0, 60, 200);
      x.fillStyle = '#55c4b5';
      x.beginPath(); x.arc(30, 18, 12, 0, Math.PI * 2); x.fill();
      x.beginPath();
      x.moveTo(19, 34); x.lineTo(41, 34); x.lineTo(45, 96); x.lineTo(36, 96);
      x.lineTo(36, 118); x.lineTo(24, 118); x.lineTo(24, 96); x.lineTo(15, 96);
      x.closePath(); x.fill();
      x.fillRect(20, 116, 7, 80); x.fillRect(33, 116, 7, 80);
      var t = new THREE.CanvasTexture(c);
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 2;
      return t;
    }
    var hum = new THREE.Mesh(
      new THREE.PlaneGeometry(0.51, HUMAN),
      new THREE.MeshBasicMaterial({ map: humanTexture(), transparent: true, depthWrite: false, side: THREE.DoubleSide })
    );
    hum.position.set(humX, HUMAN / 2, humZ);
    hum.renderOrder = 4;
    scene.add(hum);

    /* ---------- الكاميرا: إطار كروي، لا يتغير بالدوران ---------- */
    function orient() {
      var ce = Math.cos(el);
      cam.position.set(
        target.x + radius * ce * Math.sin(az),
        target.y + radius * Math.sin(el),
        target.z + radius * ce * Math.cos(az)
      );
      cam.lookAt(target);
      cam.updateMatrixWorld(true);
      if (hum) hum.quaternion.copy(cam.quaternion);
    }

    function fitBox(min, max, pad) {
      target.set((min[0] + max[0]) / 2, (min[1] + max[1]) / 2, (min[2] + max[2]) / 2);
      radius = Math.max(160, (max[0] - min[0] + max[2] - min[2]) * 0.9);
      orient();
      var inv = new THREE.Matrix4().copy(cam.matrixWorld).invert();
      var xs = [min[0], max[0]], ys = [min[1], max[1]], zs = [min[2], max[2]];
      var xmin = 1e9, xmax = -1e9, ymin = 1e9, ymax = -1e9, v = new THREE.Vector3();
      for (var a = 0; a < 2; a++) for (var b = 0; b < 2; b++) for (var c = 0; c < 2; c++) {
        v.set(xs[a], ys[b], zs[c]).applyMatrix4(inv);
        if (v.x < xmin) xmin = v.x; if (v.x > xmax) xmax = v.x;
        if (v.y < ymin) ymin = v.y; if (v.y > ymax) ymax = v.y;
      }
      var W = STAGE.clientWidth || 1, H = STAGE.clientHeight || 1, asp = W / H;
      var w = (xmax - xmin) * (pad || 1.08), h = (ymax - ymin) * (pad || 1.08);
      if (w / h < asp) { w = h * asp; } else { h = w / asp; }
      var cx = (xmin + xmax) / 2, cy = (ymin + ymax) / 2;
      cam.left = cx - w / 2; cam.right = cx + w / 2;
      cam.top = cy + h / 2; cam.bottom = cy - h / 2;
      cam.near = 1; cam.far = radius * 4 + 2000;
      cam.updateProjectionMatrix();
    }

    var BOX = {
      both: [[dzX - DZ.base / 2, 0, -KH.base / 2], [asX1 + AS.w / 2, KH.hgt, KH.base / 2]],
      djoser: [[dzX - DZ.base / 2, 0, -DZ.ns / 2], [dzX + DZ.base / 2, DZ.hgt, DZ.ns / 2]],
      bent: [[bentX - BENT.base / 2, 0, -BENT.base / 2], [bentX + BENT.base / 2, BENT.height, BENT.base / 2]],
      khufu: [[khX - KH.base / 2, 0, -KH.base / 2], [khX + KH.base / 2, KH.hgt, KH.base / 2]],
      abu: [[asX0 - AS.w, 0, -AS.depth * 0.8], [asX1 + AS.w, AS.lift + AS.h, AS.depth * 0.8]],
      human: [[humX - 9, 0, humZ - 9], [humX + 9, 15, humZ + 9]]
    };
    var VIEW = {
      both: { az: 0.42, el: 0.26, pad: 1.02 },
      djoser: { az: 0.42, el: 0.17, pad: 1.10 },
      bent: { az: 0.42, el: 0.17, pad: 1.10 },
      khufu: { az: 0.42, el: 0.17, pad: 1.10 },
      abu: { az: 0.42, el: 0.16, pad: 1.06 },
      human: { az: 0.62, el: 0.10, pad: 1.12 }
    };

    function preset(name) {
      var v = VIEW[name] || VIEW.both, b = BOX[name] || BOX.both;
      az = v.az; el = v.el;
      focus = (name === 'djoser') ? 'dz' : (name === 'khufu') ? 'kh' : (name === 'bent') ? 'bent' : (name === 'abu') ? 'as' : (name === 'human') ? 'hum' : 'both';
      curId = name === 'both' ? 'khBase' : null;
      for (var gi = 0; gi < asGuides.length; gi++) asGuides[gi].visible = (focus === 'as');
      SRCCARD.hidden = true;
      fitBox(b[0], b[1], v.pad);
      var bs = document.querySelectorAll('.bar button[data-p]');
      for (var i = 0; i < bs.length; i++) bs[i].setAttribute('aria-pressed', bs[i].getAttribute('data-p') === name ? 'true' : 'false');
      draw();
    }

    /* ---------- اللافتات ---------- */
    var els = [];
    var host = document.getElementById('labels');
    LABELS.forEach(function (L) {
      var b = document.createElement('button');
      b.className = 'lbl' + (L.id === 'hum' ? ' hum' : '');
      b.type = 'button';
      b.textContent = L.txt;
      b.setAttribute('aria-label', L.txt + ' — اعرض المصدر');
      b.addEventListener('click', function (ev) { ev.stopPropagation(); showSrc(L); });
      host.appendChild(b);
      var lead = document.createElement('i');
      lead.className = 'lead';
      host.appendChild(lead);
      var dot = document.createElement('b');
      dot.className = 'dot';
      host.appendChild(dot);
      els.push({ L: L, el: b, lead: lead, dot: dot });
    });

    var active = null;
    function showSrc(L) {
      SRCTXT.textContent = L.src;
      SRCCARD.hidden = false;
      SRCCARD.setAttribute('data-for', L.id);
    }
    if (SRCCLOSE) SRCCLOSE.addEventListener('click', function () { SRCCARD.hidden = true; });

    /* اختيار لافتة واحدة على الشاشة الضيقة */
    var curId = 'khBase';
    var focus = 'both';
    var eligible = [];

    function place() {
      var W = STAGE.clientWidth, H = STAGE.clientHeight;
      var narrow = NARROW();
      var st = [], i, o, L, a, v, sx, sy;

      for (i = 0; i < els.length; i++) {
        o = els[i]; L = o.L; a = L.anchor();
        v = new THREE.Vector3(a[0], a[1], a[2]).project(cam);
        sx = (v.x * 0.5 + 0.5) * W; sy = (-v.y * 0.5 + 0.5) * H;
        var behind = v.z > 1 || v.z < -1;
        var okSize = true;
        if (L.minPx) {
          var p2 = new THREE.Vector3(a[0], a[1] + (L.id === 'hum' ? HUMAN : 1), a[2]).project(cam);
          var px = Math.abs((-p2.y * 0.5 + 0.5) * H - sy);
          okSize = px >= L.minPx;
        }
        var inFrame = sx > -2 && sx < W + 2 && sy > -2 && sy < H + 2;
        /* لافتات أبو سمبل تظهر في إطاره وحده: في الإطار الشامل الكتلتان صغيرتان واللافتات تتزاحم */
        var inFocus = (focus === 'both') ? (L.mon !== 'as') : (L.mon === focus);
        st.push({ o: o, L: L, sx: sx, sy: sy, ok: !behind && okSize && inFrame && inFocus });
      }

      eligible = st.filter(function (entry) { return entry.ok; }).map(function (entry) { return entry.L.id; });
      if (narrow) {
        var vis = eligible;
        if (vis.indexOf(curId) < 0) curId = vis.length ? vis[0] : null;
      }

      var shown = 0;
      for (i = 0; i < st.length; i++) {
        o = st[i].o; L = st[i].L; sx = st[i].sx; sy = st[i].sy;
        var show = st[i].ok;
        if (narrow && show) show = (L.id === curId);
        o.el.style.display = show ? 'block' : 'none';
        o.lead.style.display = show ? 'block' : 'none';
        o.dot.style.display = show ? 'block' : 'none';
        if (!show) continue;
        shown++;
        var lx = sx + L.off[0], ly = sy + L.off[1];
        lx = Math.min(Math.max(lx, o.el.offsetWidth / 2 + 4), W - o.el.offsetWidth / 2 - 4);
        ly = Math.min(Math.max(ly, 18), H - 18);
        o.el.style.left = lx + 'px';
        o.el.style.top = ly + 'px';
        o.dot.style.left = sx + 'px';
        o.dot.style.top = sy + 'px';
        var dx = lx - sx, dy = ly - sy, len = Math.sqrt(dx * dx + dy * dy);
        o.lead.style.left = sx + 'px';
        o.lead.style.top = sy + 'px';
        o.lead.style.width = Math.max(0, len - 14) + 'px';
        o.lead.style.transform = 'rotate(' + Math.atan2(dy, dx) + 'rad)';
      }
      if (HINT) {
        HINT.textContent = narrow
          ? (shown ? 'اضغط على الرقم ليعرض مصدره، واضغط على الرسمة لعرض بقية الأرقام' : 'اضغط على الرسمة لعرض الأرقام')
          : '';
      }
    }

    function draw() { renderer.render(scene, cam); place(); }

    function resize() {
      var W = STAGE.clientWidth || 1, H = STAGE.clientHeight || 1;
      renderer.setSize(W, H, false);
      var n = document.querySelector('.bar button[aria-pressed="true"]');
      var name = n ? n.getAttribute('data-p') : 'both';
      var b = BOX[name] || BOX.both, v = VIEW[name] || VIEW.both;
      fitBox(b[0], b[1], v.pad);
      draw();
    }

    /* ---------- التفاعل: سحب مباشر، بلا تنعيم ---------- */
    var drag = null;
    var cv = renderer.domElement;
    cv.addEventListener('pointerdown', function (e) {
      drag = { x: e.clientX, y: e.clientY, az: az, el: el, moved: 0 };
      cv.classList.add('drag');
      cv.setPointerCapture(e.pointerId);
    });
    cv.addEventListener('pointermove', function (e) {
      if (!drag) return;
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      drag.moved = Math.max(drag.moved, Math.abs(dx) + Math.abs(dy));
      az = drag.az - dx * 0.006;
      el = Math.min(0.95, Math.max(0.02, drag.el + dy * 0.004));
      orient(); draw();
    });
    function endDrag(e) {
      if (!drag) return;
      var moved = drag.moved;
      drag = null;
      cv.classList.remove('drag');
      if (e.type === 'pointerup' && moved < 6) tapStage();
    }
    cv.addEventListener('pointerup', endDrag);
    cv.addEventListener('pointercancel', endDrag);

    function tapStage() {
      if (!NARROW()) return;
      var vis = eligible;
      if (!vis.length) return;
      var at = vis.indexOf(curId);
      curId = vis[(at + 1) % vis.length];
      draw();
    }

    var wheelT = 0;
    cv.addEventListener('wheel', function (e) {
      e.preventDefault();
      var now = Date.now();
      if (now - wheelT < 60) return;
      wheelT = now;
      var f = e.deltaY > 0 ? 1.08 : 0.926;
      cam.left *= f; cam.right *= f; cam.top *= f; cam.bottom *= f;
      cam.updateProjectionMatrix();
      draw();
    }, { passive: false });

    var bar = document.querySelector('.bar');
    if (bar) bar.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-p]');
      if (b) preset(b.getAttribute('data-p'));
    });

    window.addEventListener('resize', resize);
    if (window.ResizeObserver) new ResizeObserver(function () { resize(); }).observe(STAGE);

    preset('both');
    /* لا رسم في الخلفية: المشهد يُرسم عند التغيير فقط */
    if (!MOTION) { /* الحركة معطّلة أصلًا: لا انتقالات ولا دوران تلقائي */ }
  }

  window.__museumBoot = boot;
  window.__museumNoWebGL = fail;
  window.__museumLabels = LABELS;
})();
