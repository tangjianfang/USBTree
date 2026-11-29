#!/usr/bin/env bash
# USB 整体架构图：一份数据模型 → SVG（主格式）→ PDF / PNG / 转曲 SVG
# 用法：posters/build.sh [--extra DIR]
#   产物写到 site/public/posters/（入库，站点 /posters/ 页使用）；--extra 另把 150 dpi 预览 PNG 与转曲 SVG 写到 DIR。
# 依赖：python3 + fonttools brotli pyyaml pillow；node + svgo + puppeteer-core（POSTER_TOOLS 指向其 node_modules 所在目录）；
#       Google Chrome（CHROME）；poppler-utils（pdftocairo，用于转曲）；字体 Noto Sans CJK SC（Regular/Bold TTC）。
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
TOOLS=${POSTER_TOOLS:-$PWD/.tools}
export POSTER_TOOLS=$TOOLS
OUT=../site/public/posters
EXTRA=""
[ "${1:-}" = "--extra" ] && EXTRA=$2
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT"
rm -f "$OUT"/*.svg "$OUT"/*.pdf "$OUT"/*.png "$OUT"/*.webp "$OUT"/manifest.json

echo "== 1/5 生成 SVG"
$PY gen.py --out "$TMP"

echo "== 2/5 svgo 压缩（保留 <text>、<style>）"
node "$TOOLS/node_modules/svgo/bin/svgo" -q --config svgo.config.cjs -f "$TMP" -o "$TMP/min"

echo "== 3/5 PDF（纸张：裁切尺寸 + 3 mm 出血版）"
for s in a4 a3 a2 a1; do
  read -r W H < <($PY -c "import json;t=[x for x in json.load(open('$TMP/targets.json')) if x['id']=='usb-architecture-$s'][0];print(t['w'],t['h'])")
  node render.mjs pdf "$TMP/min/usb-architecture-$s.svg" "$OUT/usb-architecture-$s.pdf" "$W" "$H"
  node render.mjs pdf "$TMP/min/usb-architecture-$s-bleed3mm.svg" "$OUT/usb-architecture-$s-bleed3mm.pdf" "$((W + 6))" "$((H + 6))"
  cp "$TMP/min/usb-architecture-$s.svg" "$OUT/"
  node render.mjs png "$TMP/min/usb-architecture-$s.svg" "$TMP/$s-prev.png" 2400 "$(( 2400 * H / W ))"
done

echo "== 4/5 壁纸 PNG（像素精确）"
$PY - "$TMP" <<'PYEOF'
import json, sys, subprocess
tmp = sys.argv[1]
for t in json.load(open(f'{tmp}/targets.json')):
    if t['kind'] != 'wallpaper': continue
    subprocess.run(['node', 'render.mjs', 'png', f"{tmp}/min/{t['id']}.svg", f"{tmp}/{t['id']}.png", str(t['w']), str(t['h'])], check=True)
PYEOF

echo "== 5/5 优化 PNG、缩略图与清单"
$PY postprocess.py "$TMP" "$OUT" "${EXTRA}"
ls -la "$OUT"
