[Winter Hall](../README.md) / 01 of 05

# A wide opening and a smoother turn

[![The entrance in the browser preview](../media/preview-0.jpg)](../media/wide.jpg)

The camera starts 2.60 m above the floor. Its 11.35 mm lens fits the near corners of the tables, the far window and the tree into a single frame. For two seconds the aisle gives the eye a fixed direction. Only then does the camera lower toward the table. The first close-up means more once you know how far you have moved.

## Draw the path on the floor

![Plan view of the flight from the doors, past the side tree and back to the aisle](../media/route.svg)

The plan hides one important dimension. At 8 seconds the camera is only 2.39 m off the floor. At 21 seconds it looks back through the candles from 6.13 m. It then climbs toward the trusses, dips across the tables and returns to the centerline by the final bell.

| Time | Frame at 48 fps | Lens | Focus | What to watch |
| --- | --- | --- | --- | --- |
| 0 s | 0 | 11.35 mm | 36.32 m | All four tables establish the scale. |
| 8 s | 384 | 27 mm | 0.92 m | The ornament separates from the branch behind it. |
| 10 s | 480 | 19.5 mm | 1.25 m | The flame crosses its dish. |
| 21 s | 1,008 | 15.55 mm | 1.69 m | Near candles pass the lens faster than the roof. |
| 28 s | 1,344 | 21.8 mm | 23.36 m | The distant tree returns to the center. |

## Find the jolt

The early take changed direction abruptly near the wall. Playing it at a higher frame rate would still leave that turn in the path. We measured both curves at **48 Hz**. [The motion test](../source/unreal/GreatHallNY/Scripts/motion.mjs#L21-L35) differentiates the unit viewing direction and removes its radial component to measure turning acceleration. That avoids a false spike when yaw passes through 360°.

![Working take and finishing take angular acceleration across 36 seconds](../media/acceleration.svg)

| Measurement | Working take | Finishing take |
| --- | ---: | ---: |
| Peak turn rate | 75.53°/s | 51.53°/s |
| Peak angular acceleration | 272.90°/s² | 51.63°/s² |
| Peak linear acceleration | 6.85 m/s² | 2.80 m/s² |
| RMS jerk, the rate of change of acceleration | 17.76 m/s³ | 1.80 m/s³ |

The peak turning acceleration fell by **81%**. The largest forward speed barely changed, from 3.65 to 3.57 m/s. The camera can still cover the room in 36 seconds.

## Protect the close-up

[The finishing curve](../source/unreal/GreatHallNY/Scripts/flight.mjs#L50-L94) spreads each velocity change over a small window. Pan and tilt get more time than translation. Focus is interpolated in diopters. Local corrections then bring key poses back onto their subjects. This is the row for the ornament, in seconds, metres, degrees, millimetres, metres and f-number.

```js
// time, correction radius, [x, y, z, yaw, pitch, lens, focus, aperture]
[8, 1.74, [14, 4.33, 2.39, 92.8, -2.5, 27.0, .92, 2.55]]
```

A wider smoothing window can move the lens closer to a table or lose an ornament. The [clearance test](../source/unreal/GreatHallNY/Scripts/check.mjs) samples four substeps per frame and reserves a margin for travel between samples. The tightest bound here is **0.502 m** beside a table candle. [Extra bell geometry](../metrics/chimes.json) gets its own test.

## Try it

From [the source directory](../source/README.md), run `npm run motion` with Node.js 24. Compare [the data](../metrics/motion.json) to your report in `renders/great-hall-ny/hall/qa/`. With the preview running, open [the working turn](http://localhost:5201/great-hall-ny/previz/?t=14) and [the smoother turn](http://localhost:5201/great-hall-ny/previz/?flight=smooth&t=14). Scrub from 13.5 to 14.5 seconds and watch the vertical edges at the side of the frame.

To redraw the two charts for the original take, run `node ../tools/trace.mjs`. The script checks the measured peaks before writing the chart files. [The CSV](../metrics/angular-acceleration.csv) contains 1,726 interior samples.

[Next · Geometry →](02-geometry.md)
