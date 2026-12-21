#!/usr/bin/env python3
"""كل div.pa-sec-body لازم يكون جوه <details> عنده <summary>.

رقعة ٥٩ شالت رأس قسم وسابت جسمه: الوسوم بتتوازن، فـtagscan بتقول ٠، والقارئ
بيلاقي جسم قسم من غير عنوان. الفحص ده بيقرأ الشجرة مش العدّ.
"""
import glob
import html.parser
import os
import sys


class P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, has_summary, has_body, is_details)
        self.bad_body = []       # bodies whose nearest details has no summary
        self.bad_details = 0     # details with no summary at all
        self.stray_close = 0     # </summary> with no <summary> open
        self.n_details = 0
        self.n_body = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get('class') or '').split()
        is_body = (tag == 'div' and 'pa-sec-body' in cls)
        if tag == 'details':
            self.n_details += 1
            self.stack.append({'tag': 'details', 'summary': False, 'body': False, 'owner': None})
        elif is_body:
            self.n_body += 1
            owner = None
            for f in reversed(self.stack):
                if f['tag'] == 'details':
                    owner = f
                    break
            if owner is None:
                self.bad_body.append('pa-sec-body outside any details')
            else:
                owner['body'] = True
                if not owner['summary']:
                    self.bad_body.append('pa-sec-body in a details with no summary')
        elif tag == 'summary':
            for f in reversed(self.stack):
                if f['tag'] == 'details':
                    f['summary'] = True
                    break
            self.stack.append({'tag': 'summary'})
        elif tag in ('div', 'section', 'article', 'li', 'p', 'span', 'a', 'button'):
            self.stack.append({'tag': tag})
        if tag == 'details':
            pass

    def handle_endtag(self, tag):
        if tag == 'details':
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i]['tag'] == 'details':
                    f = self.stack.pop(i)
                    if not f['summary']:
                        self.bad_details += 1
                        if f['body']:
                            self.bad_body.append('details with a pa-sec-body and no summary')
                    break
        elif tag == 'summary':
            # </summary> بلا فاتحة: قافلة رأس يتيمة. الوسوم بتتوازن في العدّ الكلي،
            # فـtag_closure بتعدّيها، والقارئ بيشوف عنوان مقطوع.
            if any(f['tag'] == 'summary' for f in self.stack):
                for i in range(len(self.stack) - 1, -1, -1):
                    if self.stack[i]['tag'] == 'summary':
                        del self.stack[i:]
                        break
            else:
                self.stray_close += 1
                self.bad_body.append('stray </summary> with no <summary>')
        else:
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i]['tag'] == tag:
                    del self.stack[i:]
                    break


def main(root):
    pages = sorted(glob.glob(os.path.join(root, '**/*.html'), recursive=True))
    bad = []
    tot_d = tot_b = 0
    for p in pages:
        if '/node_modules/' in p or '/assets/' in p:
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        pr = P()
        try:
            pr.feed(s)
        except Exception as e:
            bad.append((os.path.relpath(p, root), ['parse error: %s' % e]))
            continue
        tot_d += pr.n_details
        tot_b += pr.n_body
        if pr.stray_close:
            pass
        if pr.bad_body or pr.bad_details:
            bad.append((os.path.relpath(p, root),
                        pr.bad_body[:3] + (['%d details with no summary' % pr.bad_details] if pr.bad_details else [])))
    print('pages: %d | details: %d | pa-sec-body: %d | pages with a problem: %d'
          % (len(pages), tot_d, tot_b, len(bad)))
    for rel, why in bad[:20]:
        print('  FAIL %-52s %s' % (rel, '; '.join(why)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
