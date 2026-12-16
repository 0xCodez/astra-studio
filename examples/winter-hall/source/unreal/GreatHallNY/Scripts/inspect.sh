#!/bin/zsh
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
engine="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac"
editor="$engine/UnrealEditor.app/Contents/MacOS/UnrealEditor"
suffix="${HALL_VERSION:-_B2}"
for kind in Clay Wire; do
  log="$project/Saved/pass-$kind$suffix-$(date +%Y%m%d-%H%M%S).log"
  echo "MRQ $kind -> $log"
  "$editor" "$project/GreatHallNY.uproject" "/Game/Hall/L_$kind$suffix" -game \
    -LevelSequence="/Game/Hall/LS_Inspect$suffix" -MoviePipelineConfig="/Game/Hall/MRQ_$kind$suffix" \
    -windowed -ResX=640 -ResY=360 -log -unattended -nosplash -NoLoadingScreen -nop4 >"$log" 2>&1
  grep -Ei 'Error:|Failed to compile|MoviePipelin.*(finished|complete)' "$log" | tail -4 |cut -c1-190 || true
done
