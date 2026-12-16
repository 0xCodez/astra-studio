# Sound design

The studio synthesizes stereo sound from code. A cue sheet ties each accent to a named event in the shot. Run these commands from the project root after creating `demo/intro` and rendering its silent clip.

```sh
npm run cues -- from-timeline threejs/demo/intro/main.js --out projects/demo/cues.json
npm run mix -- projects/demo/cues.json --out renders/demo/intro/mix.wav
npm run mux -- renders/demo/intro/shot.mp4 renders/demo/intro/mix.wav renders/demo/intro/master.mp4
npm run probe -- renders/demo/intro/master.mp4
```

Review the JSON before mixing. The timeline reader evaluates a literal `TIMELINE` or `defineTimeline({...})` with simple numeric constants in an isolated context. Use it with trusted project files. The rules in `cues.mjs` infer a preset from the beat name. Override a mapping with `--map impact=hit` or choose a bed with `--bed drone`, `--bed wind` or `--bed none`.

## Palette

| Name | Character | Controls |
| --- | --- | --- |
| wind | Wide pink noise with a drifting band | low, high, gust_rate, gust_depth, whistle |
| creak | Stick-slip impulses through wood or rope | rate, rate_end, pitch, body, jitter |
| swell / riser | Climbing tone and filtered noise | f_start, f_end, curve, tone, noise |
| impact / hit | Low pitch drop and short transient | weight, drop, decay, punch, brightness |
| click / tick | Single click or a metered train | count, interval, freq, accent_every |
| drone / hum | Harmonics with slow stereo beating | root, harmonics, detune, air, brightness |
| whoosh | Panned sweep above and below a peak | f_low, f_high, peak, pan_from, pan_to |

```sh
npm run synth -- list
npm run synth -- impact --dur 1.5 --seed 3 --out hit.wav -p weight=48 -p brightness=0.3
npm run synth -- tick --dur 2 -p count=8 -p interval=0.25 -p accent_every=4 --out clock.wav
```

## Cue sheet

```json
{
  "duration": 5,
  "seed": 1,
  "master_gain": 0,
  "ceiling": -1,
  "cues": [
    {"t": 0, "preset": "wind", "dur": 5, "gain": -16, "fade_in": 0.5, "note": "field"},
    {"t": 1.8, "preset": "riser", "dur": 1.4, "gain": -9, "align": "end", "note": "arrival"},
    {"t": 1.8, "preset": "hit", "gain": -4, "seed": 3, "params": {"weight": 48}, "pan": 0.2, "note": "touchdown"}
  ]
}
```

`t` and fades are seconds. `align` positions the start, center or end of the sound at `t`. Pan ranges from −1 to 1. Set a cue seed explicitly if its sound must survive reordering. Otherwise its seed is the master seed plus the cue index. Keep action notes in `note`.

The mixer uses a 10 ms look-ahead on either side and a 5 ms smoothing radius. Check peak, RMS, gain reduction and the number of samples above the ceiling. A nonzero count fails the command. Listen to the decoded file as well. The WAV sample ceiling does not guarantee the same true peak after AAC encoding.

Use synthesized or documented CC0 audio. Copy the [credits template](CREDITS-template.md) into the production record.
