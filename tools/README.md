# Capture and review

Run commands from the repository root. Put `ffmpeg` and `ffprobe` on PATH. Sound also needs Python 3.10+ with NumPy. Treat all path names in angle brackets as placeholders.

| npm script | Arguments after `npm run <script> --` | Result |
| --- | --- | --- |
| `new` | `<project> <shot>` | Create a shot from the Three.js template and scaffold a project. |
| `shot` | `<url> <prefix> <seconds...>` | Capture one PNG per time with `?t=`. |
| `video` | `<url> <out.mp4> [duration] [fps]` | Capture frames into an H.264 clip. |
| `sheet` | `<out.png> <dirs...>` | Build a contact sheet. |
| `compare` | `<a.png> <b.png>` | Compare structure with SSIM. The studio threshold is 0.99. |
| `probe` | `<video> [--expect-fps N --expect-dur S --expect-size WxH] [--json]` | Inspect duration, frame count, size, cadence and audio. Also export the first and last frames. |
| `loopcheck` | `<frames-or-video> [--n N] [--f F]` | Check loop position, step size, speed and duplicate frames. |
| `phone` | `<video>` | Export a 360 px clip, contact sheet and silhouettes. |
| `smoke` | `--port 5298` | Run the sample, check optional engines and write `renders/_smoke/REPORT.md`. |
| `synth` | `<preset> --dur S --seed N --out x.wav [-p key=value]` | [Synthesize a cue](sound/README.md). |
| `cues` | `from-timeline <main.js> --out cues.json` | Draft a cue sheet. Also accepts `from-markers <markers.json>`. |
| `mix` | `<cues.json> --out mix.wav` | Mix with a look-ahead limiter. |
| `mux` | `<video.mp4> <audio.wav> <out.mp4>` | Copy the video and add 192 kbps AAC matched to its length. |
| `breakdown` | `<final> <clay> <wire> <out.mp4>` | [Show three passes with wipes](breakdown/README.md). |

## Loop test

A five-second loop at 30 fps needs **151 test frames** and **150 delivery frames**. Compare frame 150 to frame zero, then check that frame 149 flows into zero without a repeated frame. With the demo server running, try

```sh
npm run video -- http://localhost:5201/demo/intro/ renders/demo/test.mp4 5.0334 30
npm run loopcheck -- renders/demo/test.mp4 --n 150
npm run video -- http://localhost:5201/demo/intro/ renders/demo/loop.mp4 5 30
npm run loopcheck -- renders/demo/loop.mp4
```

Use a shot designed to loop. A non-periodic shot can fail this test by design. A failed check exits with code 1. Inspect the printed SSIM, speed change and seam step relative to the interior before adjusting the animation.
