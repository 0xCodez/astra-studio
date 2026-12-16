"""Export a LevelSequence's marked frames as markers.json for `npm run cues -- from-markers`.
UNTESTED: written while the editor was busy.

Unreal Editor, Output Log (Python):
    py "<repo>/tools/sound/ue_export_markers.py" /Game/Meadow/SEQ_Meadow "<abs path>/markers.json"

Add markers in Sequencer (M key) and name them after the action: "impact", "door creak",
"rise" … The cue drafter picks a preset from the words in the label. A marker's duration can be
given in its label as "rise 1.5s"; otherwise it is a point.
Output: {"fps": 30, "duration": 10.0, "markers": [{"time": 1.5, "frame": 45, "label": "impact"}]}
Times are seconds from the start of the playback range.
"""

import json
import re
import sys

import unreal

DURATION_IN_LABEL = re.compile(r'\s+([\d.]+)\s*s$')


def main(sequence_path, out_path):
    sequence = unreal.load_asset(sequence_path)
    if not isinstance(sequence, unreal.LevelSequence):
        raise SystemExit(f'{sequence_path} is not a LevelSequence')
    tick = sequence.get_tick_resolution()
    display = sequence.get_display_rate()
    fps = display.numerator / display.denominator
    start_s = sequence.get_playback_start_seconds()
    end_s = sequence.get_playback_end_seconds()
    markers = []
    for marked in sequence.get_marked_frames():
        seconds = marked.frame_number.value * tick.denominator / tick.numerator - start_s
        label = str(marked.label)
        marker = {'time': round(seconds, 4), 'frame': round(seconds * fps), 'label': label}
        match = DURATION_IN_LABEL.search(label)
        if match:
            marker['label'] = label[:match.start()]
            marker['duration'] = float(match.group(1))
        markers.append(marker)
    markers.sort(key=lambda m: m['time'])
    data = {'source': sequence_path, 'fps': fps, 'duration': round(end_s - start_s, 4), 'markers': markers}
    with open(out_path, 'w', encoding='utf-8') as handle:
        json.dump(data, handle, indent=2)
    unreal.log(f'[markers] {len(markers)} markers from {sequence_path} -> {out_path}')


if len(sys.argv) < 3:
    raise SystemExit('usage: ue_export_markers.py /Game/Path/To/Sequence <out markers.json>')
main(sys.argv[1], sys.argv[2])
