/* ==========================================================================
   بر عنخ — محرك الحركة / Per Ankh motion runtime v1
   No dependencies. Two jobs only:
   1) a scene is a pure function of time  t -> visual state   (so it can be
      frozen, seeked and inspected frame by frame), driven by one rAF loop
      that stops when the scene ends or the tab is hidden;
   2) reveals are CSS transitions gated by IntersectionObserver, once.
   Reduced motion: every scene jumps to its end state; nothing animates.
   ========================================================================== */
(function () {
  'use strict';
  var root = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  var PM = { scenes: [], ease: {} };

  PM.ease.linear = function (p) { return p; };
  PM.ease.out = function (p) { return 1 - Math.pow(1 - p, 3); };
  PM.ease.out2 = function (p) { return 1 - (1 - p) * (1 - p); };
  PM.ease.inOut = function (p) { return p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2; };
  PM.clamp = function (v, a, b) { return v < a ? a : (v > b ? b : v); };
  PM.prog = function (t, start, dur) { return PM.clamp((t - start) / dur, 0, 1); };

  PM.reduced = function () {
    var f = root.getAttribute('data-pm-reduce');
    if (f === '1') return true;
    if (f === '0') return false;
    return !!mq.matches;
  };

  /* ---- a scene: t -> state ---- */
  PM.scene = function (o) {
    var s = {
      el: o.el, total: o.total || 1, onTime: o.onTime,
      state: 'idle', t: 0, raf: 0, start: 0, elapsed: 0
    };
    function frame(now) {
      if (!s.start) s.start = now - s.elapsed;
      var t = now - s.start;
      if (t >= s.total) { s.elapsed = s.total; s.t = s.total; s.onTime(s.total); s.state = 'done'; return; }
      s.elapsed = t; s.t = t; s.onTime(t);
      s.raf = requestAnimationFrame(frame);
    }
    s.play = function () {
      if (s.state === 'playing' || s.state === 'done') return s;
      if (PM.reduced()) return s.seek(s.total);
      s.state = 'playing'; s.start = 0; s.elapsed = 0;
      s.raf = requestAnimationFrame(frame);
      return s;
    };
    s.pause = function () {
      if (s.state !== 'playing') return s;
      cancelAnimationFrame(s.raf); s.state = 'paused';
      return s;
    };
    s.seek = function (t) {
      cancelAnimationFrame(s.raf);
      s.t = PM.clamp(t, 0, s.total);
      s.elapsed = s.t;
      s.onTime(s.t);
      s.state = s.t >= s.total ? 'done' : 'seek';
      return s;
    };
    s.reset = function () { cancelAnimationFrame(s.raf); s.state = 'idle'; s.elapsed = 0; s.t = 0; s.onTime(0); return s; };
    PM.scenes.push(s);
    return s;
  };

  /* ---- reveals + scene triggers ---- */
  function sceneById(id) {
    for (var i = 0; i < PM.scenes.length; i++) if (PM.scenes[i].el && PM.scenes[i].el.id === id) return PM.scenes[i];
    return null;
  }

  PM.seekParam = function () {
    var m = /[?&#]t=(\d+)/.exec(location.href);
    return m ? parseInt(m[1], 10) : null;
  };

  PM.boot = function () {
    var nodes = [].slice.call(document.querySelectorAll('[data-pm],[data-pm-scene]'));
    var forced = PM.seekParam();
    var io = ('IntersectionObserver' in window) ? new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('pm-in');
        var s = sceneById(e.target.getAttribute('data-pm-scene'));
        if (s) s.play();
        io.unobserve(e.target);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -8% 0px' }) : null;

    nodes.forEach(function (n) {
      var s = sceneById(n.getAttribute('data-pm-scene'));
      if (forced !== null || PM.reduced()) {
        n.classList.add('pm-in');
        if (s) s.seek(forced !== null ? forced : s.total);
        return;
      }
      if (io) io.observe(n);
      else { n.classList.add('pm-in'); if (s) s.play(); }
    });

    document.addEventListener('visibilitychange', function () {
      PM.scenes.forEach(function (s) {
        if (document.hidden) s.pause();
        else if (s.state === 'paused') s.play();
      });
    });

    if (/[?&]perf=1/.test(location.href)) PM.measureAll();
  };

  /* ---- dev measurement: real frame deltas while a scene runs ---- */
  PM.measure = function (s) {
    return new Promise(function (res) {
      var frames = [], longs = [], last = 0, start = 0;
      if (window.PerformanceObserver) {
        try {
          new PerformanceObserver(function (l) { l.getEntries().forEach(function (e) { longs.push(Math.round(e.duration)); }); })
            .observe({ type: 'longtask', buffered: true });
        } catch (e) { /* older engines */ }
      }
      s.seek(0);
      s.play();
      function f(now) {
        if (!start) { start = now; last = now; }
        frames.push(now - last); last = now;
        if (now - start < s.total) requestAnimationFrame(f);
        else {
          var sorted = frames.slice().sort(function (a, b) { return a - b; });
          var q = function (p) { return Math.round(sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))] * 10) / 10; };
          var out = {
            scene: s.el ? s.el.id : '', total: s.total, frames: frames.length,
            p50: q(0.5), p95: q(0.95), max: Math.round(sorted[sorted.length - 1] * 10) / 10,
            over20: frames.filter(function (x) { return x > 20; }).length,
            longTasks: longs
          };
          window.__paPerf = window.__paPerf || []; window.__paPerf.push(out);
          var box = document.getElementById('pm-perf');
          if (box) {
            box.classList.add('on');
            box.textContent += (box.textContent ? '\n' : '') + out.scene + '  p50 ' + out.p50 + 'ms  p95 ' + out.p95 +
              'ms  max ' + out.max + 'ms  >20ms ' + out.over20 + '/' + out.frames + '  longtasks ' + (out.longTasks.length || 0);
          }
          res(out);
        }
      }
      requestAnimationFrame(f);
    });
  };

  PM.measureAll = function () {
    var i = 0;
    (function next() {
      if (i >= PM.scenes.length) return;
      var s = PM.scenes[i++];
      PM.measure(s).then(next);
    })();
  };


  /* ---- v2: bind to real markup without inventing any ---- */
  PM.stagger = function (el, cap, step) {
    if (!el) return el;
    cap = cap || 8; step = step || 40;
    var kids = [].slice.call(el.children);
    kids.forEach(function (k, i) { k.style.setProperty('--pm-d', (i < cap ? i * step : cap * step) + 'ms'); });
    el.setAttribute('data-pm-stagger', '');
    if (PM.reduced()) el.classList.add('pm-in');
    return el;
  };
  PM.reveal = function (sel) {
    var els = typeof sel === 'string' ? document.querySelectorAll(sel) : [sel];
    [].forEach.call(els, function (e) { if (e) e.setAttribute('data-pm-reveal', ''); });
    return els;
  };


  /* 3D stage: poster until the viewer starts, then the frame appears. No spin. */
  PM.stage = function (el) {
    if (!el) return el;
    el.setAttribute('data-pm', 'stage');
    return el;
  };
  PM.startStage = function (el) {
    if (!el) return el;
    el.classList.add('pm-live');
    return el;
  };

  window.PM = PM;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', PM.boot);
  else PM.boot();
})();
