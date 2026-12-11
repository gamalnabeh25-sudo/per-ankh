/* Per Ankh · 3D dimension — worked sample
   Djoser's Step Pyramid, Saqqara: six documented building stages.
   Geometry uses the plan dimensions and heights the sources give; anything the
   sources do not fix (step distribution, stone texture, height of abandoned
   designs) is labelled schematic in the panel.
   Source: Dickinson 2014 (UCL PhD), pp.144-146, citing Lauer 1936a.
   Height dispute: Hawass, 100 حقيقة مثيرة, p.59. */
(function () {
  'use strict';

  var CUBIT = 0.523748;                    // Giza royal cubit, comparative conversion
  function cu(n) { return n * CUBIT; }

  /* keep "121 × 109.2" in that order inside RTL text */
  function bidi(str) {
    return String(str).replace(/(\d[\d.,]*\s*×\s*\d[\d.,]*)/g, '<span dir="ltr">$1</span>');
  }

  var PAL = { gold: 0xd8b56b, gold2: 0xf0d79d, teal: 0x55c4b5, papyrus: 0xe8d8b5 };

  function srgb(tex) {
    if ('colorSpace' in tex && THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace;
    else if ('encoding' in tex) tex.encoding = THREE.sRGBEncoding;
    return tex;
  }

  /* ---------------------------------------------------------------- *
   *  Documented stages
   * ---------------------------------------------------------------- */
  var STAGES = [
    {
      code: 'M1', name: 'المصطبة الأولى', form: 'مصطبة مربعة',
      badge: 'موثّق', badgeCls: '', height: 8, heightLabel: '8 م',
      dims: [
        ['المسقط', '63 × 63 م'],
        ['الارتفاع', '8 م'],
        ['الحجر', 'جيري رمادي · مداميك 0.30 م'],
        ['التكسية', '2.6 م سمكًا'],
        ['البئر', '28 × 7 م في وسط المصطبة']
      ],
      note: 'بدأ البناء مصطبة مربعة حول بئر مركزي، ومادتها 23,500 م³. فوق الحجرة الأولى سقف من بلاطات جيرية نُقشت عليها نجوم خماسية من الوجهين.',
      ref: 'دِكنسون 2014، ص145 — نقلاً عن لور 1936أ: 12–13',
      plan: { w: 63, d: 63 },
      solids: [{ w: 63, d: 63, h: 8, steps: 1, stone: 'grey', tile: 2.4 }],
      ghosts: []
    },
    {
      code: 'M2', name: 'التكسية المزدوجة', form: 'مربع محفوظ · تكسية ثانية',
      badge: 'موثّق', badgeCls: '', height: 8, heightLabel: '7.35 م + 0.65 م',
      dims: [
        ['المسقط', 'مربع 63 × 63 م محفوظ'],
        ['التكسية المضافة', '8.5 م سمكًا'],
        ['القمة', 'أخفض من M1 بـ 0.65 م'],
        ['الحجر', 'جيري جيد · 0.28 × 0.30 م']
      ],
      note: 'تكسية ثانية حول المصطبة الأولى، بحجر جيري جيد على مدماك تأسيس. قمتها أخفض من قمة M1 بـ 0.65 م فتُنتج درجة زخرفية عند الحافة. اتساع القمة الظاهرة في النموذج تخطيطي.',
      ref: 'دِكنسون 2014، ص145 — نقلاً عن لور 1936أ: 14',
      plan: { w: 63, d: 63 },
      solids: [
        { w: 63, d: 63, h: 7.35, steps: 1, stone: 'grey', tile: 2.4 },
        { w: 50, d: 50, h: 8, steps: 1, stone: 'grey', tile: 2.4 }
      ],
      ghosts: []
    },
    {
      code: 'M3', name: 'الامتداد الشرقي', form: 'مستطيل بمحور شرق–غرب',
      badge: 'شكل تخطيطي', badgeCls: 'plan', height: 8, heightLabel: '8 م (تخطيطي)',
      dims: [
        ['المسقط', 'لا يذكر المصدر رقمًا'],
        ['التغيير', 'المربع يصير مستطيلًا'],
        ['الحجر', 'جيري أصفر · طبقات تراكمية'],
        ['التكسية', 'ناقصة · الواجهة الشمالية غير مشذبة']
      ],
      note: 'المرحلة المنسوبة إلى زوسر يقينًا: تمديد M2 شرقًا فيتحول المربع إلى مستطيل بمحور شرق–غرب بدل المحور الشمالي–الجنوبي التقليدي. المسقط في النموذج تخطيطي لأن المصدر لا يذكر رقماً.',
      ref: 'دِكنسون 2014، ص145 — نقلاً عن لور 1962أ: 70–72',
      plan: { w: 79, d: 63, schematic: true },
      solids: [{ w: 79, d: 63, h: 8, steps: 1, stone: 'yellow', tile: 2.4, cx: 8 }],
      ghosts: []
    },
    {
      code: 'P1', name: 'أربع درجات', form: 'تصميم هُجر مبكرًا',
      badge: 'تصميم مهجور', badgeCls: 'flag', height: 2.5, heightLabel: 'المنفَّذ 2.5 م',
      dims: [
        ['المسقط', '163 × 147 ذراعًا'],
        ['بالأمتار (مقارن)', '85.4 × 77.0 م'],
        ['التصميم', 'أربع درجات'],
        ['المنفَّذ', '8 مداميك = 2.5 م على الواجهة الشمالية']
      ],
      note: 'التصميم الرابع يحوّل المصطبة إلى هرم مستطيل القاعدة بأربع درجات، ثم تُرك البناء سريعًا بعد ثمانية مداميك على الواجهة الشمالية. الكتلة الصلبة هي المنفَّذ، والخط الذهبي هو التصميم المهجور وارتفاعه تخطيطي.',
      ref: 'دِكنسون 2014، ص146 — نقلاً عن لور 1936أ: 21–22',
      plan: { w: cu(163), d: cu(147), ghost: true },
      solids: [{ w: cu(163), d: cu(147), h: 2.5, steps: 1, stone: 'yellow', tile: 4.0 }],
      ghosts: [{ w: cu(163), d: cu(147), h: 34, steps: 4 }]
    },
    {
      code: 'P′', name: 'التوسعة الشمالية', form: 'ست درجات مخططة · أربع منفَّذة',
      badge: 'شكل تخطيطي', badgeCls: 'plan', height: 44, heightLabel: '44 م (تخطيطي)',
      dims: [
        ['المسقط', '200 × 225 ذراعًا'],
        ['بالأمتار (مقارن)', '104.8 × 117.8 م'],
        ['المقصود', 'ست درجات · طبقتان تراكميتان 10–11 ذراعًا'],
        ['المنفَّذ', 'أربع درجات']
      ],
      note: 'توسعة شمالية تغطي المعبد. قُصد ست درجات، وهُجر التصميم بعد أربع. ترتيب المحورين في النموذج تخطيطي: المصدر يذكر المقياسين لا اتجاههما.',
      ref: 'دِكنسون 2014، ص146 — نقلاً عن لور 1936أ: 21',
      plan: { w: cu(200), d: cu(225), ghost: true },
      solids: [{ w: cu(200), d: cu(225), h: 44, steps: 4, stone: 'yellow', tile: 4.0 }],
      ghosts: [{ w: cu(200), d: cu(225), h: 64, steps: 6 }]
    },
    {
      code: 'P2', name: 'الشكل النهائي', form: 'ست درجات · 121 × 109.2 م',
      badge: 'موثّق · الارتفاع محل خلاف', badgeCls: 'flag', height: 60, heightLabel: 'نحو 60 م',
      dims: [
        ['المسقط', '121 × 109.2 م'],
        ['الارتفاع', 'نحو 60 م'],
        ['الدرجات', 'ست'],
        ['التكسية', 'نصف درجة (5 أذرع) · بلاطات 0.48–0.52 م'],
        ['الحجم', 'نحو 330,400 م³']
      ],
      note: 'أُضيفت درجتان على الواجهة الشمالية بتكسية نصف درجة، فبلغ الهرم غلافه الأخير. لور وصالح ونور الدين يذكرون نحو 60 م، وحواس يذكر نحو 43 م (ص59). زر «43 م» يرسم غلاف حواس بخط ذهبي.',
      ref: 'دِكنسون 2014، ص146 — نقلاً عن لور 1936أ: 23–24 · الحجم: جدول 8.1',
      plan: { w: 121, d: 109.2 },
      solids: [{ w: 121, d: 109.2, h: 60, steps: 6, stone: 'yellow', tile: 4.0 }],
      ghosts: [],
      dispute: 43
    }
  ];

  /* ---------------------------------------------------------------- *
   *  Renderer
   * ---------------------------------------------------------------- */
  var canvas = document.getElementById('gl');
  var host = document.getElementById('stage');
  var overlay = document.getElementById('overlay');
  var isMobile = matchMedia('(max-width: 900px)').matches;

  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isMobile ? 1.6 : 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  // runs on the three.js build the site already ships (r132) and on newer ones
  if ('outputColorSpace' in renderer) renderer.outputColorSpace = THREE.SRGBColorSpace;
  else if ('outputEncoding' in renderer) renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.14;

  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(34, 1, 0.5, 4000);

  scene.add(new THREE.HemisphereLight(0x2f6285, 0x0a1520, 0.65));

  var key = new THREE.DirectionalLight(0xfff0d4, 3.1);
  key.position.set(155, 215, 125);
  key.castShadow = true;
  var sm = isMobile ? 1024 : 2048;
  key.shadow.mapSize.set(sm, sm);
  key.shadow.camera.left = -150; key.shadow.camera.right = 150;
  key.shadow.camera.top = 190; key.shadow.camera.bottom = -80;
  key.shadow.camera.near = 20; key.shadow.camera.far = 700;
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.8;
  scene.add(key, key.target);

  var rim = new THREE.DirectionalLight(0x4fbfb0, 0.75);
  rim.position.set(-165, 130, -150);
  scene.add(rim);

  var fill = new THREE.DirectionalLight(0xbcd8ea, 0.85);
  fill.position.set(-150, 70, 170);
  scene.add(fill);

  /* ---------------------------------------------------------------- *
   *  Generated textures (no image weight)
   * ---------------------------------------------------------------- */
  function stoneTexture() {
    var S = 512, c = document.createElement('canvas');
    c.width = c.height = S;
    var g = c.getContext('2d');
    g.fillStyle = '#dad4c7';
    g.fillRect(0, 0, S, S);
    var img = g.getImageData(0, 0, S, S), d = img.data;
    for (var i = 0; i < d.length; i += 4) {
      var n = (Math.random() - 0.5) * 40;
      d[i] += n; d[i + 1] += n; d[i + 2] += n * 0.92;
    }
    g.putImageData(img, 0, 0);
    var rows = 8, rh = S / rows;
    for (var r = 0; r < rows; r++) {
      var y = r * rh;
      g.fillStyle = 'rgba(' + (r % 2 ? '255,250,236' : '120,112,96') + ',' + (0.10 + Math.random() * 0.06) + ')';
      g.fillRect(0, y, S, rh);
      g.fillStyle = 'rgba(58,52,40,.65)';
      g.fillRect(0, y, S, 3);
      var off = (r % 2) ? S / 8 : 0, bw = S / 4;
      for (var x = off; x < S + S / 4; x += bw) g.fillRect(x, y, 1.5, rh);
      for (var x2 = off - bw; x2 < S + bw; x2 += bw) {
        g.fillStyle = 'rgba(255,252,240,' + (0.03 + Math.random() * 0.09) + ')';
        g.fillRect(x2 + 2, y + 2, bw - 4, rh - 3);
      }
    }
    var t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    return srgb(t);
  }
  var tex = stoneTexture();

  var MATS = {
    grey: new THREE.MeshStandardMaterial({ map: tex, color: 0x9a9c94, roughness: 0.93, metalness: 0 }),
    yellow: new THREE.MeshStandardMaterial({ map: tex, color: 0xd3c4a1, roughness: 0.88, metalness: 0 })
  };

  /* alphaMap reads the green channel, so this one is painted as opaque grey */
  function groundTexture() {
    var S = 512, c = document.createElement('canvas');
    c.width = c.height = S;
    var g = c.getContext('2d');
    g.fillStyle = '#000'; g.fillRect(0, 0, S, S);
    var grd = g.createRadialGradient(S / 2, S / 2, S * 0.05, S / 2, S / 2, S * 0.5);
    grd.addColorStop(0, '#fff');
    grd.addColorStop(0.42, '#e8e8e8');
    grd.addColorStop(0.78, '#555');
    grd.addColorStop(1, '#000');
    g.fillStyle = grd; g.fillRect(0, 0, S, S);
    var t = new THREE.CanvasTexture(c);
    return t;
  }

  /* ---------------------------------------------------------------- *
   *  Geometry helpers
   * ---------------------------------------------------------------- */
  /* a frustum block: the casing batter is applied as a small inward slope per
     face (the source names the batter, not its angle, so the angle is schematic) */
  function frustumGeo(wB, dB, wT, dT, h, cx, cy, cz, tile) {
    var pos = [], nor = [], uv = [];
    function quad(p0, p1, p2, p3, u, v) {
      var e1 = [p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]];
      var e2 = [p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2]];
      var n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
      var L = Math.hypot(n[0], n[1], n[2]) || 1;
      n = [n[0] / L, n[1] / L, n[2] / L];
      var pts = [p0, p1, p2, p0, p2, p3];
      var uvs = [[0, 0], [u, 0], [u, v], [0, 0], [u, v], [0, v]];
      for (var i = 0; i < 6; i++) {
        pos.push(pts[i][0], pts[i][1], pts[i][2]);
        nor.push(n[0], n[1], n[2]);
        uv.push(uvs[i][0], uvs[i][1]);
      }
    }
    var x0b = cx - wB / 2, x1b = cx + wB / 2, z0b = cz - dB / 2, z1b = cz + dB / 2;
    var x0t = cx - wT / 2, x1t = cx + wT / 2, z0t = cz - dT / 2, z1t = cz + dT / 2;
    var y0 = cy - h / 2, y1 = cy + h / 2, vh = h / tile;
    quad([x1b, y0, z1b], [x1b, y0, z0b], [x1t, y1, z0t], [x1t, y1, z1t], dB / tile, vh);
    quad([x0b, y0, z0b], [x0b, y0, z1b], [x0t, y1, z1t], [x0t, y1, z0t], dB / tile, vh);
    quad([x0b, y0, z1b], [x1b, y0, z1b], [x1t, y1, z1t], [x0t, y1, z1t], wB / tile, vh);
    quad([x1b, y0, z0b], [x0b, y0, z0b], [x0t, y1, z0t], [x1t, y1, z0t], wB / tile, vh);
    quad([x0t, y1, z1t], [x1t, y1, z1t], [x1t, y1, z0t], [x0t, y1, z0t], wT / tile, dT / tile);
    quad([x0b, y0, z0b], [x1b, y0, z0b], [x1b, y0, z1b], [x0b, y0, z1b], wB / tile, dB / tile);
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    return g;
  }

  function merge(geos) {
    var pos = [], nor = [], uv = [];
    geos.forEach(function (g) {
      pos = pos.concat(Array.prototype.slice.call(g.attributes.position.array));
      nor = nor.concat(Array.prototype.slice.call(g.attributes.normal.array));
      uv = uv.concat(Array.prototype.slice.call(g.attributes.uv.array));
      g.dispose();
    });
    var out = new THREE.BufferGeometry();
    out.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    out.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
    out.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    out.computeBoundingSphere();
    return out;
  }

  function steppedGeo(o) {
    var steps = Math.max(1, o.steps | 0), topRatio = o.topRatio || 0.34, batter = o.batter || 0.965;
    var geos = [], sh = o.h / steps, cx = o.cx || 0, cz = o.cz || 0;
    for (var i = 0; i < steps; i++) {
      var t = steps === 1 ? 0 : i / (steps - 1);
      var k = 1 - (1 - topRatio) * t;
      geos.push(frustumGeo(o.w * k, o.d * k, o.w * k * batter, o.d * k * batter,
        sh, cx, i * sh + sh / 2, cz, o.tile || 4));
    }
    return merge(geos);
  }

  /* ---------------------------------------------------------------- *
   *  Build stages
   * ---------------------------------------------------------------- */
  var root = new THREE.Group();
  scene.add(root);

  var stageGroups = STAGES.map(function (st) {
    var g = new THREE.Group();
    (st.solids || []).forEach(function (s) {
      var mesh = new THREE.Mesh(steppedGeo(s), MATS[s.stone] || MATS.yellow);
      mesh.castShadow = true; mesh.receiveShadow = true;
      g.add(mesh);
    });
    (st.ghosts || []).forEach(function (s) {
      var geo = steppedGeo(s);
      var line = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 20),
        new THREE.LineBasicMaterial({ color: PAL.gold2, transparent: true, opacity: 0.62 }));
      geo.dispose();
      g.add(line);
    });
    g.visible = false;
    root.add(g);
    return g;
  });

  /* faint envelope of the finished monument, kept as context */
  var finalGhost = (function () {
    var geo = steppedGeo({ w: 121, d: 109.2, h: 60, steps: 6, tile: 4 });
    var l = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 20),
      new THREE.LineBasicMaterial({ color: 0x3f7f93, transparent: true, opacity: 0.28 }));
    geo.dispose();
    l.visible = false;
    root.add(l);
    return l;
  })();

  /* ground */
  var gTex = groundTexture();
  var ground = new THREE.Mesh(new THREE.CircleGeometry(430, 72),
    new THREE.MeshStandardMaterial({ color: 0x14324a, roughness: 1, metalness: 0, alphaMap: gTex, transparent: true }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.03;
  ground.receiveShadow = true;
  scene.add(ground);

  var ring = new THREE.Mesh(new THREE.RingGeometry(99, 99.7, 120),
    new THREE.MeshBasicMaterial({ color: PAL.gold, transparent: true, opacity: 0.20 }));
  ring.rotation.x = -Math.PI / 2; ring.position.y = 0.06;
  scene.add(ring);

  /* warm pool of light and contact shadow on the floor */
  function radialTex(inner, outer, stops) {
    var S = 256, c = document.createElement('canvas');
    c.width = c.height = S;
    var g = c.getContext('2d');
    var grd = g.createRadialGradient(S / 2, S / 2, S * inner, S / 2, S / 2, S * outer);
    stops.forEach(function (st) { grd.addColorStop(st[0], st[1]); });
    g.fillStyle = grd; g.fillRect(0, 0, S, S);
    return srgb(new THREE.CanvasTexture(c));
  }
  var pool = new THREE.Mesh(new THREE.PlaneGeometry(420, 420), new THREE.MeshBasicMaterial({
    map: radialTex(0.02, 0.5, [[0, 'rgba(244,221,165,.55)'], [0.30, 'rgba(216,181,107,.22)'], [0.48, 'rgba(216,181,107,0)']]),
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending
  }));
  pool.rotation.x = -Math.PI / 2; pool.position.y = 0.02;
  scene.add(pool);

  var contact = new THREE.Mesh(new THREE.PlaneGeometry(210, 190), new THREE.MeshBasicMaterial({
    map: radialTex(0.02, 0.5, [[0, 'rgba(0,0,0,.85)'], [0.55, 'rgba(0,0,0,.35)'], [1, 'rgba(0,0,0,0)']]),
    transparent: true, depthWrite: false
  }));
  contact.rotation.x = -Math.PI / 2; contact.position.y = 0.04;
  scene.add(contact);

  /* dust */
  var dustN = isMobile ? 130 : 240;
  var dustPos = new Float32Array(dustN * 3);
  for (var i = 0; i < dustN; i++) {
    dustPos[i * 3] = (Math.random() - 0.5) * 340;
    dustPos[i * 3 + 1] = Math.random() * 160;
    dustPos[i * 3 + 2] = (Math.random() - 0.5) * 340;
  }
  var dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
  var dustTex = (function () {
    var S = 64, c = document.createElement('canvas');
    c.width = c.height = S;
    var g = c.getContext('2d');
    var grd = g.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
    grd.addColorStop(0, 'rgba(255,255,255,1)');
    grd.addColorStop(0.35, 'rgba(255,255,255,.55)');
    grd.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grd; g.fillRect(0, 0, S, S);
    return srgb(new THREE.CanvasTexture(c));
  })();
  var dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({
    color: PAL.gold2, size: 2.6, map: dustTex, transparent: true, opacity: 0.30,
    depthWrite: false, alphaTest: 0.01
  }));
  scene.add(dust);

  /* ---------------------------------------------------------------- *
   *  Camera + controls
   * ---------------------------------------------------------------- */
  var cam = { target: new THREE.Vector3(0, 33, 0), radius: 172, phi: 1.21, theta: 0.70,
              rT: 172, pT: 1.21, tT: 0.70, minR: 105, maxR: 520, autoSpin: false };

  function applyCam() {
    var r = cam.radius, p = cam.phi, t = cam.theta;
    camera.position.set(
      cam.target.x + r * Math.sin(p) * Math.sin(t),
      cam.target.y + r * Math.cos(p),
      cam.target.z + r * Math.sin(p) * Math.cos(t)
    );
    camera.lookAt(cam.target);
  }

  var drag = null, pinch = null;
  canvas.addEventListener('pointerdown', function (e) {
    drag = { x: e.clientX, y: e.clientY, t: cam.theta, p: cam.phi };
    canvas.setPointerCapture && canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', function (e) {
    if (!drag) return;
    cam.tT = drag.t - (e.clientX - drag.x) * 0.006;
    cam.pT = Math.min(1.46, Math.max(0.22, drag.p - (e.clientY - drag.y) * 0.005));
  });
  window.addEventListener('pointerup', function () { drag = null; });
  canvas.addEventListener('wheel', function (e) {
    e.preventDefault();
    cam.rT = Math.min(cam.maxR, Math.max(cam.minR, cam.rT * (1 + Math.sign(e.deltaY) * 0.09)));
  }, { passive: false });
  canvas.addEventListener('touchstart', function (e) {
    if (e.touches.length === 2) {
      pinch = { d: Math.hypot(e.touches[0].clientX - e.touches[1].clientX,
                              e.touches[0].clientY - e.touches[1].clientY), r: cam.rT };
    }
  }, { passive: true });
  canvas.addEventListener('touchmove', function (e) {
    if (e.touches.length === 2 && pinch) {
      var d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX,
                         e.touches[0].clientY - e.touches[1].clientY);
      cam.rT = Math.min(cam.maxR, Math.max(cam.minR, pinch.r * (pinch.d / d)));
    }
  }, { passive: true });
  canvas.addEventListener('touchend', function () { pinch = null; }, { passive: true });

  /* ---------------------------------------------------------------- *
   *  Overlay labels
   * ---------------------------------------------------------------- */
  function mkLabel(cls) {
    var el = document.createElement('div');
    el.className = 'lbl ' + (cls || '');
    overlay.appendChild(el);
    return el;
  }
  var labHeight = mkLabel('dim'), labBase = mkLabel('dim'), labTop = mkLabel();
  labTop.style.opacity = 0;
  var ruler = document.createElement('div');
  ruler.className = 'ruler';
  overlay.appendChild(ruler);

  function project(x, y, z) {
    var v = new THREE.Vector3(x, y, z).project(camera);
    return { x: (v.x * 0.5 + 0.5) * host.clientWidth, y: (-v.y * 0.5 + 0.5) * host.clientHeight, z: v.z };
  }

  /* ---------------------------------------------------------------- *
   *  State
   * ---------------------------------------------------------------- */
  var cur = STAGES.length - 1, playing = false, playTimer = null, disputeOn = false, disputeLine = null;

  function stageFrame(st) {
    var w = Math.max(st.plan.w, (st.solids[0] || {}).w || 0);
    var h = Math.max((st.solids[0] || {}).h || 8, (st.ghosts && st.ghosts[0]) ? st.ghosts[0].h * 0.55 : 0);
    return { R: Math.max(26, 0.5 * Math.hypot(w, h * 1.35)) * 1.06, ty: h * 0.55 };
  }

  function fitStage(st) {
    var fr = stageFrame(st);
    cam.frameR = fr.R;
    cam.targetT = fr.ty;
    if (cam.base) cam.rT = Math.max(cam.minR, Math.min(cam.maxR, fr.R * (cam.base / 88)));
  }

  function showStage(idx) {
    cur = Math.max(0, Math.min(STAGES.length - 1, idx));
    fitStage(STAGES[cur]);
    stageGroups.forEach(function (g, i) { g.visible = (i === cur); });
    finalGhost.visible = (cur < STAGES.length - 1) && !(STAGES[cur].ghosts && STAGES[cur].ghosts.length);
    renderPanel(STAGES[cur]);
    renderPlan(cur);
    document.getElementById('cNow').textContent = cur + 1;
    Array.prototype.forEach.call(document.querySelectorAll('button.step'), function (b, i) {
      b.classList.toggle('on', i === cur);
    });
    if (disputeOn) toggleDispute(false);
  }

  function renderPanel(st) {
    document.getElementById('pCode').textContent = st.code;
    document.getElementById('pName').textContent = st.name;
    document.getElementById('pForm').textContent = st.form;
    var badge = document.getElementById('pBadge');
    badge.textContent = st.badge;
    badge.className = 'badge ' + (st.badgeCls || '');
    document.getElementById('pDims').innerHTML = st.dims.map(function (r) {
      return '<tr><th>' + r[0] + '</th><td>' + bidi(r[1]) + '</td></tr>';
    }).join('');
    document.getElementById('pNote').textContent = st.note;
    document.getElementById('pRef').innerHTML = '<b>المصدر:</b> ' + st.ref;
    labHeight.innerHTML = 'الارتفاع <i>' + bidi(st.heightLabel) + '</i>';
  }

  function renderPlan(idx) {
    var W = 260, H = 186, pad = 10, scale = Math.min((W - pad * 2) / 121, (H - pad * 2 - 12) / 121), out = '';
    STAGES.forEach(function (st, i) {
      var w = st.plan.w * scale, d = st.plan.d * scale;
      var x = (W - w) / 2, y = (H - d) / 2;
      var ghost = st.plan.ghost || st.plan.schematic;
      if (i === idx) {
        out += '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + d +
          '" fill="rgba(216,181,107,.18)" stroke="#f0d79d" stroke-width="1.6"' + (ghost ? ' stroke-dasharray="5 3"' : '') + '/>';
      } else {
        out += '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + d +
          '" fill="none" stroke="rgba(169,183,197,.24)" stroke-width=".9"' + (ghost ? ' stroke-dasharray="3 3"' : '') + '/>';
      }
    });
    var p = STAGES[idx].plan;
    out += '<text x="' + (W / 2) + '" y="' + (H - 3) + '" fill="#8ea3af" font-size="8.5" text-anchor="middle" direction="ltr">' +
      p.w.toFixed(1).replace(/\.0$/, '') + ' × ' + p.d.toFixed(1).replace(/\.0$/, '') + ' م</text>';
    out += '<g opacity=".8"><path d="M20 34 L20 14" stroke="#55c4b5" stroke-width="1"/>' +
      '<path d="M20 11 L16.5 18 L23.5 18 Z" fill="#55c4b5"/>' +
      '<text x="20" y="46" fill="#55c4b5" font-size="8" text-anchor="middle" font-family="Cinzel,serif">N</text></g>';
    document.getElementById('plan').innerHTML = out;
  }

  function toggleDispute(on) {
    disputeOn = (on === undefined) ? !disputeOn : on;
    document.getElementById('btnDispute').classList.toggle('on', disputeOn);
    if (disputeOn) {
      var st = STAGES[STAGES.length - 1];
      var geo = steppedGeo({ w: 121, d: 109.2, h: st.dispute, steps: 6, tile: 4 });
      disputeLine = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 20),
        new THREE.LineDashedMaterial({ color: 0xf0b48a, transparent: true, opacity: 0.95, dashSize: 2.6, gapSize: 1.9, depthTest: false }));
      disputeLine.computeLineDistances();
      disputeLine.renderOrder = 10;
      root.add(disputeLine);
      geo.dispose();
      labTop.textContent = 'عند حواس: نحو 43 م';
      labTop.style.opacity = 1;
    } else if (disputeLine) {
      root.remove(disputeLine);
      disputeLine.geometry.dispose();
      disputeLine = null;
      labTop.style.opacity = 0;
    }
  }

  /* ---------------------------------------------------------------- *
   *  UI
   * ---------------------------------------------------------------- */
  var stepsEl = document.getElementById('steps');
  STAGES.forEach(function (st, i) {
    var b = document.createElement('button');
    b.className = 'step' + (i === STAGES.length - 1 ? ' on' : '');
    b.innerHTML = '<b>' + st.code + '</b>' + st.name;
    b.addEventListener('click', function () { stopPlay(); showStage(i); });
    stepsEl.appendChild(b);
  });

  function stopPlay() {
    playing = false;
    if (playTimer) { clearInterval(playTimer); playTimer = null; }
    document.getElementById('btnPlay').textContent = '▶ شغّل مراحل البناء';
  }
  document.getElementById('btnPlay').addEventListener('click', function () {
    if (playing) { stopPlay(); return; }
    playing = true;
    this.textContent = '❙❙ إيقاف';
    showStage(0);
    playTimer = setInterval(function () {
      if (cur >= STAGES.length - 1) { stopPlay(); return; }
      showStage(cur + 1);
    }, 2200);
  });
  document.getElementById('btnSpin').addEventListener('click', function () {
    cam.autoSpin = !cam.autoSpin;
    this.classList.toggle('on', cam.autoSpin);
  });
  document.getElementById('btnDispute').addEventListener('click', function () {
    if (cur !== STAGES.length - 1) showStage(STAGES.length - 1);
    toggleDispute();
  });
  document.getElementById('btnReset').addEventListener('click', function () {
    showStage(STAGES.length - 1);
    cam.pT = 1.21; cam.tT = 0.70;
  });
  window.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') { stopPlay(); showStage(cur + 1); }
    if (e.key === 'ArrowRight') { stopPlay(); showStage(cur - 1); }
  });

  /* ---------------------------------------------------------------- *
   *  Loop
   * ---------------------------------------------------------------- */
  function resize() {
    var w = host.clientWidth, h = host.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();

    // frame the monument by both fields of view, so a phone in portrait
    // shows the whole mass instead of cropping it
    var R = cam.frameR || 88;
    var vF = THREE.MathUtils.degToRad(camera.fov) / 2;
    var hF = Math.atan(Math.tan(vF) * camera.aspect);
    var narrow = camera.aspect < 1.25 ? 1.14 : 1.0;
    var need = Math.max(R / Math.tan(vF), R / Math.tan(hF)) * narrow;
    if (!cam.base || Math.abs(need - cam.base) > 1) {
      var f = cam.base ? cam.rT / cam.base : 1;
      cam.base = need;
      cam.minR = need * 0.45;
      cam.maxR = need * 2.6;
      cam.rT = need * f;
      cam.radius = cam.rT;
    }
  }
  window.addEventListener('resize', resize);

  var t0 = performance.now(), frames = 0, fpsT = t0, fps = 0, tris = 0;

  function frame() {
    requestAnimationFrame(frame);
    var now = performance.now(), dt = Math.min(0.05, (now - t0) / 1000); t0 = now;

    if (cam.autoSpin) cam.tT += dt * 0.16;
    cam.radius += (cam.rT - cam.radius) * 0.10;
    cam.phi += (cam.pT - cam.phi) * 0.10;
    cam.theta += (cam.tT - cam.theta) * 0.10;
    cam.target.y += (cam.targetT - cam.target.y) * 0.10;
    applyCam();

    dust.rotation.y += dt * 0.01;

    var st = STAGES[cur], main = st.solids[0];
    var hx = -(main.w / 2 + 13);
    var pA = project(hx, 0, main.d / 2), pB = project(hx, st.height, main.d / 2);
    var rx = Math.max(58, Math.min(host.clientWidth - 58, pA.x));
    var tall = st.height >= 6;
    ruler.style.display = tall ? 'block' : 'none';
    ruler.style.left = rx + 'px';
    ruler.style.top = Math.min(pA.y, pB.y) + 'px';
    ruler.style.height = Math.max(0, Math.abs(pA.y - pB.y)) + 'px';
    labHeight.style.left = Math.max(62, rx - 46) + 'px';
    labHeight.style.top = (tall ? (pA.y + pB.y) / 2 : pB.y - 18) + 'px';

    var pC = project(main.w / 2 + 32, -2, main.d / 2 + 32);
    labBase.style.left = Math.max(46, Math.min(host.clientWidth - 46, pC.x)) + 'px';
    labBase.style.top = Math.min(host.clientHeight - 24, pC.y) + 'px';
    labBase.innerHTML = '<span dir="ltr">' + st.plan.w.toFixed(1).replace(/\.0$/, '') + ' × ' +
                        st.plan.d.toFixed(1).replace(/\.0$/, '') + '</span> م';

    if (disputeOn) {
      var pD = project(0, STAGES[5].dispute + 7, 0);
      labTop.style.left = pD.x + 'px';
      labTop.style.top = pD.y + 'px';
    }

    renderer.render(scene, camera);

    frames++;
    if (now - fpsT > 1000) {
      fps = frames; frames = 0; fpsT = now;
      tris = renderer.info.render.triangles;
    }
  }

  resize();
  showStage(STAGES.length - 1);
  try {
    var q = new URLSearchParams(location.search);
    if (q.has('stage')) showStage(parseInt(q.get('stage'), 10) || 0);
    if (q.get('dispute') === '1') toggleDispute(true);
    if (q.get('spin') === '1') cam.autoSpin = true;
    if (q.get('stats') === '1') setTimeout(function () {
      document.title = 'STATS ' + JSON.stringify(window.__pa3d.stats());
    }, 4000);
  } catch (e) {}
  cam.phi = cam.pT = 0.95; cam.radius = cam.rT = cam.base * 1.7;
  setTimeout(function () { cam.rT = cam.base; cam.pT = 1.21; }, 60);
  frame();

  function geomTris() {
    var t = 0;
    root.traverse(function (o) {
      if (o.isMesh && o.geometry) {
        var g = o.geometry;
        t += (g.index ? g.index.count : g.attributes.position.count) / 3;
      }
    });
    return Math.round(t);
  }

  window.__pa3d = {
    stats: function () { return { fps: fps, tris: tris, calls: renderer.info.render.calls, stages: STAGES.length, monumentTris: geomTris() }; },
    setStage: showStage
  };
})();
