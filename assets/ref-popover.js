/* Reference popover — one component for the whole site.
 *
 * A citation marker is a plain anchor: <a href="#4">[4]</a> or <a href="#r1">[1]</a>.
 * Clicking it jumps to the bottom of the page, away from the sentence being read. This
 * opens the reference where the marker is instead: the source, its text and its link, in
 * a card beside the marker. The jump is stopped and the URL does not change; a link typed
 * straight into the address bar (#4) still lands on the reference list, because the hash
 * is intercepted on click only.
 *
 * The content is read from the reference element itself (<li id="r1">): nothing is copied
 * into this file, so a corrected reference corrects the card.
 *
 * Close: the X, Escape, or a click anywhere outside. Focus returns to the marker.
 */
(function () {
  'use strict';

  var ID = 'refpop';
  var open = null;

  /* Pages with no marker have nothing to open: leave without adding a style or a listener. */
  if (!anyMarker()) return;

  var CSS = [
    '.refpop{position:absolute;z-index:80;box-sizing:border-box;width:370px;max-width:calc(100vw - 20px);',
    'padding:11px 13px 12px;background:linear-gradient(180deg,#0b2136 0%,#071624 100%);',
    'border:1px solid rgba(216,181,107,.55);border-radius:10px;box-shadow:0 12px 30px rgba(0,0,0,.6);',
    'direction:rtl;text-align:right;font-family:inherit;',
    'opacity:0;transform:translateY(3px);transition:opacity 110ms ease-out,transform 110ms ease-out}',
    '.refpop.rp-in{opacity:1;transform:none}',
    '.refpop .refpop-x{position:absolute;inset-inline-start:8px;top:8px;width:23px;height:23px;padding:0;',
    'display:grid;place-items:center;background:transparent;color:#e9d49a;cursor:pointer;',
    'border:1px solid rgba(216,181,107,.45);border-radius:6px}',
    '.refpop .refpop-x svg{width:13px;height:13px;display:block}',
    '.refpop .refpop-x:hover{background:rgba(216,181,107,.14)}',
    '.refpop .refpop-x:focus-visible,.refpop .refpop-link:focus-visible{outline:2px solid #e8c877;outline-offset:2px}',
    '.refpop .refpop-src{color:#f2dca0;font-size:13px;font-weight:700;line-height:1.6;',
    'margin:0 30px 7px 0;padding-bottom:7px;border-bottom:1px solid rgba(216,181,107,.18)}',
    '.refpop .refpop-body{color:#cfc7b4;font-size:12.5px;line-height:1.75;margin:0;overflow-wrap:anywhere}',
    '.refpop .refpop-body + .refpop-body{margin-top:7px}',
    '.refpop .refpop-link{color:#e8c877;text-decoration:underline;text-decoration-thickness:1px;',
    'text-underline-offset:2px;overflow-wrap:anywhere}',
    '.refpop .refpop-link::after{content:"\\2197";font-size:11px;margin-inline-start:3px;display:inline-block}',
    '@media(max-width:519px){.refpop{width:calc(100vw - 20px);max-height:50vh;overflow:auto}}',
    '@media(min-width:520px){.refpop{width:360px;max-height:60vh;overflow:auto}}'
  ].join('');

  function ensureStyle() {
    if (document.getElementById(ID + '-css')) return;
    var st = document.createElement('style');
    st.id = ID + '-css';
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  /* Pages carry two id families: id="4" and id="r1". A marker may point at either. */
  function target(id) {
    var el = document.getElementById(id);
    if (el) return el;
    if (id.charAt(0) === 'r') return document.getElementById(id.slice(1));
    return document.getElementById('r' + id);
  }

  function plain(el) { return (el.textContent || '').replace(/\s+/g, ' ').trim(); }

  /* A marker is «[4]» pointing at a reference entry. A section link (#s2) or the nav
     (#home) is not, and must keep its normal jump. */
  function isMarker(a, ref) {
    /* Both must hold, or the link keeps its normal jump: the marker points at a list item
       (5515 markers across the 300 pages all point at an <li>; none points at a section or
       a table row), and it reads as a citation token. Two token shapes exist on the site:
       «[4]» / «[م18]» / «[1a]» on the king pages, and a bare numeral «1» / «8» inside
       <sup class="cn"> on the site pages (/sites/…, 280 of them on Giza alone). The bare
       numeral is only a marker inside that sup — a stray «2» elsewhere is not a citation. */
    if (!ref || ref.tagName !== 'LI') return false;
    var t = plain(a);
    if (/^\[[^\]]{1,6}\]$/.test(t)) return true;
    return /^[0-9\u0660-\u0669]{1,3}$/.test(t) && !!(a.closest && a.closest('sup.cn'));
  }

  function anyMarker() {
    var links = document.querySelectorAll('a[href^="#"]');
    for (var i = 0; i < links.length; i++) {
      var id = links[i].getAttribute('href').slice(1);
      if (id && isMarker(links[i], target(id))) return true;
    }
    return false;
  }

  /* The link the reader gets, not the one the page happens to store: a Hindawi PDF URL
     opens the book page once the links are unified, so the card shows that one and the
     text under it is the same string. */
  function shownLink(href) {
    var m = href.match(/^https?:\/\/(?:downloads\.)?hindawi\.org\/books\/(\d+)(?:\.pdf)?\/?$/);
    if (m) return 'https://hindawi.org/books/' + m[1];
    return href;
  }

  /* «[4] مصر الرقمية للجامعات (كلية لندن الجامعية UCL), «Narmer» …» -> «مصر الرقمية للجامعات …» */
  function sourceName(text) {
    var t = text.replace(/^\s*\[\d+\]\s*/, '');
    var cut = t.search(/[،,:]/);
    var name = cut > 3 ? t.slice(0, cut) : t.slice(0, 60);
    return name.replace(/[،,:]\s*$/, '').trim() || t.slice(0, 60);
  }

  function content(el) {
    var all = plain(el).replace(/^\s*\[\d+\]\s*/, '');
    var src = sourceName(plain(el));
    var text = all;
    if (text.indexOf(src) === 0) text = text.slice(src.length).replace(/^[\s،,:]+/, '');

    /* The reference line repeats its URL as visible text; the card shows it as the link,
       so the plain copy is dropped instead of printed twice. */
    var a = el.querySelector('a[href]');
    if (a) {
      var label = plain(a);
      if (label) text = text.split(label).join(' ');
      var href = a.getAttribute('href') || '';
      if (href.charAt(0) !== '#') {
        var bare = href.replace(/^https?:\/\//, '').replace(/\/$/, '');
        if (bare) text = text.split(bare).join(' ');
        text = text.split(href).join(' ');
      }
      text = text.replace(/\s+/g, ' ').replace(/[\s:،,]+$/, '').trim();
    }
    return { src: src, text: text || all, href: a && a.getAttribute('href') ? shownLink(a.getAttribute('href')) : '' };
  }

  function close(returnFocus) {
    if (!open) return;
    var marker = open.marker;
    marker.setAttribute('aria-expanded', 'false');
    marker.removeAttribute('aria-controls');
    open.card.remove();
    open = null;
    if (returnFocus && marker.focus) marker.focus();
  }

  function place(card, marker) {
    var r = marker.getBoundingClientRect();
    var vw = document.documentElement.clientWidth;
    var vh = document.documentElement.clientHeight;
    var w = card.offsetWidth;
    var h = card.offsetHeight;
    var pad = 10;
    var sx = window.pageXOffset;
    var sy = window.pageYOffset;
    var left, top;

    if (vw < 520) {
      /* under the marker, pinned inside the screen */
      left = r.left + sx;
      top = r.bottom + sy + 8;
      if (left + w > sx + vw - pad) left = sx + vw - w - pad;
      if (left < sx + pad) left = sx + pad;
      if (top + h > sy + vh - pad) {
        var above = r.top + sy - h - 8;
        top = above > sy + pad ? above : Math.max(sy + pad, sy + vh - h - pad);
      }
    } else {
      /* beside the marker: right of it if there is room, otherwise left */
      var rightSide = r.right + sx + 8;
      if (rightSide + w <= sx + vw - pad) left = rightSide;
      else left = Math.max(sx + pad, r.left + sx - w - 8);
      top = r.top + sy;
      if (top + h > sy + vh - pad) top = Math.max(sy + pad, sy + vh - h - pad);
      if (top < sy + pad) top = sy + pad;
    }
    card.style.left = Math.round(left) + 'px';
    card.style.top = Math.round(top) + 'px';
  }

  function show(marker, id) {
    var ref = target(id);
    if (!ref || !isMarker(marker, ref)) return false;
    close(false);
    ensureStyle();

    var data = content(ref);
    var n = id.replace(/^r/, '');

    var card = document.createElement('div');
    card.className = 'refpop';
    card.id = ID + '-' + n;
    card.setAttribute('role', 'dialog');
    card.setAttribute('aria-labelledby', 'rp-t');
    card.setAttribute('data-ref', id);

    var x = document.createElement('button');
    x.className = 'refpop-x';
    x.type = 'button';
    x.setAttribute('aria-label', 'إغلاق');
    x.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" ' +
                  'stroke-linecap="round" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg>';
    x.addEventListener('click', function (e) { e.preventDefault(); close(true); });

    var src = document.createElement('div');
    src.className = 'refpop-src';
    src.id = 'rp-t';
    src.textContent = data.src;

    var body = document.createElement('div');
    body.className = 'refpop-body';
    body.textContent = data.text;

    card.appendChild(x);
    card.appendChild(src);
    card.appendChild(body);

    if (data.href && data.href.charAt(0) !== '#') {
      var wrap = document.createElement('div');
      wrap.className = 'refpop-body';
      var a = document.createElement('a');
      a.className = 'refpop-link';
      a.href = data.href;
      a.target = '_blank';
      a.rel = 'noopener';
      a.textContent = data.href.replace(/^https?:\/\//, '').replace(/\/$/, '');
      wrap.appendChild(a);
      card.appendChild(wrap);
    }

    document.body.appendChild(card);
    place(card, marker);
    marker.setAttribute('aria-expanded', 'true');
    marker.setAttribute('aria-controls', card.id);
    requestAnimationFrame(function () { card.classList.add('rp-in'); });
    open = { card: card, marker: marker };
    return true;
  }

  /* On window, in the capture phase: a page script that also listens for clicks must not
     scroll the page out from under the reader after the card is open. */
  window.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
    if (a) {
      var id = a.getAttribute('href').slice(1);
      if (id && show(a, id)) {
        e.preventDefault();
        e.stopPropagation();
        if (e.stopImmediatePropagation) e.stopImmediatePropagation();
        return;
      }
    }
    if (open && !open.card.contains(e.target)) close(false);
  }, true);

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && open) close(true);
  });

  window.addEventListener('resize', function () {
    if (open) place(open.card, open.marker);
  });
})();
