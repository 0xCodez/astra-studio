[Winter Hall](../README.md) / Measurements

# Reading the production data

The **working take** is labeled `A4`. The smooth curve is `B` in the motion report and `_B2` in Unreal's asset names. Time starts at zero. Positions use metres before the Unreal conversion.

| File | What it measures |
| --- | --- |
| [motion.json](motion.json) | Early and final paths evaluated on the same 48 Hz grid. The report indexes each finite-difference array from zero. |
| [angular-acceleration.csv](angular-acceleration.csv) | The centered time of each interior sample. The [chart script](../tools/trace.mjs) confirms both peaks against the motion report. |
| [speed.csv](speed.csv) | Frame intervals and the camera's speed along the finishing path. |
| [checks.json](checks.json) | Opening margins, path length, clearance by object group and a ray test for suspended candle centers at 21 s. |
| [chimes.json](chimes.json) | Extra finishing geometry. The smaller of the two clearance bounds applies to the full scene. |
| [timing.json](timing.json) | The finishing time grid at 48 fps. The ranges are seconds, even when names retain early frame identifiers. |
| [score.json](score.json) | WAV sample rate, peak, sample count per channel and early 24 fps cue indices. |
| [master.json](master.json) · [breakdown.json](breakdown.json) | Original file probes. The 1080p master has sound. The 720p inspection reel is silent. |
| [screening.json](screening.json) | Decoded master, 480 × 270 full-range luma. All 1,728 downsampled frames have distinct hashes. |
| [public-copies.json](public-copies.json) | Actual dimensions, stream metadata, durations and sizes of both lighter MP4s in [media/](../media/). |

## Rebuild test

A fresh macOS checkout of the source files was prepared with Node, NumPy and Unreal Engine 5.9. The generated scene manifest, camera data, score WAV and weather texture were compared to the production inputs. The clean Unreal build completed its 29-frame study. These four pairs were compared with `npm run compare -- first.png second.png` at 1280 × 720.

| Study index | Master index | SSIM |
| ---: | ---: | ---: |
| 0 | 0 | 0.99999 |
| 8 | 456 | 0.99987 |
| 16 | 1,008 | 0.99999 |
| 27 | 1,642 | 0.99999 |

These four results describe the **Study** preset only. The full production flight used 1,728 frames, six temporal samples per frame and 1,441 seconds of wall time including startup, about 834 ms per frame on the production machine. The decoded master measured −16.5 LUFS integrated and −1.5 dBTP using FFmpeg's `ebur128=peak=true` filter. Render time and exact pixel matches can vary across machines.

Visual checks cover the opening, final frame, readability at phone width and fast turns. A tight clearance or a high frame difference is a reason to look at the image. The preferred composition remains an artistic judgment.
