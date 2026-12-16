#!/bin/zsh
# Make the silent encode, mux the original 48 kHz score and validate the result.
set -euo pipefail
cd "$(dirname "$0")/../../.."
scene=renders/great-hall-ny
take="$scene/hall"
output="$scene/delivery"
mkdir -p "$output/stills"
python3 - "$take/frames_B2" <<'PY'
from pathlib import Path
import sys,struct
path=Path(sys.argv[1])
files=sorted(path.glob('hall.*.png'))
assert len(files)==1728,len(files)
for i,item in enumerate(files):
    assert item.name=='hall.%04d.png'%i,item
    with item.open('rb') as stream:
        stream.seek(16)
        assert struct.unpack('>II',stream.read(8))==(1920,1080),item
        stream.seek(-8,2)
        assert stream.read(4)==b'IEND',item
print('1728/1728 complete HD frames')
PY
# MRQ writes full-range sRGB PNGs. Preserve display values while encoding BT.709 YUV.
ffmpeg -hide_banner -nostdin -loglevel error -xerror -y -threads 4 -framerate 48 -start_number 0 \
 -i "$take/frames_B2/hall.%04d.png" -frames:v 1728 -an \
 -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v libx264 -crf 15 -preset fast \
 -threads 6 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart "$take/flight-picture.mp4"
npm run --silent mux -- "$take/flight-picture.mp4" "$scene/previz/score.wav" "$output/master.mp4"
npm run --silent probe -- "$output/master.mp4" --expect-fps 48 --expect-dur 36 --expect-size 1920x1080 --json > "$output/probe.json"
npm run --silent phone -- "$output/master.mp4"
for frame in 0000 0158 0384 0437 0480 0787 1008 1350 1512 1592 1727; do
  cp "$take/frames_B2/hall.$frame.png" "$output/stills/F$frame.png"
done
ffmpeg -loglevel error -y -i "$output/master.mp4" -vf 'fps=1/2,scale=310:-2:flags=lanczos,tile=3x6:padding=4' -frames:v 1 -q:v 2 "$output/contact.jpg"
ffmpeg -loglevel error -y -i "$output/master.phone-sheet.png" -vf scale=960:-2 -q:v 2 "$output/phone.jpg"
ffmpeg -hide_banner -nostdin -i "$output/master.mp4" -map 0:a -af ebur128=peak=true -f null - 2> "$take/qa/loudness.log"
tail -13 "$take/qa/loudness.log"
python3 unreal/GreatHallNY/Scripts/screening.py
shasum -a 256 "$output/master.mp4"
