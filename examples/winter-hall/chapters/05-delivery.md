[Winter Hall](../README.md) / 05 of 05

# Check the file the viewer gets

[![The final composition with the tree and window framed by the hall](../media/arrival.jpg)](../media/arrival.jpg)

The last frame needs to work even on a small screen. Confirm that the tree, window and two sides of the room still separate after the video is compressed. Also watch the dark edges as the camera turns. Numbers help find frames that need attention.

## Start with a small render

[The Unreal camera script](../source/unreal/GreatHallNY/Scripts/camera.py#L7-L17) builds a study of 29 chosen moments, including the first and last frame. Study frame 5 is master frame 384. Study frame 23 is master frame 1,350. This lets you check the ornament and the snow before spending time on the full sequence.

A clean build of the example produced all 29 poses. Four of those poses scored **0.99987 or higher** in a structural similarity comparison against the production study. See [the test record](../metrics/README.md) for the individual values. This checks the same study preset in two builds. It does not compare a clay pass to a finished frame.

## What the passes show

[![Left to right, surfaces and lighting, clay, visible topology](../media/passes.jpg)](../media/breakdown.mp4?raw=true)

[The pass builder](../source/unreal/GreatHallNY/Scripts/passes.py) makes two separate levels and reuses the camera data. The clay surface has a roughness of 0.88. In the wireframe pass a recessed opaque surface hides edges behind the visible surface. [The compositing script](../source/tools/breakdown/overlay.mjs) uses those lines to show topology over the neutral shading. The geometry passes omit particles and volumetric fire.

The breakdown samples four two-second excerpts. Each begins at the following frame of the 48 fps master. Every second frame is selected for the 24 fps comparison.

| Starting frame | Time | Detail |
| ---: | ---: | --- |
| 0 | 0.000 s | Doors, tables and the roofline |
| 336 | 7.000 s | Approach to the ornament |
| 978 | 20.375 s | The suspended candles |
| 1,308 | 27.250 s | Return to the aisle and midnight |

Three eight-second reels overlap in two half-second wipes. The [result](../media/breakdown.mp4?raw=true) lasts 23 seconds. The full 36-second film has no wipes, captions or letterboxing.

## Try it with the included files

Run these commands in [source/](../source/README.md) with Node, FFmpeg and ffprobe installed. The dimensions apply to the smaller files in this repository.

```sh
npm run probe -- ../media/winter-hall.mp4 --expect-dur 36 --expect-fps 48 --expect-size 1280x720
npm run probe -- ../media/breakdown.mp4 --expect-dur 23 --expect-fps 24 --expect-size 1024x576
```

Each command saves first and last frame JPEGs beside the clip. The first file should contain **1,728 video frames and stereo AAC**. The breakdown should contain **552 frames and no audio**. [The two probe results](../metrics/public-copies.json) give the exact byte counts.

## Check a new master

1. Inspect the [camera bounds](../metrics/checks.json) and the [bell bounds](../metrics/chimes.json). A positive margin proves only the tested geometry is clear.
2. Run [the full render](../source/README.md#render-in-unreal-on-macos). [The delivery script](../source/unreal/GreatHallNY/Scripts/deliver.sh) checks the sequence numbering, PNG dimensions and end markers, then encodes the picture and muxes the WAV.
3. [The screening test](../source/unreal/GreatHallNY/Scripts/screening.py) decodes the MP4 at 480 × 270 and measures luminance, adjacent differences and unique frames. The largest change here came at frame 1,011, in the candle fly-through. Watch that section at normal speed.
4. Watch the first and last frame, the wall turn around 13 seconds and the switch to snow. Check the audio against the last bell. A valid media container alone cannot tell if those moments feel right.

[← Sound](04-sound.md) · [Back to Winter Hall](../README.md) · [Run the project →](../source/README.md)
