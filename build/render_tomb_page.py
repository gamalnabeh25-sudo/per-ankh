#!/usr/bin/env python3
"""Render a tomb page from its record, inside the page it already lives in.

The shell - head, nav, breadcrumb, footer, the community scripts - is the live page's
and is not rebuilt here: this replaces the tomb block only, from data. A page built this
way can be checked against its own text, and the next edit is a record edit.

    python3 build/render_tomb_page.py g7660-kaemsekhem --template /tmp/live.html

Three things the old builder got wrong, fixed here and not carried over: the word joiner
it printed before every citation, an empty "pictures" block on a page with no pictures,
and the plan figure written into the paragraph flow.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = re.compile(r'(\S?)\[(\d+)\]')

# مدى الأرقام في نص عربي بيتقفل في span معزول، وإلا الـRTL بيقلب طرفيه على الشاشة:
# «(١–٦)» بتظهر «(٦–١)». القاعدة مطبَّقة على كل الموقع بالـspan ده، والقوالب هنا
# كانت بتطبع المدى نصًّا عاديًا، فصفحات المقابر الجديدة كانت الوحيدة الخارجة عنه.
RANGE = re.compile(r'([\u0660-\u0669\d]{1,4}\s*[\u2013\u2014-]\s*[\u0660-\u0669\d]{1,4})')
ISO = '<span dir="ltr" style="unicode-bidi:isolate-override">%s</span>'


def iso(text):
    """يلفّ كل مدى أرقام في النص في span معزول. المدخل نص مُهرَّب جاهز للطباعة."""
    return RANGE.sub(lambda m: ISO % m.group(1), text)


def cite(text, valid=None):
    """[1] -> a superscript marker, only for a number that is a source on this page."""
    def rep(m):
        n = int(m.group(2))
        if valid is not None and n not in valid:
            return m.group(0)
        return '%s<sup class="ref"><a href="#src-%d">%d</a></sup>' % (m.group(1), n, n)
    return iso(REF.sub(rep, html.escape(text)))


def build_body(rec):
    o = ['<header>']
    if rec.get('badge_num'):
        o.append('<span class="badge num">%s</span>' % html.escape(rec['badge_num']))
    if rec.get('badge'):
        o.append('<span class="badge">%s</span>' % html.escape(rec['badge']))
    o.append('<h1>%s</h1>' % html.escape(rec['title_ar']))
    if rec.get('subtitle_ar'):
        o.append('<p class="sub">%s</p>' % iso(html.escape(rec['subtitle_ar'])))
    if rec.get('badgenote'):
        o.append('<p class="badgenote">%s</p>' % iso(html.escape(rec['badgenote'])))
    o.append('</header>')
    if rec.get('lead_ar'):
        o.append('<p class="lead">%s</p>' % iso(html.escape(rec['lead_ar'])))
    if rec.get('facts'):
        o.append('<div class="facts">%s</div>' % ''.join(
            '<div class="fact"><span class="k">%s</span><span class="v">%s</span></div>'
            % (html.escape(f['k']), iso(html.escape(f['v']))) for f in rec['facts']))
    valid = {s['n'] for s in rec.get('sources', [])}
    photo = rec.get('photo') or {}
    if photo.get('src'):
        # The picture sits with the page, not in a gallery of its own, and it carries no
        # credit line under it: the credit belongs in the sources at the end, which is where
        # a reader looks for it and where the licence is stated in one place for the page.
        # The page's own figure markup (.fig / .im): the stylesheet in the release page sizes
        # the picture at a fixed 260px box and contains it there, so the photo cannot run past
        # the column on a phone. A bare <figure class="photo"> had no rule at all, and a
        # 1000px-wide image with no constraint blanked the whole page at 390 and 500.
        # .fig art is the page's own variant that sizes the box by the picture (4:3) and
        # contains the image with object-fit. The plain .fig box is a flex row with a fixed
        # 260px height, and a picture with both max-width and max-height set is stretched
        # there: the 4:3 wall photograph came out 860x260, the figures wide and squat.
        o.append('<figure class="fig art"><div class="im"><picture>'
                 '<source type="image/webp" srcset="%s.720.webp 720w, %s.1000.webp 1000w" '
                 'sizes="(max-width:760px) 92vw, 65vw">'
                 '<img src="%s.1000.webp" alt="%s" width="%d" height="%d" loading="lazy" decoding="async">'
                 '</picture></div></figure>'
                 % (photo['src'], photo['src'], photo['src'], html.escape(photo.get('alt', '')),
                    photo.get('w', 1000), photo.get('h', 667)))

    def emit_section(sec):
        o.append('<section id="%s"><h2>%s</h2>' % (html.escape(sec['id']), html.escape(sec['title'])))
        for b in sec.get('blocks', []):
            if 'html' in b:
                o.append(b['html'])
            else:
                cls = ' class="%s"' % b['cls'] if b.get('cls') else ''
                o.append('<p%s>%s</p>' % (cls, cite(b['t'], valid)))
        o.append('</section>')

    body_seq = rec.get('body')
    if body_seq:
        for item in body_seq:
            if 'section' in item:
                emit_section(rec['sections'][item['section']])
            else:
                o.append(item['html'])
    else:
        for sec in rec.get('sections', []):
            emit_section(sec)
    if rec.get('silences'):
        o.append('<div class="note"><h2>ما لا تقوله المصادر</h2><ul>%s</ul></div>'
                 % ''.join('<li>%s</li>' % iso(html.escape(x)) for x in rec['silences']))
    srcs = []
    for lang, label in (('arabic', 'مصادر عربية'), ('foreign', 'مصادر أجنبية')):
        group = [s for s in rec.get('sources', []) if s.get('lang') == lang]
        if not group:
            continue
        rows = []
        for s in group:
            direction = 'rtl' if lang == 'arabic' else 'ltr'
            rows.append('<li id="src-%d"><span class="num">%d</span><span class="cit" dir="%s">%s</span>%s%s</li>' % (
                s['n'], s['n'], direction,
                s.get('cit_html') or html.escape(s.get('citation', '')),
                '<span class="meta">%s</span>' % (s.get('meta_html') or iso(html.escape(s.get('where', ''))))
                if (s.get('meta_html') or s.get('where')) else '',
                '<a class="u" dir="ltr" href="%s">%s</a>' % (html.escape(s['url']), html.escape(s['url']))
                if s.get('url') else ''))
        srcs.append('<h3>%s</h3><ol class="srcs">%s</ol>' % (label, ''.join(rows)))
    if photo.get('src'):
        srcs.append('<h3>الصور ونسبتها</h3><ol class="srcs"><li>'
                    '<span class="cit" dir="rtl">%s</span>'
                    '<span class="meta">%s</span>'
                    '<a class="u" dir="ltr" href="%s">%s</a></li></ol>'
                    % (html.escape(photo.get('alt', '')),
                       html.escape('%s · %s' % (photo.get('author', ''), photo.get('license', ''))),
                       html.escape(photo.get('page', '')), html.escape(photo.get('page', ''))))
    if srcs:
        o.append('<div class="note"><h2>المصادر</h2>%s</div>' % ''.join(srcs))
    return '\n'.join(o)


def words(page):
    i, j = page.find('<main'), page.find('</main>')
    body = page[i:j] if i >= 0 else page
    body = re.sub(r'<script.*?</script>', ' ', body, flags=re.S)
    body = re.sub(r'<style.*?</style>', ' ', body, flags=re.S)
    return len(re.findall(r'[\u0600-\u06FF]+', html.unescape(re.sub(r'<[^>]+>', ' ', body))))


def render(rec, template):
    open_tag = '<div class="tomb-page">'
    i = template.find(open_tag)
    assert i > 0, 'template has no tomb block'
    start = i + len(open_tag)
    j = template.find('</main>')
    k = template.rfind('</div>', start, j)
    assert k > start
    return template[:start] + '\n' + build_body(rec) + '\n' + template[k:]


if __name__ == '__main__':
    args = sys.argv[1:]
    tmpl = None
    if '--template' in args:
        n = args.index('--template')
        tmpl = args[n + 1]
        args = args[:n] + args[n + 2:]
    for slug in args:
        rec = json.load(open(os.path.join(ROOT, 'data', 'tombs', slug + '.json'), encoding='utf-8'))
        site = rec.get('site_slug') or ('01-hdbh-algyzh' if slug.startswith('g') or slug == 'bebib' else '07-bny-hsn')
        page = os.path.join(ROOT, 'sites', site, 'tombs', slug, 'index.html')
        template = open(tmpl or page, encoding='utf-8').read()
        out = render(rec, template)
        before, after = words(template), words(out)
        open(page, 'w', encoding='utf-8').write(out)
        print('%s: words before=%d after=%d (%+d)' % (slug, before, after, after - before))
