#!/bin/zsh
# Render SEQ_NeonRun with Movie Render Queue (command-line, GPU/Metal), then encode.
# Usage: Scripts/render.sh            (full 240 frames)
set -euo pipefail
PROJECT_DIR=$(cd "$(dirname "$0")/.." && pwd)
REPO_DIR=$(cd "$PROJECT_DIR/../.." && pwd)
UE_ROOT="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}"
EDITOR="$UE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
OUT_DIR="$REPO_DIR/renders/unreal-showcase/neon-run"

rm -rf "$OUT_DIR/frames"
mkdir -p "$OUT_DIR/frames" "$PROJECT_DIR/Saved"
start=$(date +%s)
# -game + -LevelSequence + -MoviePipelineConfig = MRQ in-process executor; the app quits when done.
"$EDITOR" "$PROJECT_DIR/AstraShowcase.uproject" /Game/Astra/L_NeonRun -game \
  -LevelSequence=/Game/Astra/SEQ_NeonRun -MoviePipelineConfig=/Game/Astra/MRQ_NeonRun \
  -windowed -ResX=1280 -ResY=720 -log -unattended -nosplash -NoLoadingScreen -nop4 \
  > "$PROJECT_DIR/Saved/render.out" 2>&1 || echo "editor exit code $?"
end=$(date +%s)
echo "render wall time: $((end - start)) s, frames: $(ls "$OUT_DIR/frames" | wc -l | tr -d ' ')"
"$PROJECT_DIR/Scripts/encode.sh"
