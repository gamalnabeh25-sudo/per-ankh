#!/usr/bin/env python3
"""Compare two screenshot sets: same name, pixel difference and size difference."""
import os, sys
from PIL import Image, ImageChops
a_dir, b_dir = sys.argv[1], sys.argv[2]
threshold = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
scale = float(os.environ.get('SCALE', '0.5'))
names = sorted(set(os.listdir(a_dir)) & set(os.listdir(b_dir)))
bad = 0
for n in names:
    if not n.endswith('.png'):
        continue
    A = Image.open(os.path.join(a_dir, n)).convert('RGB')
    B = Image.open(os.path.join(b_dir, n)).convert('RGB')
    if scale != 1.0:
        A = A.resize((max(1, int(A.width * scale)), max(1, int(A.height * scale))), Image.BOX)
        B = B.resize((max(1, int(B.width * scale)), max(1, int(B.height * scale))), Image.BOX)
    if A.size != B.size:
        print(f'{n}: SIZE {A.size} -> {B.size}')
        bad += 1
        continue
    d = ImageChops.difference(A, B)
    bbox = d.getbbox()
    px = 0 if bbox is None else sum(1 for p in d.convert('L').getdata() if p > 8)
    pct = 100.0 * px / (A.size[0] * A.size[1])
    flag = 'OK  ' if pct <= threshold else 'DIFF'
    print(f'{flag} {n}: {pct:.3f}% pixels differ' + (f' bbox={bbox}' if bbox else ''))
    if pct > threshold:
        bad += 1
sys.exit(1 if bad else 0)
