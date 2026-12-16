[Astra Studio](../../README.md) / Production notes / 01

# Winter Hall

[![The first frame with all four banquet tables, the distant tree and the suspended lights](media/wide.jpg)](media/winter-hall.mp4?raw=true)

**One camera. A room 42 metres long. Twelve bells at midnight.**

The first version opened on a drinking cup. It was a handsome detail, but there was no way to tell where the camera was going. We moved the start back to the doors. Now the viewer sees the entire room before the lens drops to the table and the scale changes.

[Film · 36 s, stereo, 27.8 MB](media/winter-hall.mp4?raw=true) · [Breakdown · 23 s, silent, 12.4 MB](media/breakdown.mp4?raw=true) · [Interactive comparison · HTML](inspector.html?raw=true)

## Look inside a frame

[![Final, clay and wireframe views from the same position](media/passes.jpg)](inspector.html?raw=true)

Save the [pass inspector](inspector.html?raw=true) as `inspector.html` and open it locally in a browser. Choose **Entrance**, **Ornament**, **Candles** or **Midnight**. Drag the divider or focus it and use the arrow keys. Switch between clay and wireframe while keeping the camera fixed. The lens, focus, height and aperture below the image come from that frame's camera data. All twelve images are embedded, so it works offline.

## Follow the take

| Time | Finished frame | Question |
| --- | --- | --- |
| 00–04 s | [Entrance](media/wide.jpg) → [Place settings](media/table.jpg) | [How do we lower the lens without losing the room?](chapters/01-camera.md) |
| 06–10 s | [Glass ornament](media/ornament.jpg) → [Bells](media/bells.jpg) | [Which details need real geometry?](chapters/02-geometry.md) |
| 10–24 s | [Hearth](media/hearth.jpg) → [Candle canopy](media/canopy.jpg) | [How do hundreds of flames light the room?](chapters/03-lighting.md) |
| 17–33 s | [Midnight](media/midnight.jpg) → [Star](media/star.jpg) | [How do twelve strikes stay in sync at 24 and 48 fps?](chapters/04-sound.md) |
| 00–36 s | [Last frame](media/arrival.jpg) | [How do we check what survived the encode?](chapters/05-delivery.md) |

The chapters overlap because movement, light and sound share the same clock. Each includes an exercise, direct links to implementation files and a result to check.

## From layout to light

| Three.js camera preview | Unreal Engine render |
| --- | --- |
| [![Ornament preview](media/preview-8.jpg)](media/preview-8.jpg) | [![Glass ornament at eight seconds](media/ornament.jpg)](media/ornament.jpg) |
| [![Preview of the turn through the candles](media/preview-21.jpg)](media/preview-21.jpg) | [![Unreal view across the same candle field](media/canopy.jpg)](media/canopy.jpg) |
| [![Closing preview](media/preview-33-5.jpg)](media/preview-33-5.jpg) | [![Star above the tree](media/star.jpg)](media/star.jpg) |

The left column uses the finishing camera inside the lighter Three.js scene. The right column adds Unreal materials, reflections, volumetric fog, motion blur and the final lighting. Blender supplies the props in both.

## Get the example

For a quick look, download the two films or the inspector above. To run the code, use a fresh folder. This sparse checkout fetches the example from `main` without a full checkout of the other projects.

```sh
git clone --depth 1 --filter=blob:none --sparse --branch main https://github.com/0xCodez/astra-studio.git winter-hall-study
cd winter-hall-study
git sparse-checkout set examples/winter-hall
cd examples/winter-hall/source
node --input-type=module -e "import {cameraAt} from './unreal/GreatHallNY/Scripts/flight.mjs'; console.log(cameraAt(8))"
```

That last command needs only Node.js 24. Look for a **27 mm lens** and **0.92 m focus**. From here, follow [Run the example](source/README.md) to preview the scene, synthesize the soundtrack or build the Unreal level. The general [studio starter](../../studio/install/SETUP.md) is independent.

## Production record

| Item | Result |
| --- | --- |
| Architecture | 42 × 13.5 m floor, eight bays, four long tables |
| Camera | 62.95 m of travel, 0.502 m conservative minimum clearance |
| Geometry | 103 mesh buffers, 357 placements after batching, 3,920,737 triangles |
| Light sources in the design | 400 suspended candles, 52 more on tables and mantels, 3,283 string lights |
| Original master | 1920 × 1080, 48 fps, 1,728 frames, 48 kHz stereo |
| Files in this folder | 1280 × 720 film at 48 fps and 1024 × 576 breakdown at 24 fps |

See [measurements and definitions](metrics/README.md) for the difference between authored objects, light actors, projection tests and screen appearance. The original full-resolution image sequences and editor caches are local build outputs.

**Credits.** Astra Studio built the room, prop meshes, camera, shaders and score with Three.js, Blender, Unreal Engine, Python, NumPy and FFmpeg. The assets here are generated geometry and synthesized sound. No film plates or sampled soundtrack are needed.

[Start with the camera →](chapters/01-camera.md)
