#!/usr/bin/env python3
"""给 Wireshark / Packetry 真实截图加红框和编号标注，裁剪并压缩成 webp。
用法: annotate.py <in.png> <out.webp> <crop x,y,w,h|full> [x,y,w,h[@lx,ly]=>标注 ...]   （坐标为原图像素）
"""
import sys
from PIL import Image, ImageDraw, ImageFont
CJK = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 20, index=2)
src, out, crop = sys.argv[1:4]
img = Image.open(src).convert('RGB'); d = ImageDraw.Draw(img)
for n, a in enumerate(sys.argv[4:], 1):
    box, note = a.split('=>', 1)
    box, _, at = box.partition('@')          # 可选 "@lx,ly" 指定标签位置
    x, y, w, h = map(int, box.split(','))
    d.rectangle([x, y, x + w, y + h], outline='#e11d48', width=4)
    tag = f'{n} {note}'
    tw = CJK.getlength(tag)
    tx = min(x + w + 8, img.width - tw - 14); ty = y + (h - 28) // 2
    if tx < x + w:  # 放不下就放到框下方
        tx, ty = x, y + h + 4
    if at:
        tx, ty = map(int, at.split(','))
    d.rounded_rectangle([tx, ty, tx + tw + 14, ty + 30], radius=6, fill='#e11d48')
    d.text((tx + 7, ty + 2), tag, font=CJK, fill='white')
if crop != 'full':
    x, y, w, h = map(int, crop.split(',')); img = img.crop((x, y, x + w, y + h))
if img.width > 1400:
    img = img.resize((1400, int(img.height * 1400 / img.width)), Image.LANCZOS)
img.save(out, 'WEBP', quality=82, method=6)
print(out, img.size)
