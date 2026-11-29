#!/usr/bin/env bash
# 渲染 USBTree 代码视频（带中文旁白）→ site/public/videos/<id>.{mp4,png,thumb.jpg,vtt}（入库）
#
#   videos/render.sh                              # 全部渲染（1080p30 + 旁白）
#   videos/render.sh 03-transfers 05-typec-pd     # 只渲染指定 id
#   NARRATION=0 videos/render.sh                  # 无声版（按阅读速度的原时间轴）
#   QUALITY=draft videos/render.sh 01-enumeration # 480p15 快速预览（含旁白，只输出到 videos/out/）
#   WEBM=1 videos/render.sh                       # 额外输出 VP9/Opus WebM
#
# 流程（每个 id）：
#   1. 干跑场景（manim --dry_run，几秒）拿到全部字幕文本
#   2. tools/voiceover.py tts：按 videos.yaml 的 voice 逐句合成旁白，写 videos/voice/timing/<id>.json（入库）
#   3. 正式渲染：场景读时长表，每条字幕停留到旁白念完（usbstyle.USBScene.hold）
#   4. tools/voiceover.py mix：按最终字幕时间轴摆放旁白，loudnorm 到 -16 LUFS，AAC 48 kHz 128 kbps
#   5. 与画面合成 MP4，导出封面、缩略图、WebVTT
#   6. tools/publish_kit.py：竖版发布包 → videos/publish/<id>/（PUBLISH=0 可跳过）
#
# 依赖：Python 3.10+、pip install -r videos/requirements.txt（manim、edge-tts）、ffmpeg、
#       字体 Noto Sans CJK SC（fonts-noto-cjk）与 JetBrains Mono（缺失时自动回退到其它等宽字体）。
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
OUT="$HERE/out"                       # 中间产物（gitignore）
DEST="$ROOT/site/public/videos"       # 站点发布文件（入库）
MANIM="${MANIM:-manim}"
PY="${PY:-python3}"                   # 需能 import edge_tts（与 manim 同一 venv 即可）
QUALITY="${QUALITY:-final}"
NARRATION="${NARRATION:-1}"
CRF="${CRF:-30}"
mkdir -p "$OUT" "$DEST"
export USBTREE_VIDEO_OUT="$OUT" USBTREE_NARRATION="$NARRATION"

mapfile -t ROWS < <(python3 - "$HERE/videos.yaml" "$@" <<'PY'
import sys, re
text = open(sys.argv[1], encoding="utf-8").read()
text = text[text.index("\nvideos:"):]
want = set(sys.argv[2:])
for blk in re.split(r"\n  - ", text)[1:]:
    g = lambda k: (re.search(rf"^\s*{k}:\s*(.+)$", blk, re.M) or [None, ""])[1].strip()
    vid = blk.split("\n")[0].split(":", 1)[1].strip()
    if not want or vid in want:
        print("\t".join([vid, g("scene"), g("class"), g("poster")]))
PY
)
[ ${#ROWS[@]} -gt 0 ] || { echo "没有匹配的视频 id"; exit 1; }

for row in "${ROWS[@]}"; do
  IFS=$'\t' read -r ID SCENE CLASS POSTER <<<"$row"
  echo "▶ $ID ($CLASS)"
  if [ "$NARRATION" = 1 ]; then
    USBTREE_VIDEO_OUT="$OUT/dry" "$MANIM" --dry_run --disable_caching -ql --media_dir "$OUT/dry/media/$ID" \
      "$HERE/scenes/$SCENE" "$CLASS" >/dev/null
    "$PY" "$HERE/tools/voiceover.py" tts "$ID" "$OUT/dry/$ID.cues.json"
  fi
  if [ "$QUALITY" = draft ]; then
    "$MANIM" -ql --disable_caching --media_dir "$OUT/media/$ID" -o "$ID" "$HERE/scenes/$SCENE" "$CLASS"
    SRC="$(find "$OUT/media/$ID/videos" -path "*480p15*" -name "$ID.mp4" | head -1)"
  else
    "$MANIM" --resolution 1920,1080 --frame_rate 30 --disable_caching --media_dir "$OUT/media/$ID" -o "$ID" "$HERE/scenes/$SCENE" "$CLASS"
    SRC="$(find "$OUT/media/$ID/videos" -path "*1080p30*" -name "$ID.mp4" | head -1)"
  fi
  AUDIO=()
  if [ "$NARRATION" = 1 ]; then
    "$PY" "$HERE/tools/voiceover.py" mix "$ID" "$OUT/$ID.cues.json" "$OUT/$ID.m4a"
    AUDIO=(-i "$OUT/$ID.m4a" -map 0:v:0 -map 1:a:0 -c:a copy)
  fi
  if [ "$QUALITY" = draft ]; then
    ffmpeg -v error -y -i "$SRC" "${AUDIO[@]}" -c:v libx264 -preset veryfast -crf 28 -pix_fmt yuv420p -shortest "$OUT/$ID.draft.mp4"
    echo "  草稿：$OUT/$ID.draft.mp4"; continue
  fi
  # H.264（静态矢量画面：tune animation + 较高 CRF 即可保持清晰）+ AAC 旁白
  ffmpeg -v error -y -i "$SRC" "${AUDIO[@]}" -c:v libx264 -preset slow -tune animation -crf "$CRF" -pix_fmt yuv420p \
    $([ "$NARRATION" = 1 ] || echo -an) -movflags +faststart "$DEST/$ID.mp4"
  if [ "${WEBM:-0}" = 1 ]; then
    ffmpeg -v error -y -i "$SRC" "${AUDIO[@]/copy/libopus}" -c:v libvpx-vp9 -b:v 0 -crf 42 -row-mt 1 -deadline good \
      $([ "$NARRATION" = 1 ] || echo -an) "$DEST/$ID.webm"
  fi
  # 封面：1280×720 PNG（调色板量化，矢量画面几乎无损，约 100 KB）
  ffmpeg -v error -y -ss "$POSTER" -i "$SRC" -frames:v 1 \
    -vf "scale=1280:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=single[p];[b][p]paletteuse=dither=none" "$DEST/$ID.png"
  ffmpeg -v error -y -ss "$POSTER" -i "$SRC" -frames:v 1 -vf scale=640:-2 -q:v 4 "$DEST/$ID.thumb.jpg"   # 首页卡片缩略图
  # 字幕：场景运行时记录的时间轴 → WebVTT（站点「字幕全文」用；画面已烧录字幕，不再挂 <track>）
  python3 "$HERE/cues2vtt.py" "$OUT/$ID.cues.json" "$DEST/$ID.vtt"
  if [ "${PUBLISH:-1}" = 1 ]; then
    "$PY" "$HERE/tools/publish_kit.py" "$ID"
  fi
  ls -lh "$DEST/$ID".* | awk '{print "  " $5 "\t" $9}'
done
[ "$QUALITY" = draft ] || python3 "$HERE/cues2vtt.py" --manifest "$OUT" "$DEST/manifest.json"
echo "完成 → $DEST"
