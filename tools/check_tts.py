#!/usr/bin/env python3
"""页面朗读音频校验（tools/validate.sh 第 14 项）。

硬性错误（退出码 1）：
  - tools/tts.yaml 的页面源文件不存在、slug 重复或非 ASCII；
  - site/src/data/tts.json 与 tools/tts.yaml 不一致（多了 / 少了页面）；
  - 音频或时间轴缺失、单个文件 ≥ 15 MB、时间轴格式不对（起止时间非递增、超出总时长、块区间无效）。
提醒（不影响退出码）：
  - 源文件在生成音频后又改过（srcHash 不同）→ 网页仍可播放，个别句子可能对不上高亮，重跑 gen_tts.py；
  - tools/tts.yaml 换了声音或语速，但音频还是旧声音。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 15 * 1024 * 1024


def main() -> int:
    cfg = yaml.safe_load((ROOT / "tools/tts.yaml").read_text(encoding="utf-8"))
    mpath = ROOT / "site/src/data/tts.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
    errs: list[str] = []
    warns: list[str] = []
    voice, rate = cfg["voice"]["name"], cfg["voice"].get("rate", "+0%")
    slugs: set[str] = set()
    total = 0
    dur = 0.0
    for p in cfg.get("pages", []):
        src, slug = p.get("source", ""), p.get("slug", "")
        if not (ROOT / src).is_file():
            errs.append(f"源文件不存在：{src}")
            continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
            errs.append(f"slug 只能用小写字母、数字和连字符：{slug!r}")
        if slug in slugs:
            errs.append(f"slug 重复：{slug}")
        slugs.add(slug)
        if src not in manifest:
            errs.append(f"{src} 还没有生成音频（python3 tools/gen_tts.py {slug}）")
            continue
        d = ROOT / "site/public/audio" / slug
        mp3, tj = d / "audio.mp3", d / "timing.json"
        for f in (mp3, tj):
            if not f.is_file():
                errs.append(f"缺少 {f.relative_to(ROOT)}")
            elif f.stat().st_size >= MAX_BYTES:
                errs.append(f"{f.relative_to(ROOT)} 超过 15 MB")
        if not (mp3.is_file() and tj.is_file()):
            continue
        total += mp3.stat().st_size + tj.stat().st_size
        t = json.loads(tj.read_text(encoding="utf-8"))
        if t.get("source") != src or t.get("audio") != f"/audio/{slug}/audio.mp3":
            errs.append(f"{tj.relative_to(ROOT)} 的 source/audio 字段与配置不符")
        ss = t.get("sentences") or []
        if not ss:
            errs.append(f"{tj.relative_to(ROOT)} 没有句子")
        prev = -1.0
        for i, s in enumerate(ss):
            a, z = s.get("a"), s.get("z")
            if not (isinstance(a, (int, float)) and isinstance(z, (int, float)) and prev <= a < z <= t["duration"]):
                errs.append(f"{slug} 第 {i + 1} 句时间无效（a={a}, z={z}）"); break
            if s.get("k") == "f":
                if not isinstance(s.get("f"), int):
                    errs.append(f"{slug} 第 {i + 1} 句图序号无效"); break
            elif not (isinstance(s.get("b"), int) and 0 <= s.get("s", -1) < s.get("e", -1) and s.get("t")):
                errs.append(f"{slug} 第 {i + 1} 句块区间无效"); break
            prev = z
        dur += t.get("duration", 0)
        if hashlib.sha1((ROOT / src).read_bytes()).hexdigest()[:12] != t.get("srcHash"):
            warns.append(f"{src} 在生成音频后改过，建议重跑 python3 tools/gen_tts.py {slug}")
        if t.get("voice") != voice or t.get("rate", "+0%") != rate:
            warns.append(f"{slug} 的音频是 {t.get('voice')}（{t.get('rate')}），配置已改为 {voice}（{rate}），重跑 gen_tts.py")
    extra = set(manifest) - {p.get("source") for p in cfg.get("pages", [])}
    for src in sorted(extra):
        errs.append(f"site/src/data/tts.json 里有 tools/tts.yaml 没列的页面：{src}")
    for w in warns:
        print(f"  提醒：{w}")
    for e in errs:
        print(f"  {e}")
    if not errs:
        print(f"  {len(slugs)} 页朗读音频，共 {dur / 60:.1f} 分钟，{total / 1e6:.1f} MB")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
