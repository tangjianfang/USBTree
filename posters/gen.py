#!/usr/bin/env python3
"""USBTree · USB 整体架构图生成器

一份数据模型（usb-architecture.yaml，条目带 lvl 1–4）→ 按目标尺寸输出自包含 SVG：
  · 纸张海报 A4/A3/A2/A1（单位 mm，横版；可选 3 mm 出血）
  · 屏幕壁纸（单位 px，浅色 / 深色）
文字保持为真实 <text>，并内嵌 Noto Sans CJK SC 子集（WOFF2，OFL 许可），保证任何浏览器排版一致；
PDF / PNG / 转曲 SVG 由 build.sh 从同一份 SVG 派生。

用法：python3 gen.py --out DIR [--only a3,phone-1179x2556-dark] [--list]
"""
import argparse, base64, io, json, math, os, re, sys, datetime
import yaml
from fontTools.ttLib import TTFont
from fontTools import subset as ftsubset
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_REG = os.environ.get('POSTER_FONT_REG', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
FONT_BOLD = os.environ.get('POSTER_FONT_BOLD', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
FONT_INDEX = 2  # TTC 内的 Noto Sans CJK SC
FAMILY = "USBTreePosterSans"
FONT_STACK = f"{FAMILY},'Noto Sans CJK SC','Source Han Sans SC','PingFang SC','Microsoft YaHei',sans-serif"

# ───────────────────────────── 目标 ─────────────────────────────
MM_PER_PT = 25.4 / 72
PAPER = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594)}
# min_pt：最小字（来源行、比特号）的磅值下限；body ≈ 最小字 / 0.72
TARGETS = []
for name, lvl, min_pt, max_pt in [('A4', 1, 6.5, 12), ('A3', 2, 6, 12), ('A2', 3, 6.5, 14), ('A1', 4, 7, 16)]:
    w, h = PAPER[name]
    TARGETS.append(dict(id=f'usb-architecture-{name.lower()}', kind='paper', paper=name, w=w, h=h, unit='mm', lvl=lvl,
                        theme='light', margin=10, fmin=min_pt * MM_PER_PT / 0.72, fmax=max_pt * MM_PER_PT,
                        cols=[c for c in range(2, 10)]))
PHONE_CARDS = ['classes']  # 手机竖屏只放主干
WALL = [  # id, w, h, lvl, 最小字 px
    ('phone-1179x2556', 1179, 2556, 1, 22),   # iPhone 15 Pro / 16
    ('phone-1170x2532', 1170, 2532, 1, 22),   # iPhone 12–14
    ('desktop-1920x1080', 1920, 1080, 1, 12),
    ('desktop-2560x1440', 2560, 1440, 2, 12),
    ('desktop-3840x2160', 3840, 2160, 2, 18),
    ('desktop-5120x2880', 5120, 2880, 3, 18),
]
for wid, w, h, lvl, minpx in WALL:
    for theme in ('light', 'dark'):
        phone = h > w
        TARGETS.append(dict(id=f'wallpaper-{wid}-{theme}', kind='wallpaper', w=w, h=h, unit='px', lvl=lvl, theme=theme,
                            margin=round(w * (0.06 if phone else 0.025)), fmin=minpx / 0.72, fmax=minpx / 0.72 * 2.2,
                            top_reserve=0.20 if phone else 0.0, bottom_reserve=0.035 if phone else 0.0,
                            cols=[1, 2] if phone else list(range(3, 9)), min_col_em=11 if phone else 21,
                            only_cards=PHONE_CARDS if phone else None))

# ───────────────────────────── 字体度量 ─────────────────────────────
class Metrics:
    def __init__(self, path):
        self.f = TTFont(path, fontNumber=FONT_INDEX, lazy=True)
        self.upm = self.f['head'].unitsPerEm
        self.cmap = self.f.getBestCmap()
        self.hmtx = self.f['hmtx']
        self.cache = {}
    def adv(self, ch):
        if ch not in self.cache:
            g = self.cmap.get(ord(ch))
            self.cache[ch] = (self.hmtx[g][0] / self.upm) if g else 1.0
        return self.cache[ch]
    def width(self, s, size):
        return sum(self.adv(c) for c in s) * size

M = {False: Metrics(FONT_REG), True: Metrics(FONT_BOLD)}
USED = {False: set(), True: set()}

def tw(s, size, bold=False):
    return M[bold].width(s, size)

TOKEN = re.compile(r"[A-Za-z0-9_\-\.\/\+#:'′″^()=×≤≥~%]+|\s+|.", re.S)
NO_START = set('，。、；：）》」』”’!?！？,.;:)]】·%')
NO_END = set('（《「『“‘([【')

def wrap(s, size, maxw, bold=False):
    """CJK 按字断行，拉丁按词；简单避头尾。"""
    if not s:
        return ['']
    toks = TOKEN.findall(s)
    lines, cur = [], ''
    for t in toks:
        cand = cur + t
        if tw(cand.rstrip(), size, bold) <= maxw + 0.02 * size or not cur.strip():
            if not cur.strip() and tw(t, size, bold) > maxw and len(t) > 1:  # 超长单词：逐字拆
                for ch in t:
                    if tw(cur + ch, size, bold) > maxw and cur:
                        lines.append(cur); cur = ch
                    else:
                        cur += ch
                continue
            cur = cand
        else:
            if t[0] in NO_START and len(t) == 1:
                cur = cand; continue  # 标点挂在行尾（轻微超出由 slack 吸收）
            if cur and cur[-1] in NO_END:
                lines.append(cur[:-1].rstrip()); cur = cur[-1] + t.lstrip(); continue
            lines.append(cur.rstrip()); cur = t.lstrip()
    if cur.strip() or not lines:
        lines.append(cur.rstrip())
    return lines

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

# ───────────────────────────── 主题 ─────────────────────────────
def hex2rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t):
    A, B = hex2rgb(a), hex2rgb(b)
    return '#%02x%02x%02x' % tuple(round(A[i] + (B[i] - A[i]) * t) for i in range(3))

TEAL = '#0f766e'
def theme(name, domains):
    if name == 'light':
        T = dict(bg='#f6faf9', grid='#e2ecea', card='#ffffff', text='#1f2937', muted='#4b5563', faint='#6b7280', line='#d1d5db',
                 band=TEAL, band_text='#ffffff', band_sub='#ccfbf1', zebra='#f9fafb', arrow='#475569', link='#64748b')
        T['d'] = {k: dict(fill=v['fill'], stroke=v['stroke'], text=v['text'], soft=mix(v['fill'], '#ffffff', 0.45), head=v['fill'])
                  for k, v in domains.items()}
    else:
        T = dict(bg='#0b1416', grid='#13221f', card='#101b1e', text='#e5e7eb', muted='#a3adb8', faint='#8b95a1', line='#2b3a3e',
                 band='#115e59', band_text='#ffffff', band_sub='#99f6e4', zebra='#132124', arrow='#94a3b8', link='#94a3b8')
        T['d'] = {k: dict(fill=mix('#101b1e', v['stroke'], 0.30), stroke=v['stroke'], text=mix(v['fill'], '#ffffff', 0.15),
                          soft=mix('#101b1e', v['stroke'], 0.16), head=mix('#101b1e', v['stroke'], 0.34)) for k, v in domains.items()}
    return T

# ───────────────────────────── SVG 片段 ─────────────────────────────
class G:
    """一个可平移的元素组：items 是 (svg 字符串)；坐标在局部系。"""
    def __init__(self):
        self.items = []
    def add(self, s):
        self.items.append(s)
    def text(self, x, y, s, size, fill, bold=False, anchor='start', opacity=None):
        USED[bold].update(s)
        a = '' if anchor == 'start' else f' text-anchor="{anchor}"'
        b = ' font-weight="700"' if bold else ''
        o = f' fill-opacity="{opacity}"' if opacity else ''
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size:.2f}"{b}{a} fill="{fill}"{o}>{esc(s)}</text>')
    def rect(self, x, y, w, h, fill, stroke=None, sw=0, r=0, dash=None, opacity=None):
        st = f' stroke="{stroke}" stroke-width="{sw:.2f}"' if stroke else ''
        d = f' stroke-dasharray="{dash}"' if dash else ''
        o = f' opacity="{opacity}"' if opacity else ''
        rr = f' rx="{r:.2f}"' if r else ''
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"{rr} fill="{fill}"{st}{d}{o}/>')
    def line(self, x1, y1, x2, y2, stroke, sw, dash=None, marker=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        m = f' marker-end="url(#{marker})"' if marker else ''
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" stroke-width="{sw:.2f}"{d}{m}/>')
    def path(self, d, fill='none', stroke=None, sw=0, marker=None, dash=None):
        st = f' stroke="{stroke}" stroke-width="{sw:.2f}" stroke-linecap="round" stroke-linejoin="round"' if stroke else ''
        m = f' marker-end="url(#{marker})"' if marker else ''
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<path d="{d}" fill="{fill}"{st}{m}{da}/>')
    def place(self, other, dx, dy):
        if other.items:
            self.add(f'<g transform="translate({dx:.2f} {dy:.2f})">' + ''.join(other.items) + '</g>')

def lines_block(g, x, y, lines, size, fill, lh, bold=False, anchor='start'):
    for i, ln in enumerate(lines):
        g.text(x, y + i * lh + 0.5 * lh + 0.35 * size, ln, size, fill, bold, anchor)
    return len(lines) * lh

def arrow_head(g, x, y, dx, dy, size, fill):
    """小三角箭头，尖端在 (x,y)，方向 (dx,dy)。"""
    L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L
    bx, by = x - ux * size, y - uy * size
    px, py = -uy * size * 0.55, ux * size * 0.55
    g.path(f'M{x:.2f},{y:.2f} L{bx + px:.2f},{by + py:.2f} L{bx - px:.2f},{by - py:.2f} Z', fill=fill)

# ───────────────────────────── 区块排版 ─────────────────────────────
def vis(o, lvl):
    return (o.get('lvl', 1) if isinstance(o, dict) else 1) <= lvl

class Ctx:
    def __init__(self, f, lvl, T, dom):
        self.f, self.lvl, self.T, self.dom = f, lvl, T, dom
        self.lh = 1.42 * f
        self.small = 0.74 * f
        self.sw = max(0.06 * f, 0.0)
    def D(self, d=None):
        return self.T['d'][d or self.dom]

def blk_title(c, g, y, w, t):
    s = 0.84 * c.f
    g.rect(0, y + 0.28 * c.f, 0.22 * c.f, 0.84 * c.f, c.D()['stroke'], r=0.08 * c.f)
    lines = wrap(t, s, w - 0.5 * c.f, True)
    h = lines_block(g, 0.45 * c.f, y, lines, s, c.D()['text'] if c.T['bg'] != '#0b1416' else c.D()['text'], 1.36 * s, True)
    return h + 0.15 * c.f

def L_text(c, b, w):
    g = G(); s = 0.9 * c.f
    lines = wrap(b['t'], s, w, False)
    h = lines_block(g, 0, 0, lines, s, c.T['muted'], 1.42 * s)
    return h, g

def L_kv(c, b, w):
    g = G(); y = 0
    if b.get('title'): y += blk_title(c, g, y, w, b['title'])
    rows = [r for r in b['rows'] if (len(r) < 3 or r[2] <= c.lvl)]
    s = 0.9 * c.f
    kw_nat = max([tw(r[0], s, True) for r in rows] + [0])
    kw = min(kw_nat, w * 0.4) + 0.6 * c.f
    for i, r in enumerate(rows):
        kl = wrap(r[0], s, kw - 0.6 * c.f, True) if r[0] else ['']
        vl = wrap(r[1], s, w - kw, False)
        n = max(len(kl), len(vl)); rh = n * 1.36 * s + 0.36 * c.f
        if i > 0 and r[0]:
            g.line(0, y, w, y, c.T['line'], c.sw * 0.8)
        lines_block(g, 0, y + 0.18 * c.f, kl, s, c.D()['text'], 1.36 * s, True)
        lines_block(g, kw, y + 0.18 * c.f, vl, s, c.T['text'], 1.36 * s)
        y += rh
    return y, g

def L_table(c, b, w):
    g = G(); y = 0
    if b.get('title'): y += blk_title(c, g, y, w, b['title'])
    cols = [i for i, col in enumerate(b['cols']) if vis(col, c.lvl)]
    s = 0.88 * c.f; pad = 0.45 * c.f
    heads = [b['cols'][i]['h'] for i in cols]
    rows = [[r[i] for i in cols] for r in b['rows']]
    nat = [max([tw(h, s, True)] + [tw(r[j], s, j == 0) for r in rows]) + 2 * pad for j, h in enumerate(heads)]
    minw = [max([tw(t, s, True) for cell in [h] + [r[j] for r in rows] for t in TOKEN.findall(cell) if t.strip() and len(t) > 1] + [3 * s]) + 2 * pad for j, h in enumerate(heads)]
    if sum(nat) <= w:
        ws = [n + (w - sum(nat)) * n / sum(nat) for n in nat]
    else:  # 注水：自然宽不超过平均份额的列给足自然宽，余量按自然宽比例分给其余列（不低于最小宽）
        k = len(nat); fixed = {}
        while True:
            free = [j for j in range(k) if j not in fixed]
            rem = w - sum(fixed.values())
            if not free: break
            share = rem / len(free)
            newly = {j: nat[j] for j in free if nat[j] <= share}
            if not newly: break
            fixed.update(newly)
        free = [j for j in range(k) if j not in fixed]; rem = w - sum(fixed.values())
        tot = sum(nat[j] for j in free) or 1
        ws = [fixed[j] if j in fixed else max(min(minw[j], nat[j]), rem * nat[j] / tot) for j in range(k)]
        over = sum(ws) - w
        if over > 1e-6:
            big = max(range(k), key=lambda j: ws[j]); ws[big] -= over
    def row(cells, bold_all, yy, fill=None):
        wrapped = [wrap(t, s, ws[j] - 2 * pad, bold_all or j == 0) for j, t in enumerate(cells)]
        n = max(len(x) for x in wrapped); rh = n * 1.34 * s + 0.4 * c.f
        if fill: g.rect(0, yy, w, rh, fill, r=0.25 * c.f if bold_all else 0)
        x = 0
        for j, ln in enumerate(wrapped):
            col = c.D()['text'] if (bold_all or j == 0) else c.T['text']
            lines_block(g, x + pad, yy + 0.2 * c.f, ln, s, col, 1.34 * s, bold_all or j == 0)
            x += ws[j]
        return rh
    y += row(heads, True, y, c.D()['soft'])
    for i, r in enumerate(rows):
        if i % 2 == 1: g.rect(0, y, w, 0, c.T['zebra'])
        rh = row(r, False, y, c.T['zebra'] if i % 2 == 1 else None)
        y += rh
    g.line(0, y, w, y, c.T['line'], c.sw)
    return y, g

def chip_dims(c, t, s, maxw, padx):
    lines = wrap(t, s, maxw - 2 * padx, False)
    wd = max(tw(l, s) for l in lines) + 2 * padx
    return lines, wd, len(lines) * 1.3 * s + 0.42 * c.f

def L_chips(c, b, w):
    g = G(); y = 0
    if b.get('title'): y += blk_title(c, g, y, w, b['title'])
    items = [i for i in b['items'] if vis(i, c.lvl)]
    s = 0.86 * c.f; padx = 0.5 * c.f; gap = 0.36 * c.f
    x = 0; rowh = 0; D = c.D()
    for it in items:
        t = it['t']
        lines, cw, ch = chip_dims(c, t, s, w, padx)
        if x > 0 and x + cw > w:
            y += rowh + gap; x = 0; rowh = 0
        g.rect(x, y, cw, ch, D['soft'], D['stroke'], c.sw, r=min(ch / 2, 0.75 * c.f))
        m = re.match(r'^([0-9A-F]{2}(?: / [0-9A-F]{2})?) (.*)$', t) if b.get('mono') else None
        if m and len(lines) == 1:  # 代码前缀加粗
            code, rest = m.group(1), m.group(2)
            g.text(x + padx, y + ch / 2 + 0.35 * s, code, s, D['text'], True)
            g.text(x + padx + tw(code + ' ', s, True), y + ch / 2 + 0.35 * s, rest, s, c.T['text'])
            cw2 = tw(code + ' ', s, True) + tw(rest, s) + 2 * padx
            if cw2 > cw:  # 粗体略宽：重画背景
                g.items[-3] = g.items[-3].replace(f'width="{cw:.2f}"', f'width="{cw2:.2f}"'); cw = cw2
        else:
            lines_block(g, x + padx, y + 0.21 * c.f, lines, s, c.T['text'], 1.3 * s)
        x += cw + gap; rowh = max(rowh, ch)
    return y + rowh, g

CIRCLED = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫'

def L_flow(c, b, w):
    g = G(); y = 0
    if b.get('title'): y += blk_title(c, g, y, w, b['title'])
    s = 0.86 * c.f; padx = 0.5 * c.f; aw = 1.25 * c.f; gapy = 0.45 * c.f
    D = c.T['d']['state']
    steps = b['steps']
    boxes = []
    for i, st in enumerate(steps):
        t = (CIRCLED[i] + ' ' + st) if b.get('numbered') else st
        lines, bw, bh = chip_dims(c, t, s, min(w * 0.72, w - aw), padx)
        boxes.append((lines, bw, bh))
    # 按行排布
    rows, cur, cx = [], [], 0
    for bx in boxes:
        need = bx[1] + (aw if cur else 0)
        if cur and cx + need > w:
            rows.append(cur); cur = []; cx = aw  # 换行后行首留一个“续”箭头
        cx += (aw if cur else 0) + bx[1]; cur.append(bx)
    rows.append(cur)
    if len(rows) > 1 and min(len(r) for r in rows) == 1 and len(steps) > 2:
        # 窄栏：改成竖排，步骤之间用向下箭头
        ag = 0.9 * c.f
        for i, (lines, bw, bh) in enumerate(boxes):
            g.rect(0, y, bw, bh, D['soft'], D['stroke'], c.sw, r=0.4 * c.f)
            lines_block(g, padx, y + 0.21 * c.f, lines, s, c.T['text'], 1.3 * s)
            y += bh
            if i < len(boxes) - 1:
                ax = 1.0 * c.f
                g.line(ax, y + 0.1 * c.f, ax, y + ag - 0.3 * c.f, c.T['arrow'], c.sw * 1.6)
                arrow_head(g, ax, y + ag - 0.08 * c.f, 0, 1, 0.38 * c.f, c.T['arrow'])
                y += ag
        return y, g
    for ri, row in enumerate(rows):
        rh = max(b_[2] for b_ in row)
        x = 0
        if ri > 0:  # 续行箭头 ↳
            cy = y + rh / 2
            g.path(f'M{0.25 * c.f:.2f},{y - gapy - 0.1 * c.f:.2f} L{0.25 * c.f:.2f},{cy:.2f} L{aw - 0.25 * c.f:.2f},{cy:.2f}', stroke=c.T['arrow'], sw=c.sw * 1.6)
            arrow_head(g, aw - 0.12 * c.f, cy, 1, 0, 0.42 * c.f, c.T['arrow'])
            x = aw
        for bi, (lines, bw, bh) in enumerate(row):
            if bi > 0:
                cy = y + rh / 2
                g.line(x + 0.15 * c.f, cy, x + aw - 0.35 * c.f, cy, c.T['arrow'], c.sw * 1.6)
                arrow_head(g, x + aw - 0.12 * c.f, cy, 1, 0, 0.42 * c.f, c.T['arrow'])
                x += aw
            by = y + (rh - bh) / 2
            g.rect(x, by, bw, bh, D['soft'], D['stroke'], c.sw, r=0.4 * c.f)
            lines_block(g, x + padx, by + 0.21 * c.f, lines, s, c.T['text'], 1.3 * s)
            x += bw
        y += rh + gapy
    return y - gapy, g

def L_fields(c, b, w):
    g = G(); y = 0
    if b.get('title'): y += blk_title(c, g, y, w, b['title'])
    s = 0.82 * c.f; sb = 0.7 * c.f; pad = 0.3 * c.f
    fs = b['fields']
    D = c.D()
    mins = [max(tw(n, s, True), tw(bits, sb)) + 2 * pad for n, bits, _ in fs]
    tot = sum(x[2] for x in fs)
    # 分行：一行内最小宽之和 ≤ w
    rows, cur = [], []
    for i in range(len(fs)):
        if cur and sum(mins[k] for k in cur + [i]) > w:
            rows.append(cur); cur = [i]
        else:
            cur.append(i)
    rows.append(cur)
    bh = 1.25 * s + 1.15 * sb + 0.5 * c.f
    for row in rows:
        wt = sum(fs[k][2] for k in row)
        # 注水分配：按权重分，低于最小宽的固定为最小宽，余量再按权重分给其余格
        fixed = {}
        while True:
            free = [k for k in row if k not in fixed]
            rem = w - sum(fixed.values())
            wt = sum(fs[k][2] for k in free) or 1
            newly = {k: mins[k] for k in free if rem * fs[k][2] / wt < mins[k]}
            if not newly: break
            fixed.update(newly)
        ws = [fixed.get(k, rem * fs[k][2] / wt) for k in row]
        x = 0
        for i, k in enumerate(row):
            n, bits, _ = fs[k]
            g.rect(x, y, ws[i], bh, D['soft'], D['stroke'], c.sw)
            g.text(x + ws[i] / 2, y + 0.25 * c.f + 0.95 * s, n, s, D['text'], True, 'middle')
            if bits:
                g.text(x + ws[i] / 2, y + bh - 0.32 * c.f, bits, sb, c.T['muted'], False, 'middle')
            x += ws[i]
        y += bh + 0.3 * c.f
    return y - 0.3 * c.f, g

def L_stack(c, b, w, title=None):
    g = G(); y = 0
    t = title or b.get('title')
    if t: y += blk_title(c, g, y, w, t)
    s = 0.88 * c.f; ss = 0.76 * c.f; pad = 0.5 * c.f; gap = 0.42 * c.f
    layers = [l for l in b['layers'] if vis(l, c.lvl)]
    for i, l in enumerate(layers):
        D = c.T['d'][l.get('d', c.dom)]
        tl = wrap(l['t'], s, w - 2 * pad, True)
        sl = wrap(l['s'], ss, w - 2 * pad) if l.get('s') else []
        h = len(tl) * 1.3 * s + len(sl) * 1.3 * ss + 0.5 * c.f
        g.rect(0, y, w, h, D['fill'], D['stroke'], c.sw * 1.2, r=0.35 * c.f)
        yy = y + 0.25 * c.f
        yy += lines_block(g, pad, yy, tl, s, D['text'], 1.3 * s, True)
        lines_block(g, pad, yy, sl, ss, c.T['text'] if c.T['bg'] != '#0b1416' else c.T['muted'], 1.3 * ss)
        y += h
        if i < len(layers) - 1:  # 层间连接短线
            cx = w / 2
            g.line(cx, y, cx, y + gap, c.T['arrow'], c.sw * 2.0)
            y += gap
    return y, g

def L_stacks(c, b, w):
    g = G()
    cols = b['cols']; gap = 0.7 * c.f
    cw = (w - gap * (len(cols) - 1)) / len(cols)
    hmax = 0
    for i, col in enumerate(cols):
        h, sg = L_stack(c, col, cw, title=col['title'])
        g.place(sg, i * (cw + gap), 0); hmax = max(hmax, h)
    return hmax, g

def L_tree(c, b, w):
    g = G(); y = 0
    if b.get('title'): y += blk_title(c, g, y, w, b['title'])
    s = 0.88 * c.f; ss = 0.76 * c.f; ind = 1.25 * c.f
    def walk(nodes, depth, y):
        nodes = [n for n in nodes if vis(n, c.lvl)]
        first_mid = last_mid = None
        for n in nodes:
            x = depth * ind
            tl = wrap(n['t'], s, w - x - 0.4 * c.f, True)
            sl = wrap(n['s'], ss, w - x - 0.4 * c.f) if n.get('s') else []
            mid = y + 0.5 * 1.3 * s + 0.1 * c.f
            lc = c.T['line'] if c.T['bg'] != '#0b1416' else c.T['faint']
            if depth > 0:
                g.line(x - ind + 0.12 * c.f, mid, x - 0.05 * c.f, mid, lc, c.sw * 1.4)
            g.add(f'<circle cx="{x + 0.12 * c.f:.2f}" cy="{mid:.2f}" r="{0.16 * c.f:.2f}" fill="{c.D()["stroke"]}"/>')
            yy = y + 0.1 * c.f
            yy += lines_block(g, x + 0.45 * c.f, yy, tl, s, c.D()['text'], 1.3 * s, True)
            yy += lines_block(g, x + 0.45 * c.f, yy, sl, ss, c.T['muted'], 1.3 * ss)
            first_mid = mid if first_mid is None else first_mid
            last_mid = mid
            y = yy + 0.2 * c.f
            if n.get('children'):
                y, fm, lm = walk(n['children'], depth + 1, y)
                if lm is not None:
                    g.line(x + 0.12 * c.f, mid + 0.2 * c.f, x + 0.12 * c.f, lm, lc, c.sw * 1.4)
        return y, first_mid, last_mid
    y, _, _ = walk(b['nodes'], 0, y)
    return y - 0.2 * c.f, g

LAYOUT = dict(text=L_text, kv=L_kv, table=L_table, chips=L_chips, flow=L_flow, fields=L_fields, stack=L_stack, stacks=L_stacks, tree=L_tree)

def src_label(p):
    base = os.path.basename(p).replace('.md', '')
    return re.sub(r'^\d+-', '', base)

def layout_card(card, w, f, lvl, T, show_src):
    c = Ctx(f, lvl, T, card['domain'])
    D = c.D()
    g = G(); pad = 0.85 * f
    inner = w - 2 * pad
    # 标题栏
    ts = 1.12 * f; es = 0.74 * f
    tl = wrap(card['title'], ts, inner - 0.3 * f, True)
    en = card.get('en', '')
    en_inline = len(tl) == 1 and tw(tl[0], ts, True) + 0.6 * f + tw(en, es) <= inner
    hh = len(tl) * 1.3 * ts + (0 if en_inline or not en else 1.3 * es) + 0.75 * f
    body = G(); y = 0
    for b in card['blocks']:
        if not vis(b, lvl):
            continue
        h, bg = LAYOUT[b['type']](c, b, inner)
        body.place(bg, 0, y); y += h + 0.7 * f
    y -= 0.7 * f
    src = None
    if show_src and card.get('src'):
        ss = 0.7 * f
        srcl = wrap('§ 本库：' + ' · '.join(src_label(p) for p in card['src']), ss, inner)
        src = (srcl, ss)
        y += 0.55 * f + len(srcl) * 1.3 * ss
    H = hh + 0.7 * f + y + pad
    def draw(height):
        out = G()
        out.rect(0, 0, w, height, T['card'], D['stroke'], c.sw * 1.6, r=0.7 * f)
        out.add(f'<path d="M0,{0.7 * f:.2f} a{0.7 * f:.2f},{0.7 * f:.2f} 0 0 1 {0.7 * f:.2f},-{0.7 * f:.2f} h{w - 1.4 * f:.2f} a{0.7 * f:.2f},{0.7 * f:.2f} 0 0 1 {0.7 * f:.2f},{0.7 * f:.2f} v{hh - 0.7 * f:.2f} h-{w:.2f} Z" fill="{D["head"]}"/>')
        out.line(0, hh, w, hh, D['stroke'], c.sw * 1.2)
        out.rect(0.0, 0.0, 0, 0, 'none')
        yy = 0.38 * f
        yy += lines_block(out, pad, yy, tl, ts, D['text'], 1.3 * ts, True)
        if en:
            if en_inline:
                out.text(pad + tw(tl[0], ts, True) + 0.6 * f, 0.38 * f + 0.5 * 1.3 * ts + 0.35 * ts, en, es, D['text'], False, opacity='0.75')
            else:
                lines_block(out, pad, yy, [en], es, D['text'], 1.3 * es)
        if card['lvl'] > 1:  # 级别角标
            lab = f"L{card['lvl']}"; bs = 0.7 * f
            bw = tw(lab, bs, True) + 0.6 * f
            out.rect(w - pad - bw, 0.42 * f, bw, 1.05 * f, D['stroke'], r=0.5 * f)
            out.text(w - pad - bw / 2, 0.42 * f + 0.525 * f + 0.35 * bs, lab, bs, '#ffffff', True, 'middle')
        out.place(body, pad, hh + 0.7 * f)
        if src:
            srcl, ss = src
            lines_block(out, pad, height - pad - len(srcl) * 1.3 * ss + 0.1 * f, srcl, ss, T['faint'], 1.3 * ss)
        return out
    return H, draw

# ───────────────────────────── 顶部总图 ─────────────────────────────
def layout_hero(hero, w, f, lvl, T, narrow=False):
    c = Ctx(f, lvl, T, 'state')
    g = G(); pad = 0.9 * f
    ts = 1.2 * f
    titles = G()
    y = 0.35 * f
    # 左：分层模型；右：拓扑
    if narrow:
        lw, rw = w - 2 * pad, w - 2 * pad
    else:
        rw = max(w * 0.30, 16 * f); lw = w - 2 * pad - rw - 1.4 * f
    # —— 分层模型 ——
    m = G(); my = 0
    my += lines_block(m, 0, my, wrap(hero['title'] + '  ' + hero['en'], ts * 0.92, lw, True), ts * 0.92, T['text'], 1.3 * ts, True) + 0.35 * f
    labw = min(max(tw(l['name'], 0.9 * f, True) for l in hero['layers']) + 0.6 * f, lw * 0.16)
    colw = (lw - labw - 0.5 * f) * 0.36; linkw = (lw - labw - 0.5 * f) - 2 * colw
    x_host = labw + 0.5 * f; x_link = x_host + colw; x_dev = x_link + linkw
    hs = m_s = 0.92 * f; ss = 0.76 * f
    # 列头
    for x, t in ((x_host, '主机（Host）'), (x_dev, '设备（Device）')):
        m.text(x + colw / 2, my + 0.95 * f, t, 0.95 * f, T['muted'], True, 'middle')
    m.text(x_link + linkw / 2, my + 0.95 * f, '通信', 0.86 * f, T['faint'], False, 'middle')
    my += 1.5 * f
    for li, L in enumerate(hero['layers']):
        blocks = []
        for side in ('host', 'dev'):
            bx = L[side]
            tl = wrap(bx['t'], hs, colw - 1.0 * f, True)
            sl = wrap(bx['s'], ss, colw - 1.0 * f) if (bx.get('s') and lvl >= 1) else []
            blocks.append((bx, tl, sl))
        lk = L['link']
        lt = wrap(lk['t'], 0.8 * f, linkw - 1.2 * f, True)
        lsub = wrap(lk['s'], 0.72 * f, linkw - 1.2 * f) if lk.get('s') and lvl >= 2 else []
        h = max(max(len(tl) * 1.3 * hs + len(sl) * 1.3 * ss for _, tl, sl in blocks) + 0.7 * f,
                len(lt) * 1.3 * 0.8 * f + len(lsub) * 1.3 * 0.72 * f + 1.4 * f)
        # 层标签
        m.rect(0, my, labw, h, T['d']['note']['soft'], T['d']['note']['stroke'], c.sw, r=0.35 * f)
        nl = wrap(L['name'], 0.88 * f, labw - 0.4 * f, True)
        el = wrap(L['en'], 0.7 * f, labw - 0.4 * f) if lvl >= 2 else []
        th = len(nl) * 1.25 * 0.88 * f + len(el) * 1.2 * 0.7 * f
        yy = my + (h - th) / 2
        yy += lines_block(m, labw / 2, yy, nl, 0.88 * f, T['text'], 1.25 * 0.88 * f, True, 'middle')
        lines_block(m, labw / 2, yy, el, 0.7 * f, T['faint'], 1.2 * 0.7 * f, False, 'middle')
        for (bx, tl, sl), x in zip(blocks, (x_host, x_dev)):
            D = T['d'][bx['d']]
            m.rect(x, my, colw, h, D['fill'], D['stroke'], c.sw * 1.4, r=0.45 * f)
            ch = len(tl) * 1.3 * hs + len(sl) * 1.3 * ss
            yy = my + (h - ch) / 2
            yy += lines_block(m, x + colw / 2, yy, tl, hs, D['text'], 1.3 * hs, True, 'middle')
            lines_block(m, x + colw / 2, yy, sl, ss, T['text'] if T['bg'] != '#0b1416' else T['muted'], 1.3 * ss, False, 'middle')
        # 通信箭头（双向）
        cy = my + h / 2 + 0.15 * f
        x1, x2 = x_link + 0.35 * f, x_dev - 0.35 * f
        solid = lk.get('solid')
        m.line(x1 + 0.4 * f, cy, x2 - 0.4 * f, cy, T['d']['hw']['stroke'] if solid else T['arrow'], c.sw * (3 if solid else 1.6), None if solid else f'{0.5 * f:.2f} {0.35 * f:.2f}')
        col = T['d']['hw']['stroke'] if solid else T['arrow']
        arrow_head(m, x2, cy, 1, 0, 0.55 * f, col); arrow_head(m, x1, cy, -1, 0, 0.55 * f, col)
        tht = len(lt) * 1.3 * 0.8 * f
        lines_block(m, x_link + linkw / 2, cy - 0.35 * f - tht, lt, 0.8 * f, T['text'], 1.3 * 0.8 * f, True, 'middle')
        lines_block(m, x_link + linkw / 2, cy + 0.35 * f, lsub, 0.72 * f, T['muted'], 1.3 * 0.72 * f, False, 'middle')
        my += h + 0.45 * f
    # 线缆一行
    cab = '线缆：USB 2.0 D+ / D− · SuperSpeed TX / RX 差分对 · Type-C CC / VBUS / VCONN' if lvl >= 2 else '线缆：D+ / D− · SuperSpeed TX / RX · Type-C CC / VBUS'
    cl = wrap(cab, 0.8 * f, lw - x_host)
    my += lines_block(m, x_host, my - 0.1 * f, cl, 0.8 * f, T['muted'], 1.3 * 0.8 * f)
    mh = my
    # —— 拓扑 ——
    tp = hero['topology']; t = G(); ty = 0
    ty += lines_block(t, 0, ty, wrap(tp['title'], ts * 0.92, rw, True), ts * 0.92, T['text'], 1.3 * ts, True) + 0.35 * f
    D = T['d']['hw']
    nodes = tp['chain']
    bwid = rw * 0.86
    for i, n in enumerate(nodes):
        nl = wrap(n, 0.88 * f, bwid - 0.8 * f, True)
        bh = len(nl) * 1.3 * 0.88 * f + 0.6 * f
        xoff = (rw - bwid) * (i / max(1, len(nodes) - 1))
        dd = T['d']['device'] if i == len(nodes) - 1 else (T['d']['host'] if i == 0 else D)
        dash = f'{0.4 * f:.2f} {0.3 * f:.2f}' if '…' in n else None
        t.rect(xoff, ty, bwid, bh, dd['fill'], dd['stroke'], c.sw * 1.4, r=0.4 * f, dash=dash)
        lines_block(t, xoff + bwid / 2, ty + 0.3 * f, nl, 0.88 * f, dd['text'], 1.3 * 0.88 * f, True, 'middle')
        ty += bh
        if i < len(nodes) - 1:
            nx = (rw - bwid) * ((i + 1) / max(1, len(nodes) - 1))
            x0 = xoff + bwid * 0.18; x1_ = nx + bwid * 0.18
            t.path(f'M{x0:.2f},{ty:.2f} L{x0:.2f},{ty + 0.5 * f:.2f} L{x1_:.2f},{ty + 0.5 * f:.2f} L{x1_:.2f},{ty + 0.95 * f:.2f}', stroke=T['arrow'], sw=c.sw * 1.6)
            arrow_head(t, x1_, ty + 1.05 * f, 0, 1, 0.4 * f, T['arrow'])
            ty += 1.1 * f
    ty += 0.55 * f
    for n in tp['notes']:
        if n.get('lvl', 1) > lvl: continue
        nl = wrap(n['t'], 0.84 * f, rw - 1.0 * f)
        t.add(f'<circle cx="{0.3 * f:.2f}" cy="{ty + 0.6 * f:.2f}" r="{0.17 * f:.2f}" fill="{D["stroke"]}"/>')
        ty += lines_block(t, 0.8 * f, ty, nl, 0.84 * f, T['text'], 1.32 * 0.84 * f) + 0.1 * f
    th = ty
    if narrow:
        H = 0.9 * f + mh + 1.2 * f + th + 0.9 * f
    else:
        H = 0.9 * f + max(mh, th) + 0.9 * f
    def draw(height):
        out = G()
        out.rect(0, 0, w, height, T['card'], TEAL, c.sw * 2.2, r=0.8 * f)
        out.place(m, pad, 0.9 * f)
        if narrow:
            out.place(t, pad, 0.9 * f + mh + 1.2 * f)
        else:
            out.line(pad + lw + 0.7 * f, 1.2 * f, pad + lw + 0.7 * f, height - 1.2 * f, T['line'], c.sw * 1.2, f'{0.3 * f:.2f} {0.3 * f:.2f}')
            out.place(t, pad + lw + 1.4 * f, 0.9 * f)
        return out
    return H, draw

# ───────────────────────────── 整页 ─────────────────────────────
def compose(data, tgt, f, cols, bleed=0.0, final=False):
    lvl = tgt['lvl']; T = theme(tgt['theme'], data['domains'])
    W, Hh = tgt['w'], tgt['h']
    mg = tgt['margin']
    top0 = Hh * tgt.get('top_reserve', 0); bot0 = Hh * tgt.get('bottom_reserve', 0)
    cw_all = W - 2 * mg
    gap = 1.1 * f
    # 页眉
    head_h = 3.9 * f
    # 页脚
    narrow = cols <= 2
    hero_h, hero_draw = layout_hero(data['hero'], cw_all, f, lvl, T, narrow=narrow)
    colw = (cw_all - gap * (cols - 1)) / cols
    if not final and cols > 1 and colw < tgt.get('min_col_em', 21) * f:
        return False, 1e9
    cards = [cd for cd in data['cards'] if cd['lvl'] <= lvl and (not tgt.get('only_cards') or cd['id'] in tgt['only_cards'])]
    show_src = tgt['kind'] == 'paper' and lvl >= 2
    lay = []
    for cd in cards:
        span = min(cd.get('span', 1) if lvl >= 3 else 1, cols)
        wcard = colw * span + gap * (span - 1)
        h, draw = layout_card(cd, wcard, f, lvl, T, show_src)
        lay.append((span, wcard, h, draw))
    def pack(order):
        heights = [0.0] * cols; pl = []
        for i in order:
            span, wcard, h, draw = lay[i]
            best = min(range(cols - span + 1), key=lambda k: (max(heights[k:k + span]), k))
            y = max(heights[best:best + span])
            pl.append(dict(i=i, c=best, span=span, y=y, h=h, draw=draw, w=wcard))
            for k in range(best, best + span):
                heights[k] = y + h + gap
        return max(heights) if pl else 0, pl, heights
    import random
    rnd = random.Random(7)
    n = len(lay)
    orders = [list(range(n)), sorted(range(n), key=lambda i: -lay[i][2] * lay[i][0])]
    for _ in range(400):
        o = list(range(n)); rnd.shuffle(o); orders.append(o)
    best = None
    for o in orders:
        hmax, pl, heights = pack(o)
        # 次要目标：各列高度差小（少留白）
        spread = sum(hmax - x for x in heights)
        key = (round(hmax, 3), spread)
        if best is None or key < best[0]:
            best = (key, pl, heights)
    _, placed, heights = best
    body_h = max(heights) - gap if cards else 0
    foot_h, ft = build_footer(data, tgt, cards, f, cw_all, T, tgt.get('paper') or f"{W}×{Hh}")
    content_top = top0 + mg + head_h + gap
    grid_top = content_top + hero_h + gap
    avail = Hh - bot0 - mg - foot_h - gap - grid_top
    fits = body_h <= avail + 1e-6
    if not final:
        return fits, body_h - avail
    # —— 拉伸每列最后一张卡，底边对齐 ——
    bottom = avail
    for k in range(cols):
        inc = [p for p in placed if p['c'] <= k < p['c'] + p['span']]
        if not inc: continue
        last = max(inc, key=lambda p: p['y'] + p['h'])
        if last['span'] == 1:
            last['h'] = bottom - last['y']
    for p in placed:
        if p['span'] > 1:
            below = [q for q in placed if q is not p and q['y'] > p['y'] and q['c'] < p['c'] + p['span'] and p['c'] < q['c'] + q['span']]
            if not below: p['h'] = bottom - p['y']
    # —— 输出 ——
    svg = G()
    BW, BH = W + 2 * bleed, Hh + 2 * bleed
    svg.rect(0, 0, BW, BH, T['bg'])
    # 背景点阵
    step = 2.4 * f
    svg.add(f'<rect x="0" y="0" width="{BW:.2f}" height="{BH:.2f}" fill="url(#dots)"/>')
    page = G()
    # 页眉条
    hb = G()
    hb.rect(0, 0, cw_all, head_h, T['band'], r=0.8 * f)
    title = data['meta']['title']
    t1 = 1.75 * f
    hb.text(1.2 * f, head_h / 2 - 0.15 * f, title, t1, T['band_text'], True)
    sub = data['meta']['subtitle']
    lvinfo = data['meta']['levels'][lvl]
    sizes = tgt.get('paper') or f"{W}×{Hh}"
    hb.text(1.2 * f, head_h / 2 + 1.25 * f, sub, 0.86 * f, T['band_sub'])
    # 右侧：级别阶梯
    lx = cw_all - 1.2 * f
    steps = [(k, data['meta']['levels'][k]['name'], {1: 'A4', 2: 'A3', 3: 'A2', 4: 'A1'}[k]) for k in (4, 3, 2, 1)]
    if not narrow:
        for k, nm, pz in steps:
            lab = f'{pz} · {nm}'; s = 0.74 * f
            bw = tw(lab, s, k == lvl) + 1.0 * f
            lx -= bw
            on = k <= lvl
            hb.rect(lx, head_h * 0.4 - 0.65 * f, bw, 1.3 * f, '#ffffff' if k == lvl else ('none'), '#ffffff', c_sw(f) * 1.2, r=0.65 * f, opacity=None if on else '0.55')
            hb.text(lx + bw / 2, head_h * 0.4 + 0.26 * f, lab, s, TEAL if k == lvl else '#ffffff', k == lvl, 'middle')
            lx -= 0.4 * f
        hb.text(cw_all - 1.2 * f, head_h / 2 + 1.25 * f, f'本图颗粒度：{lvinfo["name"]} — {lvinfo["desc"]}', 0.72 * f, T['band_sub'], False, 'end')
    else:
        hb.text(cw_all - 1.2 * f, head_h / 2 - 0.15 * f, lvinfo['name'], 0.86 * f, '#ffffff', True, 'end')
    page.place(hb, mg, top0 + mg)
    page.place(hero_draw(hero_h), mg, content_top)
    for p in placed:
        page.place(p['draw'](p['h']), mg + p['c'] * (colw + gap), grid_top + p['y'])
    page.place(ft, mg, Hh - bot0 - mg - foot_h + 0.3 * f)
    svg.place(page, bleed, bleed)
    return svg, (BW, BH), T

def build_footer(data, tgt, cards, f, cw_all, T, sizes):
    ft = G(); s = 0.74 * f
    used = []
    for cd in cards:
        if cd['domain'] not in used: used.append(cd['domain'])
    items = [('图例', None)] + [(data['domains'][d]['name'], d) for d in used]
    note = '实线箭头 = 真实总线传输，虚线 = 逻辑通信'
    right = f'USBTree · {data["meta"]["site"]} · MIT'
    line = 0; x = 0; lh = 1.45 * f
    def base(l): return l * lh + 0.95 * f
    for nm, d in items:
        wd = (tw(nm, s, True) + 0.6 * f) if d is None else (1.3 * f + tw(nm, s) + 1.0 * f)
        if x + wd > cw_all and x > 0:
            line += 1; x = 0
        if d is None:
            ft.text(x, base(line), nm, s, T['muted'], True)
        else:
            D = T['d'][d]
            ft.rect(x, base(line) - 0.7 * f, 1.0 * f, 0.9 * f, D['fill'], D['stroke'], c_sw(f) * 1.4, r=0.2 * f)
            ft.text(x + 1.3 * f, base(line), nm, s, T['text'])
        x += wd
    wn, wr = tw(note, s) + 0.4 * f, tw(right, s, True)
    if x + wn + wr + 1.0 * f <= cw_all:
        ft.text(x + 0.4 * f, base(line), note, s, T['faint'])
        ft.text(cw_all, base(line), right, s, T['muted'], True, 'end')
    elif wn + wr + 1.0 * f <= cw_all:
        line += 1
        ft.text(0, base(line), note, s, T['faint'])
        ft.text(cw_all, base(line), right, s, T['muted'], True, 'end')
    else:
        line += 1; ft.text(0, base(line), right, s, T['muted'], True)
    if tgt['kind'] == 'paper':
        msg = ('内容取自 USBTree 本库文章（各卡片底部 § 列出），文章逐条溯源到 USB-IF / Bluetooth SIG 官方规范章节；数值以规范原文为准。'
               f'  {sizes} 横版 · 生成于 {datetime.date.today().isoformat()}')
        for ln in wrap(msg, 0.7 * f, cw_all):
            line += 1; ft.text(0, base(line) - 0.1 * f, ln, 0.7 * f, T['faint'])
    return base(line) + 0.5 * f, ft

def c_sw(f):
    return 0.06 * f

def fit(data, tgt):
    best = None
    for cols in tgt['cols']:
        lo, hi = tgt['fmin'], tgt['fmax']
        ok, _ = compose(data, tgt, lo, cols)
        if not ok:
            continue
        for _ in range(26):
            mid = (lo + hi) / 2
            if compose(data, tgt, mid, cols)[0]: lo = mid
            else: hi = mid
        # 偏好：字大优先；同字号附近偏好更少列（卡片更宽、更易读）
        score = lo * (1 - 0.012 * cols)
        if not best or score > best[0]:
            best = (score, lo, cols)
    if not best:
        raise SystemExit(f"{tgt['id']}: 最小字号下也放不下，需减内容或加列")
    return best[1], best[2]

def otf_to_ttf(font, max_err=1.0):
    """把子集字体的 CFF 轮廓转成 TrueType（glyf）——Chrome 打印 PDF 时可嵌入为 CIDFontType2，而不是 Type 3。"""
    order = font.getGlyphOrder()
    gs = font.getGlyphSet()
    glyf = newTable('glyf'); glyf.glyphOrder = order; glyf.glyphs = {}
    for name in order:
        pen = TTGlyphPen(gs)
        gs[name].draw(Cu2QuPen(pen, max_err, reverse_direction=True))
        glyf.glyphs[name] = pen.glyph()
    for name in order:
        g = glyf.glyphs[name]
        if g.numberOfContours: g.recalcBounds(glyf)
        else: g.xMin = g.yMin = g.xMax = g.yMax = 0
    font['loca'] = newTable('loca'); font['glyf'] = glyf
    for t in ('CFF ', 'VORG'):
        if t in font: del font[t]
    maxp = newTable('maxp'); maxp.tableVersion = 0x00010000
    for k in ('maxZones',): setattr(maxp, k, 1)
    for k in ('maxTwilightPoints', 'maxStorage', 'maxFunctionDefs', 'maxInstructionDefs', 'maxStackElements', 'maxSizeOfInstructions', 'maxComponentElements'):
        setattr(maxp, k, 0)
    maxp.numGlyphs = len(order)
    font['maxp'] = maxp
    maxp.recalc(font)
    post = font['post']; post.formatType = 2.0; post.extraNames = []; post.mapping = {}; post.glyphOrder = order
    font['head'].glyphDataFormat = 0
    font.sfntVersion = '\x00\x01\x00\x00'

def font_css(final_chars):
    css = []
    for bold, path in ((False, FONT_REG), (True, FONT_BOLD)):
        chars = ''.join(sorted(final_chars[bold] | set('0123456789')))
        opts = ftsubset.Options(); opts.flavor = 'woff2'; opts.layout_features = ['*']; opts.name_IDs = ['*']; opts.notdef_outline = True
        opts.font_number = FONT_INDEX
        font = ftsubset.load_font(path, opts)
        sub = ftsubset.Subsetter(opts); sub.populate(text=chars); sub.subset(font)
        otf_to_ttf(font)
        buf = io.BytesIO(); ftsubset.save_font(font, buf, opts)
        b64 = base64.b64encode(buf.getvalue()).decode()
        css.append(f"@font-face{{font-family:{FAMILY};font-weight:{700 if bold else 400};src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return ''.join(css)

def render(data, tgt, bleed=0.0, embed=True):
    f, cols = fit(data, tgt)
    USED[False].clear(); USED[True].clear()
    svg, (BW, BH), T = compose(data, tgt, f, cols, bleed=bleed, final=True)
    for b in (False, True):
        miss = sorted(c for c in USED[b] if ord(c) > 32 and ord(c) not in M[b].cmap)
        if miss: print(f"  ⚠ 字体缺字（会回退到系统字体）：{''.join(miss)}", file=sys.stderr)
    unit = tgt['unit']
    dims = f'width="{BW:g}{unit}" height="{BH:g}{unit}"' if unit == 'mm' else f'width="{BW}" height="{BH}"'
    style = (font_css(USED) if embed else '') + f"text{{font-family:{FONT_STACK};white-space:pre}}"
    step = 2.4 * f
    defs = (f'<defs><style>{style}</style>'
            f'<pattern id="dots" width="{step:.2f}" height="{step:.2f}" patternUnits="userSpaceOnUse">'
            f'<circle cx="{step / 2:.2f}" cy="{step / 2:.2f}" r="{0.07 * f:.2f}" fill="{T["grid"]}"/></pattern></defs>')
    title = f"{data['meta']['title']} · {data['meta']['levels'][tgt['lvl']]['name']}"
    out = (f'<svg xmlns="http://www.w3.org/2000/svg" {dims} viewBox="0 0 {BW:g} {BH:g}" lang="zh-CN">'
           f'<title>{esc(title)}</title>{defs}' + ''.join(svg.items) + '</svg>')
    unit_pt = (f / MM_PER_PT) if unit == 'mm' else f
    info = dict(id=tgt['id'], kind=tgt['kind'], lvl=tgt['lvl'], theme=tgt['theme'], w=tgt['w'], h=tgt['h'], unit=unit, cols=cols,
                body=round(unit_pt, 2), smallest=round(unit_pt * 0.7, 2), size_unit='pt' if unit == 'mm' else 'px', bleed=bleed,
                paper=tgt.get('paper'))
    return out, info

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='')
    ap.add_argument('--bleed', type=float, default=3.0, help='纸张额外输出带出血版（mm），0 = 不输出')
    ap.add_argument('--no-embed', action='store_true')
    a = ap.parse_args()
    data = yaml.safe_load(open(os.path.join(HERE, 'usb-architecture.yaml'), encoding='utf8'))
    os.makedirs(a.out, exist_ok=True)
    only = [x for x in a.only.split(',') if x]
    infos = []
    for tgt in TARGETS:
        if only and not any(o in tgt['id'] for o in only):
            continue
        svg, info = render(data, tgt, embed=not a.no_embed)
        open(os.path.join(a.out, tgt['id'] + '.svg'), 'w', encoding='utf8').write(svg)
        infos.append(info)
        print(f"{tgt['id']}: L{info['lvl']} cols={info['cols']} 正文 {info['body']}{info['size_unit']} 最小字≈{info['smallest']}{info['size_unit']}")
        if tgt['kind'] == 'paper' and a.bleed > 0:
            svg2, info2 = render(data, tgt, bleed=a.bleed, embed=not a.no_embed)
            open(os.path.join(a.out, tgt['id'] + '-bleed3mm.svg'), 'w', encoding='utf8').write(svg2)
    json.dump(infos, open(os.path.join(a.out, 'targets.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
