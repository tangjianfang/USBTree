#!/usr/bin/env python3
"""build.sh 第 5 步：壁纸 PNG 优化、站点缩略图（WebP）、manifest.json；可选输出 150 dpi 预览与转曲 SVG。"""
import json, os, shutil, subprocess, sys
from PIL import Image

tmp, out, extra = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else '')
targets = json.load(open(os.path.join(tmp, 'targets.json'), encoding='utf8'))
man = {'posters': [], 'wallpapers': []}

def size(p):
    return os.path.getsize(p)

for t in targets:
    tid = t['id']
    if t['kind'] == 'paper':
        s = tid.rsplit('-', 1)[1]
        prev = Image.open(os.path.join(tmp, f'{s}-prev.png')).convert('RGB')
        th = prev.copy(); th.thumbnail((1600, 1600), Image.LANCZOS)
        th.save(os.path.join(out, f'{tid}.preview.webp'), 'WEBP', quality=86, method=6)
        man['posters'].append(dict(id=tid, paper=t['paper'], lvl=t['lvl'], w_mm=t['w'], h_mm=t['h'], cols=t['cols'], body_pt=t['body'], min_pt=t['smallest'],
                                   svg=f'{tid}.svg', pdf=f'{tid}.pdf', pdf_bleed=f'{tid}-bleed3mm.pdf', preview=f'{tid}.preview.webp',
                                   bytes=dict(svg=size(os.path.join(out, f'{tid}.svg')), pdf=size(os.path.join(out, f'{tid}.pdf')),
                                              pdf_bleed=size(os.path.join(out, f'{tid}-bleed3mm.pdf')))))
    else:
        src = os.path.join(tmp, f'{tid}.png')
        im = Image.open(src).convert('RGB')
        # 256 色调色板（文字图形无可见差异，体积约为真彩色的 1/3）
        q = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        dst = os.path.join(out, f'{tid}.png')
        q.save(dst, optimize=True)
        th = im.copy(); th.thumbnail((640, 640), Image.LANCZOS)
        th.save(os.path.join(out, f'{tid}.thumb.webp'), 'WEBP', quality=82, method=6)
        man['wallpapers'].append(dict(id=tid, w=t['w'], h=t['h'], lvl=t['lvl'], theme=t['theme'], cols=t['cols'], body_px=t['body'], min_px=t['smallest'],
                                      png=f'{tid}.png', thumb=f'{tid}.thumb.webp', bytes=size(dst)))
json.dump(man, open(os.path.join(out, 'manifest.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)

if extra:
    os.makedirs(extra, exist_ok=True)
    for t in targets:
        tid = t['id']
        if t['kind'] != 'paper':
            shutil.copy(os.path.join(out, f'{tid}.png'), extra); continue
        for suf in ('.svg', '.pdf', '-bleed3mm.pdf', '.preview.webp'):
            shutil.copy(os.path.join(out, tid + suf), extra)
        # 150 dpi 预览 PNG 与转曲 SVG（文字转为路径，供印刷厂 / 无字体环境）
        pdf = os.path.join(out, f'{tid}.pdf')
        subprocess.run(['pdftocairo', '-png', '-r', '150', '-singlefile', pdf, os.path.join(extra, f'{tid}-150dpi')], check=True)
        subprocess.run(['pdftocairo', '-svg', pdf, os.path.join(extra, f'{tid}-outlined.svg')], check=True)
    shutil.copy(os.path.join(out, 'manifest.json'), extra)
