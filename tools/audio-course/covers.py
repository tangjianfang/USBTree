#!/usr/bin/env python3
"""专辑封面与分集封面。SVG 是源，PNG 由同一段 SVG 光栅化。

需要 cairosvg 和一种中文字体（文泉驿微米黑或 Noto Sans CJK）。
不画二维码、不放微信、不做“精品”角标，也不用装饰照片。
"""
from __future__ import annotations

from pathlib import Path

from parse import Course

FONT = "WenQuanYi Micro Hei, Noto Sans CJK SC, Noto Sans CJK JP, sans-serif"

# 与 site/src/assets/logo.svg 同一棵树，深色底 + 青色。
LOGO = """
<g transform="translate({x} {y}) scale({s}) translate(-32 -32)">
  <rect width="64" height="64" rx="14" fill="#0f766e"/>
  <path d="M32 10v34" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
  <path d="M32 10l-5 7h10z" fill="#fff"/>
  <path d="M32 34l-11-9v-6" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="21" cy="16" r="3.6" fill="#fff"/>
  <path d="M32 29l11-8v-4" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
  <rect x="39.5" y="11" width="7" height="7" rx="1.2" fill="#fff"/>
  <circle cx="32" cy="49" r="5" fill="#fff"/>
</g>
"""


def _svg_album() -> str:
    mark = LOGO.format(x=700, y=390, s=5.2)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1400" viewBox="0 0 1400 1400">
  <rect width="1400" height="1400" fill="#0e1116"/>
  <rect x="48" y="48" width="1304" height="1304" rx="48" fill="none" stroke="#134e4a" stroke-width="4"/>
  {mark}
  <text x="700" y="700" text-anchor="middle" fill="#2dd4bf" font-size="44" font-family="{FONT}" letter-spacing="10">USBTree</text>
  <text x="700" y="860" text-anchor="middle" fill="#e6edf3" font-size="120" font-family="{FONT}">基础入门</text>
  <text x="700" y="980" text-anchor="middle" fill="#a7f3e8" font-size="48" font-family="{FONT}">六集口语课</text>
  <text x="700" y="1188" text-anchor="middle" fill="#93a1b0" font-size="36" font-family="{FONT}">对照规范，不照读文章</text>
</svg>
"""


def _svg_episode(num: str, label: str) -> str:
    mark = LOGO.format(x=700, y=300, s=3.4)
    safe = (label.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1400" viewBox="0 0 1400 1400">
  <rect width="1400" height="1400" fill="#0e1116"/>
  <rect x="48" y="48" width="1304" height="1304" rx="48" fill="none" stroke="#134e4a" stroke-width="4"/>
  {mark}
  <text x="700" y="760" text-anchor="middle" fill="#2dd4bf" font-size="200" font-family="{FONT}">{num}</text>
  <text x="700" y="940" text-anchor="middle" fill="#e6edf3" font-size="84" font-family="{FONT}">{safe}</text>
  <text x="700" y="1188" text-anchor="middle" fill="#93a1b0" font-size="36" font-family="{FONT}">USB 基础入门</text>
</svg>
"""


def _raster(svg: str, dest: Path, px: int) -> None:
    try:
        import cairosvg
    except ImportError as e:
        raise SystemExit("生成封面需要 cairosvg：pip install cairosvg") from e
    dest.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(dest), output_width=px, output_height=px)


def write_covers(course: Course) -> list[Path]:
    out = course.dir / "covers"
    out.mkdir(parents=True, exist_ok=True)
    made: list[Path] = []
    album = _svg_album()
    (out / "album.svg").write_text(album, encoding="utf-8")
    for px in course.raw.get("cover_px") or [1400, 960]:
        dest = out / f"album-{px}.png"
        _raster(album, dest, int(px))
        made.append(dest)
    for i, ep in enumerate(course.episodes, start=1):
        svg = _svg_episode(f"{i:02d}", ep.cover or ep.title)
        (out / f"{ep.id}.svg").write_text(svg, encoding="utf-8")
        dest = out / f"{ep.id}-1400.png"
        _raster(svg, dest, 1400)
        made.append(dest)
        dest960 = out / f"{ep.id}-960.png"
        _raster(svg, dest960, 960)
        made.append(dest960)
    return made
