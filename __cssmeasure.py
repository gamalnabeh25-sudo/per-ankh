import glob, hashlib, os, re, json
from collections import Counter, defaultdict

pages = sorted(p for p in glob.glob('**/index.html', recursive=True) if 'node_modules' not in p)
STYLE = re.compile(r'<style[^>]*>(.*?)</style>', re.S)
LINK = re.compile(r'<link[^>]+rel=["\']?stylesheet[^>]*>', re.I)

total_html = 0
total_css = 0
blocks = Counter()          # normalized text -> how many pages
raw_sha = {}
page_blocks = {}
links = Counter()
pages_with_style = 0
largest = (0, '', '')

for p in pages:
    s = open(p, encoding='utf-8').read()
    total_html += len(s.encode('utf-8'))
    found = STYLE.findall(s)
    if found:
        pages_with_style += 1
    page_blocks[p] = len(found)
    for b in found:
        norm = re.sub(r'\s+', ' ', b).strip()
        total_css += len(b.encode('utf-8'))
        blocks[norm] += 1
        if len(norm) > largest[0]:
            largest = (len(norm), p, norm[:120])
    for m in LINK.findall(s):
        links[m] += 1

distinct_bytes = sum(len(b.encode('utf-8')) for b in blocks)
print('pages                :', len(pages))
print('pages with <style>   :', pages_with_style)
print('total HTML bytes     :', total_html, '(%.1f MB)' % (total_html / 1048576))
print('bytes inside <style> :', total_css, '(%.1f MB)' % (total_css / 1048576),
      '= %.1f%% of HTML' % (100.0 * total_css / total_html))
print('distinct blocks      :', len(blocks))
print('distinct bytes       :', distinct_bytes, '(%.2f MB)' % (distinct_bytes / 1048576))
print('saving if deduped    :', total_css - distinct_bytes,
      '(%.1f MB)' % ((total_css - distinct_bytes) / 1048576))
print('largest block        :', largest[0], 'bytes on', sum(1 for p in pages if largest[2] in re.sub(r'\s+', ' ', open(p, encoding='utf-8').read())), 'pages')
print()
print('top 12 blocks by page count:')
for b, n in blocks.most_common(12):
    print('  %4d pages  %6d bytes  sha256=%s  %s' % (
        n, len(b.encode('utf-8')), hashlib.sha256(b.encode('utf-8')).hexdigest()[:16], b[:60]))
print()
print('distinct <link rel=stylesheet> lines:', len(links))
for l, n in links.most_common(12):
    print('  %4d pages  %s' % (n, l[:120]))
