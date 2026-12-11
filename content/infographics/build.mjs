#!/usr/bin/env node
/* Per Ankh — infographic language generator.
   Reads data/*.json, writes out/*.svg. No page templates touched. */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, 'out');
fs.mkdirSync(OUT, { recursive: true });
const read = f => JSON.parse(fs.readFileSync(path.join(HERE, 'data', f), 'utf8'));

/* ---------- tokens ---------- */
const C = {
  bg: '#071321', bg2: '#0b1d30', panel: '#10263b', lapis: '#173f68',
  gold: '#d8b56b', gold2: '#f0d79d', goldBright: '#f4dda5', goldDeep: '#9e773b',
  teal: '#55c4b5', malachite: '#237d70', carnelian: '#a84d36',
  papyrus: '#e8d8b5', white: '#f5f1e8', muted: '#a9b7c5',
  ornament: 'rgba(218,184,112,.34)'
};

const AR_DIGITS = '٠١٢٣٤٥٦٧٨٩';
const DIGITS = process.env.PA_DIGITS === 'arabic' ? 'arabic' : 'western';
const num = v => (DIGITS === 'western' ? String(v) : String(v).replace(/[0-9]/g, d => AR_DIGITS[+d]));

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const T = (x, y, cls, text, o = {}) =>
  `<text x="${x}" y="${y}" class="${cls}" text-anchor="${o.anchor || 'start'}" direction="${o.dir || 'rtl'}"${o.extra ? ' ' + o.extra : ''}>${o.raw ? text : esc(text)}</text>`;

/* a number that carries its source, as a circled mark */
const refMark = (x, y, n) => `<g>
  <circle cx="${x}" cy="${y - 3}" r="7.5" fill="${C.bg}" stroke="${C.teal}" stroke-opacity=".55"/>
  ${T(x, y + 0.5, 'ref', num(n), { anchor: 'middle', dir: 'ltr' })}</g>`;

const STYLE = `<style type="text/css"><![CDATA[
.k{font:800 10px 'PAKufi','Noto Kufi Arabic',sans-serif;letter-spacing:.17em;fill:${C.teal}}
.h1c{font:800 21px 'PAKufi','Noto Kufi Arabic',sans-serif;fill:#f0d79d}
.h1{font:800 29px 'PAKufi','Noto Kufi Arabic',sans-serif;fill:${C.gold2}}
.h2{font:800 14px 'PAKufi','Noto Kufi Arabic',sans-serif;fill:${C.gold2}}
.h3{font:800 12.5px 'PAKufi','Noto Kufi Arabic',sans-serif;fill:${C.goldBright}}
.sub{font:400 13px 'Amiri','Noto Naskh Arabic',serif;fill:${C.muted}}
.body{font:400 12.5px 'Amiri','Noto Naskh Arabic',serif;fill:${C.papyrus}}
.small{font:400 10.5px 'Amiri','Noto Naskh Arabic',serif;fill:${C.muted}}
.note{font:400 9.5px 'Amiri','Noto Naskh Arabic',serif;fill:${C.muted};opacity:.85}
.micro{font:400 9px 'Amiri','Noto Naskh Arabic',serif;fill:${C.goldDeep}}
.holder{font:400 10px 'Amiri','Noto Naskh Arabic',serif;fill:${C.papyrus};opacity:.9}
.val{font:800 16px 'PAKufi','Noto Kufi Arabic',sans-serif;fill:${C.goldBright}}
.big{font:800 28px 'PAKufi','Noto Kufi Arabic',sans-serif;fill:${C.goldBright}}
.ref{font:800 8px 'PAKufi','Noto Kufi Arabic',sans-serif;fill:${C.teal}}
.year{font:400 10.5px 'Amiri','Noto Naskh Arabic',serif;fill:${C.teal}}
.lat{font:800 8.5px 'PAKufi','Noto Kufi Arabic',sans-serif;letter-spacing:.14em;fill:${C.goldDeep}}
]]></style>`;

const DEFS = `<defs>
  <linearGradient id="bgGrad" x1="0" y1="0" x2="0.35" y2="1">
    <stop offset="0" stop-color="${C.bg2}"/><stop offset="0.55" stop-color="#0a1b2c"/><stop offset="1" stop-color="${C.bg}"/>
  </linearGradient>
  <pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="7" stroke="${C.carnelian}" stroke-width="1.6" stroke-opacity=".75"/>
  </pattern>
  <pattern id="hatchSoft" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="9" stroke="${C.carnelian}" stroke-width="1.1" stroke-opacity=".5"/>
  </pattern>
</defs>`;

function frame(W, H) {
  return `
  <rect x="0" y="0" width="${W}" height="${H}" rx="18" fill="url(#bgGrad)"/>
  <rect x="11.5" y="11.5" width="${W - 23}" height="${H - 23}" rx="12" fill="none" stroke="${C.ornament}" stroke-width="1" stroke-opacity=".55"/>
  <rect x=".5" y=".5" width="${W - 1}" height="${H - 1}" rx="18" fill="none" stroke="${C.goldDeep}" stroke-opacity=".55"/>`;
}

function head(W, kicker, title, sub) {
  const rx = W - 52;
  return `
  ${T(rx, 58, 'k', kicker, { dir: 'ltr', anchor: 'end' })}
  ${T(rx, 104, 'h1', title)}
  ${T(rx, 132, 'sub', sub)}
  <line x1="${rx - 260}" y1="150" x2="${rx}" y2="150" stroke="${C.goldDeep}" stroke-opacity=".65" stroke-width="1"/>`;
}

/* one source per line: citation, then the link in a dimmer run */
function sourceBlock(x, y, sources) {
  const twoCol = sources.length > 2;
  let s = `<g>${T(x, y, 'lat', 'SOURCES', { dir: 'ltr', anchor: 'end' })}`;
  sources.forEach((src, i) => {
    const col = twoCol ? i % 2 : 0;
    const row = twoCol ? Math.floor(i / 2) : i;
    const yy = y + 20 + row * 18;
    s += T(x - col * 592, yy, 'small', `${num(src.n)}  ${esc(src.text)}  —  <tspan class="micro" direction="ltr">${esc(src.url)}</tspan>`, { raw: true });
  });
  return s + '</g>';
}

function legendItem(x, y, swatch, label) {
  return `<g>${swatch(x, y)}${T(x - 30, y + 4, 'small', label)}</g>`;
}

/* =======================================================================
   PIECE 1 — chronology
   ======================================================================= */
function buildChronology() {
  const d = read('chronology.json');
  const W = 1240, H = 760;
  const XL = 58, XR = 1182;
  const { from, to } = d.span;
  const xOf = yr => XR - ((from - yr) * (XR - XL)) / (from - to);
  const AXIS = 372, BAND_Y = 212, BAND_H = 88;
  let defs = '', body = '';

  /* stable era bands (above the axis) */
  d.eras.filter(e => e.kind === 'stable').forEach((e, i) => {
    const x1 = xOf(e.to), x2 = xOf(e.from), w = x2 - x1;
    const gid = `bg${i}`;
    defs += `<linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${x1}" y1="0" x2="${x2}" y2="0">
      <stop offset="0" stop-color="${C.gold}" stop-opacity="0"/>
      <stop offset="0.06" stop-color="${C.gold}" stop-opacity=".14"/>
      <stop offset="0.94" stop-color="${C.gold}" stop-opacity=".14"/>
      <stop offset="1" stop-color="${C.gold}" stop-opacity="0"/></linearGradient>`;
    body += `<rect x="${x1}" y="${BAND_Y}" width="${w}" height="${BAND_H}" fill="url(#${gid})"/>`;
    body += `<line x1="${x1 + 3}" y1="${BAND_Y}" x2="${x2 - 3}" y2="${BAND_Y}" stroke="${C.gold}" stroke-opacity=".42"/>`;
    body += `<line x1="${x1}" y1="${BAND_Y + 10}" x2="${x1}" y2="${BAND_Y + BAND_H - 10}" stroke="${C.gold}" stroke-opacity=".22"/>`;
    const cx = x1 + w / 2;
    body += T(cx, BAND_Y + 32, 'h2', e.name, { anchor: 'middle' });
    body += T(cx, BAND_Y + 54, 'year', e.label, { anchor: 'middle' });
    body += T(cx, BAND_Y + 74, 'small', e.dynasties, { anchor: 'middle' });
    if (e.boundary_note) {
      const tw = 96;
      body += `<rect x="${cx - tw / 2}" y="${BAND_Y + BAND_H + 8}" width="${tw}" height="20" rx="10" fill="${C.carnelian}" fill-opacity=".10" stroke="${C.carnelian}" stroke-opacity=".45"/>`;
      body += `<polygon points="${cx - tw / 2 + 11},${BAND_Y + BAND_H + 18} ${cx - tw / 2 + 15.5},${BAND_Y + BAND_H + 13} ${cx - tw / 2 + 20},${BAND_Y + BAND_H + 18} ${cx - tw / 2 + 15.5},${BAND_Y + BAND_H + 23}" fill="${C.carnelian}"/>`;
      body += T(cx + 6, BAND_Y + BAND_H + 22, 'note', e.boundary_note, { anchor: 'middle' });
    }
  });

  /* axis */
  body += `<line x1="${XL}" y1="${AXIS}" x2="${XR}" y2="${AXIS}" stroke="${C.teal}" stroke-opacity=".55" stroke-width="1.2"/>`;
  [4400, 4000, 3500, 3000, 2500, 2000, 1500, 1000, 500].forEach(t => {
    const x = xOf(t);
    body += `<line x1="${x}" y1="${AXIS - 5}" x2="${x}" y2="${AXIS + 5}" stroke="${C.teal}" stroke-opacity=".45"/>`;
    body += T(x, AXIS - 12, 'year', num(t), { anchor: 'middle', dir: 'ltr' });
  });
  body += T(XL, AXIS + 32, 'small', 'سنة قبل الميلاد', { anchor: 'end' });

  /* transition periods: hatched segments on the axis + staggered callouts */
  const callouts = d.eras.filter(e => e.kind === 'transition').map(e => {
    const x1 = xOf(e.to), x2 = xOf(e.from), w = x2 - x1;
    body += `<rect x="${x1}" y="${AXIS - 8}" width="${w}" height="16" fill="${C.carnelian}" fill-opacity=".18"/>`;
    body += `<rect x="${x1}" y="${AXIS - 8}" width="${w}" height="16" fill="url(#hatch)" stroke="${C.carnelian}" stroke-opacity=".7"/>`;
    return { x: x1 + w / 2, e };
  });

  const CW = 250, CH = 54, rowY = [444, 512];
  const rightEdge = [Infinity, Infinity];
  callouts.sort((a, b) => b.x - a.x).forEach(c => {
    let row = 0;
    if (c.x + CW / 2 > rightEdge[0] - 14) row = 1;
    rightEdge[row] = c.x - CW / 2;
    const px = c.x - CW / 2, py = rowY[row];
    body += `<path d="M ${c.x} ${AXIS + 9} L ${c.x} ${py - 6}" stroke="${C.carnelian}" stroke-opacity=".5" stroke-width="1" fill="none"/>`;
    body += `<circle cx="${c.x}" cy="${AXIS + 9}" r="2.6" fill="${C.carnelian}"/>`;
    body += `<rect x="${px}" y="${py}" width="${CW}" height="${CH}" rx="8" fill="${C.carnelian}" fill-opacity=".07" stroke="${C.carnelian}" stroke-opacity=".45"/>`;
    body += T(px + CW - 14, py + 22, 'h2', c.e.name, { anchor: 'start' });
    body += T(px + CW - 14, py + 41, 'small', `${c.e.label}  ·  ${c.e.dynasties}`, { anchor: 'start' });
  });

  /* legend */
  const ly = 606;
  body += legendItem(XR, ly, (x, y) => `<rect x="${x - 18}" y="${y - 6}" width="18" height="12" fill="${C.gold}" fill-opacity=".16" stroke="${C.gold}" stroke-opacity=".5"/>`, 'عصر مستقر، مداه كما في الموقع');
  body += legendItem(XR - 300, ly, (x, y) => `<rect x="${x - 18}" y="${y - 6}" width="18" height="12" fill="url(#hatch)" stroke="${C.carnelian}" stroke-opacity=".7"/>`, 'عصر انتقالي، حدوده محل خلاف');
  body += legendItem(XR - 610, ly, (x, y) => `<line x1="${x - 18}" y1="${y}" x2="${x}" y2="${y}" stroke="${C.teal}" stroke-opacity=".6"/>`, 'المحور الزمني');
  body += T(XR, 638, 'small', d.note);

  /* reading direction cue, bottom left */
  body += `<g opacity=".85">
    <line x1="${300}" y1="${636}" x2="${72}" y2="${636}" stroke="${C.gold}" stroke-opacity=".35"/>
    <path d="M 84 630 L 72 636 L 84 642" fill="none" stroke="${C.gold}" stroke-opacity=".5"/>
    ${T(312, 640, 'note', 'الزمن يمر من اليمين إلى اليسار', { anchor: 'end' })}</g>`;

  body += sourceBlock(XR, 682, d.sources);

  return svg(W, H, d.title, `${d.title} — ${d.note}`,
    `${DEFS}${defs}${STYLE}${frame(W, H)}${head(W, 'PER ANKH · INFOGRAPHIC 01 — CHRONOLOGY', d.title, 'من نحو 4400 إلى 343 ق.م. · تسع فترات، والتواريخ تقريبية')}${body}`);
}

/* =======================================================================
   PIECE 2 — reign lengths
   ======================================================================= */
function buildReigns() {
  const d = read('reign-lengths.json');
  const W = 1240, H = 848;
  const XR = 1182;                  // label column right edge
  const LAB = 212;
  const BAR_R = XR - LAB;           // bars start here and grow left
  const maxY = 55;
  const px = (BAR_R - 176) / maxY;
  const xOf = v => BAR_R - v * px;
  const AXIS = 198, ROW0 = 244, STEP = 52;
  let body = '';

  /* grid + top axis */
  for (let v = 0; v <= maxY; v += 5) {
    const x = xOf(v);
    body += `<line x1="${x}" y1="${AXIS}" x2="${x}" y2="${ROW0 + STEP * (d.kings.length - 1) + 22}" stroke="${C.teal}" stroke-opacity="${v === 0 ? '.35' : '.09'}" stroke-dasharray="${v === 0 ? '0' : '3 5'}"/>`;
    body += T(x, AXIS - 10, 'year', num(v), { anchor: 'middle', dir: 'ltr' });
  }
  body += T(xOf(maxY) - 8, AXIS + 26, 'small', 'سنة', { anchor: 'end' });
  body += `<line x1="${BAR_R}" y1="${AXIS}" x2="${xOf(maxY)}" y2="${AXIS}" stroke="${C.teal}" stroke-opacity=".5"/>`;

  d.kings.forEach((k, i) => {
    const cy = ROW0 + i * STEP;
    const disputed = k.values.length > 1;
    body += T(XR, cy - 8, 'h2', k.name, { anchor: 'start' });
    body += T(XR, cy + 8, 'small', k.dynasty, { anchor: 'start' });
    if (k.note) body += T(XR, cy + 24, 'note', k.note, { anchor: 'start' });

    if (!disputed) {
      const v = k.values[0], x = xOf(v);
      body += `<rect x="${x}" y="${cy - 10}" width="${BAR_R - x}" height="20" rx="3" fill="${C.teal}" fill-opacity=".18"/>`;
      body += `<rect x="${x}" y="${cy - 10}" width="${BAR_R - x}" height="20" rx="3" fill="none" stroke="${C.teal}" stroke-opacity=".5"/>`;
      body += `<rect x="${x}" y="${cy - 10}" width="2.5" height="20" fill="${C.teal}"/>`;
      body += T(x - 14, cy + 6, 'val', num(v), { anchor: 'end', dir: 'ltr' });
      body += refMark(x - 14 - num(v).length * 11 - 14, cy, k.refs[0]);
    } else {
      const [a, b] = k.values;
      const xa = xOf(a), xb = xOf(b);
      body += `<rect x="${xa}" y="${cy - 10}" width="${BAR_R - xa}" height="20" rx="3" fill="${C.carnelian}" fill-opacity=".16" stroke="${C.carnelian}" stroke-opacity=".45"/>`;
      body += `<rect x="${xb}" y="${cy - 10}" width="${xa - xb}" height="20" fill="url(#hatchSoft)" stroke="${C.carnelian}" stroke-opacity=".45"/>`;
      [[a, k.refs[0], k.holders[0]], [b, k.refs[1], k.holders[1]]].forEach(([v, ref, holder]) => {
        const x = xOf(v);
        body += `<line x1="${x}" y1="${cy - 16}" x2="${x}" y2="${cy + 16}" stroke="${C.carnelian}" stroke-width="1.6"/>`;
        body += `<circle cx="${x}" cy="${cy}" r="4.6" fill="${C.bg}" stroke="${C.carnelian}" stroke-width="2"/>`;
        body += T(x, cy - 22, 'val', num(v), { anchor: 'middle', dir: 'ltr' });
        body += refMark(x + 24, cy - 24, ref);
        body += T(x, cy + 31, 'holder', holder, { anchor: 'middle' });
      });
    }
  });

  const by = ROW0 + STEP * (d.kings.length - 1) + 66;
  body += legendItem(XR, by, (x, y) => `<rect x="${x - 22}" y="${y - 6}" width="22" height="12" fill="${C.teal}" fill-opacity=".18" stroke="${C.teal}" stroke-opacity=".5"/>`, 'قيمة واحدة موثقة');
  body += legendItem(XR - 272, by, (x, y) => `<rect x="${x - 22}" y="${y - 6}" width="22" height="12" fill="url(#hatchSoft)" stroke="${C.carnelian}" stroke-opacity=".5"/>`, 'قيمتان مختلفتان، ولكل قيمة صاحبها');
  body += legendItem(XR - 690, by, (x, y) => `<circle cx="${x - 8}" cy="${y - 4}" r="7.5" fill="${C.bg}" stroke="${C.teal}" stroke-opacity=".55"/>`, 'رقم المرجع');
  body += T(XR, by + 36, 'small', 'الترتيب بحسب طول الحكم لا بحسب التسلسل الزمني. والصفحات التي لم يرد فيها رقم لا تدخل المقارنة.');
  body += sourceBlock(XR, by + 74, d.sources);

  return svg(W, H, d.title, d.sub,
    `${DEFS}${STYLE}${frame(W, H)}${head(W, 'PER ANKH · INFOGRAPHIC 02 — REIGN LENGTHS', d.title, 'بالسنوات · تسعة ملوك من صفحات موثقة')}${body}`);
}

/* =======================================================================
   PIECE 3 — disputed figure
   ======================================================================= */
function buildDispute() {
  const d = read('dispute-intef3.json');
  const W = 1240, H = 800;
  const X0 = 1092, STEPX = 88;
  const xOf = v => X0 - v * STEPX;
  const AXIS = 372;
  const XR = W - 52;
  let body = '';

  body += T(XR, 176, 'small', `${d.subject.dynasty}  ·  ${d.subject.era}  ·  ${d.subject.horus}`);

  /* scale */
  body += `<line x1="${xOf(d.scale.max)}" y1="${AXIS}" x2="${X0}" y2="${AXIS}" stroke="${C.teal}" stroke-opacity=".5"/>`;
  for (let v = 0; v <= d.scale.max; v++) {
    const x = xOf(v);
    body += `<line x1="${x}" y1="${AXIS}" x2="${x}" y2="${AXIS + 6}" stroke="${C.teal}" stroke-opacity=".4"/>`;
    body += T(x, AXIS + 24, 'year', num(v), { anchor: 'middle', dir: 'ltr' });
  }
  body += T(X0 + 18, AXIS + 24, 'micro', d.scale.unit);

  /* the two claims */
  const claims = [...d.claims].sort((a, b) => b.value - a.value);
  claims.forEach(c => {
    const x = xOf(c.value);
    body += `<line x1="${x}" y1="${AXIS - 6}" x2="${x}" y2="${AXIS - 92}" stroke="${C.carnelian}" stroke-width="1.4"/>`;
    body += `<circle cx="${x}" cy="${AXIS - 92}" r="5" fill="${C.carnelian}"/>`;
    body += `<circle cx="${x}" cy="${AXIS - 92}" r="10" fill="none" stroke="${C.carnelian}" stroke-opacity=".45"/>`;
    body += T(x, AXIS - 152, 'big', num(c.value), { anchor: 'middle', dir: 'ltr' });
    body += T(x, AXIS - 184, 'h2', c.holder, { anchor: 'middle' });
    body += T(x, AXIS - 202, 'micro', `${c.page}  ·  مرجع ${num(c.ref)}`, { anchor: 'middle' });
  });

  /* disagreement span */
  const vals = d.claims.map(c => c.value);
  const xa = xOf(Math.min(...vals)), xb = xOf(Math.max(...vals));
  const diff = Math.max(...vals) - Math.min(...vals);
  body += `<line x1="${xa}" y1="${AXIS - 54}" x2="${xb}" y2="${AXIS - 54}" stroke="${C.carnelian}" stroke-opacity=".6" stroke-dasharray="5 4"/>`;
  [xa, xb].forEach(x => {
    body += `<line x1="${x}" y1="${AXIS - 60}" x2="${x}" y2="${AXIS - 48}" stroke="${C.carnelian}" stroke-opacity=".6"/>`;
  });
  body += `<rect x="${(xa + xb) / 2 - 80}" y="${AXIS - 66}" width="160" height="24" rx="12" fill="${C.bg}" stroke="${C.carnelian}" stroke-opacity=".35"/>`;
  body += T((xa + xb) / 2, AXIS - 49, 'small', `يفصل بينهما ${num(diff)} سنوات`, { anchor: 'middle' });

  /* claim cards */
  /* what is not in dispute */
  const sp = { x: 52, y: 210, w: 268, h: 148 };
  body += `<rect x="${sp.x}" y="${sp.y}" width="${sp.w}" height="${sp.h}" rx="10" fill="${C.panel}" fill-opacity=".38" stroke="${C.gold}" stroke-opacity=".16"/>`;
  body += T(sp.x + sp.w - 16, sp.y + 28, 'h3', d.settled.title);
  body += T(sp.x + sp.w - 16, sp.y + 46, 'micro', `مرجع ${num(d.settled.items[0].ref)}`);
  d.settled.items.forEach((it, i) => {
    const yy = sp.y + 76 + i * 46;
    body += T(sp.x + sp.w - 16, yy, 'note', it.label);
    body += T(sp.x + sp.w - 16, yy + 20, 'body', it.value);
  });

  const cardW = 552, cardH = 138, cy = 448;
  const cardX = [XR - cardW, XR - cardW * 2 - 28];
  claims.forEach((c, i) => {
    const x = cardX[i];
    body += `<rect x="${x}" y="${cy}" width="${cardW}" height="${cardH}" rx="10" fill="${C.panel}" fill-opacity=".5" stroke="${C.gold}" stroke-opacity=".2"/>`;
    body += `<rect x="${x + cardW - 3}" y="${cy}" width="3" height="${cardH}" rx="2" fill="${C.carnelian}"/>`;
    body += T(x + cardW - 20, cy + 30, 'h2', c.holder);
    body += T(x + cardW - 20, cy + 48, 'micro', `${c.page} · مرجع ${num(c.ref)}`);
    body += T(x + cardW - 20, cy + 76, 'h3', c.claim);
    wrap(c.argument, cardW - 84, 10.5, (line, k) => {
      body += T(x + cardW - 20, cy + 100 + k * 18, 'small', line);
    });
  });

  /* rule + context */
  const ry = cy + cardH + 44;
  body += `<rect x="${XR - 1130}" y="${ry - 24}" width="1130" height="68" rx="10" fill="${C.gold}" fill-opacity=".05" stroke="${C.gold}" stroke-opacity=".18"/>`;
  body += T(XR - 18, ry, 'small', d.rule);
  body += T(XR - 18, ry + 24, 'small', d.context_line);
  body += sourceBlock(XR, ry + 82, d.sources);

  return svg(W, H, d.title, `${d.title} — ${d.sub}`,
    `${DEFS}${STYLE}${frame(W, H)}${head(W, 'PER ANKH · INFOGRAPHIC 03 — DISPUTED FIGURE', d.title, 'المصدران لا يتفقان، والرقمان معروضان كما هما')}${body}`);
}

/* rough Arabic width estimate + greedy wrap (size in px) */
function wrap(text, maxW, size, emit) {
  const per = 0.44 * size;
  const words = text.split(/\s+/);
  let line = '', k = 0;
  words.forEach(w => {
    const test = line ? line + ' ' + w : w;
    if (test.length * per > maxW && line) { emit(line, k++); line = w; }
    else line = test;
  });
  if (line) emit(line, k++);
}

function svg(W, H, title, desc, inner) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-labelledby="ttl dsc">
<title id="ttl">${esc(title)}</title>
<desc id="dsc">${esc(desc)}</desc>
${inner}
</svg>
`;
}

for (const [name, fn] of [
  ['01-chronology.svg', buildChronology],
  ['02-reign-lengths.svg', buildReigns],
  ['03-dispute-intef3.svg', buildDispute],
  ['02-reign-lengths-compact.svg', buildReignsCompact]
]) {
  const out = fn();
  fs.writeFileSync(path.join(OUT, name), out);
  console.log(name, (out.length / 1024).toFixed(1) + 'KB');
}

/* =======================================================================
   PIECE 2c — reign lengths, compact layout (phones)
   ======================================================================= */
function buildReignsCompact() {
  const d = read('reign-lengths.json');
  const W = 440, H = 900;
  const XR = W - 22, BAR_R = XR - 6;
  const maxY = 55, px = (BAR_R - 46) / maxY;
  const xOf = v => BAR_R - v * px;
  const ROW0 = 176, STEP = 64;
  let body = '';

  d.kings.forEach((k, i) => {
    const cy = ROW0 + i * STEP;
    body += T(XR, cy, 'h3', k.name, { anchor: 'start' });
    body += T(XR, cy + 15, 'note', k.dynasty, { anchor: 'start' });
    if (k.note) body += T(XR - 116, cy + 15, 'note', k.note, { anchor: 'start' });

    if (k.values.length === 1) {
      const v = k.values[0], x = xOf(v);
      body += `<rect x="${x}" y="${cy + 24}" width="${BAR_R - x}" height="9" rx="2" fill="${C.teal}" fill-opacity=".2" stroke="${C.teal}" stroke-opacity=".5"/>`;
      body += `<rect x="${x}" y="${cy + 24}" width="2" height="9" fill="${C.teal}"/>`;
      body += T(x - 8, cy + 33, 'val', num(v), { anchor: 'end', dir: 'ltr' });
      body += refMark(x - 10 - num(v).length * 10 - 12, cy + 29, k.refs[0]);
    } else {
      const [a, b] = k.values, xa = xOf(a), xb = xOf(b);
      body += `<rect x="${xa}" y="${cy + 24}" width="${BAR_R - xa}" height="9" rx="2" fill="${C.carnelian}" fill-opacity=".18"/>`;
      body += `<rect x="${xb}" y="${cy + 24}" width="${xa - xb}" height="9" fill="url(#hatchSoft)"/>`;
      [a, b].forEach(v => {
        const x = xOf(v);
        body += `<circle cx="${x}" cy="${cy + 28}" r="4" fill="${C.bg}" stroke="${C.carnelian}" stroke-width="2"/>`;
      });
      /* one line under the bar: both values, each with its holder */
      body += T(XR - 6, cy + 50, 'holder', `${k.holders[0]}: ${num(a)}  ·  ${k.holders[1]}: ${num(b)}`, { anchor: 'start' });
    }
  });

  const by = ROW0 + STEP * d.kings.length + 4;
  body += legendItem(XR, by, (x, y) => `<rect x="${x - 16}" y="${y - 5}" width="16" height="10" fill="${C.teal}" fill-opacity=".2" stroke="${C.teal}" stroke-opacity=".5"/>`, 'قيمة واحدة موثقة');
  body += legendItem(XR - 196, by, (x, y) => `<rect x="${x - 16}" y="${y - 5}" width="16" height="10" fill="url(#hatchSoft)" stroke="${C.carnelian}" stroke-opacity=".5"/>`, 'قيمتان، ولكل قيمة صاحبها');
  body += T(XR, by + 30, 'note', 'الترتيب بحسب طول الحكم. والصفحات التي لم يرد فيها رقم لا تدخل المقارنة.');
  body += T(XR, by + 60, 'lat', 'SOURCES', { dir: 'ltr', anchor: 'end' });
  d.sources.forEach((src, i) => {
    body += T(XR, by + 78 + i * 16, 'micro', `${num(src.n)}  ${src.text}`, { extra: 'fill="#a9b7c5"' });
  });

  return svg(W, H, d.title + ' — نسخة الجوال', d.sub,
    `${DEFS}${STYLE}${frame(W, H)}${T(XR, 44, 'k', 'PER ANKH · INFO 02 — COMPACT', { dir: 'ltr', anchor: 'end' })}
     ${T(XR, 84, 'h1c', d.title)}${T(XR, 106, 'sub', 'بالسنوات · تسعة ملوك من صفحات موثقة')}
     <line x1="${XR - 180}" y1="120" x2="${XR}" y2="120" stroke="${C.goldDeep}" stroke-opacity=".65"/>${body}`);
}
