#!/usr/bin/env bash
# 帧序列 → 1080×1920 MP4。
# 用法: bash assemble.sh <frames_dir> <out.mp4> [fps]
# 注意: Chrome 截图实际高度会因视口扣减小于设定值，必须 scale+pad 到偶数尺寸，
#       否则 libx264 报 "height not divisible by 2"。
set -euo pipefail
FRAMES="${1:?用法: assemble.sh <frames_dir> <out.mp4> [fps]}"
OUT="${2:?缺少输出路径}"
FPS="${3:-12}"
ffmpeg -y -v error -framerate "$FPS" -pattern_type glob -i "$FRAMES/f*.png" \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1" \
  -c:v libx264 -pix_fmt yuv420p -crf 22 "$OUT"
echo "written $OUT ($(du -h "$OUT" | cut -f1))"
