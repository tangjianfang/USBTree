#!/usr/bin/env python3
"""把 16:9 母版做成可手传的短视频发布包。

不重渲染 Manim，也不重新配音。母版底部已经烧了中文字幕：这里先裁掉那一条，
再按 WebVTT 在竖版安全区写一层更大的字幕，避免双字幕，也避免缩进 9:16 后字小到看不清。

  python3 videos/tools/publish_kit.py                  # 全部已有成片
  python3 videos/tools/publish_kit.py 01-enumeration   # 指定 id
  python3 videos/tools/publish_kit.py --still 01-enumeration

每个 videos/publish/<id>/：
  vertical.mp4      1080×1920 H.264 + AAC
  cover-9x16.jpg    抖音 / 视频号 / B 站 / YouTube Shorts 封面
  cover-3x4.jpg     小红书 3:4 封面
  文案.md           各平台可直接粘贴的标题、正文、话题
  kit.json          时长、分辨率、体积和同一份文案

依赖：ffmpeg、Pillow、一种中文字体（fonts-noto-cjk 的 Noto Sans CJK SC，或文泉驿微米黑）。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
except ImportError:
    sys.exit("需要 Pillow：sudo apt-get install -y python3-pil    或    pip install pillow")

HERE = Path(__file__).resolve().parents[1]          # videos/
ROOT = HERE.parent
PUB = ROOT / "site" / "public" / "videos"
DEST_ROOT = HERE / "publish"
WORK = HERE / "out" / "publish"
SITE = "https://usbtree.gumuhub.com"

# 母版 1920×1080 里，底部字幕白字稳定落在 y≈979–1024。裁到 960 去掉字幕条，正文还在。
CROP_H = 960
# 9:16 画布。画面靠左，给右侧点赞栏留出空档；字幕放在画面下方、底部文案区之上。
CANVAS = (1080, 1920)
PIC_W, PIC_H = 900, 450
PIC_X = 48
TOP_SAFE = 268
SUB_LEFT = 48
SUB_RIGHT = 176          # 字幕右缘停在 x=904，不进右侧按钮
SUB_FONT = 40
BOTTOM_SAFE = 1500       # 这行以下不放需要阅读的字
XHS = (1080, 1440)

BG = (14, 17, 22)
TEAL = (45, 212, 191)
FG = (230, 237, 243)
MUTED = (168, 176, 186)
PANEL = (19, 24, 32)

# 平台后台的常见字数上限（按 Unicode 码位计）。超出就让命令失败，避免截出半句话。
LIMITS = {
    "douyin": 1000,
    "channels_short": 16,
    "channels": 1000,
    "xhs_title": 20,
    "xhs": 1000,
    "bili_title": 80,
    "bili": 2000,
    "bili_tag": 20,
    "yt_title": 100,
    "yt": 5000,
}


def find_font(bold: bool = False) -> tuple[str, int]:
    """返回 (字体文件, TTC 索引)。索引 2 是 Noto Sans CJK SC。"""
    name = "NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc"
    for base in (
        Path("/usr/share/fonts/opentype/noto"),
        Path("/usr/share/fonts/noto-cjk"),
        Path("/usr/share/fonts/truetype/noto"),
    ):
        p = base / name
        if p.exists():
            return str(p), 2
    fallback = Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc")
    if fallback.exists():
        return str(fallback), 0
    sys.exit("找不到中文字体。请安装 fonts-noto-cjk 或 fonts-wqy-microhei。")


FONT_PATH, FONT_INDEX = find_font(False)
FONT_BOLD, FONT_BOLD_INDEX = find_font(True)
FONT_DIR = str(Path(FONT_PATH).parent)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path, index = (FONT_BOLD, FONT_BOLD_INDEX) if bold else (FONT_PATH, FONT_INDEX)
    return ImageFont.truetype(path, size, index=index)


ASS_FONT = font(32).getname()[0]


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def probe(path: Path) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        text=True,
    )
    return json.loads(out)


def stream(info: dict, kind: str) -> dict:
    for s in info.get("streams", []):
        if s.get("codec_type") == kind:
            return s
    return {}


def parse_catalog(text: str) -> dict:
    """按缩进读 videos.yaml。足够覆盖 groups / videos 这种一层列表。"""
    lines = text.splitlines()
    root: dict = {}
    # 栈： (indent, container)
    stack: list[tuple[int, object]] = [(-1, root)]

    def scalar(raw: str):
        raw = re.split(r"\s+#", raw, maxsplit=1)[0].strip()
        if raw.startswith("[") and raw.endswith("]"):
            inner = raw[1:-1].strip()
            return [] if not inner else [p.strip().strip("'\"") for p in inner.split(",")]
        if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
            return raw[1:-1]
        if re.fullmatch(r"-?\d+", raw):
            return int(raw)
        if re.fullmatch(r"-?\d+\.\d+", raw):
            return float(raw)
        return raw

    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        body = line.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        container = stack[-1][1]
        if body.startswith("- "):
            if not isinstance(container, list):
                raise SystemExit(f"列表项没有挂在列表上：{body}")
            item: dict = {}
            container.append(item)
            stack.append((indent, item))
            rest = body[2:].strip()
            if rest:
                if ":" not in rest:
                    raise SystemExit(f"无法解析：{rest}")
                k, _, v = rest.partition(":")
                item[k.strip()] = scalar(v)
            continue
        if ":" not in body:
            raise SystemExit(f"无法解析：{body}")
        k, _, v = body.partition(":")
        k, v = k.strip(), v.strip()
        if v:
            if not isinstance(container, dict):
                raise SystemExit(f"键写进了非映射：{body}")
            container[k] = scalar(v)
            continue
        # 空值：往下看第一行非空内容，决定是列表还是映射
        j = i
        while j < len(lines) and (not lines[j].strip() or lines[j].lstrip().startswith("#")):
            j += 1
        child: object = [] if j < len(lines) and lines[j].strip().startswith("- ") else {}
        if not isinstance(container, dict):
            raise SystemExit(f"键写进了非映射：{body}")
        container[k] = child
        stack.append((indent, child))
    return root


def load_catalog() -> tuple[list[dict], list[dict]]:
    doc = parse_catalog((HERE / "videos.yaml").read_text(encoding="utf-8"))
    groups = doc.get("groups") or []
    videos = doc.get("videos") or []
    if not isinstance(videos, list):
        raise SystemExit("videos.yaml 的 videos: 不是列表")
    return groups, videos


def page_title(rel: str) -> str:
    text = (ROOT / rel).read_text(encoding="utf-8")
    fm = re.match(r"^---\n(.*?)\n---", text, re.S)
    if fm:
        m = re.search(r"^title:\s*(.+)$", fm.group(1), re.M)
        if m:
            return m.group(1).strip().strip("'\"")
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else Path(rel).stem


def page_url(rel: str) -> str:
    slug = rel[:-3] if rel.endswith(".md") else rel
    return f"{SITE}/{slug}/"


def parse_vtt(text: str) -> list[tuple[float, float, str]]:
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        time = next((ln for ln in lines if "-->" in ln), None)
        if not time:
            continue
        a, b = [p.strip().split()[0] for p in time.split("-->")]
        body = "".join(ln for ln in lines if "-->" not in ln and not re.fullmatch(r"\d+", ln) and not ln.startswith("NOTE") and not ln.startswith("WEBVTT"))
        if not body:
            continue
        if body.startswith("规范出处"):
            # 片尾画面已经逐条列出章节。字幕只指向画面，不把整段出处再铺一层。
            body = "规范出处见画面，章节已列在上方。"
        cues.append((ts_sec(a), ts_sec(b), body))
    return cues


def ts_sec(s: str) -> float:
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def ass_time(t: float) -> str:
    cs_total = int(round(max(t, 0) * 100))
    cs = cs_total % 100
    sec = cs_total // 100
    s = sec % 60
    minutes = sec // 60
    m = minutes % 60
    h = minutes // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def ass_escape(s: str) -> str:
    return s.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def write_ass(cues: list[tuple[float, float, str]], sub_y: int, path: Path) -> None:
    if sub_y + SUB_FONT * 4 > BOTTOM_SAFE:
        raise SystemExit(f"字幕起点 {sub_y} 太低，会进入平台底部文案区")
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {CANVAS[0]}
PlayResY: {CANVAS[1]}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{ASS_FONT},{SUB_FONT},&H00F3EDE6,&H000000FF,&H0016110E,&H0016110E,0,0,0,0,100,100,0,0,3,12,0,7,{SUB_LEFT},{SUB_RIGHT},{sub_y},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = [header]
    for a, b, text in cues:
        rows.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{ass_escape(text)}")
    path.write_bytes(b"\xef\xbb\xbf" + "\n".join(rows).encode("utf-8") + b"\n")


def wrap(text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for ch in text:
        trial = cur + ch
        if fnt.getlength(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines or [""]


def extract_frame(src: Path, t: float, dest: Path) -> None:
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1", str(dest)])


def crop_frame(im: Image.Image) -> Image.Image:
    return im.convert("RGB").crop((0, 0, im.width, CROP_H))


def fit_title(text: str, max_w: int) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    size = 54
    while size >= 40:
        fnt = font(size, bold=True)
        lines = wrap(text, fnt, max_w)
        if len(lines) <= 2:
            return fnt, lines
        size -= 2
    fnt = font(40, bold=True)
    return fnt, wrap(text, fnt, max_w)[:2]


def paint(size: tuple[int, int], poster: Image.Image, *, title: str, kicker: str, meta: str,
          caption: str | None, pic: tuple[int, int, int, int]) -> Image.Image:
    """模糊铺底 + 标题区 + 可选的静帧画面。caption 只用于封面；成片字幕走 ASS。"""
    W, H = size
    src = crop_frame(poster)
    scale = max(W / src.width, H / src.height)
    bg = src.resize((int(src.width * scale) + 1, int(src.height * scale) + 1), Image.Resampling.LANCZOS)
    left = max((bg.width - W) // 2, 0)
    top = max((bg.height - H) // 2, 0)
    bg = bg.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(radius=18))
    bg = ImageEnhance.Brightness(bg).enhance(0.38)
    bg = Image.blend(bg, Image.new("RGB", (W, H), (8, 10, 14)), 0.42)
    canvas = bg.convert("RGBA")
    veil = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    for y in range(min(520, H)):
        vd.line([(0, y), (W, y)], fill=(8, 10, 14, int(150 * (1 - y / 520))))
    fade_from = max(H - 720, 0)
    span = max(H - fade_from, 1)
    for n, y in enumerate(range(fade_from, H)):
        vd.line([(0, y), (W, y)], fill=(8, 10, 14, int(180 * n / span)))
    canvas = Image.alpha_composite(canvas, veil)
    draw = ImageDraw.Draw(canvas)
    pic_x, pic_y, pic_w, pic_h = pic
    text_w = pic_w
    title_font, title_lines = fit_title(title, text_w)
    kicker_font = font(26, bold=True)
    meta_font = font(26)
    y = TOP_SAFE if H > 1600 else 88
    draw.text((pic_x, y), kicker, font=kicker_font, fill=TEAL)
    y += 44
    for line in title_lines:
        draw.text((pic_x, y), line, font=title_font, fill=FG)
        y += int(title_font.size * 1.25)
    y += 8
    for line in wrap(meta, meta_font, text_w):
        draw.text((pic_x, y), line, font=meta_font, fill=MUTED)
        y += 36
    title_bottom = y
    if pic_y < title_bottom + 16:
        raise SystemExit(f"标题区（到底 {title_bottom}）和画面（{pic_y}）重叠，请缩短标题")
    draw.rectangle([pic_x - 3, pic_y - 3, pic_x + pic_w + 3, pic_y + pic_h + 3], outline=TEAL, width=3)
    draw.rectangle([pic_x, pic_y, pic_x + pic_w, pic_y + pic_h], fill=BG)
    sharp = crop_frame(poster).resize((pic_w, pic_h), Image.Resampling.LANCZOS)
    canvas.paste(sharp, (pic_x, pic_y))
    if caption:
        cap_font = font(36 if H > 1600 else 34)
        cy = pic_y + pic_h + 36
        for line in wrap(caption, cap_font, text_w)[:3]:
            if cy > (BOTTOM_SAFE if H > 1600 else H - 80):
                break
            tw = cap_font.getlength(line)
            pad_x, pad_y = 16, 10
            box = [pic_x, cy - 2, pic_x + tw + pad_x * 2, cy + cap_font.size + pad_y]
            draw.rounded_rectangle(box, radius=10, fill=(*BG, 230))
            draw.text((pic_x + pad_x, cy), line, font=cap_font, fill=FG)
            cy += int(cap_font.size * 1.45) + 8
    # 顶部一条品牌色，被状态栏挡住也没关系
    draw.rectangle([0, 0, W, 8], fill=TEAL)
    return canvas.convert("RGB")


def stack_bottom(title: str, meta: str, text_w: int, top: int) -> int:
    """与 paint() 里标题区的走线一致，返回标题区结束的 y。"""
    title_font, title_lines = fit_title(title, text_w)
    meta_lines = wrap(meta, font(26), text_w)
    return top + 44 + int(title_font.size * 1.25) * len(title_lines) + 8 + 36 * len(meta_lines)


def layout_9x16(title: str, meta: str) -> dict:
    pic_y = stack_bottom(title, meta, PIC_W, TOP_SAFE) + 24
    sub_y = pic_y + PIC_H + 36
    if sub_y + SUB_FONT * 5 > BOTTOM_SAFE:
        raise SystemExit("竖版布局放不下四行字幕，请缩短标题")
    return {"pic": (PIC_X, pic_y, PIC_W, PIC_H), "sub_y": sub_y}


def layout_xhs(title: str, meta: str) -> tuple[int, int, int, int]:
    pic_x, pic_w, pic_h = 48, 984, 492
    pic_y = stack_bottom(title, meta, pic_w, 88) + 28
    if pic_y + pic_h > 1440 - 80:
        raise SystemExit("3:4 封面放不下画面，请缩短标题")
    return (pic_x, pic_y, pic_w, pic_h)


def ff_filter_path(path: Path) -> str:
    return str(path).replace("\\", r"\\").replace(":", r"\:").replace("'", r"\'")


def encode(src: Path, bg: Path, ass: Path, pic: tuple[int, int, int, int], dest: Path, still_at: float | None) -> None:
    pic_x, pic_y, pic_w, pic_h = pic
    # setpts 把快进后的时间轴拉回 0，否则静帧的第一张会在画面到达之前就输出，矩形里是空的。
    fc = (
        f"[0:v]crop=1920:{CROP_H}:0:0,scale={pic_w}:{pic_h}:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[fg];"
        f"[1:v]setpts=PTS-STARTPTS[bg];"
        f"[bg][fg]overlay={pic_x}:{pic_y}:format=auto:shortest=1,"
        f"subtitles={ff_filter_path(ass)}:fontsdir={ff_filter_path(Path(FONT_DIR))},format=yuv420p[v]"
    )
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-framerate", "30", "-loop", "1", "-i", str(bg)]
    if still_at is not None:
        # 输入侧快进。调用方已把 ASS 时间减去同一偏移，静帧字幕才对得上这一帧。
        dest.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{still_at:.3f}", "-i", str(src),
               "-framerate", "30", "-loop", "1", "-i", str(bg),
               "-filter_complex", fc, "-map", "[v]", "-frames:v", "1", str(dest)]
    else:
        cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "0:a:0",
                "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation", "-crf", "22",
                "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", "-shortest", str(dest)]
    run(cmd)


def tags_of(v: dict) -> list[str]:
    tags = []
    for t in v.get("tags") or []:
        t = str(t).strip().lstrip("#")
        if not t or t in tags:
            continue
        if any(ch.isspace() for ch in t):
            raise SystemExit(f"{v['id']} 的话题不能含空格：{t}")
        tags.append(t)
    if "USBTree" not in tags:
        tags.append("USBTree")
    return tags


def article_lines(v: dict) -> list[tuple[str, str]]:
    out = []
    for rel in v.get("pages") or []:
        out.append((page_title(rel), page_url(rel)))
    return out


def build_copy(v: dict, n_total: int) -> dict[str, str]:
    pages = article_lines(v)
    arts = "\n".join(f"{title}\n{url}" for title, url in pages)
    specs = "；".join(str(s) for s in v.get("specs") or [])
    tag_line = " ".join(f"#{t}" for t in tags_of(v))
    order = int(v["order"])
    body = (
        f"{v['title']}\n\n"
        f"{v['summary']}\n\n"
        f"这是学习顺序第 {order} 集，共 {n_total} 集。\n\n"
        f"规范出处：{specs}\n\n"
        f"配套文章：\n{arts}\n\n"
        f"系列与 16:9 原片：\n{SITE}/videos/#{v['id']}\n\n"
        f"{tag_line}"
    )
    short = str(v.get("short") or v["title"]).strip()
    xhs_title = v["title"] if len(v["title"]) <= LIMITS["xhs_title"] else short
    bili_title = f"{v['title']}｜USBTree 代码视频"
    yt_title = f"{v['title']}｜USBTree"
    bili_tags = "，".join(tags_of(v))
    bili_body = body.rsplit("\n\n", 1)[0] + f"\n\n标签：{bili_tags}"
    yt_body = body if body.rstrip().endswith("#Shorts") else body + " #Shorts"
    copy = {
        "douyin": body,
        "channels_short": short,
        "channels": body,
        "xhs_title": xhs_title,
        "xhs": body,
        "bili_title": bili_title,
        "bili": bili_body,
        "bili_tags": bili_tags,
        "yt_title": yt_title,
        "yt": yt_body,
    }
    checks = {
        "douyin": copy["douyin"],
        "channels_short": copy["channels_short"],
        "channels": copy["channels"],
        "xhs_title": copy["xhs_title"],
        "xhs": copy["xhs"],
        "bili_title": copy["bili_title"],
        "bili": copy["bili"],
        "yt_title": copy["yt_title"],
        "yt": copy["yt"],
    }
    for key, text in checks.items():
        limit = LIMITS[key]
        if len(text) > limit:
            raise SystemExit(f"{v['id']} 的 {key} 有 {len(text)} 字，超过 {limit}")
    for tag in tags_of(v):
        if len(tag) > LIMITS["bili_tag"]:
            raise SystemExit(f"{v['id']} 的话题「{tag}」超过 {LIMITS['bili_tag']} 字")
    if len(tags_of(v)) > 10:
        raise SystemExit(f"{v['id']} 的话题超过 10 个")
    return copy


def write_copy_md(v: dict, copy: dict[str, str], dest: Path) -> None:
    scene = f"../../scenes/{v['scene']}"
    script = f"../../{v['script']}" if v.get("script") else ""
    script_line = f"\n旁白稿：[{v['script']}]({script})" if script else ""
    text = f"""# {v['title']}

竖版成片 [vertical.mp4](vertical.mp4)（1080×1920，H.264 + AAC，字幕在画面下方的安全区）。
封面 [cover-9x16.jpg](cover-9x16.jpg)（9:16，抖音 / 视频号 / B站 / YouTube Shorts）。
封面 [cover-3x4.jpg](cover-3x4.jpg)（3:4，小红书）。

16:9 母版仍是站点用的 `site/public/videos/{v['id']}.mp4`（底部自带字幕）。不要把母版当竖版上传，也不要给竖版再开一层平台字幕，否则会和成片字幕叠在一起。

动画源码：[{v['scene']}]({scene}){script_line}

上传：选竖版 MP4，封面按平台选一张，下面每段代码块整段复制。文案只复述本集摘要和规范出处，不写互动引导。

建议分区（以 App 里实际可选的为准）：B站 科技 → 计算机技术；YouTube 选 Science & Technology。

## 抖音

描述（上限 {LIMITS['douyin']} 字，首行就是信息流里看到的标题）

```
{copy['douyin']}
```

## 视频号

短标题（上限 {LIMITS['channels_short']} 字）

```
{copy['channels_short']}
```

描述（上限 {LIMITS['channels']} 字）

```
{copy['channels']}
```

## 小红书

标题（上限 {LIMITS['xhs_title']} 字）

```
{copy['xhs_title']}
```

正文（上限 {LIMITS['xhs']} 字）。封面用 cover-3x4.jpg。

```
{copy['xhs']}
```

## B站

标题（上限 {LIMITS['bili_title']} 字）

```
{copy['bili_title']}
```

简介（上限 {LIMITS['bili']} 字）

```
{copy['bili']}
```

标签（逗号分隔，每个不超过 {LIMITS['bili_tag']} 字）

```
{copy['bili_tags']}
```

## YouTube Shorts

标题（上限 {LIMITS['yt_title']} 字）

```
{copy['yt_title']}
```

说明（上限 {LIMITS['yt']} 字）

```
{copy['yt']}
```
"""
    if text.count("```") % 2:
        raise SystemExit(f"{v['id']} 文案的代码围栏不成对")
    dest.write_text(text, encoding="utf-8")


def group_title(groups: list[dict], gid: str) -> str:
    for g in groups:
        if g.get("id") == gid:
            return str(g.get("title") or gid)
    return gid


def build_one(v: dict, groups: list[dict], n_total: int, still: bool) -> dict:
    vid = v["id"]
    src = PUB / f"{vid}.mp4"
    vtt = PUB / f"{vid}.vtt"
    if not src.exists() or not vtt.exists():
        raise SystemExit(f"缺少母版或字幕：{src} / {vtt}。先跑 videos/render.sh {vid}")
    for key in ("title", "summary", "scene", "order", "hook", "short", "group"):
        if v.get(key) in (None, ""):
            raise SystemExit(f"{vid} 缺少 {key}")
    info = probe(src)
    src_dur = float(info["format"]["duration"])
    work = WORK / vid
    work.mkdir(parents=True, exist_ok=True)
    out = DEST_ROOT / vid
    out.mkdir(parents=True, exist_ok=True)

    poster_t = float(v.get("poster") or min(5.0, src_dur / 2))
    mid_t = min(max(src_dur * 0.55, 1.0), max(src_dur - 0.4, 0.1))
    extract_frame(src, poster_t, work / "poster.png")
    poster = Image.open(work / "poster.png")
    gtitle = group_title(groups, v.get("group") or "")
    kicker = f"USBTree · {gtitle}"
    meta = f"{int(v['order']):02d} / {n_total:02d}  ·  {v['specs'][0]}"
    lay = layout_9x16(v["title"], meta)
    # 封面用 hook，不用某一句字幕，这样封面和成片字幕不会各说各的
    cover = paint(CANVAS, poster, title=v["title"], kicker=kicker, meta=meta, caption=str(v["hook"]), pic=lay["pic"])
    cover.save(out / "cover-9x16.jpg", quality=90, optimize=True)
    xhs = paint(XHS, poster, title=v["title"], kicker=kicker, meta=meta, caption=str(v["hook"]), pic=layout_xhs(v["title"], meta))
    xhs.save(out / "cover-3x4.jpg", quality=90, optimize=True)

    # 成片底图用真实海报做模糊，再把画面孔涂回纯色，运动画面由 ffmpeg 叠进同一个矩形。
    bg = paint(CANVAS, poster, title=v["title"], kicker=kicker, meta=meta, caption=None, pic=lay["pic"])
    px, py, pw, ph = lay["pic"]
    hole = ImageDraw.Draw(bg)
    hole.rectangle([px, py, px + pw, py + ph], fill=BG)
    bg_path = work / "bg.png"
    bg.save(bg_path)

    cues = parse_vtt(vtt.read_text(encoding="utf-8"))
    ass = work / f"{vid}.ass"
    if still:
        # 静帧从 mid_t 快进，字幕时间轴跟着平移，这一帧才会显示当时的那一句。
        shown = [(max(0.0, a - mid_t), max(0.08, b - mid_t), text) for a, b, text in cues if b > mid_t]
        write_ass(shown, lay["sub_y"], ass)
    else:
        write_ass(cues, lay["sub_y"], ass)
    copy = build_copy(v, n_total)
    write_copy_md(v, copy, out / "文案.md")

    still_path = work / "still-mid.png"
    encode(src, bg_path, ass, lay["pic"], still_path if still else out / "vertical.mp4", mid_t if still else None)
    if still:
        # 静帧也走同一滤镜，方便看字幕和安全区，不入库
        print(f"  静帧 {still_path}")

    kit = {
        "id": vid,
        "title": v["title"],
        "order": int(v["order"]),
        "group": v.get("group"),
        "hook": v.get("hook"),
        "source": {
            "path": f"site/public/videos/{vid}.mp4",
            "width": int(stream(info, "video").get("width") or 0),
            "height": int(stream(info, "video").get("height") or 0),
            "duration": round(src_dur, 3),
            "audio": stream(info, "audio").get("codec_name"),
            "channels": stream(info, "audio").get("channels"),
        },
        "layout": {"pic": lay["pic"], "sub_y": lay["sub_y"], "crop_h": CROP_H},
        "covers": {},
        "copy": copy,
    }
    for name, w, h in (("cover-9x16.jpg", 1080, 1920), ("cover-3x4.jpg", 1080, 1440)):
        im = Image.open(out / name)
        if im.size != (w, h):
            raise SystemExit(f"{vid} {name} 尺寸是 {im.size}，期望 {(w, h)}")
        kit["covers"][name] = {"width": w, "height": h, "bytes": (out / name).stat().st_size}
    if not still:
        vinfo = probe(out / "vertical.mp4")
        vs, aus = stream(vinfo, "video"), stream(vinfo, "audio")
        dur = float(vinfo["format"]["duration"])
        if int(vs.get("width") or 0) != 1080 or int(vs.get("height") or 0) != 1920:
            raise SystemExit(f"{vid} 竖版分辨率不是 1080×1920")
        if aus.get("codec_name") != "aac":
            raise SystemExit(f"{vid} 竖版没有 AAC 音轨")
        if abs(dur - src_dur) > 0.25:
            raise SystemExit(f"{vid} 竖版时长 {dur:.3f}s 与母版 {src_dur:.3f}s 相差超过 0.25s")
        kit["vertical"] = {
            "path": f"videos/publish/{vid}/vertical.mp4",
            "width": 1080,
            "height": 1920,
            "duration": round(dur, 3),
            "audio": aus.get("codec_name"),
            "channels": aus.get("channels"),
            "sample_rate": aus.get("sample_rate"),
            "bytes": (out / "vertical.mp4").stat().st_size,
        }
        print(f"  竖版 {kit['vertical']['duration']}s  {kit['vertical']['bytes'] / 1048576:.1f} MB  AAC×{aus.get('channels')}")
    (out / "kit.json").write_text(json.dumps(kit, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return kit


def write_index(kits: list[dict]) -> None:
    lines = [
        "# 短视频发布包",
        "",
        "由 `videos/publish.sh` 从 16:9 母版生成。站点只发布 `site/public/videos/` 里的横版，这里的竖版不会进 Pages。",
        "",
        "每一集一个目录：`vertical.mp4`（1080×1920）、`cover-9x16.jpg`、`cover-3x4.jpg`、`文案.md`。上传步骤写在该集的文案页顶部。",
        "",
        "| 顺序 | 视频 | 文案 |",
        "|---|---|---|",
    ]
    for k in sorted(kits, key=lambda x: x["order"]):
        lines.append(f"| {k['order']:02d} | {k['title']} | [{k['id']}/文案.md]({k['id']}/文案.md) |")
    lines += [
        "",
        "重新生成：在仓库根目录运行 `videos/publish.sh`。渲染新视频时 `videos/render.sh` 会顺便做这一步。",
        "",
    ]
    (DEST_ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str]) -> None:
    still = False
    args = []
    for a in argv:
        if a == "--still":
            still = True
        else:
            args.append(a)
    groups, videos = load_catalog()
    want = set(args)
    chosen = [v for v in videos if not want or v["id"] in want]
    if want and len(chosen) != len(want):
        known = {v["id"] for v in videos}
        raise SystemExit("没有这个视频 id：" + ", ".join(sorted(want - known)))
    ready = []
    for v in chosen:
        if (PUB / f"{v['id']}.mp4").exists():
            ready.append(v)
        else:
            print(f"跳过 {v['id']}：还没有母版")
    if not ready:
        raise SystemExit("没有可打包的成片")
    # 「共 N 集」按清单里已经有母版的视频计，不把还没渲染的算进去
    n_total = sum(1 for v in videos if (PUB / f"{v['id']}.mp4").exists())
    kits = []
    for v in ready:
        print(f"▶ {v['id']}")
        kits.append(build_one(v, groups, n_total, still))
    if not still and not want:
        write_index(kits)
    elif not still:
        # 单集重做时，索引仍按全部已有 kit.json 重写，避免目录表被缩成一条
        all_kits = []
        for v in videos:
            kj = DEST_ROOT / v["id"] / "kit.json"
            if kj.exists():
                all_kits.append(json.loads(kj.read_text(encoding="utf-8")))
        if all_kits:
            write_index(all_kits)
    print(f"完成 → {DEST_ROOT}")


if __name__ == "__main__":
    main(sys.argv[1:])
