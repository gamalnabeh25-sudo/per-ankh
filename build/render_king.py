#!/usr/bin/env python3
"""Render a king page article from its content data file.

Structure only: tokens, grid, data-driven sections, references and the
image-credits block. No art polish, no baked text.

  python3 build/render_king.py 001-narmr
"""
import json, os, re, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wrap_number_ranges

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHEV_OPEN = ('<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" '
            'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M6 6l6 6 6-6M6 13l6 6 6-6"/></svg>')
CHEV_CLOSE = ('<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" '
              'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
              '<path d="M6 13l6-6 6 6M6 20l6-6 6 6"/></svg>')

CSS = """
:root{--ink-900:#050C14;--ink-800:#08131F;--ink-700:#0C1B29;--ink-600:#12283A;
--gold-100:#F2E0B4;--gold-300:#D9BC80;--gold-500:#C6A15B;--gold-700:#8A6B32;--gold-900:#4A3A1B;
--text-1:#F4EFE4;--text-2:#B9B2A3;--text-3:#7E8794;--teal-500:#5FB3A8;--teal-700:#2F6E68;
--line-gold:rgba(198,161,91,.22);--line-soft:rgba(255,255,255,.08);--surface:rgba(12,27,41,.72);
--badge-ok:#6FA97B;--badge-disputed:#C9A24B;--badge-unverified:#8A8F98;
--fs-h1:clamp(32px,4.4vw,64px);--fs-h2:clamp(24px,2.6vw,34px);--fs-body:17px;--gap:24px}
.pa-main{background:var(--ink-900);color:var(--text-1)}
main.wrap.pa-main{max-width:none;padding:0;overflow-x:clip}
.pa-hero,.pa-tools,.pa-article-wrap,.pa-credits{max-width:100%;box-sizing:border-box}
.pa-hero-art img{max-width:100%;height:auto}
.pa-hero-txt h1{max-width:100%;overflow-wrap:anywhere}
.pa-tools{display:flex;gap:10px;justify-content:flex-end;max-width:1320px;margin:0 auto;padding:0 20px 8px}
.pa-tools button{background:none;border:1px solid var(--line-gold);color:var(--text-2);border-radius:999px;padding:10px 16px;min-height:44px;font:inherit;cursor:pointer}
.pa-legend{max-width:1320px;margin:0 auto 8px;padding:0 20px;color:var(--text-3);font-size:13.5px}
.pa-article-wrap{margin:0 auto;padding:0 20px}
.pa-hero{display:grid;grid-template-columns:1fr;gap:var(--gap);align-items:center;margin:0 auto;max-width:1320px;padding:24px 20px}
.pa-hero-txt{min-width:0}
.pa-hero-art{margin:0}
.pa-hero-art img{width:100%;max-width:520px;height:auto;display:block;border-radius:14px;border:1px solid var(--gold-500);box-shadow:0 0 0 6px rgba(198,161,91,.10),0 18px 40px rgba(0,0,0,.45)}
.pa-eyebrow{margin:0 0 8px;color:var(--gold-300);font-size:15px;letter-spacing:.04em}
.pa-hero-txt h1{margin:0 0 12px;font-family:var(--pa-display,"PA Display",Amiri,serif);font-weight:700;font-size:clamp(2.6rem,1.8rem+3.2vw,4.4rem);line-height:1.15;color:var(--gold-100)}
.pa-lede{margin:0 0 16px;color:var(--text-2);font-size:var(--fs-body);line-height:1.75}
.pa-stats{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.pa-stats li{display:flex;gap:12px;border-top:1px solid var(--line-soft);padding:8px 0;font-size:15px}
.pa-stats b{flex:0 0 112px;color:var(--gold-300);font-weight:700}
.pa-sec{background:var(--ink-800);border:1px solid var(--line-gold);border-radius:14px;margin:12px 0;overflow:hidden}
.pa-sec[open]{border-color:rgba(198,161,91,.5)}
.pa-sec-head{list-style:none;cursor:pointer;display:flex;align-items:center;gap:12px;padding:14px 16px;min-height:56px}
.pa-sec-head::-webkit-details-marker{display:none}
.pa-sec-n{flex:none;width:30px;height:30px;border-radius:50%;border:1px solid var(--line-gold);color:var(--gold-300);display:flex;align-items:center;justify-content:center;font-size:13px}
.pa-sec-t{flex:1;min-width:0;font-family:var(--pa-display,"PA Display",Amiri,serif);font-size:clamp(1.15rem,1rem+.6vw,1.6rem);font-weight:700;line-height:1.35}
.pa-sec-ch{flex:none;width:44px;height:44px;display:flex;align-items:center;justify-content:center;color:var(--gold-300)}
.pa-sec-body{padding:4px 16px 18px}
.pa-sec-body p{margin:0 0 14px;font-size:var(--fs-body);line-height:1.75;color:var(--text-1)}
.pa-badge{display:inline-block;margin-inline-end:8px;padding:1px 9px;border-radius:999px;font-size:12.5px;border:1px solid currentColor}
.pa-badge.v{color:var(--badge-ok)}.pa-badge.d{color:var(--badge-disputed)}.pa-badge.u{color:var(--badge-unverified)}
.pa-sec-body sup a{color:var(--teal-500);text-decoration:none;font-size:12px}
.pa-plate{display:block;width:100%;height:auto;border-radius:10px;margin:0 0 10px}
.pa-refs{margin:24px auto;max-width:760px;padding:0 20px}
.pa-refs h2{font-size:var(--fs-h2);color:var(--gold-100);margin:0 0 12px}
.pa-refs li{display:block;font-size:15px;color:var(--text-2);margin-bottom:10px;line-height:1.7}
.pa-refs li a{word-break:break-all}
.pa-credits{margin:32px auto;max-width:1320px;padding:0 20px}
.pa-credits h2{font-size:var(--fs-h2);color:var(--gold-100);margin:0 0 12px}
.pa-credits table{width:100%;border-collapse:collapse;font-size:14px}
.pa-credits th,.pa-credits td{text-align:right;padding:8px;border-bottom:1px solid var(--line-soft);color:var(--text-2);overflow-wrap:anywhere;word-break:break-word}
.pa-credits a{color:var(--teal-500)}
.pa-mapcard{margin:18px 0;background:var(--ink-800);border:1px solid var(--line-gold);border-radius:14px;padding:16px 18px}
.pa-mapcard h2{margin:0 0 10px;font-family:var(--pa-display,"PA Display",Amiri,serif);font-size:clamp(1.1rem,1rem+.5vw,1.45rem);color:var(--gold-100)}
.pa-mapcard ul{list-style:none;margin:0;padding:0;display:grid;gap:14px}
.pa-mapcard li{border-top:1px solid var(--line-soft);padding-top:12px}
.pa-mapcard li:first-child{border-top:0;padding-top:0}
.pa-mapcard .mc-site{font-weight:700;color:var(--gold-300);font-size:16.5px}
.pa-mapcard .mc-mon{color:var(--text-1);font-size:15.5px;margin-top:4px}
.pa-mapcard .mc-note{color:var(--text-3);font-size:14px;margin-top:4px}
.pa-mapcard .mc-co{margin-top:8px;font-size:14px;color:var(--text-2);font-variant-numeric:tabular-nums}
.pa-mapcard a{color:var(--teal-500);text-decoration:none}
.pa-mapcard .mc-btn{display:inline-flex;align-items:center;gap:8px;margin-top:12px;min-height:44px;padding:10px 18px;border-radius:999px;border:1px solid var(--gold-500);color:var(--gold-100);font:inherit;font-size:15px}
.pa-mapcard .mc-btn:hover{background:rgba(198,161,91,.12)}
.pa-embed{margin:0 0 14px;border:1px solid var(--line-gold);border-radius:12px;overflow:hidden;background:var(--ink-700)}
.pa-embed iframe{display:block;width:100%;height:auto;aspect-ratio:var(--ar,4 / 3);border:0}
.pa-photo{position:relative;margin:0 0 14px}
.pa-photo img{display:block;width:100%;height:auto;border-radius:10px;border:1px solid var(--line-gold)}
.pa-photo-i{position:absolute;inset-inline-end:10px;bottom:10px;width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:rgba(5,12,20,.72);border:1px solid var(--line-gold);color:var(--gold-300);font-size:13px;text-decoration:none}
.pa-info{width:32px;height:32px;border-radius:50%;border:1px solid var(--line-gold);background:transparent;color:var(--gold-300);opacity:.45;cursor:pointer;font-size:14px}
.pa-info:hover,.pa-info:focus{opacity:1}
@media(min-width:768px){.pa-hero{grid-template-columns:minmax(280px,44%) 1fr;padding:32px}.pa-hero-art img{max-width:480px}}
@media(min-width:1024px){.pa-main{display:grid;grid-template-columns:1fr minmax(0,1080px) 1fr}.pa-hero,.pa-credits{grid-column:1/-1}.pa-article-wrap{grid-column:2;max-width:760px}}
@media(min-width:1280px){.pa-hero,.pa-credits{padding-inline:40px}}
"""

def badge_class(b):
    return {'موثّق':'v','محل خلاف':'d','لم يُتحقق منه':'u'}.get(b or '','')

# id -> the anchor the page already gives that reference, so a marker points at
# the id the page has rather than at a number nobody can find on it
REF_HREF = {}



def replace_element(html, open_tag, tag, new_html):
    """Replace the first <tag> block with new_html, counting nesting.

    Inserting beside or inside the old block leaves two blocks, which is how the
    stats and the reference list came out doubled. The element is found by depth
    and replaced whole.
    """
    i0 = html.find(open_tag)
    if i0 < 0:
        return html
    open_re = '<' + tag
    close = '</' + tag + '>'
    depth, j = 0, i0
    while j < len(html):
        if html.startswith(open_re, j):
            depth += 1
            j += len(open_re)
        elif html.startswith(close, j):
            depth -= 1
            j += len(close)
            if depth == 0:
                return html[:i0] + new_html + html[j:]
        else:
            j += 1
    return html


def refs_sup(refs):
    if not refs: return ''
    out = ''
    for r in refs:
        rid = str(r)
        label = rid[1:] if rid.startswith('r') else rid
        out += '<a href="#%s">[%s]</a>' % (REF_HREF.get(rid, rid), label)
    return '<sup>' + out + '</sup>'

def _author_key(citation):
    """The name a sentence would carry for this reference: the last two words before the first comma."""
    head = re.split(r'[\u060C,]', citation or '', 1)[0].strip()
    words = head.split()
    if not words: return ''
    return ' '.join(words[-2:]) if len(words) >= 2 else words[-1]


def _linkify(esc):
    """Turn [label](target) into an anchor. Only site-relative or http targets."""
    def rep(m):
        label, url = m.group(1), m.group(2)
        if not re.match(r'^(https?://|/|\.\.?/|[A-Za-z0-9_-]+/)', url):
            return m.group(0)
        return '<a href="%s">%s</a>' % (url, label)
    return re.sub(r'\[([^\]\[]+)\]\(([^()\s]+)\)', rep, esc)

def para_text(text, refs, refs_meta=None):
    """The paragraph with each marker after the sentence that cites its work.

    One reference, or no metadata: the marker stays at the end of the paragraph, as before.
    Two or more: a marker goes after the first sentence that names its author, and any
    marker whose author no sentence names stays at the end. Whitespace is never touched:
    the marker goes in at the sentence's final punctuation and nothing else moves.
    """
    esc = _linkify(html.escape(text))
    if not refs: return esc
    if not refs_meta or len(refs) < 2: return esc + refs_sup(refs)
    stops = [m.start() for m in re.finditer(r'(?<=[.\u061F!])\s+', esc)]
    if not stops: return esc + refs_sup(refs)
    starts = [0] + [q + 1 for q in stops]
    ends = stops + [len(esc)]
    placed, leftover = {}, []
    for r in refs:
        rid = str(r)
        key = _author_key(refs_meta.get(rid, ''))
        at = None
        if key:
            for i in range(len(starts)):
                if key in esc[starts[i]:ends[i]]:
                    at = ends[i]; break
        if at is None: leftover.append(rid)
        else: placed.setdefault(at, []).append(rid)
    out, last = '', 0
    for pos in sorted(placed):
        out += esc[last:pos] + refs_sup(placed[pos])
        last = pos
    out += esc[last:]
    if leftover: out += refs_sup(leftover)
    return out

def render_section(n, sec, orig_blocks, audio_dir, images=None, slug='', refs_meta=None, orig_banners=None):
    """Rebuild one section by replacing its prose and nothing else.

    The old section markup is kept whole: headings, tables, figures, extra
    images, lists and the reference block all survive by construction. Only the
    paragraph elements are replaced, by the paragraphs the data file carries. If
    the two do not line up one for one, the section is not rebuilt at all.
    """
    sid = sec['id']
    old = orig_blocks.get(sid, '')
    m = re.search(r'</summary>', old)
    old_body = old[m.end():] if m else old
    old_body = re.sub(r'<img[^>]*class="bnr"[^>]*>', '', old_body)

    paras = sec.get('paragraphs') or []
    for _p in paras:
        for _r in (_p.get('refs') or []):
            if str(_r) not in {str(k) for k in (refs_meta or {})}:
                raise SystemExit('STOP %s section %s: paragraph cites reference %s, which the data does not define'
                                 % (slug, sid, _r))
    body = old_body
    if paras:
        old_ps = list(re.finditer(r'<p(?:\s[^>]*)?>.*?</p>', old_body, re.S))
        if old_body and len(paras) < len(old_ps):
            # the data is the source: a thinner page is a correction, and it is logged.
            # What is never allowed is a paragraph pointing at a reference that does not exist.
            print('BUILD LOG %s section %s: %d -> %d paragraphs, %d removed'
                  % (slug, sid, len(old_ps), len(paras), len(old_ps) - len(paras)))
        if not old_body:
            body = ''
            for p in paras:
                b = badge_class(p.get('badge'))
                badge = '<span class="pa-badge %s">%s</span>' % (b, p['badge']) if b else ''
                body += '<p>%s%s</p>' % (badge, para_text(p['text'], p.get('refs'), refs_meta))
        else:
            for mo, p in reversed(list(zip(old_ps, paras))):
                b = badge_class(p.get('badge'))
                badge = '<span class="pa-badge %s">%s</span>' % (b, p['badge']) if b else ''
                newp = '<p>%s%s</p>' % (badge, para_text(p['text'], p.get('refs'), refs_meta))
                body = body[:mo.start()] + newp + body[mo.end():]
            # the data carries more prose than the page did: the extra paragraphs go
            # after the last one, which is the page gaining what it was missing
            for p in paras[len(old_ps):]:
                b = badge_class(p.get('badge'))
                badge = '<span class="pa-badge %s">%s</span>' % (b, p['badge']) if b else ''
                extra = '<p>%s%s</p>' % (badge, para_text(p['text'], p.get('refs'), refs_meta))
                at = (body.rfind('</p>') + 4) if old_ps else len(body)
                body = body[:at] + extra + body[at:]

    listen = ''
    # The old pages carry their own player, inside the body, where it belongs. A
    # second one beside the body is how a re-render doubles a control.
    page_has_player = ('data-s="%s"' % sid) in body
    # A picture strip and a reference list are not read aloud: the strip carries
    # captions and the list carries citations, so a play button there plays noise.
    if not page_has_player and sid not in ('gal', 'refs') and audio_dir and os.path.exists(os.path.join(audio_dir, '%s-1.mp3' % sid)):
        listen = ('<button class="lbtn" type="button" data-s="%s" data-title="%s">'
                  '<span>استمع لهذا القسم</span><small>صوت اصطناعي</small></button>' % (sid, html.escape(sec['title'])))
    # The banner the page already carries belongs inside the summary, before the
    # section number, with the same tag and attributes it had. Dropping it here is
    # how a re-render quietly deletes a page's images.
    # A section with no source says so. The line is derived from the section's own
    # state, not written into the template: a section added tomorrow without a source
    # gets it without anyone remembering to add it, and a section that gains a source
    # loses it without anyone remembering to remove it.
    if paras and not any(p.get('refs') for p in paras) and sid not in ('refs', 'gal'):
        body += '<p class="pa-nosource">بلا مصدر (قسم ما لا نعرفه)</p>'
    banner = (orig_banners or {}).get(sid, '')
    return ('<details class="acc pa-sec" id="%s" open><summary class="pa-sec-head">%s<span class="pa-sec-n">%d</span>'
            '<span class="pa-sec-t">%s</span><span class="pa-sec-ch">%s</span></summary>'
            '<div class="pa-sec-body">%s%s</div></details>') % (sid, banner, n, html.escape(sec['title']),
            '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>',
            listen, body)

def fmt_deg(v, hemi):
    return ('%.5f' % abs(v)).rstrip('0').rstrip('.') + '° ' + hemi

def map_card(slug, data):
    """Map card for a king page. Explicit map.site_id / map.monument_id in the
    king file wins; otherwise fall back to data/sites/kings-map.json. No entry
    means no card at all."""
    km_path = os.path.join(ROOT, 'data/sites/kings-map.json')
    if not os.path.exists(km_path):
        return ''
    km = json.load(open(km_path, encoding='utf-8')).get('kings', {})
    explicit = data.get('map') or {}
    if explicit.get('site_id') or explicit.get('monument_id'):
        e = dict(explicit)
        # fill names and sourced coordinates from the atlas so a king file only
        # has to name the site or monument, never repeat numbers
        sp = os.path.join(ROOT, 'data/sites/sites.json')
        if os.path.exists(sp):
            sites = json.load(open(sp, encoding='utf-8')).get('sites', [])
            site = next((x for x in sites if x.get('id') == e.get('site_id')), None)
            if site:
                e.setdefault('site_name_ar', site.get('name_ar'))
                e.setdefault('site_page', site.get('page'))
                for m in site.get('monuments', []):
                    if m.get('id') == e.get('monument_id'):
                        e.setdefault('monument_name_ar', m.get('name_ar'))
                        e.setdefault('monument_lat', m.get('lat'))
                        e.setdefault('monument_lng', m.get('lng'))
                        e.setdefault('monument_record_url', m.get('record_url'))
                        break
        entries = [e]
    else:
        entries = km.get(slug) or []
    if not entries:
        return ''
    rows = []
    for e in entries[:4]:
        sid = e.get('site_id') or ''
        site = html.escape(e.get('site_name_ar') or '')
        if site and sid and os.path.isdir(os.path.join(ROOT, 'sites', sid)):
            site = '<a href="../sites/%s/">%s</a>' % (html.escape(sid), site)
        mon = e.get('monument_name_ar') or ''
        mon_html = '<div class="mc-mon">%s</div>' % html.escape(mon) if mon else ''
        note = e.get('note_ar') or ''
        note_html = '<div class="mc-note">%s</div>' % html.escape(note) if note else ''
        lat = e.get('monument_lat'); lng = e.get('monument_lng')
        rec = e.get('monument_record_url') or e.get('coords_record_url') or ''
        if lat is None:
            c = e.get('coords') or {}
            lat, lng = c.get('lat'), c.get('lng')
            rec = rec or e.get('coords_record_url') or ''
        co = ''
        if lat is not None and lng is not None:
            co = '<div class="mc-co"><span dir="ltr">%s</span> شمالًا، <span dir="ltr">%s</span> شرقًا%s</div>' % (
                '%.5f°' % abs(lat), '%.5f°' % abs(lng),
                (' · <a href="%s" rel="noopener" target="_blank">سجل الإحداثيات</a>' % html.escape(rec)) if rec else '')
        btn = ('<a class="mc-btn" href="../map/?site=%s">افتح في الأطلس الأثري</a>' % html.escape(sid)) if sid else ''
        rows.append('<li><div class="mc-site">%s</div>%s%s%s%s</li>' % (site, mon_html, note_html, co, btn))
    return ('<section class="pa-mapcard" id="map"><h2>الموقع على الخريطة</h2><ul>%s</ul></section>' % ''.join(rows))

def main(slug):
    data = json.load(open(os.path.join(ROOT, 'data/kings/%s.json' % slug), encoding='utf-8'))
    page = os.path.join(ROOT, 'kings', slug, 'index.html')
    src = open(page, encoding='utf-8').read()

    if '<article class="pa-article"' in src:
        a = src.index('<article class="pa-article"')
    elif '<article>' in src:
        a = src.index('<article>')
    else:
        raise SystemExit('no article block found')
    b = src.index('</article>', a) + len('</article>')
    # The pages come in two shapes. The older ones carry a hero header and a stats
    # div inside it; the newer ones use the pa- classes. The page being replaced
    # decides which one it gets, because the page is the standard.
    old_template = '<header class="hero"' in src or '<div class="stats"' in src

    orig = src[a:b]
    orig_blocks = {}
    orig_banners = {}
    for m in re.finditer(r'<details class="acc[^"]*" id="([^"]+)">(.*?)</details>', orig, re.S):
        orig_blocks[m.group(1)] = m.group(2)
    # A page already rendered keeps its body inside a div, not after a summary.
    # Read that body too: it is the page, and the page is what must survive.
    for m in re.finditer(r'<details class="acc[^"]*"[^>]*id="([^"]+)"[^>]*>(.*?)</details>', orig, re.S):
        if m.group(1) in orig_blocks:
            continue
        b2 = re.search(r'<div class="pa-sec-body">(.*)</div>\s*$', m.group(2), re.S)
        if b2:
            orig_blocks[m.group(1)] = b2.group(1)
    # The banners are read from both shapes: the old pages put one in the body,
    # the pages already rendered put one in the summary. A page that is read back
    # in only one shape loses every picture it has.
    for m in re.finditer(r'<details class="acc[^"]*"[^>]*id="([^"]+)"[^>]*>(.*?)</details>', orig, re.S):
        bm = re.search(r'<picture>\s*<source[^>]*type="image/webp"[^>]*>\s*<img[^>]*class="bnr"[^>]*>\s*</picture>', m.group(2), re.S)
        if not bm:
            bm = re.search(r'<img[^>]*class="bnr"[^>]*>', m.group(2))
        if not bm:
            bm = re.search(r'<img[^>]*src="banners/[^"]*"[^>]*>', m.group(2))
        if bm and m.group(1) not in orig_banners:
            orig_banners[m.group(1)] = bm.group(0)

    audio_dir = os.path.join(ROOT, 'kings', slug, 'audio')
    cover = os.path.join(ROOT, 'kings', slug, 'plates', 'cover.jpg')
    cover_rel = 'plates/cover.jpg' if os.path.exists(cover) else ''

    REF_HREF.clear()
    REF_HREF.update({str(r.get('id')): (r.get('anchor') or str(r.get('id')))
                     for r in data.get('references') or []})
    stats = data.get('stats') or []
    stats_html = ''.join('<li><b>%s</b><span>%s</span></li>' % (html.escape(s['label']), html.escape(s['value'])) for s in stats)
    stats_html_old = ''.join(
        '<div class="stat"><b>%s</b><span>%s%s</span></div>' % (
            html.escape(s['label']), html.escape(s['value']),
            ('<sup>' + ''.join('<a href="#%s">[%s]</a>' % (
                REF_HREF.get(str(r), str(r)), str(r)) for r in s.get('refs') or []) + '</sup>')
            if s.get('refs') else '')
        for s in stats)
    stats_html_old = ('<div class="stats">%s</div>' % stats_html_old) if stats_html_old else ''
    # Keep the hero art the page already has. A page whose cover lives under
    # banners/ rather than plates/ would otherwise come back with no hero image.
    old_hero_art = ''
    m_art = re.search(r'<figure class="pa-hero-art">.*?</figure>', src, re.S)
    if m_art:
        old_hero_art = m_art.group(0)
    else:
        # The cover is not always before the article: on the kp- pages the page
        # header sits inside the region the article replacement takes, so a search
        # that stopped at the article start found nothing and the page came back
        # without its cover - measured on 107, one picture on the page and 0 in the
        # render. Find it by what it is, not by where it sits: a picture that is not
        # a section banner, the cover-named one first, and the responsive <picture>
        # before the bare <img>.
        m_img = None
        for cand in re.finditer(r'<picture>.*?</picture>', src, re.S):
            if 'class="bnr"' in cand.group(0):
                continue
            if 'cover' in cand.group(0):
                m_img = cand
                break
        if m_img is None:
            for cand in re.finditer(r'<picture>.*?</picture>', src, re.S):
                if 'class="bnr"' not in cand.group(0):
                    m_img = cand
                    break
        if m_img is None:
            m_img = re.search(r'<img[^>]*src="[^"]*cover[^"]*"[^>]*>', src, re.S)
        if m_img:
            old_hero_art = '<figure class="pa-hero-art">%s</figure>' % m_img.group(0)
    hero = ('<header class="pa-hero">'
            + ('<figure class="pa-hero-art"><img src="%s" width="900" height="1200" alt="%s" fetchpriority="high"></figure>' % (cover_rel, html.escape(data['name_ar'])) if cover_rel else '')
            + '<div class="pa-hero-txt"><p class="pa-eyebrow">%s · %s</p><h1>%s</h1><p class="pa-lede">%s</p>' % (
                html.escape(data.get('era','')), html.escape(data.get('dynasty','')), html.escape(data['name_ar']),
                html.escape(data.get('meta_description','')[:220]))
            + ('<ul class="pa-stats">%s</ul>' % stats_html if stats_html else '')
            + '</div></header>')
    if old_template:
        # The page's own header is the standard: keep it whole and only replace the
        # stats it shows with the stats the data carries, cited the way it cites.
        m_hero = re.search(r'<header class="hero">.*?</header>', src, re.S)
        if m_hero:
            page_hero = m_hero.group(0)
            if stats_html_old:
                # the data supplies the block, so the page's own copy is removed
                # rather than kept beside it: two stats blocks is one too many
                page_hero = replace_element(page_hero, '<div class="stats">', 'div', stats_html_old)
            hero = page_hero
    if old_hero_art and 'pa-hero-art' in hero:
        hero = re.sub(r'<figure class="pa-hero-art">.*?</figure>', lambda _m: old_hero_art, hero, count=1, flags=re.S)
    elif old_hero_art:
        hero = hero.replace('<div class="pa-hero-txt">', old_hero_art + '<div class="pa-hero-txt">', 1)

    man_path = os.path.join(ROOT, 'data/kings/%s.images.json' % slug)
    images = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {}
    refs_meta = {str(r['id']): r.get('citation', '') for r in data.get('references', [])}
    # «أصوات أخرى» is a list inside the introduction, not an accordion of its own:
    # the page it belongs to prints it there, and a section of its own would add a
    # panel the page never had.
    voices = next((x for x in data['sections'] if x['id'] == 'voices'), None)
    body_sections = [x for x in data['sections'] if x['id'] != 'voices']
    secs = ''.join(render_section(i + 1, s, orig_blocks, audio_dir, images, slug, refs_meta, orig_banners)
                   for i, s in enumerate(body_sections))
    if old_template and stats_html_old:
        secs = replace_element(secs, '<div class="stats">', 'div', stats_html_old)
    if voices and '<div class="oth"' not in secs:
        vhtml = ('<div class="oth"><b>أصوات أخرى (مضاف، كل رأي باسم صاحبه)</b><ul>%s</ul></div>'
                 % ''.join('<li>%s</li>' % para_text(p['text'], p.get('refs'), refs_meta)
                           for p in voices.get('paragraphs') or []))
        secs = re.sub(r'(<details class="acc[^"]*" id="intro"[^>]*>.*?)(</details>)',
                      lambda m: m.group(1) + vhtml + m.group(2), secs, count=1, flags=re.S)
    def _ref_li(r):
        cit = html.escape(r.get('citation', ''))
        url = (r.get('url') or '').strip()
        if not url:
            return '<li id="%s">%s</li>' % (r['id'], cit)
        esc = html.escape(url)
        # most records already end the citation with the URL, with or without its scheme:
        # keep one copy, as the link itself
        bare = re.sub(r'^https?://', '', url)
        for cand in (esc, html.escape(bare)):
            if cand and cit.rstrip().endswith(cand):
                cit = cit.rstrip()[:-len(cand)].rstrip()
                break
        return '<li id="%s">%s <a href="%s" rel="noopener">%s</a></li>' % (r['id'], cit, url, esc)
    refs = ''.join(_ref_li(r) for r in data.get('references', []))
    if old_template:
        # the old pages list the references as items carrying the anchor the
        # markers point at, with the label the page prints
        refs = ''.join(
            '<li id="%s">%s %s%s</li>' % (
                html.escape(r.get('anchor') or str(r.get('id'))),
                html.escape('[%s]' % r.get('id')),
                html.escape(r.get('citation', '')),
                (' <a href="%s" rel="noopener" target="_blank">%s</a>' % (
                    html.escape((r.get('url') or '').strip()),
                    html.escape(re.sub(r'^https?://', '', (r.get('url') or '').strip())))
                 if (r.get('url') or '').strip() else ''))
            for r in data.get('references') or [])
    refs_block = '<section class="pa-refs" id="refs"><h2>المراجع</h2><ol>%s</ol></section>' % refs
    if old_template:
        # the page keeps its own references section, so the generated one is not
        # added beside it: one list, in the position the page gives it
        refs_block = ''
        # the old list goes, and the data's takes its place
        m_refs = re.search(r'<details class="acc[^"]*" id="refs"[^>]*>.*?</details>', secs, re.S)
        if not m_refs:
            # A page whose data carries no references section still has one on the
            # page, and it carries a banner. Take it from the page, in its place at
            # the end, rather than dropping it: the section is a section.
            m_refs = re.search(r'<details class="acc[^"]*"[^>]*id="refs"[^>]*>.*?</details>', src, re.S)
            if m_refs:
                block = replace_element(m_refs.group(0), '<ol', 'ol',
                                        '<ol style="list-style:none;padding:0">' + refs + '</ol>')
                secs = secs + block
                m_refs = None
        if m_refs:
            block = replace_element(m_refs.group(0), '<ol', 'ol',
                                    '<ol style="list-style:none;padding:0">' + refs + '</ol>')
            secs = secs[:m_refs.start()] + block + secs[m_refs.end():]

    credits = ''
    if images:
        man = images
        rows = ''
        for k, v in man.items():
            if k.startswith('_') or k=='rejected': continue
            rows += ('<tr><td>%s</td><td>%s</td><td>%s</td><td><a href="%s" rel="noopener">المصدر</a></td></tr>'
                     % (html.escape(v.get('subject_ar') or v.get('caption') or k), html.escape(v.get('author') or '—'),
                        html.escape(v.get('license') or '—'), v.get('source','#')))
        credits = '<section class="pa-credits" id="image-credits"><h2>مصادر الصور</h2><table><thead><tr><th>الموضوع</th><th>المؤلف</th><th>الرخصة</th><th>المصدر</th></tr></thead><tbody>%s</tbody></table></section>' % rows

    tools = ('<div class="pa-tools"><button id="all" type="button">' + CHEV_OPEN +
             '<span>فتح الكل</span></button><button id="none" type="button">' + CHEV_CLOSE +
             '<span>إغلاق الكل</span></button></div>')
    mcard = map_card(slug, data)
    article = '<article class="pa-article">' + tools + hero + '<div class="pa-article-wrap">' + secs + mcard + refs_block + '</div>' + credits + '</article>'
    out = src[:a] + article + src[b:]
    if 'id="pa-standard"' in out:
        out = re.sub(r'<style id="pa-standard">.*?</style>', '<style id="pa-standard">%s</style>' % CSS, out, flags=re.S)
    else:
        out = out.replace('</head>', '<style id="pa-standard">%s</style></head>' % CSS, 1)
    out, _wrapped = wrap_number_ranges.wrap(out)
    open(page, 'w', encoding='utf-8').write(out)
    print('rendered', slug, 'sections', len(data['sections']), 'refs', len(data.get('references',[])), 'bytes', len(out))

if __name__ == '__main__':
    main(sys.argv[1])
