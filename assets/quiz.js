/* Per Ankh — shared page quiz.
   Reads JSON from <script type="application/json" id="quiz-data"> and renders
   into #qprog / #qbox / #qres. One implementation for every page.

   Data shape:
   {"pass": 12,
    "questions":[{"q":"…","o":["…","…","…","…"],"a":0,"why":"…","sec":"s3","seclabel":"3 — …"}]}
*/
(function () {
  var src = document.getElementById('quiz-data');
  if (!src) return;
  var D;
  try { D = JSON.parse(src.textContent); } catch (e) { return; }
  var Q = (D && D.questions) || [];
  if (!Q.length) return;

  var box = document.getElementById('qbox'),
      prog = document.getElementById('qprog'),
      res = document.getElementById('qres');
  if (!box || !prog || !res) return;

  var N = Q.length;
  var pass = D.pass || Math.ceil(N * 0.8);
  var i = 0, score = 0, missed = [];

  function esc(t) {
    var d = document.createElement('div');
    d.textContent = t == null ? '' : String(t);
    return d.innerHTML;
  }

  function secLine(q) {
    if (!q.seclabel) return '';
    var label = esc(q.seclabel);
    return q.sec
      ? '<a class="qsec" href="#' + esc(q.sec) + '">راجع القسم ' + label + '</a>'
      : '<span class="qsec">راجع القسم ' + label + '</span>';
  }

  function show() {
    res.style.display = 'none';
    box.style.display = '';
    var q = Q[i];
    prog.innerHTML = "<i style='width:" + (i / N * 100) + "%'></i>";
    var h = "<div class='q'><div class='qn'>السؤال " + (i + 1) + " من " + N + "</div>" +
            "<h3>" + esc(q.q) + "</h3>";
    q.o.forEach(function (o, k) {
      h += "<button type='button' class='opt' data-k='" + k + "'>" + esc(o) + "</button>";
    });
    box.innerHTML = h + "<div id='qwhy'></div></div>";
    box.querySelectorAll('.opt').forEach(function (b) {
      b.onclick = function () {
        var k = +b.dataset.k;
        box.querySelectorAll('.opt').forEach(function (x) {
          x.disabled = true;
          if (+x.dataset.k === q.a) x.classList.add('ok');
        });
        if (k !== q.a) {
          b.classList.add('no');
          if (q.seclabel) missed.push({ sec: q.sec, label: q.seclabel });
        } else {
          score++;
        }
        document.getElementById('qwhy').innerHTML =
          "<div class='why'><b>" + (k === q.a ? 'إجابة صحيحة. ' : 'الصحيح هو المميّز بالأخضر. ') +
          "</b>" + esc(q.why) + '</div>' + secLine(q) +
          "<button type='button' class='nx'>" +
          (i < N - 1 ? 'السؤال التالي' : 'عرض النتيجة') + '</button>';
        document.querySelector('#qwhy .nx').onclick = function () {
          i++;
          if (i < N) show(); else fin();
        };
      };
    });
  }

  function fin() {
    box.style.display = 'none';
    prog.innerHTML = "<i style='width:100%'></i>";
    res.style.display = '';
    var ok = score >= pass;
    var uniq = [];
    missed.forEach(function (m) {
      if (!uniq.some(function (u) { return u.label === m.label; })) uniq.push(m);
    });
    function order(m) {
      if (!m.sec || m.sec === 'intro') return 1;
      var n = parseInt(String(m.sec).replace(/\D/g, ''), 10);
      return isNaN(n) ? 999 : n;
    }
    uniq.sort(function (a, b) { return order(a) - order(b); });
    var h = "<div class='sc' dir='ltr'>" + score + ' / ' + N + '</div>' +
            "<p class='qverdict " + (ok ? 'ok' : 'no') + "'>" +
            (ok
              ? 'نجحت. حد النجاح ' + pass + ' من ' + N + '، وأنت قرأت الصفحة بتركيز.'
              : 'لم تصل إلى حد النجاح: ' + pass + ' من ' + N + '. ') + '</p>';
    if (!ok && uniq.length) {
      h += "<div class='qmiss'><b>ارجع إلى:</b><ul>" +
           uniq.map(function (m) {
             var t = 'القسم ' + esc(m.label);
             return '<li>' + (m.sec ? '<a href="#' + esc(m.sec) + '">' + t + '</a>' : t) + '</li>';
           }).join('') +
           '</ul></div>';
    }
    h += "<button class='qagain' type='button'>أعد الاختبار</button>";
    res.innerHTML = h;
    res.querySelector('.qagain').onclick = function () {
      i = 0; score = 0; missed = []; show();
    };
  }

  show();
})();
