#!/usr/bin/env python3
"""Render a king page article from its content data file.

Structure only: tokens, grid, data-driven sections, references and the
image-credits block. No art polish, no baked text.

  python3 build/render_king.py 001-narmr
"""
import json, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The open/close marker is drawn by CSS, not typed as a character and not an SVG
# per section. U+2304 is in no bundled face, so every rendered page carried a
# glyph the font guard could not place and a phone would draw as a box; an inline
# SVG fixes that but costs about 200 bytes on every section of a page that is
# already the heaviest on the site. A rotated border costs nothing per section.
CHEV = ''

# How many sections ship inside the first document. The rest keep their header
# and fetch their body when the reader opens them, one small file each.
INLINE_SECTIONS = 5

LAZY_JS = ('<script>(function(){function load(d){var b=d.querySelector(".pa-sec-body"),src=d.getAttribute("data-src");'
           'if(!src||b.getAttribute("data-loaded"))return;b.textContent="…";'
           'fetch(src).then(function(r){if(!r.ok)throw 0;return r.text()}).then(function(t){'
           'b.innerHTML=t;b.setAttribute("data-loaded","1")}).catch(function(){'
           'b.textContent="تعذّر تحميل هذا القسم. أعد فتحه للمحاولة مرة أخرى."})}'
           'document.addEventListener("toggle",function(e){var d=e.target;'
           'if(d&&d.tagName==="DETAILS"&&d.open&&d.hasAttribute("data-src"))load(d)},true)})();</script>')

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
.pa-stats sup{margin-inline-start:4px;white-space:nowrap}
.pa-stats sup a{color:var(--teal-500);text-decoration:none;font-size:12px}
.pa-sec{background:var(--ink-800);border:1px solid var(--line-gold);border-radius:14px;margin:12px 0;overflow:hidden}
.pa-sec[open]{border-color:rgba(198,161,91,.5)}
/* The page's own stylesheet has .acc>summary{padding:0;display:block;line-height:0}
   for the old banner summaries, and it outranks a single class, so the new header
   was laid out as a block with no padding: the number sat on top of the title and
   clipped its first letters. The selector below is specific enough to win, and it
   names the same element the markup uses. */
details.pa-sec>summary.pa-sec-head{list-style:none;cursor:pointer;display:flex;align-items:center;gap:12px;padding:14px 16px;min-height:56px;line-height:1.35;position:relative}
details.pa-sec>summary.pa-sec-head::-webkit-details-marker{display:none}
.pa-sec-n{flex:none;width:30px;height:30px;border-radius:50%;border:1px solid var(--line-gold);color:var(--gold-300);display:flex;align-items:center;justify-content:center;font-size:13px}
.pa-sec-t{flex:1;min-width:0;font-family:var(--pa-display,"PA Display",Amiri,serif);font-size:clamp(1.15rem,1rem+.6vw,1.6rem);font-weight:700;line-height:1.35}
.pa-sec-ch{flex:none;width:44px;height:44px;display:flex;align-items:center;justify-content:center;color:var(--gold-300)}
.pa-sec-ch::before{content:"";width:10px;height:10px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg) translate(-2px,-2px);transition:transform .15s}
.pa-sec[open]>.pa-sec-head .pa-sec-ch::before{transform:rotate(225deg) translate(-2px,-2px)}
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
@media(max-width:700px){.pa-article{display:flex;flex-direction:column}.pa-tools{order:1}.pa-hero{order:2}.legend{order:3}.pa-article-wrap{order:4}.pa-credits{order:5}}
@media(min-width:768px){.pa-hero{grid-template-columns:minmax(280px,44%) 1fr;padding:32px}.pa-hero-art img{max-width:480px}}
@media(min-width:1024px){.pa-main{display:grid;grid-template-columns:1fr minmax(0,1080px) 1fr}.pa-hero,.pa-credits{grid-column:1/-1}.pa-article-wrap{grid-column:2;max-width:760px}}
@media(min-width:1280px){.pa-hero,.pa-credits{padding-inline:40px}}
"""

def badge_class(b):
    return {'موثّق':'v','محل خلاف':'d','لم يُتحقق منه':'u'}.get(b or '','')

def refs_sup(refs):
    if not refs: return ''
    out = ''
    for r in refs:
        rid = str(r)
        label = rid[1:] if rid.startswith('r') else rid
        out += '<a href="#%s">[%s]</a>' % (rid, label)
    return '<sup>' + out + '</sup>'

def render_section(n, sec, orig_blocks, audio_dir, images=None, slug='', lazy=False):
    sid = sec['id']
    body = ''
    paras = sec.get('paragraphs') or []
    if paras:
        for p in paras:
            b = badge_class(p.get('badge'))
            badge = '<span class="pa-badge %s">%s</span>' % (b, p['badge']) if b else ''
            body += '<p>%s%s%s</p>' % (badge, html.escape(p['text']), refs_sup(p.get('refs')))
    if not paras:
        body = orig_blocks.get(sid, '')
        body = re.sub(r'<img[^>]*class="bnr"[^>]*>', '', body)
        body = re.sub(r'<img[^>]*src="banners/[^"]*"[^>]*>', '', body)
    photo = ''
    num = re.sub(r'\D', '', sid)
    banner = ''
    if num:
        for cand in ('banners/b%02d.jpg' % int(num), 'banners/b%d.jpg' % int(num)):
            if os.path.exists(os.path.join(ROOT, 'kings', slug, cand)):
                # loading="lazy" is not decoration: the live pages carry it on
                # the same banners and the renderer was dropping it, so five
                # section plates 2000 px down the page were fetched before the
                # reader had seen the title. 270 KB of the 598 KB this page
                # transfers was below the fold and eager.
                banner = ('<img class="pa-plate" src="%s" alt="" width="1000" height="667" '
                          'loading="lazy" decoding="async">' % cand)
                break
    if num and images:
        ent = images.get('s%02d' % int(num))
        if ent and ent.get('file'):
            f = os.path.basename(ent['file'])
            if os.path.exists(os.path.join(ROOT, 'kings', slug, 'photos', f)):
                alt = (sec.get('image_slot') or {}).get('alt') or ent.get('subject_ar') or ''
                photo = ('<figure class="pa-photo"><img src="photos/%s" alt="%s" loading="lazy" decoding="async" width="%s" height="%s">'
                         '<a class="pa-photo-i" href="#image-credits" aria-label="sources">i</a></figure>'
                         % (f, html.escape(alt), ent.get('width') or 1400, ent.get('height') or 933))
    if sec.get('embed_src'):
        body = ('<figure class="pa-embed" data-pm="stage" style="--ar:%s"><iframe src="%s" title="%s" loading="lazy" allow="fullscreen"></iframe></figure>'
                % (sec.get('embed_ratio', '4 / 3'), html.escape(sec['embed_src']), html.escape(sec.get('embed_title', '')))) + body
    body = banner + photo + body
    listen = ''
    if audio_dir and os.path.exists(os.path.join(audio_dir, '%s-1.mp3' % sid)):
        listen = ('<button class="lbtn" type="button" data-s="%s" data-title="%s">'
                  '<span>استمع لهذا القسم</span><small>صوت اصطناعي</small></button>' % (sid, html.escape(sec['title'])))
    head = ('<details class="acc pa-sec" id="%s"%s><summary class="pa-sec-head"><span class="pa-sec-n">%d</span>'
            '<span class="pa-sec-t">%s</span><span class="pa-sec-ch">%s</span></summary>'
            % (sid, '' if not lazy else ' data-src="sections/%s.html"' % sid, n, html.escape(sec['title']), CHEV))
    if lazy:
        # the header ships, the prose does not: a 74-section page is 344 KB of
        # HTML that a phone on a slow line spends twenty seconds on, and the
        # reader needs the first screen, not the whole chapter
        return head + '<div class="pa-sec-body"></div></details>', listen + body
    return head + '<div class="pa-sec-body">%s%s</div></details>' % (listen, body), None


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
    orig = src[a:b]
    orig_blocks = {}
    for m in re.finditer(r'<details class="acc[^"]*" id="([^"]+)">(.*?)</details>', orig, re.S):
        orig_blocks[m.group(1)] = m.group(2)

    audio_dir = os.path.join(ROOT, 'kings', slug, 'audio')
    # the pages keep their plate under banners/, and the renderer only looked in
    # plates/, so every rebuilt page came out with no plate at all
    cover_rel = ''
    for cand in ('plates/cover.webp', 'plates/cover.jpg', 'banners/cover_b.webp', 'banners/cover_b.jpg',
                 'banners/cover.webp', 'banners/cover.jpg'):
        if os.path.exists(os.path.join(ROOT, 'kings', slug, cand)):
            cover_rel = cand
            break

    stats = data.get('stats') or []
    # A stat's refs are citations like any other, and the validator has counted
    # them as citations since 2026-12-13. The page drew label and value only, so
    # a reference cited from a stat was counted as cited and printed nowhere: 831
    # such citations across the corpus. The marker is drawn here.
    stats_html = ''.join('<li><b>%s</b><span>%s%s</span></li>' % (
        html.escape(s['label']), html.escape(s['value']), refs_sup(s.get('refs'))) for s in stats)
    hero = ('<header class="pa-hero">'
            + ('<figure class="pa-hero-art"><img src="%s" width="900" height="1200" alt="%s" fetchpriority="high"></figure>' % (cover_rel, html.escape(data['name_ar'])) if cover_rel else '')
            + '<div class="pa-hero-txt"><p class="pa-eyebrow">%s · %s</p><h1>%s</h1><p class="pa-lede">%s</p>' % (
                html.escape(data.get('era','')), html.escape(data.get('dynasty','')), html.escape(data['name_ar']),
                html.escape(data.get('meta_description','')[:220]))
            + ('<ul class="pa-stats">%s</ul>' % stats_html if stats_html else '')
            + '</div></header>')

    man_path = os.path.join(ROOT, 'data/kings/%s.images.json' % slug)
    images = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {}
    frag_dir = os.path.join(ROOT, 'kings', slug, 'sections')
    if os.path.isdir(frag_dir):
        for f in os.listdir(frag_dir):
            if f.endswith('.html'):
                os.remove(os.path.join(frag_dir, f))
    secs = ''
    lazy_count = 0
    for i, s in enumerate(data['sections']):
        lazy = i >= INLINE_SECTIONS
        html_sec, frag = render_section(i + 1, s, orig_blocks, audio_dir, images, slug, lazy=lazy)
        secs += html_sec
        if frag is not None:
            os.makedirs(frag_dir, exist_ok=True)
            open(os.path.join(frag_dir, '%s.html' % s['id']), 'w', encoding='utf-8').write(frag)
            lazy_count += 1
    if lazy_count:
        secs += LAZY_JS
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
    refs_block = '<section class="pa-refs" id="refs"><h2>المراجع</h2><ol>%s</ol></section>' % refs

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

    tools = ('<div class="pa-tools"><button id="all" type="button">فتح الكل</button>'
            '<button id="none" type="button">إغلاق الكل</button></div>'
            )
    legend = ('<div class="legend" role="note"><b>دليل العلامات في الصفحة</b>'
              '<div class="row"><span class="bdg v">موثّق</span><span>مذكور في مصدر مرقّم يمكن فتحه من قسم المراجع.</span></div>'
              '<div class="row"><span class="bdg d">محل خلاف</span><span>الصفحة نفسها تذكر أن الباحثين أو المصادر مختلفون فيه.</span></div>'
              '<div class="row"><span class="bdg u">لم يُتحقق منه</span><span>الصفحة تذكر أنه من مصدر واحد ولم يُتحقق منه في مصدر ثانٍ.</span></div></div>')
    mcard = map_card(slug, data)
    article = '<article class="pa-article">' + tools + legend + hero + '<div class="pa-article-wrap">' + secs + mcard + refs_block + '</div>' + credits + '</article>'
    out = src[:a] + article + src[b:]
    if 'id="pa-standard"' in out:
        out = re.sub(r'<style id="pa-standard">.*?</style>', '<style id="pa-standard">%s</style>' % CSS, out, flags=re.S)
    else:
        out = out.replace('</head>', '<style id="pa-standard">%s</style></head>' % CSS, 1)
    open(page, 'w', encoding='utf-8').write(out)
    print('rendered', slug, 'sections', len(data['sections']), 'refs', len(data.get('references',[])), 'bytes', len(out))

if __name__ == '__main__':
    main(sys.argv[1])
