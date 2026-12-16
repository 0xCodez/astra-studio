# Kinetic typography

The eight-second launch example combines type, procedural graphics and a JSON palette. The two aspect ratios share one timeline. In portrait mode the sculpture moves above the text.

## Render the example

Use Python 3.10+, Arial, Arial Bold, Arial Black and FFmpeg with libx264 and ffprobe. Activate the project environment first. On Windows use `python` inside the environment or `py -3` outside it.

```sh
python3 -m pip install -r python/kinetic/requirements.txt
python3 python/kinetic/render.py launch --aspect 16x9 --fps 30 --out renders/kinetic/astra-launch/16x9/
python3 python/kinetic/render.py launch --aspect 9x16 --fps 30 --out renders/kinetic/astra-launch/9x16/
python3 python/kinetic/check.py
```

Each directory gets 240 PNGs and a silent H.264 `launch.mp4` with CRF 18, 4:2:0 chroma and fast start. Repeating a command overwrites matching files. Choose a new directory if the frame rate or duration changes.

Copy [the JSON](examples/astra-launch.json) and point `--config` to your copy. Set a short `hook`, two lines each for `product` and `tagline`, three `features`, RGB colors and a nonnegative integer seed. The default four temporal samples cover half a frame. Use `--samples 1` for fast drafts or `--samples 8` for a smoother shutter.

[The check](check.py) expects the example at 30 fps. It writes a probe, contact sheet and both edge frames, then redraws five frames per aspect out of order and compares pixels. An alternate output root must contain both aspect directories.

## Add a template

1. Copy [launch.py](templates/launch.py) to `templates/demo.py`. The CLI skips helper modules beginning with an underscore.
2. Set `DEFAULT_CONFIG` to a `Path`. Return an object from `build(aspect, config)` with a seeded `Stage`, a duration in seconds and `draw(t)` returning an RGB Pillow image the size of the stage.
3. Use named `Beat(start, end)` entries in `TIMELINE`. Generate random parameters once and begin each frame with a copy of the background. See [the engine](engine.py) for easing, masks and motion blur.
4. Set text inside `stage.safe`. [Line](typeface.py) measures the glyph contours, uses font metrics and pair kerning, and accepts tracking in em. Supply `offset(index)` to move individual glyphs.
5. Render and check both formats.

The renderer handles separate Latin and Cyrillic glyphs. Complex shaping and ligatures are outside this template. Font versions can change line widths. The reference run used macOS and Blender is unnecessary for this example.
