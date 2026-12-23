/* بر عنخ · قاعة المقارنة — خمس كتل على مقياس واحد: زوسر، المنحني، خوفو، أبو سمبل، الكرنك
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
  /* الكرنك: قاعة العمد الكبرى والصرح الأول. كل رقم محوّل من صفحة مطبوعة:
     سليم حسن، موسوعة مصر القديمة ج٦ ص٢٠–٢١ (١٧٠ × ٣٣٨ قدماً، ٦٩، ٤٢٫٥)؛
     Baedeker, Egypt and the Sudan 1908, ص٢٦٢ (٣٧٠ × ٤٩ × ١٤٢٫٥ قدماً) وص٢٦٦ (١١⅛، ٦٩، ١١، ٤٢٫٥، ٢٧٫٥). */
  /* المحور شرق-غرب. الصرح يمتد عرضًا على المحور (١١٢٫٨ م شمالًا-جنوبًا، وسُمكه ١٤٫٩ م على المحور)،
     والقاعة تمتد على المحور (١٠٣ م شرقًا-غربًا، و٥١٫٨ م عرضًا). فالطولان متعامدان لا متوازيان.
     الفناء بينهما وبين القاعة بعرض تخطيطي، وعرض الصحن كذلك: لا قياس منشور لأي منهما. */
  var KN = { L: 103.0, W: 51.8, nave: 21.0, aisle: 12.95, pyW: 112.8, pyD: 14.9, pyH: 43.4,
             portal: 8, court: 40, court2: 22, naveW: 13.0,
             py2W: 70, py2D: 12, py2H: 18 };
  var knX = asX1 + AS.w / 2 + GAP + KN.pyD / 2;
  var kn2X = knX + KN.pyD / 2 + KN.court + KN.py2D / 2;
  var knHallX = kn2X + KN.py2D / 2 + KN.court2 + KN.L / 2;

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
    knHall: 'قاعة العمد الكبرى: ١٧٠ × ٣٣٨ قدماً = ٥١٫٨ × ١٠٣٫٠ م. المصدر: سليم حسن، موسوعة مصر القديمة، الجزء السادس، ص٢٠ (الهيئة المصرية العامة للكتاب). والصفحة تقول مساحتها «نحو ٦٠٠٠ ياردة مربعة» أي ٥٠١٧ م²، والأبعاد تعطي ٥٣٣٩ م² — الرقمان كما هما، والفارق ٦٪ داخل «حوالي».',
    knNave: 'الصحن الأوسط ٦٩ قدماً = ٢١٫٠ م. المصدر: سليم حسن ج٦ ص٢٠؛ وBaedeker ١٩٠٨ ص٢٦٦. والموسوعة العربية (دمشق، مج١٦ ص١٧٩) تقول ١٩٫٢٥ م — الرقمان بالاسم، ولا يُختار بينهما ولا يُتوسط.',
    knAisle: 'الجوانب ٤٢٫٥ قدماً = ١٢٫٩٥ م. المصدر: سليم حسن ج٦ ص٢١؛ وBaedeker ١٩٠٨ ص٢٦٦.',
    knPyW: 'الصرح الأول: العرض ٣٧٠ قدماً = ١١٢٫٨ م، والسُمك ٤٩ قدماً = ١٤٫٩ م. المصدر: Baedeker, Egypt and the Sudan، ١٩٠٨، ص٢٦٢. وعند الموسوعة العربية (مج١٦ ص١٧٩) ١١٣ × ١٥ م — متوافقان.',
    knPortal: 'الفتحة بين برجَي الصرح ليست بمقاس منشور في أي من المصدرين، فعرضها في الرسم تخطيطي ولا يُقرأ كمقاس. الصرح نفسه برجان بسُمك واحد وارتفاع واحد في المصدرين.',
    knPy2: 'الصرح الثاني: كتلة تخطيطية بلا مقاس. في الموقع بين الصرح الأول والقاعة فناء كبير ثم الصرح الثاني، ولا مقاسات للصرح الثاني في المصادر التي في اليد. فحجمه وارتفاعه هنا شكل لا قياس، وكذلك الفراغات حوله.',
    knCourt: 'المسافة بين الصرح وقاعة العمد تخطيطية: في الموقع فناء واسع بينهما، وليس في المصدرين اللذين في اليد قياس لعرضه، فالفراغ في المسقط لا يُقرأ كمقاس.',
    knNaveW: 'عرض الصحن وسُمك الحوائط في المقطع تخطيطيان: المصدران يعطيان ارتفاع الصحن ٢١ م وارتفاع الجوانب ١٢٫٩٥ م وعرض القاعة ٥١٫٨ م، ولا يعطيان عرض الصحن ولا سُمك الحوائط، فلا يُقرأ العرضان في المقطع كمقاس.',
    knScale: 'علامة ٥٠ م على الأرض: مسافة مرسومة للمقياس فقط، ولا ادّعاء أثري فيها.',
    knAxis: 'المحور: الصرح يمتد عرضًا عليه ١١٢٫٨ م شمالًا-جنوبًا، والقاعة تمتد عليه ١٠٣ م شرقًا-غربًا. الاتجاه من وصف الموقع، والأرقام من بايدكر ١٩٠٨ ص٢٦٢ وسليم حسن ج٦ ص٢٠.',
    knPyH: 'ارتفاع الصرح ١٤٢٫٥ قدماً = ٤٣٫٤ م، وهو غير مكتمل. المصدر: Baedeker ١٩٠٨ ص٢٦٢. والموسوعة العربية تقول ٤٠ م. الرقمان بالاسم، وكلاهما يقول إنه لم يكتمل. وفي تأريخه: الأسرة الثلاثين عند الموسوعة، والبطالمة عند Baedeker.',
    hum: '١٧٠ سم: علامة قياس بشرية موضوعة في المشهد، ولا تمثّل شخصًا بعينه، وليست قياسًا أثريًا فلا مصدر لها.'
  };

  /* ---------- الأرقام على الشاشة ---------- */
  /* اسم المنشأة بيُقرأ مع الرقم في قارئ الشاشة: رقم بلا صاحبه = صفر. */
  var MONNAME = { dz: 'زوسر', bent: 'المنحني', kh: 'خوفو', as: 'أبو سمبل', kn: 'الكرنك', hum: 'المقياس البشري' };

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
    { id: 'knPyH', mon: 'kn', mode: 'persp', txt: '٤٣٫٤ م', src: SRC.knPyH, off: [-56, -6], anchor: function () { return [knX, KN.pyH, 0]; }, minPx: 0.6 },
    { id: 'knPyW', mon: 'kn', mode: 'persp', txt: '١١٢٫٨ م', src: SRC.knPyW, off: [0, 26], anchor: function () { return [knX, 0.6, KN.pyW / 2]; }, minPx: 0.6 },
    { id: 'knPortal', mon: 'kn', mode: 'persp', txt: 'الفتحة تخطيطي', src: SRC.knPortal, off: [0, -16], anchor: function () { return [knX - KN.pyD / 2, KN.pyH * 0.30, 0]; }, minPx: 0.6 },
    { id: 'knNave', mon: 'kn', mode: 'persp', txt: '٢١ م', src: SRC.knNave, off: [34, -10], anchor: function () { return [knHallX, KN.nave, 0]; }, minPx: 0.6 },
    { id: 'knAisle', mon: 'kn', mode: 'persp', txt: '١٢٫٩٥ م', src: SRC.knAisle, off: [0, 18], anchor: function () { return [knHallX, KN.aisle, (KN.naveW + (KN.W - KN.naveW) / 2) / 2]; }, minPx: 0.6 },
    { id: 'knHall', mon: 'kn', mode: 'persp', txt: '١٠٣ × ٥١٫٨ م', src: SRC.knHall, off: [-58, 44], anchor: function () { return [knHallX, 0.6, -KN.W / 2]; }, minPx: 0.6 },
    { id: 'knPy2', mon: 'kn', mode: 'persp', txt: 'الصرح الثاني · بلا مقاس', src: SRC.knPy2, off: [34, -44], anchor: function () { return [kn2X, KN.py2H, 0]; }, minPx: 0.3 },
    { id: 'knPlanPy2', mon: 'kn', mode: 'plan', txt: 'الصرح الثاني · بلا مقاس', src: SRC.knPy2, off: [0, -26], anchor: function () { return [kn2X, 0.2, 0]; } },
    { id: 'knPlanPyW', mon: 'kn', mode: 'plan', txt: '١١٢٫٨ م', src: SRC.knPyW, off: [0, 26], anchor: function () { return [knX, 0.2, KN.pyW / 2]; } },
    { id: 'knPlanPyD', mon: 'kn', mode: 'plan', txt: '١٤٫٩ م', src: SRC.knPyW, off: [52, 0], anchor: function () { return [knX + KN.pyD / 2, 0.2, -KN.pyW / 4]; } },
    { id: 'knPlanL', mon: 'kn', mode: 'plan', txt: '١٠٣ م', src: SRC.knHall, off: [0, 26], anchor: function () { return [knHallX, 0.2, KN.W / 2]; } },
    { id: 'knPlanW', mon: 'kn', mode: 'plan', txt: '٥١٫٨ م', src: SRC.knHall, off: [58, 0], anchor: function () { return [knHallX + KN.L / 2, 0.2, 0]; } },
    { id: 'knPlanCourt', mon: 'kn', mode: 'plan', txt: 'الفناء تخطيطي', src: SRC.knCourt, off: [0, -26], anchor: function () { return [knX + KN.pyD / 2 + KN.court / 2, 0.2, 0]; } },
    { id: 'knPlanAxis', mon: 'kn', mode: 'plan', txt: 'محور المعبد', src: SRC.knAxis, off: [-50, -22], anchor: function () { return [knX - KN.pyD / 2 - 10, 0.2, 0]; } },
    { id: 'knPlan50', mon: 'kn', mode: 'plan', txt: '٥٠ م', src: SRC.knScale, off: [0, -20], anchor: function () { return [knHallX + KN.L / 2 - 25, 0.3, KN.pyW / 2 + 20]; } },
    { id: 'knSectW', mon: 'kn', mode: 'sect', txt: '٥١٫٨ م', src: SRC.knHall, off: [0, 26], anchor: function () { return [knHallX, -3, 0]; }, minPx: 0.3 },
    { id: 'knSectNave', mon: 'kn', mode: 'sect', txt: '٢١ م', src: SRC.knNave, off: [-58, -20], anchor: function () { return [knHallX, KN.nave, 0]; }, minPx: 0.3 },
    { id: 'knSectAisle', mon: 'kn', mode: 'sect', txt: '١٢٫٩٥ م', src: SRC.knAisle, off: [-58, -24], anchor: function () { return [knHallX, KN.aisle, KN.W / 2]; }, minPx: 0.3 },
    { id: 'knSectSch', mon: 'kn', mode: 'sect', txt: 'الصحن والحيطان تخطيطي', src: SRC.knNaveW, off: [0, 30], anchor: function () { return [knHallX, KN.nave * 0.40, 0]; }, minPx: 0.3 },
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
    function baseOutline(w, d, x, z, group) {
      var g2 = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(x - w / 2, 0.14, z - d / 2), new THREE.Vector3(x + w / 2, 0.14, z - d / 2),
        new THREE.Vector3(x + w / 2, 0.14, z + d / 2), new THREE.Vector3(x - w / 2, 0.14, z + d / 2),
        new THREE.Vector3(x - w / 2, 0.14, z - d / 2)
      ]);
      var ln = new THREE.Line(g2, new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: 0.95 }));
      (group || scene).add(ln);
      return ln;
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

    /* ---------- الكرنك: الصرح ثم قاعة العمد. كتل بحدودها المنشورة فقط ----------
       المحور شرق-غرب: الصرح يمتد عرضًا عليه، والقاعة تمتد عليه. الطولان متعامدان. */
    var knMat = new THREE.MeshLambertMaterial({ color: 0xcdb083 });
    var knMat2 = new THREE.MeshLambertMaterial({ color: 0xbb9d6f });
    var knGroup = new THREE.Group();
    scene.add(knGroup);
    /* الصرح برجان بينهما فتحة. عرض الفتحة ليس بمقاس منشور، فهي تخطيطية ومكتوب عليها. */
    var knTower = (KN.pyW - KN.portal) / 2;
    [-1, 1].forEach(function (sgn) {
      var t = new THREE.Mesh(new THREE.BoxGeometry(KN.pyD, KN.pyH, knTower), knMat);
      t.position.set(knX, KN.pyH / 2, sgn * (KN.portal + knTower) / 2);
      knGroup.add(t);
    });
    /* القاعة: صحن مرفوع إلى ٢١ م وجناحان إلى ١٢٫٩٥ م. فرق الـ٨ م هو فرق السقفين،
       فيظهر على الواجهة نفسها لا في رقم. عرض الصحن تخطيطي ومكتوب عليه. */
    var knSideW = (KN.W - KN.naveW) / 2;
    [-1, 1].forEach(function (sgn) {
      var s = new THREE.Mesh(new THREE.BoxGeometry(KN.L, KN.aisle, knSideW), knMat2);
      s.position.set(knHallX, KN.aisle / 2, sgn * (KN.naveW / 2 + knSideW / 2));
      knGroup.add(s);
    });
    /* الصرح الثاني: برجان كالأول، لكن الحجم والارتفاع تخطيطيان — لا مقاس منشور له في اليد */
    var kn2Mat = new THREE.MeshLambertMaterial({ color: 0x9a8058, transparent: true, opacity: 0.58 });
    var kn2Edge = new THREE.LineBasicMaterial({ color: 0xf0d79d, transparent: true, opacity: 0.5 });
    var kn2Tower = (KN.py2W - KN.portal) / 2;
    [-1, 1].forEach(function (sgn) {
      var t2 = new THREE.Mesh(new THREE.BoxGeometry(KN.py2D, KN.py2H, kn2Tower), kn2Mat);
      t2.position.set(kn2X, KN.py2H / 2, sgn * (KN.portal + kn2Tower) / 2);
      knGroup.add(t2);
      var e2 = new THREE.LineSegments(new THREE.EdgesGeometry(t2.geometry), kn2Edge);
      e2.position.copy(t2.position);
      knGroup.add(e2);
    });
    var knNaveBox = new THREE.Mesh(new THREE.BoxGeometry(KN.L, KN.nave, KN.naveW), knMat);
    knNaveBox.position.set(knHallX, KN.nave / 2, 0);
    knGroup.add(knNaveBox);
    baseOutline(KN.pyD, KN.pyW, knX, 0, knGroup);
    baseOutline(KN.L, KN.W, knHallX, 0, knGroup);

    /* ---------- مسقط أفقي: محور المعبد وعلامة ٥٠ م على الأرض ---------- */
    var knPlanG = new THREE.Group();
    knPlanG.visible = false;
    scene.add(knPlanG);
    (function () {
      var axMat = new THREE.LineBasicMaterial({ color: 0x55c4b5, transparent: true, opacity: 0.9 });
      var x0 = knX - KN.pyD / 2 - 14, x1 = knHallX + KN.L / 2 + 14;
      knPlanG.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(
        [new THREE.Vector3(x0, 0.3, 0), new THREE.Vector3(x1, 0.3, 0)]), axMat));
      var zs = KN.pyW / 2 + 20, s0 = knHallX + KN.L / 2 - 50, sb = [];
      sb.push(new THREE.Vector3(s0, 0.3, zs), new THREE.Vector3(s0 + 50, 0.3, zs));
      sb.push(new THREE.Vector3(s0, 0.3, zs - 5), new THREE.Vector3(s0, 0.3, zs + 5));
      sb.push(new THREE.Vector3(s0 + 50, 0.3, zs - 5), new THREE.Vector3(s0 + 50, 0.3, zs + 5));
      knPlanG.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(sb), axMat));
    })();

    /* ---------- مقطع عرضي: ارتفاع الصحن وارتفاع الجوانب في مستوى واحد ----------
       الأبعاد الرأسية والعرض الكلي من المصادر؛ عرض الصحن وسُمك الحوائط تخطيطيان. */
    var knSectG = new THREE.Group();
    knSectG.visible = false;
    scene.add(knSectG);
    (function () {
      var hw = KN.W / 2, nw = KN.naveW / 2, ai = KN.aisle, nv = KN.nave;
      var pts = [[-hw, 0], [-hw, ai], [-nw, ai], [-nw, nv], [nw, nv], [nw, ai], [hw, ai], [hw, 0]];
      var sh = new THREE.Shape();
      sh.moveTo(pts[0][0], pts[0][1]);
      for (var i = 1; i < pts.length; i++) sh.lineTo(pts[i][0], pts[i][1]);
      sh.closePath();
      var fill = new THREE.Mesh(new THREE.ShapeGeometry(sh),
        new THREE.MeshBasicMaterial({ color: 0xcdb083, transparent: true, opacity: 0.16, side: THREE.DoubleSide, depthWrite: false }));
      fill.rotation.y = -Math.PI / 2;
      fill.position.set(knHallX, 0, 0);
      knSectG.add(fill);
      var v3 = pts.map(function (p) { return new THREE.Vector3(knHallX, p[1], p[0]); });
      v3.push(v3[0].clone());
      knSectG.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(v3),
        new THREE.LineBasicMaterial({ color: 0xf0d79d })));
      var dy = -3, dl = [];
      dl.push(new THREE.Vector3(knHallX, dy, -hw), new THREE.Vector3(knHallX, dy, hw));
      dl.push(new THREE.Vector3(knHallX, dy - 2, -hw), new THREE.Vector3(knHallX, dy + 2, -hw));
      dl.push(new THREE.Vector3(knHallX, dy - 2, hw), new THREE.Vector3(knHallX, dy + 2, hw));
      knSectG.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(dl),
        new THREE.LineBasicMaterial({ color: 0x55c4b5, transparent: true, opacity: 0.85 })));
    })();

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
      m.userData.noPick = true;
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
      both: [[dzX - DZ.base / 2, 0, -KH.base / 2], [knHallX + KN.L / 2, Math.max(KH.hgt, KN.pyH), KH.base / 2]],
      djoser: [[dzX - DZ.base / 2, 0, -DZ.ns / 2], [dzX + DZ.base / 2, DZ.hgt, DZ.ns / 2]],
      bent: [[bentX - BENT.base / 2, 0, -BENT.base / 2], [bentX + BENT.base / 2, BENT.height, BENT.base / 2]],
      khufu: [[khX - KH.base / 2, 0, -KH.base / 2], [khX + KH.base / 2, KH.hgt, KH.base / 2]],
      abu: [[asX0 - AS.w, 0, -AS.depth * 0.8], [asX1 + AS.w, AS.lift + AS.h, AS.depth * 0.8]],
      human: [[humX - 9, 0, humZ - 9], [humX + 9, 15, humZ + 9]],
      karnak: [[knX - KN.pyD / 2, 0, -KN.pyW / 2], [knHallX + KN.L / 2, KN.pyH, KN.pyW / 2]],
      knPlan: [[knX - KN.pyD / 2, 0, -KN.pyW / 2], [knHallX + KN.L / 2, 0, KN.pyW / 2 + 26]],
      knSect: [[knHallX - 1, -8, -KN.W / 2], [knHallX + 1, KN.nave + 3, KN.W / 2]]
    };
    var VIEW = {
      both: { az: 0.42, el: 0.26, pad: 1.02 },
      djoser: { az: 0.42, el: 0.17, pad: 1.10 },
      bent: { az: 0.42, el: 0.17, pad: 1.10 },
      khufu: { az: 0.42, el: 0.17, pad: 1.10 },
      abu: { az: 0.42, el: 0.16, pad: 1.06 },
      human: { az: 0.62, el: 0.10, pad: 1.12 },
      karnak: { az: -1.16, el: 0.46, pad: 1.05 }
    };

    var curName = 'both', mode = 'persp';

    /* الإطار الحالي: منظور، أو مسقط أفقي، أو مقطع — والثلاثة على المقاسات نفسها */
    function applyFit() {
      var b, v;
      if (curName === 'karnak' && mode === 'plan') {
        az = 0; el = 1.5509; b = BOX.knPlan; fitBox(b[0], b[1], 1.05); return;
      }
      if (curName === 'karnak' && mode === 'sect') {
        az = -Math.PI / 2; el = 0.02; b = BOX.knSect; fitBox(b[0], b[1], 1.16); return;
      }
      v = VIEW[curName] || VIEW.both; b = BOX[curName] || BOX.both;
      az = v.az; el = v.el; fitBox(b[0], b[1], v.pad);
    }

    /* في إطار الكرنك تُخفى الكتل الأخرى: الإطار مقارنة واحدة لا مشهد للموقع كله،
       وفي المقطع تُخفى الأرض أيضًا ليصير الشكل رسمًا لا مشهدًا. */
    function diagram(on) {
      scene.children.forEach(function (o) {
        if (o === knGroup || o === knPlanG || o === knSectG) return;
        if (o === ground || o === grid) { o.visible = !(on && mode === 'sect'); return; }
        if (o.isMesh || o.isLine || o.isLineSegments) {
          if (on) { if (o.userData.v0 === undefined) o.userData.v0 = o.visible; o.visible = false; }
          else if (o.userData.v0 !== undefined) { o.visible = o.userData.v0; delete o.userData.v0; }
        }
      });
    }

    function setMode(m) {
      mode = (focus === 'kn') ? m : 'persp';
      knGroup.visible = (mode !== 'sect');
      knSectG.visible = (mode === 'sect');
      knPlanG.visible = (mode === 'plan');
      diagram(focus === 'kn');
      var mb = document.getElementById('knmodes');
      if (mb) mb.hidden = (focus !== 'kn');
      var bm = document.querySelectorAll('#knmodes button[data-m]');
      for (var i = 0; i < bm.length; i++) bm[i].setAttribute('aria-pressed', bm[i].getAttribute('data-m') === mode ? 'true' : 'false');
      SRCCARD.hidden = true;
      applyFit();
      draw();
    }

    function preset(name) {
      curName = name;
      focus = (name === 'djoser') ? 'dz' : (name === 'khufu') ? 'kh' : (name === 'bent') ? 'bent' : (name === 'abu') ? 'as' : (name === 'human') ? 'hum' : (name === 'karnak') ? 'kn' : 'both';
      diagram(false);
      for (var gi = 0; gi < asGuides.length; gi++) asGuides[gi].visible = (focus === 'as');
      SRCCARD.hidden = true;
      var bs = document.querySelectorAll('.bar button[data-p]');
      for (var i = 0; i < bs.length; i++) bs[i].setAttribute('aria-pressed', bs[i].getAttribute('data-p') === name ? 'true' : 'false');
      setMode('persp');
    }

    /* ---------- اللافتات ---------- */
    var els = [];
    var host = document.getElementById('labels');
    LABELS.forEach(function (L) {
      var b = document.createElement('button');
      b.className = 'lbl' + (L.id === 'hum' ? ' hum' : '');
      b.type = 'button';
      b.textContent = L.txt;
      b.setAttribute('aria-label', (MONNAME[L.mon] || '') + ': ' + L.txt + ' — اعرض المصدر');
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

    /* قائمة الأرقام تحت اللوحة على الشاشة الضيقة */
    var LGD = document.getElementById('lgd');
    var lgdSig = '', lastLegendLen = 0;
    function renderLegend(list) {
      lastLegendLen = list.length;
      if (LGD) LGD.hidden = !list.length;
      var sig = list.map(function (e) { return e.L.id; }).join(',');
      if (sig === lgdSig) return;
      lgdSig = sig;
      if (!LGD) return;
      LGD.innerHTML = '';
      list.forEach(function (e) {
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'chip';
        b.textContent = e.L.txt;
        b.setAttribute('aria-label', (MONNAME[e.L.mon] || '') + ': ' + e.L.txt + ' — اعرض المصدر');
        b.addEventListener('click', function (ev) { ev.stopPropagation(); showSrc(e.L); });
        LGD.appendChild(b);
      });
    }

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
        var inFocus = (focus === 'both') ? (L.mon !== 'as' && L.mon !== 'kn') : (L.mon === focus);
        /* نطاق القائمة أوسع من نطاق الرسم: الرسم بيستبعد اللي بيتزاحم، والقائمة ما تستبعدش حاجة.
           في «الكل» كل المنشآت الخمسة داخلة، وفي إطار واحد منشأته وحدها. */
        var inScope = (focus === 'both') ? true : (L.mon === focus);
        var modeOk = (L.mode || 'persp') === mode;
        st.push({ o: o, L: L, sx: sx, sy: sy, inFocus: inFocus, inScope: inScope, modeOk: modeOk,
                  ok: !behind && okSize && inFrame && inFocus && modeOk });
      }

      eligible = st.filter(function (entry) { return entry.ok; }).map(function (entry) { return entry.L.id; });
      /* على الشاشة الضيقة تُرفع اللافتات من الرسم إلى قائمة تحت اللوحة:
         لافتة صغيرة غير مقروءة أسوأ من لافتة غائبة، لأنها تشغل مساحة وتوهم بمعلومة. */
      /* على الضيقة: قائمة الأرقام تحت اللوحة في إطار «الكل» وحده.
         في إطار أثر واحد الأرقام ترجع تُرسم جنب جسمها، فالقائمة تُخفى عشان ما تتكررش. */
      renderLegend(narrow && focus === 'both' ? st.filter(function (entry) { return entry.inScope && entry.modeOk; }) : []);

      var shown = 0, placed = [], ph;
      for (i = 0; i < st.length; i++) {
        o = st[i].o; L = st[i].L; sx = st[i].sx; sy = st[i].sy;
        var show = st[i].ok && (!narrow || focus !== 'both');
        /* الرقم بيفضل في الـDOM ومقروء بقارئ الشاشة حتى وهو مش مرسوم:
           الإخفاء بصري (opacity + clip) مش display:none، وtabindex=-1 عشان ما يبقاش وقفة تاب في مكان مش ظاهر.
           في إطار «الكل» على الضيقة القائمة تحت اللوحة هي البديل المقروء، فاللافتات تتشال من الشجرة عشان ما تتقريش مرتين. */
        var inA11y = st[i].inScope && st[i].modeOk && !(narrow && focus === 'both');
        o.el.style.display = inA11y ? 'block' : 'none';
        if (inA11y) {
          o.el.removeAttribute('aria-hidden');
          o.el.classList[show ? 'remove' : 'add']('vh');
          o.el.tabIndex = show ? 0 : -1;
        } else {
          o.el.setAttribute('aria-hidden', 'true');
          o.el.classList.remove('vh');
          o.el.tabIndex = -1;
        }
        o.lead.style.display = show ? 'block' : 'none';
        o.dot.style.display = show ? 'block' : 'none';
        if (!show) continue;
        shown++;
        var w = o.el.offsetWidth, h = o.el.offsetHeight;
        var lx = Math.min(Math.max(sx + L.off[0], w / 2 + 4), W - w / 2 - 4);
        var ly = Math.min(Math.max(sy + L.off[1], h / 2 + 4), H - h / 2 - 4);
        placed.push({ o: o, sx: sx, sy: sy, lx: lx, ly: ly, w: w, h: h });
      }
      /* لا تتراكب لافتتان: تُدفع التانية لتحت، ولو خرجت من الإطار تطلع فوق الأولى */
      for (i = 0; i < placed.length; i++) {
        for (var j = i + 1; j < placed.length; j++) {
          var A = placed[i], B = placed[j];
          if (Math.abs(A.lx - B.lx) < (A.w + B.w) / 2 - 2 && Math.abs(A.ly - B.ly) < (A.h + B.h) / 2 - 2) {
            B.ly = A.ly + (A.h + B.h) / 2 + 2;
            if (B.ly > H - B.h / 2 - 4) B.ly = A.ly - (A.h + B.h) / 2 - 2;
          }
        }
      }
      for (i = 0; i < placed.length; i++) {
        ph = placed[i];
        ph.o.el.style.left = ph.lx + 'px';
        ph.o.el.style.top = ph.ly + 'px';
        ph.o.dot.style.left = ph.sx + 'px';
        ph.o.dot.style.top = ph.sy + 'px';
        var ddx = ph.lx - ph.sx, ddy = ph.ly - ph.sy, dlen = Math.sqrt(ddx * ddx + ddy * ddy);
        ph.o.lead.style.left = ph.sx + 'px';
        ph.o.lead.style.top = ph.sy + 'px';
        ph.o.lead.style.width = Math.max(0, dlen - 14) + 'px';
        ph.o.lead.style.transform = 'rotate(' + Math.atan2(ddy, ddx) + 'rad)';
      }
      if (HINT) {
        HINT.textContent = narrow
          ? (focus === 'both'
              ? 'دوس على أي أثر: الإطار يقرب عليه وأرقامه تظهر جنبه.'
              : 'كل رقم دوس عليه يوريك مصدره، ودوس على مكان فاضي ترجع للكل.')
          : '';
      }
    }

    function draw() { renderer.render(scene, cam); place(); }

    function resize() {
      var W = STAGE.clientWidth || 1, H = STAGE.clientHeight || 1;
      renderer.setSize(W, H, false);
      applyFit();
      draw();
    }

    /* ---------- التفاعل: سحب مباشر، بلا تنعيم ---------- */
    var drag = null;
    var cv = renderer.domElement;

    /* ---------- الدوس على الأثر نفسه (الشاشة الضيقة) ----------
       على ٣٩٠ الأرقام بتقع في صف تحت اللوحة، فمش باين أي رقم لأي جسم.
       فالدوس على الجسم يقرب الإطار عليه ويرسم أرقامه جنبه بخط، والدوس على فراغ يرجع للكل. */
    var ray = new THREE.Raycaster();
    var PICK_PRESET = { dz: 'djoser', bent: 'bent', kh: 'khufu', as: 'abu', kn: 'karnak', hum: 'human' };

    function monAt(x) {
      if (x < dzX - DZ.base / 2 - 0.5) return 'hum';
      if (Math.abs(x - dzX) <= DZ.base / 2 + 0.5) return 'dz';
      if (Math.abs(x - bentX) <= BENT.base / 2 + 0.5) return 'bent';
      if (Math.abs(x - khX) <= KH.base / 2 + 0.5) return 'kh';
      if (x >= asX0 - AS.w / 2 - 0.5 && x <= asX1 + AS.w / 2 + 0.5) return 'as';
      if (x >= knX - KN.pyD / 2 - 0.5 && x <= knHallX + KN.L / 2 + 0.5) return 'kn';
      return null;
    }

    function shown(o) {
      for (; o; o = o.parent) { if (o.visible === false) return false; }
      return true;
    }

    function rayMon(cx, cy) {
      var r = cv.getBoundingClientRect();
      if (!r.width || !r.height) return null;
      ray.setFromCamera({ x: ((cx - r.left) / r.width) * 2 - 1, y: -(((cy - r.top) / r.height) * 2 - 1) }, cam);
      var hits = ray.intersectObjects(scene.children, true), i, o, p, mon;
      for (i = 0; i < hits.length; i++) {
        o = hits[i].object;
        if (!o.isMesh || o === ground || o.userData.noPick || !shown(o)) continue;
        p = new THREE.Vector3();
        o.getWorldPosition(p);
        mon = monAt(p.x);
        if (mon) return mon;
      }
      return null;
    }

    /* الإصبع مش دقيق زي المؤشر: في الإطار الشامل الكرنك على ٣٩٠ كتل رفيعة،
       فالدوسة بتتجرب في نقطة وحواليها ١٨ بكسل قبل ما تتقرا «فراغ». */
    var TAP_OFFS = [[0, 0], [0, -9], [0, 9], [-9, 0], [9, 0], [-7, -7], [7, -7], [-7, 7], [7, 7], [0, -18], [0, 18], [-18, 0], [18, 0]];

    function pickMon(cx, cy) {
      for (var i = 0; i < TAP_OFFS.length; i++) {
        var mon = rayMon(cx + TAP_OFFS[i][0], cy + TAP_OFFS[i][1]);
        if (mon) return mon;
      }
      return null;
    }

    function tapAt(cx, cy) {
      var mon = pickMon(cx, cy);
      if (!mon) { if (focus !== 'both') preset('both'); return; }
      var nm = PICK_PRESET[mon];
      if (nm && curName !== nm) preset(nm);
    }
    cv.addEventListener('pointerdown', function (e) {
      if (mode !== 'persp') return;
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
      /* دوسة قصيرة بلا سحب = اختيار أثر، مش تدوير */
      if (e && e.type === 'pointerup' && moved < 8 && NARROW()) tapAt(e.clientX, e.clientY);
    }
    cv.addEventListener('pointerup', endDrag);
    cv.addEventListener('pointercancel', endDrag);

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
    var modes = document.getElementById('knmodes');
    if (modes) modes.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-m]');
      if (b) setMode(b.getAttribute('data-m'));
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
