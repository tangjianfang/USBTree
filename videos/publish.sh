#!/usr/bin/env bash
# 从已经渲染好的 16:9 母版生成短视频发布包（不重跑 Manim、不重新配音）。
#
#   videos/publish.sh                      # 清单里每一个已有成片
#   videos/publish.sh 01-enumeration       # 只做指定 id
#   videos/publish.sh --still 01-enumeration   # 只出封面和一帧静帧，不编码竖版 MP4
#
# 竖版成片、封面、文案写到 videos/publish/<id>/。站点用的 16:9 仍在 site/public/videos/。
# videos/render.sh 在正式渲染结束时会调用同一个脚本。
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-python3}"
exec "$PY" "$HERE/tools/publish_kit.py" "$@"
