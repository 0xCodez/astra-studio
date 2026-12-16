#!/bin/zsh
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
export HALL_VERSION="${HALL_VERSION:-_B2}"
engine="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac"
name=${1:-build}
mkdir -p "$project/Saved"
stamp=$(date +%Y%m%d-%H%M%S)
log="$project/Saved/${name}-$stamp.log"
echo "Commandlet $name -> $log"
rc=0
"$engine/UnrealEditor-Cmd" "$project/GreatHallNY.uproject" -run=pythonscript \
  -script="$project/Scripts/$name.py" -AllowCommandletRendering -unattended -nosplash -nop4 >"$log" 2>&1 || rc=$?
grep -E 'Success - |Error: |Failed to compile|Failure - ' "$log" | tail -10 | cut -c1-260 || true
tail -4 "$project/Saved/hall.log" | cut -c1-200
exit $rc
