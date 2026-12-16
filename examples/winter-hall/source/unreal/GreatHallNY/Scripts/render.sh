#!/bin/zsh
# All variants use real Movie Render Queue passes on Metal.
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
export HALL_VERSION="${HALL_VERSION:-_B2}"
engine="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac"
editor="$engine/UnrealEditor.app/Contents/MacOS/UnrealEditor"
mkdir -p "$project/Saved"
variant="${1:-Study}"
suffix="${HALL_VERSION:-}"
sequence=Flight
[[ "$variant" == "Study" ]] && sequence=Study
log="$project/Saved/render-$variant$suffix-$(date +%Y%m%d-%H%M%S).log"
echo "MRQ $sequence $variant -> $log"
start=$(date +%s)
rc=0
"$editor" "$project/GreatHallNY.uproject" /Game/Hall/L_Solstice -game \
  -LevelSequence="/Game/Hall/LS_$sequence$suffix" -MoviePipelineConfig="/Game/Hall/MRQ_$variant$suffix" \
  -windowed -ResX=640 -ResY=360 -log -unattended -nosplash -NoLoadingScreen -nop4 >"$log" 2>&1 || rc=$?
echo "Elapsed $(($(date +%s)-start)) s. Exit $rc"
grep -Ei 'Error:|failed to compile|moviepipelin.*(finished|complete)' "$log" | tail -10 | cut -c1-236 || true
exit $rc
