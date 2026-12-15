#!/bin/zsh
# PNG sequence -> neon-run.mp4, six stills and a 3x2 contact sheet (ffmpeg only).
set -euo pipefail
PROJECT_DIR=$(cd "$(dirname "$0")/.." && pwd)
REPO_DIR=$(cd "$PROJECT_DIR/../.." && pwd)
FFMPEG="${FFMPEG:-/opt/homebrew/bin/ffmpeg}"
OUT_DIR="$REPO_DIR/renders/unreal-showcase/neon-run"
FPS=30
# time_s:frame at 30 fps
STILLS=(0.5:15 2:60 3.5:105 5:150 6.5:195 7.8:234)

"$FFMPEG" -y -loglevel error -framerate $FPS -i "$OUT_DIR/frames/neon-run.%04d.png" \
  -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -movflags +faststart "$OUT_DIR/neon-run.mp4"

inputs=()
for still in $STILLS; do
  t=${still%%:*}
  frame=$(printf "%04d" ${still##*:})
  cp "$OUT_DIR/frames/neon-run.$frame.png" "$OUT_DIR/still_t$t.png"
  inputs+=(-i "$OUT_DIR/still_t$t.png")
done
"$FFMPEG" -y -loglevel error $inputs -filter_complex \
  "[0]scale=640:360[a];[1]scale=640:360[b];[2]scale=640:360[c];[3]scale=640:360[d];[4]scale=640:360[e];[5]scale=640:360[f];\
[a][b][c]hstack=3[top];[d][e][f]hstack=3[bottom];[top][bottom]vstack=2" \
  "$OUT_DIR/sheet.png"
echo "wrote $OUT_DIR/neon-run.mp4, stills, sheet.png"
