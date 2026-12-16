# Sound credits

List only the sources and cues used in the final cut. Replace the examples below.

## Studio synthesis

- Cue sheet in `projects/<project>/sound/cues.json`
- `npm run mix -- <cues.json> --out <mix.wav>` at 48 kHz, 24-bit stereo with a −1 dBFS ceiling
- `npm run mux -- <video.mp4> <mix.wav> <out.mp4>` with 192 kbps AAC

| Time (s) | Preset | Length (s) | Seed | Gain (dB) | Picture event |
| --- | --- | --- | --- | --- | --- |
| 0.00 | wind | 5.0 | 1 | −16 | Air above the field |
| 1.80 | impact | 1.5 | 3 | −4 | Touchdown at frame 54 |

## CC0 recordings

Record the title, author, source link, license and time range for each recording.

## Acceptance

- [ ] Each transient matches a visible action.
- [ ] The sequence reads with the speakers off.
- [ ] The mix log reports zero samples above the ceiling.
- [ ] The delivered track has been auditioned.
