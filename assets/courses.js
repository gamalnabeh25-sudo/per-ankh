(function(){
  var KEY = 'perankh.courses.v1';
  var data = window.PA_COURSES || [];
  var root = document.getElementById('paCourses');
  if(!root || !data.length) return;

  var state = {};
  var last = null;          /* آخر مكان توقف: {c, l, ct, lt, at} */
  var openCourses = {};     /* المسارات المفتوحة تبقى مفتوحة بعد كل إعادة رسم */
  var uid = null;
  var syncOk = true, pushing = false, pushAgain = false, pulled = false;

  function lkey(){ return uid ? KEY + ':' + uid : KEY; }
  function loadLocal(){ try { state = JSON.parse(localStorage.getItem(lkey()) || '{}'); } catch(e){ state = {}; } }
  loadLocal();
  function saveLocal(){ try { localStorage.setItem(lkey(), JSON.stringify(state)); } catch(e){} }
  function status(msg, bad){
    var el = document.getElementById('paCourseSync');
    if(!el){
      var stats = document.getElementById('paCourseStats');
      if(!stats) return;
      el = document.createElement('span'); el.id = 'paCourseSync'; el.className = 'pc-sync'; el.setAttribute('aria-live','polite');
      stats.parentNode.insertBefore(el, stats.nextSibling);
    }
    el.textContent = msg ? ' · ' + msg : '';
    el.style.color = bad ? '#ff9b8a' : '';
  }
  function gate(){ return window.PA_GATE; }
  function client(){ var g = gate(); return g && g.client ? g.client() : null; }
  function isMember(){ var g = gate(); return !!(g && g.isMember && g.isMember()); }

  /* الحفظ على الحساب فورًا مع كل تغيير، وإعادة المحاولة عند الفشل */
  function push(){
    if(!isMember() || !pulled) return;
    var c = client(); if(!c || !c.rpc) return;
    if(pushing){ pushAgain = true; return; }
    pushing = true;
    var snapshot = JSON.parse(JSON.stringify(state));
    var p = c.rpc('save_academy_progress', { p_data: snapshot, p_last: last });
    Promise.resolve(p).then(function(r){
      pushing = false;
      if(r && r.error){ syncOk = false; status('تعذر الحفظ على الحساب، سنعيد المحاولة', true); return; }
      syncOk = true; status('محفوظ على حسابك', false);
      if(pushAgain){ pushAgain = false; push(); }
    }).catch(function(){ pushing = false; syncOk = false; status('تعذر الحفظ على الحساب، سنعيد المحاولة', true); });
  }
  window.addEventListener('online', function(){ if(!syncOk) push(); });
  function save(){ saveLocal(); push(); }

  function mergeInto(local, remote){
    var out = {}, ids = {};
    Object.keys(local||{}).concat(Object.keys(remote||{})).forEach(function(k){ if(k.indexOf('__') !== 0) ids[k] = 1; });
    Object.keys(ids).forEach(function(cid){
      var a = (local||{})[cid] || {}, b = (remote||{})[cid] || {};
      var done = (b.done||[]).slice();
      (a.done||[]).forEach(function(x){ if(done.indexOf(x) < 0) done.push(x); });
      var ex = {}, k;
      for(k in (a.ex||{})) ex[k] = a.ex[k];
      for(k in (b.ex||{})) ex[k] = b.ex[k];
      var aw = {};
      for(k in (a.awarded||{})) aw[k] = 1;
      for(k in (b.awarded||{})) aw[k] = 1;
      out[cid] = { done: done, ex: ex, awarded: aw, exam: b.exam || a.exam || null };
    });
    out.__name = (remote||{}).__name || (local||{}).__name || '';
    return out;
  }

  function pull(){
    var c = client();
    if(!isMember() || !c || !c.auth){ return; }
    Promise.resolve(c.auth.getSession()).then(function(r){
      var u = r && r.data && r.data.session && r.data.session.user;
      if(!u) return;
      if(uid !== u.id){ uid = u.id; pulled = false; loadLocal(); }
      if(pulled) return;
      return Promise.resolve(c.rpc('get_academy_progress')).then(function(res){
        if(res && res.error){ syncOk = false; pulled = true; status('تعذر تحميل تقدمك من الحساب', true); render(); return; }
        var row = Array.isArray(res.data) ? res.data[0] : res.data;
        if(row && row.data) state = mergeInto(state, row.data);
        if(row && row.last_position && (!last || (row.last_position.at||0) > (last.at||0))) last = row.last_position;
        pulled = true;
        saveLocal(); render(); push();
        offerResume();
      });
    }).catch(function(){ pulled = true; });
  }
  document.addEventListener('perankh:gate', pull);
  document.addEventListener('perankh:auth', function(){ pulled = false; pull(); });

  function setLast(cid, li){
    var course = null;
    for(var i=0;i<data.length;i++){ if(data[i].id === cid){ course = data[i]; break; } }
    if(!course || !course.lessons[li]) return;
    last = { c: cid, l: li, ct: course.title, lt: course.lessons[li].t, at: Date.now() };
  }

  /* سؤال العودة: «توقفت عند ... تحب تكمل؟» */
  function offerResume(){
    if(!last || document.getElementById('paResume')) return;
    try { if(sessionStorage.getItem('perAnkhResumeDismissed') === '1') return; } catch(e){}
    var course = null;
    for(var i=0;i<data.length;i++){ if(data[i].id === last.c){ course = data[i]; break; } }
    if(!course || !course.lessons[last.l]) return;
    var bar = document.createElement('div');
    bar.id = 'paResume'; bar.className = 'pa-resume'; bar.setAttribute('role','dialog'); bar.setAttribute('aria-live','polite');
    var t = document.createElement('p');
    t.textContent = 'توقفت في أكاديمية بر عنخ عند «' + course.lessons[last.l].t + '» من مسار «' + course.title + '». تحب تكمل من هناك؟';
    var ok = document.createElement('button'); ok.type='button'; ok.className='pa-resume-go'; ok.textContent='أكمل من حيث توقفت';
    var no = document.createElement('button'); no.type='button'; no.className='pa-resume-no'; no.textContent='لاحقًا';
    function close(){ try { sessionStorage.setItem('perAnkhResumeDismissed','1'); } catch(e){} bar.remove(); }
    no.addEventListener('click', close);
    ok.addEventListener('click', function(){
      close();
      openCourses[last.c] = true; render();
      var host = document.querySelector('#paCourses .pc-course[data-course="'+last.c+'"] .pc-lesson[data-lesson="'+last.l+'"]');
      if(host){ host.scrollIntoView({behavior:'smooth', block:'center'}); host.classList.add('pc-resume-hit'); setTimeout(function(){ host.classList.remove('pc-resume-hit'); }, 2600); }
    });
    bar.append(t, ok, no);
    document.body.appendChild(bar);
  }
  function st(cid){ if(!state[cid]) state[cid] = {done:[], ex:{}, awarded:{}}; if(!state[cid].done) state[cid].done=[]; if(!state[cid].ex) state[cid].ex={}; if(!state[cid].awarded) state[cid].awarded={}; if(!state[cid].exam) state[cid].exam=null; return state[cid]; }
  function learnerName(){ return state.__name || ''; }
  function examQuestions(c){ return c.lessons.map(function(L,i){ return {i:i, q:L.ex.q, o:L.ex.o, a:L.ex.a, t:L.t}; }); }
  function totalLessons(){ return data.reduce(function(n,c){ return n + c.lessons.length; }, 0); }
  function totalDone(){ return data.reduce(function(n,c){ return n + st(c.id).done.length; }, 0); }

  function examBlock(c, s){
    var qs = examQuestions(c), ex = s.exam;
    var pass = Math.max(1, Math.round(qs.length * 0.7));
    var head = '<div class="pc-exam-head"><b>امتحان المسار</b><span>'+qs.length+' أسئلة · النجاح من '+pass+'</span></div>';
    if(!ex){
      return '<div class="pc-exam" data-course="'+c.id+'">'+head+
        '<p class="pc-exam-note">الامتحان يعيد أسئلة دروس هذا المسار كلها بترتيب جديد. النتيجة تُحفظ، وتُضاف إلى نقاطك عند النجاح.</p>'+
        '<button class="pc-exam-start" data-course="'+c.id+'" type="button">ابدأ الامتحان</button></div>';
    }
    if(!ex.submitted){
      var body = qs.map(function(q, qi){
        var opts = q.o.map(function(o, oi){
          var on = ex.answers[qi] === oi ? ' on' : '';
          return '<button class="pc-exq-opt'+on+'" data-course="'+c.id+'" data-q="'+qi+'" data-opt="'+oi+'" type="button">'+o+'</button>';
        }).join('');
        return '<div class="pc-exq"><div class="pc-exq-t">'+(qi+1)+'. '+q.q+'</div><div class="pc-exq-o">'+opts+'</div></div>';
      }).join('');
      var answered = Object.keys(ex.answers||{}).length;
      return '<div class="pc-exam is-open" data-course="'+c.id+'">'+head+body+
        '<div class="pc-exam-foot"><span class="pc-exam-progress">أجبت '+answered+' من '+qs.length+'</span>'+
        '<button class="pc-exam-submit" data-course="'+c.id+'" type="button"'+(answered<qs.length?' disabled':'')+'>صحّح الامتحان</button></div></div>';
    }
    var ok = ex.score >= pass;
    var res = '<div class="pc-exam-result'+(ok?' ok':' no')+'">'+
      (ok?'نجحت في امتحان المسار':'لم تصل إلى حد النجاح بعد')+
      ' · '+ex.score+' من '+ex.total+'</div>';
    var cert = ok ? certificate(c, ex) : '';
    return '<div class="pc-exam is-done" data-course="'+c.id+'">'+head+res+
      '<div class="pc-exam-foot"><button class="pc-exam-retry" data-course="'+c.id+'" type="button">أعد الامتحان</button></div>'+cert+'</div>';
  }

  function certificate(c, ex){
    var name = learnerName();
    return '<div class="pc-cert" id="cert-'+c.id+'">'+
      '<div class="pc-cert-in">'+
        '<div class="pc-cert-top">شهادة إتمام</div>'+
        '<div class="pc-cert-name">'+(name ? name.replace(/[<>&]/g,'') : 'اكتب اسمك في الحقل أدناه')+'</div>'+
        '<div class="pc-cert-line">أتمّ مسار</div>'+
        '<div class="pc-cert-course">'+c.title+'</div>'+
        '<div class="pc-cert-meta">النتيجة '+ex.score+' من '+ex.total+' · '+(ex.date||'')+' · أكاديمية بر عنخ</div>'+
        '<div class="pc-cert-seal" aria-hidden="true">𓂀</div>'+
      '</div>'+
      '<div class="pc-cert-tools">'+
        '<label>اسم الشهادة <input class="pc-cert-input" data-course="'+c.id+'" type="text" value="'+(name?name.replace(/"/g,'&quot;'):'')+'" placeholder="اكتب اسمك كما تريده في الشهادة" maxlength="60"></label>'+
        '<button class="pc-cert-print" data-course="'+c.id+'" type="button">طباعة الشهادة</button>'+
      '</div>'+
    '</div>';
  }

  function render(){
    var done = totalDone(), total = totalLessons();
    var sum = document.getElementById('paCourseStats');
    if(sum) sum.textContent = 'أكملت ' + done + ' من ' + total + ' درسًا';

    root.innerHTML = data.map(function(c){
      var s = st(c.id);
      var pct = Math.round(s.done.length / c.lessons.length * 100);
      var lessons = c.lessons.map(function(L, i){
        var isDone = s.done.indexOf(i) >= 0;
        var answered = s.ex[i];
        var opts = L.ex.o.map(function(o, oi){
          var cls = '';
          if(answered !== undefined){
            if(oi === L.ex.a) cls = ' ok';
            else if(oi === answered) cls = ' no';
          }
          return '<button class="pc-opt'+cls+'" data-course="'+c.id+'" data-lesson="'+i+'" data-opt="'+oi+'" type="button"'+(answered!==undefined?' disabled':'')+'>'+o+'</button>';
        }).join('');
        var fb = answered !== undefined ? '<div class="pc-fb">'+(answered === L.ex.a ? '✔ إجابة صحيحة. ' : '✘ الإجابة الصحيحة: '+L.ex.o[L.ex.a]+'. ')+L.ex.why+'</div>' : '';
        return '<article class="pc-lesson'+(isDone?' is-done':'')+'" data-lesson="'+i+'">'+
          '<div class="pc-lhead"><span class="pc-lnum">'+(i+1)+'</span><h4>'+L.t+'</h4></div>'+
          L.p.map(function(par){ return '<p class="pc-par">'+par+'</p>'; }).join('')+
          '<p class="pc-src">المصدر: '+L.src+'</p>'+
          '<div class="pc-ex"><div class="pc-q">تمرين · '+L.ex.q+'</div><div class="pc-opts">'+opts+'</div>'+fb+'</div>'+
          '<button class="pc-done'+(isDone?' is-done':'')+'" data-course="'+c.id+'" data-lesson="'+i+'" type="button">'+(isDone?'✓ درس مكتمل':'علّم الدرس كمكتمل')+'</button>'+
        '</article>';
      }).join('');
      return '<section class="pc-course" data-course="'+c.id+'">'+
        '<div class="pc-chead">'+
          '<div class="pc-cmeta"><span class="pc-level">'+c.level+'</span><span class="pc-mins">'+c.mins+' دقيقة</span><span class="pc-count">'+c.lessons.length+' دروس</span></div>'+
          '<h3>'+c.title+'</h3><p class="pc-summary">'+c.summary+'</p>'+
          '<div class="pc-bar"><i style="width:'+pct+'%"></i></div><span class="pc-pct">'+pct+'%</span>'+
          '<button class="pc-toggle" data-course="'+c.id+'" type="button">'+(openCourses[c.id]?'إخفاء المسار':(pct?'أكمل المسار':'ابدأ المسار'))+'</button>'+
        '</div>'+
        '<div class="pc-lessons"'+(openCourses[c.id]?'':' hidden')+'>'+lessons+'</div>'+
        examBlock(c, s)+
      '</section>';
    }).join('');
  }

  root.addEventListener('click', function(e){
    var t = e.target;
    if(!t || t.tagName !== 'BUTTON') return;
    if(t.classList.contains('pc-toggle')){
      var body = t.closest('.pc-course').querySelector('.pc-lessons');
      body.hidden = !body.hidden;
      var cid0 = t.getAttribute('data-course');
      openCourses[cid0] = !body.hidden;
      t.textContent = body.hidden ? (st(cid0).done.length ? 'أكمل المسار' : 'ابدأ المسار') : 'إخفاء المسار';
      if(!body.hidden){
        var cs = null; for(var q=0;q<data.length;q++){ if(data[q].id === cid0){ cs = data[q]; break; } }
        var first = 0; if(cs){ while(first < cs.lessons.length - 1 && st(cid0).done.indexOf(first) >= 0) first++; }
        setLast(cid0, first); save();
      }
      return;
    }
    if(t.classList.contains('pc-opt')){
      var cid = t.getAttribute('data-course'), li = +t.getAttribute('data-lesson'), oi = +t.getAttribute('data-opt');
      var s = st(cid);
      if(s.ex[li] !== undefined) return;
      var sy = window.scrollY; s.ex[li] = oi; setLast(cid, li); save(); render(); window.scrollTo(0, sy);
      /* نتيجة التمرين تُرسل مرة واحدة عند إكمال التمرين: (عدد الصحيح، عدد الأسئلة)، لا لكل سؤال */
      var course = null, lesson = null;
      for (var ci = 0; ci < data.length; ci++) { if (data[ci].id === cid) { course = data[ci]; break; } }
      if (course && course.lessons[li]) lesson = course.lessons[li];
      if (lesson && !s.awarded[li] && window.PA_GATE && window.PA_GATE.awardQuiz) {
        var qs = lesson.ex.qs || [lesson.ex];
        var total = qs.length, correct = 0;
        for (var qi = 0; qi < qs.length; qi++) { if (qs[qi].a === oi) correct++; }
        s.awarded[li] = 1; save();
        window.PA_GATE.awardQuiz(correct, total);
      }
      return;
    }
    if(t.classList.contains('pc-exam-start')){
      var ce = t.getAttribute('data-course'); var se = st(ce);
      se.exam = {answers:{}, submitted:false}; save(); render();
      var card = document.querySelector('.pc-course[data-course="'+ce+'"]');
      if(card) card.scrollIntoView({block:'start', behavior:'smooth'});
      return;
    }
    if(t.classList.contains('pc-exq-opt')){
      var cq = t.getAttribute('data-course'), qi = +t.getAttribute('data-q'), qo = +t.getAttribute('data-opt');
      var sq = st(cq); if(!sq.exam || sq.exam.submitted) return;
      var syq = window.scrollY; sq.exam.answers[qi] = qo; save(); render(); window.scrollTo(0, syq);
      return;
    }
    if(t.classList.contains('pc-exam-submit')){
      var cs = t.getAttribute('data-course'); var ss = st(cs); var cx = ss.exam;
      if(!cx || cx.submitted) return;
      var cobj = null; for(var k=0;k<data.length;k++){ if(data[k].id===cs){ cobj=data[k]; break; } }
      if(!cobj) return;
      var qlist = examQuestions(cobj), correct = 0;
      for(var z=0; z<qlist.length; z++){ if(cx.answers[z] === qlist[z].a) correct++; }
      cx.submitted = true; cx.score = correct; cx.total = qlist.length;
      try { cx.date = new Date().toLocaleDateString('ar-EG',{year:'numeric',month:'long',day:'numeric'}); } catch(e){ cx.date = ''; }
      save();
      if(!cx.awarded && window.PA_GATE && window.PA_GATE.awardQuiz){
        cx.awarded = 1; save(); window.PA_GATE.awardQuiz(correct, qlist.length);
      }
      render();
      return;
    }
    if(t.classList.contains('pc-exam-retry')){
      var cr = t.getAttribute('data-course'); var sr = st(cr); sr.exam = null; save(); render(); return;
    }
    if(t.classList.contains('pc-cert-print')){ window.print(); return; }
    if(t.classList.contains('pc-done')){
      var c2 = t.getAttribute('data-course'), l2 = +t.getAttribute('data-lesson');
      var s2 = st(c2);
      var k = s2.done.indexOf(l2);
      if(k >= 0) s2.done.splice(k,1); else s2.done.push(l2);
      setLast(c2, l2); var sy2 = window.scrollY; save(); render(); window.scrollTo(0, sy2);
      return;
    }
  });

  root.addEventListener('input', function(e){
    var t = e.target;
    if(!t || !t.classList || !t.classList.contains('pc-cert-input')) return;
    state.__name = t.value.trim(); save();
    var cid = t.getAttribute('data-course');
    var cert = document.getElementById('cert-'+cid);
    if(cert){
      var nm = cert.querySelector('.pc-cert-name');
      if(nm) nm.textContent = state.__name || 'اكتب اسمك في الحقل أدناه';
    }
  });

  var reset = document.getElementById('paCourseReset');
  if(reset) reset.addEventListener('click', function(){
    state = {}; last = null; save(); render();
  });

  render();
  if(gate() && gate().ready && gate().ready()) pull();
})();
