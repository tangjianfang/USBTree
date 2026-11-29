#!/usr/bin/env python3
"""把真实终端输出渲染成截图风格的 webp，并对关键行加红框与中文标注。
用法: term.py <text-file> <out.webp> <title> [正则=>标注 ...]（每条规则只标第一处；正则前加 * 则标所有匹配行）
"""
import re, sys
from PIL import Image, ImageDraw, ImageFont
MONO = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 17)
CJK = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 16, index=2)  # SC
TITLE = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 15, index=2)
src, out, title = sys.argv[1:4]
rules = [a.split('=>', 1) for a in sys.argv[4:]]
lines = open(src, encoding='utf-8').read().rstrip('\n').split('\n')
lh, pad, bar = 24, 18, 34
cw = MONO.getlength('M')
wtext = max(MONO.getlength(l) for l in lines)
notes = []; used = set()
for i, l in enumerate(lines):
    for k, (pat, note) in enumerate(rules):
        multi = pat.startswith('*')
        if (multi or k not in used) and re.search(pat.lstrip('*'), l):
            notes.append((i, note)); used.add(k); break
nw = max([CJK.getlength(n) for _, n in notes] + [0])
W = int(pad * 2 + wtext + (nw + 60 if notes else 0)); H = bar + pad * 2 + lh * len(lines)
img = Image.new('RGB', (W, H), '#1e1e1e'); d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, bar], fill='#323233')
for k, c in enumerate(['#ff5f57', '#febc2e', '#28c840']):
    d.ellipse([12 + k * 20, 11, 24 + k * 20, 23], fill=c)
d.text((80, 7), title, font=TITLE, fill='#cccccc')
for i, l in enumerate(lines):
    y = bar + pad + i * lh
    col = '#7ee787' if l.startswith('$ ') or l.startswith('# ') else '#d4d4d4'
    d.text((pad, y), l, font=MONO, fill=col)
for i, note in notes:
    y = bar + pad + i * lh
    x2 = pad + MONO.getlength(lines[i]) + 6
    d.rectangle([pad - 5, y - 2, x2, y + lh - 2], outline='#ff4d4f', width=2)
    nx = pad + wtext + 40
    d.line([x2, y + lh // 2 - 1, nx - 6, y + lh // 2 - 1], fill='#ff4d4f', width=2)
    d.rectangle([nx - 6, y - 1, nx + CJK.getlength(note) + 6, y + lh - 3], fill='#ff4d4f')
    d.text((nx, y + 1), note, font=CJK, fill='white')
img.save(out, 'WEBP', quality=88, method=6)
print(out, img.size)
