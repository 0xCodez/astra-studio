[Winter Hall](../README.md) / 04 of 05

# Twelve strikes, one clock

[![The center aisle just after midnight](../media/midnight.jpg)](../media/midnight.jpg)

[Play the film with sound](../media/winter-hall.mp4?raw=true). Listen from 15 seconds. The first bell lands at 17, while the lens is still near the crest. The twelfth lands at 28, when the camera faces the tree again. The final eight seconds leave space for the resonance, wind and falling snow.

## Keep seconds as the common unit

The working animation ran at 24 fps. The final camera runs at 48 fps. Keeping the old frame numbers would move the bells into the first half of the flight. The [cue grid](../source/threejs/great-hall-ny/previz/timing.json) stores times in seconds. The numbers in names such as `bells408` refer to the early working take.

| Event | Time | Preview frame | Master frame | Sample index at 48 kHz |
| --- | ---: | ---: | ---: | ---: |
| First bell | 17 s | 408 | 816 | 816,000 |
| Fifth bell, candle canopy | 21 s | 504 | 1,008 | 1,008,000 |
| Twelfth bell, midnight | 28 s | 672 | 1,344 | 1,344,000 |
| Star cue | 33 s | 792 | 1,584 | 1,584,000 |

These are zero-based cue positions. The loudest part of a strike can arrive later than the cue because of its attack.

## Build the sound

[The bell synthesizer](../source/threejs/great-hall-ny/previz/score.py#L97-L110) combines eight partials. Ratios like 1.192 and 2.74 give the note its metallic edge. The high components decay first and the two stereo channels are slightly detuned. The ordinary bell lasts 3.7 seconds. The last one has six seconds to ring out.

[The room response](../source/threejs/great-hall-ny/previz/score.py#L77-L96) uses five early reflections between 37 and 157 ms. A darker diffuse tail follows. At midnight, F natural rises to F sharp while the bell keeps its D. The change of harmony gives the wide frame a lift without another cut.

## Try it

With [Python and NumPy configured](../source/README.md#prepare-the-production-files), run these commands from `source/`. This exercise works without Unreal or Blender.

```sh
npm run score
node -e "const q=require('./renders/great-hall-ny/previz/score.json'); console.table(q.bells.map(f=>({seconds:f/24,preview:f,master:f*2,sample:f*2000})))"
```

Open `renders/great-hall-ny/previz/score.wav`. You should find twelve strikes and **1,728,000 samples per channel**. For a listening test, play the WAV in mono. The low bell should remain in the center while its higher partials lose some width.

[The score report](../metrics/score.json) measures the uncompressed mix at −1.4 dBFS sample peak. [The finished master](../metrics/README.md) measured −16.5 LUFS integrated and −1.5 dBTP after encoding. Those values describe different signals and different measurements.

[← Lighting](03-lighting.md) · [Next · Delivery →](05-delivery.md)
