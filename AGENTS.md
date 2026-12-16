# Astra Studio · Production guide

Build motion graphics, films and games in code. This guide applies to everyone working in the repository. Read the project brief and storyboard before changing a shot.

## Team

| Role | Studio setup | Responsibility |
| --- | --- | --- |
| Director | Fable 5.2 | Turn the idea into a five-part brief, shot list and beat grid. |
| Lead artist | GPT-6.3 Astra via Codex | Own the first cut, staging, lighting, sound and export. Handle hero shots in a larger film. |
| Pipeline engineer | Opus 5.5 | Maintain shared tools and refactor shots while preserving their appearance. |
| Blender artist | Opus 5.5 | Model, rig and animate, then supply reusable GLB assets. |
| Unreal engineer | Opus 5.5 | Build levels and Sequencer tracks. Render with Movie Render Queue. |
| Reviewer | Fable 5.2 | Inspect frames against the brief and report timecoded findings without knowing the author. |

These names describe one working configuration. Check the provider's available models before assigning work. The command-line tools work independently of model access.

Use `/first-cut` for one clip or loop with a single lead. Use `/produce-shot` for a multi-shot project with separate owners. Build the scene in Three.js, Blender, Unreal Engine or Python. Use references to direct the work. Keep image, video and 3D generation services and photographic backplates out of the production path.

## Directory map

| Folder | Contents |
| --- | --- |
| `projects/<project>/` | Brief, storyboard, decisions, reviews, credits and the prompt log |
| `threejs/<project>/<shot>/` | One shot, including its HTML entry point, timeline and shaders |
| `threejs/shared/` | Stage, design tokens, easing, seeded randomness, timing and render passes |
| `threejs/_template/` | Starter shot for `npm run new -- <project> <shot>` |
| `blender/<project>/` | Background scripts derived from `blender/_template.py` |
| `unreal/<project>/` | Engine project, editor scripts, sequences and render presets |
| `python/kinetic/` | Typography, frame generation and FFmpeg export |
| `assets/<project>/` | Original, local meshes, textures and reusable assets |
| `renders/<project>/<shot>/` | Generated frames, review sheets and clips, excluded from Git |
| `tools/` | Capture, comparison, media verification and procedural sound |

## Three.js shot contract

1. Create the shot with `createStage` and `run` from `threejs/shared/stage.js`. Preserve the 1280 × 720 default, `preserveDrawingBuffer`, the `?t=<seconds>` endpoint and `window.__frameReady`.
2. Compute state from the requested time. Use `mulberry32(seed)` from `shared/prng.js`. Never call `Math.random()` in shot code. The same timestamp must yield the same pixels.
3. Source colours from `shared/tokens.js`. Give a new colour a token and record its purpose in `DECISIONS.md`. Keep hex literals out of shots.
4. Use `three`, `three/examples/jsm/*` and local assets only. Use the shared system font stack and canvas textures for text.
5. Test headless Chromium with SwiftShader. Aim for about two seconds per frame or faster. Report measured performance and the rendering device.

## Code and art direction

- Define named beats in seconds in one `TIMELINE` near the top of `main.js`. Use stage dimensions, named constants and descriptive identifiers. Reserve single letters for indices and familiar mathematics.
- Keep shader sources separate and document each uniform. Remove temporary scene edits and debugging workarounds before delivery.
- Keep highlight texture visible through flashes. Give quiet frames depth and a clear subject. Preserve the subject's continuity across each beat.
- Keep titles inside a 5% safe area on a quiet background. Omit all type and framing when the brief calls for a clean image.
- Overlap easing windows, inspect joint motion and check silhouettes on a phone. Keep the action understandable with audio muted.
- Use synthesized audio from `tools/sound/` or attributed CC0 recordings. Attach every significant cue to an action in the image.

## Inspect the actual frames

Use one private port per artist. Leave port 5173 available to the operator. In the first terminal run

```sh
npm run dev -- --port 5201 --strictPort
```

In a second terminal, after creating `winter/intro`, run

```sh
npm run shot -- http://localhost:5201/winter/intro/ renders/winter/intro/frame 0 1 2 3 4 4.9
npm run sheet -- renders/winter/intro/sheet.png renders/winter/intro
npm run video -- http://localhost:5201/winter/intro/ renders/winter/intro/shot.mp4 5 30
npm run probe -- renders/winter/intro/shot.mp4
```

Open the frames and compare them with the storyboard. Inspect a JPEG preview up to 1000 px on the longest side before viewing large frames with an agent. Render expensive jobs in the background or in chunks of roughly eight minutes. Stop any development server you started.

Use `npm run compare -- before.png after.png` for image-preserving changes. Require SSIM ≥ 0.99 on every sampled pair. Check the phone view, first and last frames, transitions and adjacent frames around fast motion. Details are in [the tool guide](tools/README.md).

For a loop of N = seconds × fps, render F through F+N inclusive. Export F through F+N−1. Compare F+N against F and check velocity through the seam with `npm run loopcheck`.

## Delivery

Put the master with sound, key stills, final → clay → wire breakdown and ffprobe report in `renders/<project>/delivery/`. Keep `CREDITS.md`, the exact assignments in `PROMPTS.md` and the review record in `projects/<project>/`. Separate measured results from visual judgement. Name the frame count, duration, resolution, rate, audio, repeatability and render cost that were actually checked.

Stop after three rounds of review and list unresolved issues. Obtain the owner's approval for spending, deletion, publication, commits and decisions that change the brief. Work inside assigned folders. Leave other artists' files alone. Include paths to changed files and representative frames, plus a short account of what worked, what could improve and what remains uncertain. Leave author model identities out of project files.
