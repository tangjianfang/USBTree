#!/usr/bin/env python3
"""首页构建标记校验（tools/validate.sh 第 15 项）。

确认首页和学习看板会显示构建时间与版本，并用无缓存的 /version.json 核对是否最新；
_headers 让 / 、/learn/ 与 /version.json 不被长时间缓存，且不削弱 /_astro、/audio、/videos。
本机有 node 时再跑时区换算和核对判断。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 这些路径必须短缓存。version.json 用 no-store，页面用 max-age=0 重新验证。
SHORT = {
    "/": "max-age=0",
    "/index.html": "max-age=0",
    "/learn": "max-age=0",
    "/learn/": "max-age=0",
    "/learn/index.html": "max-age=0",
    "/version.json": "no-store",
}
# 不得被短缓存规则盖住（视频保持原有一天缓存）。
KEEP = ("/_astro/*", "/audio/*", "/videos/*.mp4", "/videos/*.png", "/videos/*.jpg", "/videos/*.vtt")


def blocks(text: str) -> list[tuple[str, list[str]]]:
    out: list[tuple[str, list[str]]] = []
    cur: str | None = None
    hdrs: list[str] = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if line[0] not in " \t":
            if cur is not None:
                out.append((cur, hdrs))
            cur, hdrs = line.strip(), []
        elif cur is None:
            raise SystemExit(f"_headers 缩进行没有路径：{raw}")
        else:
            hdrs.append(line.strip())
    if cur is not None:
        out.append((cur, hdrs))
    return out


def cache_values(hdrs: list[str]) -> list[str]:
    return [h.split(":", 1)[1].strip() for h in hdrs if h.lower().startswith("cache-control:")]


def main() -> int:
    errs: list[str] = []
    hdr_path = ROOT / "site/public/_headers"
    parsed = blocks(hdr_path.read_text(encoding="utf-8"))
    by: dict[str, list[str]] = {}
    for path, hdrs in parsed:
        if path in by:
            errs.append(f"_headers 路径重复，Cache-Control 会被拼在一起：{path}")
        by[path] = cache_values(hdrs)

    for path, needle in SHORT.items():
        vals = by.get(path) or []
        if len(vals) != 1 or needle not in vals[0].lower() or "s-maxage" in vals[0].lower():
            errs.append(f"_headers {path} 应只有一条含 {needle} 的 Cache-Control，实际 {vals or '缺失'}")
        if any(tok in vals[0].lower() for tok in ("max-age=86400", "max-age=604800")):
            errs.append(f"_headers {path} 不应长期缓存")
    if "cdn-cache-control: no-store" not in " ".join(
        h.lower() for _, hs in parsed if _ == "/version.json" for h in hs
    ):
        errs.append("/version.json 应设置 CDN-Cache-Control: no-store，避免边缘把版本文件存住")

    videos = by.get("/videos/*.mp4") or []
    if not any("max-age=86400" in v for v in videos):
        errs.append("/videos/*.mp4 应保持 Cache-Control max-age=86400")
    for path, vals in by.items():
        if path in SHORT:
            continue
        blob = " ".join(vals).lower()
        if path == "/*" or path.startswith("/_astro") or path.startswith("/audio") or path.startswith("/videos"):
            if "no-store" in blob or "max-age=0" in blob or "no-cache" in blob:
                errs.append(f"{path} 不应改成短缓存（会碰到静态资源）")
    for path in KEEP:
        if path.startswith("/videos"):
            continue
        if path in by and any("max-age=0" in v or "no-store" in v.lower() for v in by[path]):
            errs.append(f"{path} 被设成了短缓存")

    def need(rel: str, *parts: str) -> None:
        text = (ROOT / rel).read_text(encoding="utf-8")
        for p in parts:
            if p not in text:
                errs.append(f"{rel} 缺少 {p}")

    need("site/src/components/Landing.astro", "BuildStamp")
    need("site/src/pages/learn/index.astro", "BuildStamp")
    need(
        "site/src/components/BuildStamp.astro",
        "更新时间", "已是最新", "可能不是最新", "未能核对", "刷新",
        "Updated", "Up to date", "May not be the latest", "Refresh",
        "data-build-stamp", "generated/build.json",
    )
    need(
        "site/src/components/build-stamp.ts",
        "cache: 'no-store'", "/version.json?t=", "pageshow", "usbtree.learn.lang", "learn:lang",
    )
    need("site/src/learn/i18n.ts", "usbtree.learn.lang")
    need("site/scripts/build-info.mjs", "Asia/Shanghai", "rev-parse", "%cI", "version.json")
    need("site/scripts/prepare.mjs", "writeBuildInfo")
    gi = (ROOT / "site/.gitignore").read_text(encoding="utf-8")
    if "public/version.json" not in gi:
        errs.append("site/.gitignore 应忽略生成的 public/version.json")

    node = shutil.which("node")
    if node:
        script = r"""
import { formatShanghai } from './site/scripts/build-info.mjs';
import { judgeFreshness } from './site/src/lib/build-fresh.mjs';
const assert = (c, m) => { if (!c) { console.error(m); process.exit(1); } };
assert(formatShanghai('2026-11-29T12:52:40Z') === '2026-11-29 20:52', 'UTC 12:52 → 上海 20:52');
assert(formatShanghai('2026-11-29T20:52:40+08:00') === '2026-11-29 20:52', '+08 原样到分钟');
assert(formatShanghai('2026-11-29T16:00:00Z') === '2026-11-30 00:00', '跨日午夜');
assert(judgeFreshness('abc1234', { sha: 'abc1234' }).state === 'current', '相同');
assert(judgeFreshness('abc1234', { sha: 'deadbee' }).state === 'stale', '不同');
assert(judgeFreshness('abc1234', {}).state === 'unknown', '缺字段');
assert(judgeFreshness('abc1234', { sha: 'nope' }).state === 'unknown', '非法');
assert(judgeFreshness('unknown', { sha: 'unknown' }).state === 'unknown', '非提交号');
"""
        r = subprocess.run([node, "--input-type=module", "-e", script], cwd=ROOT, text=True, capture_output=True)
        if r.returncode != 0:
            errs.append("构建标记运行时断言失败：" + (r.stderr or r.stdout).strip())
    else:
        print("  未找到 node，跳过时区与核对断言")

    if errs:
        for e in errs:
            print(f"  {e}")
        return 1
    print("  首页与学习看板的构建标记、短缓存头和无缓存 version.json 就绪")
    return 0


if __name__ == "__main__":
    sys.exit(main())
