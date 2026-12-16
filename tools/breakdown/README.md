# Three passes from one camera

Keep frame rate, duration, lighting and camera motion aligned. Compare the final surface with neutral material and visible topology.

```sh
npm run breakdown -- final.mp4 clay.mp4 wire.mp4 breakdown.mp4
```

The default edit plays the passes in sequence with a wipe. Use `--seg 2` for two seconds from each pass, or `--continuous` to run a single timeline across the three passes. Options include `--labels FINAL,CLAY,WIRE`, `--corner bl`, `--xfade 0.6` and `--transition wipeleft`. Labels use the bundled bitmap font. The first input determines resolution and frame rate. Add sound separately with `npm run mux`.

## Three.js

Run these from the root while the demo is open on port 5201.

```sh
npm run video -- "http://localhost:5201/demo/intro/" final.mp4 5 30
npm run video -- "http://localhost:5201/demo/intro/?pass=clay" clay.mp4 5 30
npm run video -- "http://localhost:5201/demo/intro/?pass=wire" wire.mp4 5 30
```

Clay uses a diffuse gray material under the shot lights. Append `&light=neutral` for studio lights. Wire adds hidden-line removal with a depth pass. Both draw directly to the canvas, skipping the shot's post-processing. If a custom camera drives the final picture, supply it as `passCamera` to `run`.

Points, lines and sprites keep their materials. Additive glows disappear, inward-facing skies become a flat background and studio titles remain legible. Set `object.userData.pass` to `'keep'`, `'hide'` or a custom material. Use a custom vertex shader if displacement changes the silhouette. Colors live in `TOKENS.pass`.

## Blender

```sh
blender -b scene.blend -P tools/breakdown/blender_passes.py -- --out renders/demo/passes --pass both --start 1 --end 120 --res 1280x720 --video
```

Choose a camera with `--camera Cam`. The script leaves the source scene on disk untouched. It writes numbered PNGs in `clay` and `wire` and optionally two MP4s. The smoke test uses `--demo`.

## Unreal Engine

The generic Movie Render Queue helper is experimental. Try a short frame range on a project copy first. Enable Python Editor Script and Movie Render Queue. Replace project paths and use the editor's Python console.

```text
py "<repo>/tools/breakdown/ue_mrq_passes.py" --map /Game/Test/L_Test --sequence /Game/Test/LS_Test --out "<repo>/renders/test/passes" --passes lit,clay --render
py "<repo>/tools/breakdown/ue_mrq_passes.py" --map /Game/Test/L_Test --sequence /Game/Test/LS_Test --out "<repo>/renders/test/passes" --passes wire --render
```

Lit uses the deferred renderer. Clay uses Lighting Only, or a replacement material with `--clay material`. Unlit shows the base color. Wire builds a light-on-dark mask. Composite the mask over clay before assembling the breakdown.

```sh
node tools/breakdown/overlay.mjs clay.mp4 wire.mp4 clay-wire.mp4
npm run breakdown -- final.mp4 clay.mp4 clay-wire.mp4 breakdown.mp4
```

Check visibility flags, Sequencer bindings on copied levels, Nanite and materials with world position offset. They can all change what appears in wireframe.
