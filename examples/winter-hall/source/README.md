[Winter Hall](../README.md) / Source

# Run Winter Hall

This folder is a separate project. Run the commands beside [this package.json](package.json). Keep the directory layout intact. Use a fresh working copy because the build writes to `assets/`, `renders/` and the Unreal project's generated content.

| Goal | Requirements |
| --- | --- |
| Read the camera | Node.js 24 |
| Preview the room | Node.js 24 and npm |
| Capture a browser frame | Playwright Chromium |
| Build the transfer and score | Python 3.10+ with NumPy, FFmpeg and ffprobe |
| Rebuild a prop | Blender 5.3.1 was tested. The 29 FBX exports are included. |
| Finish the film | Unreal Engine 5.9. The supplied zsh launchers target macOS and Metal. |

## Preview

```sh
npm ci
npx playwright install chromium
npm run dev -- --port 5201 --strictPort
```

Open the [working take](http://localhost:5201/great-hall-ny/previz/?t=8) and the [finishing path](http://localhost:5201/great-hall-ny/previz/?flight=smooth&t=8) side by side. Use `t` in seconds or remove it for playback. The working take samples at 24 fps and the finishing path at 48 fps. [Check a neutral frame](http://localhost:5201/great-hall-ny/previz/?flight=smooth&t=8&pass=clay). The browser renders the preview materials. The finished light and effects are built in Unreal.

In a second terminal in this folder, capture the poses. Stop the server with Ctrl+C once you finish.

```sh
npm run shot -- "http://localhost:5201/great-hall-ny/previz/?flight=smooth" renders/study/pose 0 8 21 33.5
```

## Prepare the production files

On macOS, activate a virtual environment so both the tools and the final screening script use Python with NumPy. On Windows use `py -3 -m venv .venv` and activate `.venv\Scripts\Activate.ps1` for the Node and Python steps.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install numpy
npm run prepare:hall
npm run verify
```

The preparation script runs these stages in order.

| Command | Output |
| --- | --- |
| `npm run motion` | Velocity, acceleration and jerk for both takes sampled at 48 Hz |
| `npm run clearance` | Camera path, 1,728 poses, opening composition, clearance, bells and candle visibility |
| `npm run transfer` | A scene manifest, 103 glTF mesh buffers and the seeded weather texture |
| `npm run score` | `renders/great-hall-ny/previz/score.wav` and its cue report |

[The verification script](tools/verify.mjs) checks the supplied take. If you deliberately change the duration or add geometry, review the corresponding assertions. You can [rebuild a Blender goblet](../chapters/02-geometry.md) independently.

## Render in Unreal on macOS

Quit the editor for this project before running the commandlets. The default installation is `/Users/Shared/Epic Games/UE_5.9`. Set `UE_ROOT` to the engine installation directory if it differs. Keep the shell variables in the same terminal for all three blocks.

```sh
U=unreal/GreatHallNY/Scripts
export HALL_VERSION=_B2
"$U/ue.sh" import_hall
"$U/ue.sh" build
"$U/render.sh" Study
```

Inspect the **29** PNGs in `renders/great-hall-ny/hall/qa/study_B2/`. Logs are in `unreal/GreatHallNY/Saved/`. The importer reads geometry-only buffers. Material warnings are expected at this stage. [The next commandlet](unreal/GreatHallNY/Scripts/build.py) builds the shaders, applies materials and creates the camera sequence. The fresh import also reported two deprecation warnings for mesh build settings in UE 5.9.

To explore the build, open [GreatHallNY.uproject](unreal/GreatHallNY/GreatHallNY.uproject), load `/Game/Hall/L_Solstice` and open `LS_Flight_B2` in Sequencer. Close the project again for automated rendering.

The full take uses six temporal samples per frame. Allow at least 6 GB just for the PNG sequence, plus room for engine caches, the intermediate encodes and inspection passes. These commands write the generated render and delivery folders again.

```sh
"$U/render.sh" Flight
"$U/deliver.sh"
```

To generate the clay and wireframe breakdown, keep the full PNG sequence in place.

```sh
"$U/ue.sh" passes
"$U/inspect.sh"
"$U/breakdown.sh"
```

Look in `renders/great-hall-ny/delivery/` for `master.mp4`, `breakdown.mp4`, the stills, phone preview and reports. Use [the delivery checklist](../chapters/05-delivery.md) before sharing a new take.

## Scope of the test

A clean copy was tested on macOS through dependency installation, browser capture, score synthesis, transfer, verification, Unreal import, level assembly and the 29-pose study. The full flight and inspection passes were rendered from the production project. The comparison results are [recorded here](../metrics/README.md). The Mac launchers have no Windows equivalents in this example.
