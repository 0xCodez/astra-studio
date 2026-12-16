#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")/../../.."
hall=renders/great-hall-ny/hall
output=renders/great-hall-ny/delivery
inspect=$hall/inspection
python3 - "$hall" <<'PY'
from pathlib import Path
import json,sys
p=Path(sys.argv[1])
frames=json.loads((p/'qa/inspect_B2.json').read_text())
for name in ['clay_B2','wire_B2']:
 seq=sorted((p/'inspection'/name).glob('hall.*.png'))
 assert len(seq)==len(frames)==192,(name,len(seq))
 for i,frame in enumerate(seq):
  assert frame.name=='hall.%04d.png'%i,(frame,i)
with open(p/'inspection/frames.ffconcat','w') as reel:
 print('ffconcat version 1.0',file=reel)
 for frame in frames:
  print("file '../frames_B2/hall.%04d.png'"%frame,file=reel)
PY
common=(-vf 'scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p' -an -threads 4 -c:v libx264 -preset fast -crf 13 -movflags +faststart)
ffmpeg -nostdin -loglevel error -y -r 24 -safe 0 -f concat -i "$inspect/frames.ffconcat" "${common[@]}" "$inspect/final.mp4"
for name in clay wire; do
  ffmpeg -nostdin -loglevel error -y -framerate 24 -i "$inspect/${name}_B2/hall.%04d.png" "${common[@]}" "$inspect/$name.mp4"
done
node tools/breakdown/overlay.mjs "$inspect/clay.mp4" "$inspect/wire.mp4" "$inspect/lines.mp4" --strength 0.84
npm run --silent breakdown -- "$inspect/final.mp4" "$inspect/clay.mp4" "$inspect/lines.mp4" "$output/breakdown.mp4" --xfade .5
npm run --silent probe -- "$output/breakdown.mp4" --expect-fps 24 --expect-size 1280x720 --json > "$output/breakdown-probe.json"
ffmpeg -nostdin -loglevel error -y -i "$output/breakdown.mp4" -vf 'fps=1/2,scale=299:-2,tile=3x4:padding=4' -frames:v 1 -q:v 2 "$output/breakdown.jpg"
