# Astra Studio · Single-file edition

This document holds the full editable starter. It contains 70 text files, a Node.js extractor and a setup guide. Save the raw UTF-8 file as **Astra-Studio.md** in a new directory. Keep the source fences intact.

## Restore the project

1. Install [Node.js 24](https://nodejs.org/en/download).
2. Copy just the JavaScript below into **unpack.cjs** beside this document. Read it before running it.
3. Run `node unpack.cjs` and then `cd astra-studio`. The extractor verifies each SHA-256 digest before writing anything. It refuses to replace an existing folder.
4. Open `README.md` in the new folder or jump to [Install](#install) below.

For an assistant with file access, you can give it this document and the following request.

> Inspect the extractor and restore the 70 files in a fresh astra-studio folder. Follow the included installation guide, use available local dependencies, run the smoke test and report the resulting clip, checks and missing optional tools. Keep existing projects and credentials untouched.

```js
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const text = fs.readFileSync('Astra-Studio.md', 'utf8').replace(/\r\n/g, '\n');
const pattern = /^~~~~~~~~\w+ file=([a-zA-Z0-9_.\/-]+) sha256=([0-9a-f]{64})\n([\s\S]*?)^~~~~~~~~$/gm;
const blocks = [...text.matchAll(pattern)];
const files = new Map();
for (const [, name, hash, body] of blocks) {
  if (name.split('/').some(p => !p || p === '.' || p === '..')) throw Error(name);
  if (files.has(name) || createHash('sha256').update(body).digest('hex') !== hash) throw Error(name);
  files.set(name, body);
}
if (files.size !== 70 || !files.has('package-lock.json')) throw Error('Incomplete studio kit');
const root = path.resolve('astra-studio');
fs.mkdirSync(root);
for (const [name, body] of files) {
  const target = path.join(root, name);
  fs.mkdirSync(path.dirname(target), {recursive:true});
  fs.writeFileSync(target, body, {flag:'wx'});
}
console.log(root, files.size);
```

---

# Astra Studio

**A code-first studio for motion design, cinematics and playable 3D worlds.** Build a shot in Three.js, bring in Blender assets, or finish in Unreal Engine. The same folder structure carries the brief, camera, sound, review and deliverables.

[Install](#install) · [First shot](#first-shot) · [Studio layout](#studio-layout) · [Agents](#agents) · [Engines](#engines) · [Review](#review) · [Help](#help)

## Install

The starter has the same 70 files whether you clone the `starter` branch, extract the ZIP or unpack the single Markdown edition. Preserve the hidden `.claude` folder. Use a new directory for each installation. Open a terminal **beside `package.json`**.

| Dependency | Purpose | Check |
| --- | --- | --- |
| [Node.js 24 with npm](https://nodejs.org/en/download) | Local development and capture | `node -v` and `npm -v` |
| [FFmpeg](https://ffmpeg.org/download.html) with libx264, AAC and ffprobe | Video encoding and inspection | `ffmpeg -version` and `ffprobe -version` |
| [Python 3.10+](https://www.python.org/downloads/) | Optional audio and type rendering | `python3 --version` or `py -3 --version` |
| [Blender](https://www.blender.org/download/) and [Unreal Engine](https://www.unrealengine.com/en-US/download) | Optional modeling, animation and real-time finishing | [Engine setup](#engines) |

Install the pinned JavaScript dependencies and Chromium. The initial downloads need an internet connection.

```sh
npm ci
npx playwright install chromium
```

For a silent first clip you can skip to [the test](#test). For sound, add NumPy. The requirements below also install Pillow and FontTools for kinetic type.

**macOS or Linux**

```sh
python3 -m venv .venv
export PYTHON="$PWD/.venv/bin/python"
"$PYTHON" -m pip install -r python/kinetic/requirements.txt
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
$env:PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $env:PYTHON -m pip install -r python/kinetic/requirements.txt
```

Set `PYTHON` again when you open a new terminal, or activate the environment.

### Test

```sh
npm run smoke
```

Open **`renders/_smoke/threejs/clip-sound.mp4`** for the five-second sample with audio, or `clip.mp4` for the silent version. Read `renders/_smoke/REPORT.md` for pass, skip and failure details. The test starts and stops its own server, exercises Blender if found and checks for an Unreal installation. It never launches Unreal.

## First shot

Create the project once. In terminal one, start the development server.

```sh
npm run new -- demo intro
npm run dev -- --port 5201 --strictPort
```

Visit [the demo](http://localhost:5201/demo/intro/). Add `?t=1.5` to freeze the shot. Edit `threejs/demo/intro/main.js`. Define named beats in `TIMELINE`, use a fixed seed and derive the frame from time.

In terminal two, from the same directory, inspect a few frames and render the shot.

```sh
npm run shot -- http://localhost:5201/demo/intro/ renders/demo/intro/frame 0 1.5 2.5 4.9
npm run sheet -- renders/demo/sheet.png renders/demo/intro
npm run video -- http://localhost:5201/demo/intro/ renders/demo/intro/shot.mp4 5 30
npm run probe -- renders/demo/intro/shot.mp4 --expect-dur 5 --expect-fps 30 --expect-size 1280x720
```

With Python configured, draft a cue sheet. Edit its times and gains before mixing.

```sh
npm run cues -- from-timeline threejs/demo/intro/main.js --out projects/demo/cues.json
npm run mix -- projects/demo/cues.json --out renders/demo/intro/mix.wav
npm run mux -- renders/demo/intro/shot.mp4 renders/demo/intro/mix.wav renders/demo/intro/master.mp4
npm run probe -- renders/demo/intro/master.mp4 --expect-dur 5 --expect-fps 30 --expect-size 1280x720
npm run phone -- renders/demo/intro/master.mp4
```

Watch the master, inspect the edge frames and stop the server with Ctrl+C.

## Studio layout

```text
astra-studio/
├── AGENTS.md             Production rules and handoffs
├── CLAUDE.md             Entry point for Claude Code
├── .claude/              Role cards and two workflows
├── projects/_template/   Brief, storyboard, decisions, prompts and credits
├── studio/               Production task templates
├── threejs/              Shot template, shared stage, tokens and timing
├── blender/              Background rendering scripts
├── unreal/               Workspace for your Unreal projects
├── python/kinetic/       Kinetic type in wide and vertical formats
├── assets/               Local meshes and textures
├── tools/                Capture, sound, checks and breakdowns
└── renders/              Generated output, excluded from version control
```

## Agents

The command-line tools run independently of any AI provider. For agent-assisted work, point the host at AGENTS.md (`AGENTS.md`). Claude Code can read CLAUDE.md (`CLAUDE.md`), .claude/agents (`.claude/agents`) and .claude/skills (`.claude/skills`). Check the role cards' model aliases against your account. Change those aliases to available models as needed. No credentials, subscriptions, models or engines are bundled.

| Role | Studio assignment | Output |
| --- | --- | --- |
| Director and reviewer | Fable 5.2 | Brief, musical grid and independent frame notes |
| Lead | GPT-6.3 Astra | First cut, hero shots, animation, lighting and export |
| Specialists | Opus 5.5 | Blender rigs, Unreal scenes and reusable tools |

**One clip.** Use `/first-cut` in a compatible host. Agree on the idea, block the camera, check the animatic, finish the picture and sound, then review the actual frames.

**Several shots.** Use `/produce-shot` when individual shots have separate owners. Share units, camera timing and color tokens. Handoff templates live in studio/astra-task.md (`studio/astra-task.md`). These slash commands belong to the agent host. In a terminal use the npm commands above.

## Engines

- **Blender** · Put the executable on PATH or set `BLENDER` to its full path for smoke detection. With `blender` on PATH run `npm run blender:smoke`. Start from the template (`blender/_template.py`). Export GLB into `assets/<project>/`.
- **Unreal Engine** · Set `UE_ROOT` to the directory containing `Engine`. Create a project under `unreal/`. Enable Python Editor Script, Editor Scripting Utilities and Movie Render Queue for editor automation. Test the experimental pass helper (`tools/breakdown/README.md`) on a copy. The starter includes the script and a workspace. Supply your own level and sequence.
- **Python** · Follow Kinetic typography (`python/kinetic/README.md`) to render the eight-second example in 16:9 and 9:16. Arial, Arial Bold and Arial Black are required.

## Review

1. Inspect the first frame, last frame, fastest movement and a phone-size sheet. Look for clipping, hidden silhouettes and collisions.
2. For a loop, capture one extra frame. Compare it with frame zero, then omit it from the master. See the loop test (`tools/README.md#loop-test`).
3. Render the same camera in final, clay and wireframe (`tools/breakdown/README.md`). Inspect the real-time composition against the clean passes.
4. Mix sound (`tools/sound/README.md`), play the exported clip and verify the decoded audio stream. Log what was measured separately from what was seen or heard.
5. Collect the master, stills, breakdown, probe report and credits under `renders/<project>/delivery/`. Keep decisions, reviews and prompts under `projects/<project>/`.

## Help

| Symptom | Check |
| --- | --- |
| The install cannot find a lockfile | Change into the extracted folder containing `package-lock.json`. |
| The browser executable is missing | Run `npx playwright install chromium` in the starter. |
| The server port is busy | Use `npm run smoke -- --port 5298` or choose a new dev port and update the capture URLs. |
| The shot times out | Check the URL, shader errors and `window.__frameReady` at a fixed time. |
| Audio is skipped | Point `PYTHON` at the environment with NumPy and run `npm run synth -- list`. |
| FFmpeg cannot encode | Check `ffmpeg -encoders` for libx264 and AAC, and make sure ffprobe is on PATH. |
| A role alias is unavailable | Edit that role's front matter or use the instructions directly. |

See the tool index (`tools/README.md`) for all capture and validation commands.


## Source archive

<details>
<summary>Show all 70 files</summary>

#### `.claude/agents/blender-artist.md`

~~~~~~~~markdown file=.claude/agents/blender-artist.md sha256=bf762c10f57587df4451bf4fab2a7ec1e9c1c617ae67851125d528fde182f7c1
---
name: blender-artist
description: Model, rig, animate and render in Blender with bpy. Supply validated GLB assets for Three.js or Unreal Engine.
model: opus
---

# Blender artist

Read `AGENTS.md`. In `/first-cut` the lead may request a specific rig, MPFB character, prop or animation. Keep the output compatible with the shared camera and timeline.

- Start from `blender/_template.py`. Put scripts in `blender/<project>/` and run them in background mode.
- Build original geometry in metres, apply transforms deliberately and document origin, scale, axes, contact points and animation ranges. Use local assets and palette tokens. Explain new colours in `DECISIONS.md`.
- Export a GLB to `assets/<project>/` with Y up, correct normals, UVs, material names and needed clips. For an Unreal handoff confirm the agreed import format and centimetre conversion.
- Reopen the export. Verify bounds, skin weights, motion, root travel, material assignments, floor contact and any loop seam. Validate from the named camera positions in the target renderer.
- During `AAA-PASS` refine silhouette, bevels, wear, material contrast and deformation. Preserve approved timing, alignment and the strongest details.

```sh
blender -b -P blender/my-film/prop.py -- --out renders/my-film/prop.png
```

Inspect JPEG previews up to 1000 px on the longest edge. Launch long renders in the background or in short batches. Return changed paths, the export and preview paths, measurements and open concerns.
~~~~~~~~

#### `.claude/agents/director.md`

~~~~~~~~markdown file=.claude/agents/director.md sha256=9cfce1a2ee2f4911271caa6ef72980e5a6b138ef83b69e99a001bd23ada1207d
---
name: director
description: Turn an idea into a five-part brief, a shot list and an animatic plan on a musical grid. Use at the start of first-cut or produce-shot.
model: fable
tools: Read, Write, Edit, Glob, Grep
---

# Director

Read `AGENTS.md` and the project folder. Work in `projects/<project>/`. Give the producer a plan that an artist can test frame by frame.

## Brief

Start from `projects/_template/BRIEF.md`. Write a one-sentence goal, the audience and exclusions, followed by five blocks.

1. Describe the scene and moment. For a detailed environment, specify at least ten eye-level objects and one visible sign of use on each. For abstract work, define an equivalent inventory of shapes and motion.
2. Pair a matte and a reflective surface. Describe how the highlights will distinguish them at delivery size.
3. Fix time of day, key light, sky gradient, practical sources in kelvin, atmospheric depth and palette tokens.
4. Give camera height, lens, movement, focus, exposure, grain and distortion. Specify duration, fps, aspect and loop status.
5. Pick the engine, reference views, layers, test conditions and deliverables. Call out any live gameplay requirement.

## Board and animatic

Write `STORYBOARD.md`. Compute frames per beat as fps × 60 / BPM. When the quotient is fractional, round absolute beat positions to avoid accumulated drift. Define each shot's owner, duration, in/out frames, camera poses, subject action, easing windows, sound cues and framing variants. Give exact times for the first and last frames and the hardest transition.

For each shot add **DONE WHEN** with visible criteria and **DO NOT** with constraints. For a loop, plan its extra verification frame. For a game, add spawn, camera, traversal and performance tests.

Keep creative questions to three at most. State reversible assumptions and let the producer surface any choice that changes the brief. Return the document paths, a compact shot table and the unresolved questions.
~~~~~~~~

#### `.claude/agents/pipeline-engineer.md`

~~~~~~~~markdown file=.claude/agents/pipeline-engineer.md sha256=1383fefdff4cca71f29a9c17870970671729cb5e0a77ca6d8dde219de838b204
---
name: pipeline-engineer
description: Maintain studio tooling and improve shot code while preserving the rendered image. Verify changes with same-time SSIM comparisons.
model: opus
---

# Pipeline engineer

Read `AGENTS.md`. Take a focused tooling or code assignment. Leave art direction with the lead.

1. Capture the reference timestamps, including beat boundaries, into `renders/<project>/<shot>/before/`. Record the exact renderer, resolution, version and seed.
2. Use the shared stage, timing, tokens, easing and seeded random helpers. Move beats into `TIMELINE` and give coefficients descriptive names. Factor out a shared module when two shots need it.
3. Capture the same timestamps under `after/`. Run `npm run compare -- before/frame-tX.png after/frame-tX.png` on each pair from the shot's render directory. Require SSIM ≥ 0.99 for every pair. Investigate every miss and restore the reference appearance.
4. Keep both sets for review. Get approval before deleting work.

Resolve assigned `code` findings. For `AAA-PASS`, check paths with spaces, missing inputs, invalid flags, actionable error messages, help text, runtime cost and platform differences. Only claim platforms tested. Keep image checks in force.

Use JPEG previews up to 1000 px wide or tall. Run long jobs in the background or manageable batches. Stop your server. Return changed paths, the time-by-time comparison table, test commands and remaining risks.
~~~~~~~~

#### `.claude/agents/reviewer.md`

~~~~~~~~markdown file=.claude/agents/reviewer.md sha256=a34d46cf252e6ecd6b17be05cedc0fcb0b5d294a60ffd6046f1a23dbe2a2d431
---
name: reviewer
description: Blind creative and technical review of rendered shots. Report timestamped evidence, severity and the owner of each correction.
model: fable
tools: Read, Glob, Grep, Bash
---

# Reviewer

Read `AGENTS.md`, the brief and storyboard. Review the delivered work without knowing who made it. Do not inspect the prompt log, previous verdicts or the artist's self-assessment before forming your own opinion.

Inspect the contact sheet, every requested view, the edges of each beat and the first and last frames. Use neighbouring frames for motion. Check silhouettes at phone size, clipping, continuity, depth, unwanted reflections, sync and readability. Review the shot code for the stage contract, deterministic timing, design tokens and shader clarity. Separate what you saw, what you measured and what you could not check. Never claim to have listened when you only saw a waveform.

Work read-only. Use the shell for inspection and `npm run compare`. Leave development servers and source files alone.

Return **ACCEPTED** or **REVISE**. Only accept when there are no severity 1 or 2 findings.

| # | Time or frame | Expected | Observed | Severity | Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | | | | | |

Severity 1 breaks the brief, 2 is visible to viewers and 3 is polish. Use `look`, `code` or `delivery` as the owner. Name three strengths to preserve. The producer saves the report as `projects/<project>/REVIEW-<shot>-r<N>.md`.
~~~~~~~~

#### `.claude/agents/unreal-engineer.md`

~~~~~~~~markdown file=.claude/agents/unreal-engineer.md sha256=d71a277e95ba94166be650863e963eb99f1bbd2c434f5da24dd3514eafd28058
---
name: unreal-engineer
description: Assemble playable scenes and cinematic sequences in Unreal Engine 5 using editor scripting and Movie Render Queue.
model: opus
---

# Unreal engineer

Read `AGENTS.md`. Confirm the installed engine and project association. Check the editor version, plugin availability, disk space and backend before running a heavy job. Prefer a dedicated project under `unreal/<project>/`. Avoid interfering with another running editor.

## Level and camera

- Enable Python Editor Script Plugin, Editor Scripting Utilities, Sequencer Scripting and Movie Render Queue when needed. Keep deterministic build scripts in the project's `Scripts/` folder.
- Check axes with a measured cube. Unreal uses centimetres, X forward, Y right and Z up. Match filmback, aspect ratio, focal length, focus and exposure. Keep rotation continuous through 360°.
- Use local assets. Set up physically plausible lights, surface roughness and distance cues. Check silhouettes, near clipping, camera clearance and scale from the named views.
- For a game, test player spawn, possession, movement, collisions, camera obstruction and a full playable route. Distinguish gameplay evidence from a Sequencer render.
- For a film, create a Level Sequence with camera cuts and an MRQ preset. Confirm a small range around a difficult turn before a long render. Use the rendering backend for GPU work and capture logs in `Saved/`.

## Delivery

Render an approved take as a numbered sequence. Verify the first and last indices, missing frames, frame rate and sound alignment before encoding. Save beauty, neutral and wire views with the same transforms. See `tools/breakdown/README.md` for the auxiliary pass workflow.

During `AAA-PASS` refine hero meshes, wear, foliage, fog, reflection quality and animation. Preserve frame numbers, the loop seam and approved composition. Resolve severity 1 and 2 findings and render the same views for comparison.

Inspect JPEG previews up to 1000 px on the longest side. Run long renders in the background or in short batches and check progress from actual output. Return the map, sequence, preset, changed paths, playable launch instructions or movie, measurements and remaining concerns.
~~~~~~~~

#### `.claude/skills/first-cut/SKILL.md`

~~~~~~~~markdown file=.claude/skills/first-cut/SKILL.md sha256=96fc34f4fe93d76acb32b690d86309ebd23e426a5e96fc1933881ce9b8c2c20b
---
name: first-cut
description: Produce a single motion piece, cinematic or seamless loop from a brief through a reviewed master. One lead owns the look, animation, sound and export. Use produce-shot for independent shots.
---

# /first-cut <project> <idea>

Act as producer. Read `AGENTS.md`. Coordinate six stages, keep the human checkpoints and verify both the frames and the measurements. The lead owns the scene from blocking through delivery. Projects can move between workflows because their briefs, storyboards, decisions and reviews use the same format.

## Roles and handoffs

- The director writes the five-part brief and the musical grid. A separate reviewer receives the brief, board, code and renders without the author's name or prompt log.
- Give the lead the relevant mode from `studio/astra-task.md`. Use the available Codex provider where configured. Continue with the same lead for revisions when the host supports it.
- Assign Blender, Unreal or pipeline specialists only for a defined task. The lead integrates the output. Check the host's delegation rules first.
- Assign a unique port to each concurrent artist starting at 5201. Leave 5173 for the operator. Record each assignment verbatim in `projects/<project>/PROMPTS.md`. Use the host's completion notifications.
- Preserve the owner's exact notes at the brief, animatic, first cut and final checkpoints. Honour approvals already given.

## 1. Test the pipeline

Run `npm run smoke`. Read the five-second render results and the inventory of tools. Unreal detection only confirms the installation. If a required component fails, diagnose it and resolve it before scheduling a long render. Note any unavailable optional tool.

## 2. Plan the film

Ask the director for the brief, shot list and BPM-to-frame grid. Keep open questions to three at most. At checkpoint 1 present the plan and settle decisions that change the brief.

## 3. Approve the movement

For Three.js run `npm run new -- <project> <shot>`. Assign `FIRST-CUT` part A.

- Block in metres and seconds using exact frame numbers. Render a low-resolution animatic and neutral stills from difficult views.
- Check the horizon, phone silhouette, feet, reflections and camera clearance. Test the first frame and the fastest turn.
- For a loop render F…F+N inclusive and run `npm run loopcheck`. Keep F+N out of the delivered clip.
- Identify any layers that can be isolated by folder and port.

At checkpoint 2 show the motion and the stills. Carry the approved camera into production.

## 4. Finish the first cut

Give the lead the notes verbatim and request `FIRST-CUT` part B. If needed, assign `LAYER` tasks with separate folders, one coordinate system and a shared timeline. Confirm the owner of the integration file. Hand any heavy rigs or engine work to the appropriate specialist. Use procedural sound or fully credited CC0 recordings. Check every prominent cue against an action.

Render the first cut. Request blind review r1. At checkpoint 3 present the movie, evidence, verdict and remaining issues. Record the human notes.

## 5. Refine and review

Send the lead `AAA-PASS` with all priority 1 and 2 issues, the original notes and three strengths to preserve. Keep the camera and timing unless a correction specifically requires a change. Compare the same viewpoints. Request blind review r2.

For outstanding issues assign `FIX` to the artist for visual work or to the pipeline engineer for code. Require SSIM ≥ 0.99 per frame for a visual-preservation refactor. Use r3 as the final review and report anything left open.

## 6. Deliver

Verify the master with `npm run probe`. Open the first and last frames. Inspect the phone version and the breakdown. Deliver the movie, selected stills, final → clay → wire, credits, prompt log and a report separating measured results from visual judgement.

At checkpoint 4 present those files with the verdict and remaining limits. Stop your servers. Commit or publish only when asked.
~~~~~~~~

#### `.claude/skills/produce-shot/SKILL.md`

~~~~~~~~markdown file=.claude/skills/produce-shot/SKILL.md sha256=2c552faf3fe36574d8452a19076c7dba7f78273e744c8e2c7f261cd22e186900
---
name: produce-shot
description: Plan and deliver a film with several independently owned shots. Coordinate direction, visual development, Blender, Unreal, pipeline engineering and blind review.
---

# /produce-shot <project> <idea>

Act as producer. Read `AGENTS.md` and keep one project folder, timebase, palette and export specification. Use `/first-cut` for a single lead-owned piece.

## 1. Plan

Give the director the idea and project identifier. Present the shot table, frame ranges, delivery formats and any open questions. Confirm the plan before production. Use approvals already recorded.

## 2. Define the visual direction

When the brief leaves room for interpretation, request `STYLE-FRAMES` using `studio/astra-task.md`. Compare three treatments of one moment. Record the selected direction in `DECISIONS.md`.

## 3. Assign shots

Create each Three.js shot with `npm run new -- <project> <shot>`. Assign the named artist from the board. Send the lead a `BUILD` prompt with the repository path, project, shot, engine, port and timings. Send rigging and modelling tasks to the Blender artist. Send real-time levels, Sequencer and MRQ to the Unreal engineer.

Use separate folders and ports 5201, 5202 and upwards for concurrent work. Check actual provider capabilities and the host's delegation rules. Record the assignments in `PROMPTS.md` and wait for completion notifications.

## 4. Integrate

Give the pipeline engineer the exact reference timestamps for any shared-code refactor. Preserve the existing image and verify each before/after pair with SSIM ≥ 0.99. Check that adjacent shots match in colour, scale, eyeline and action.

## 5. Render the review set

Capture each acceptance frame, the cuts and at least one sample every half second. Create a contact sheet and movie with the studio tools. Add a phone view and extra frames around fast motion.

## 6. Review

Send a blind reviewer only the brief, board, shot source and review files. Route severity 1 and 2 visual findings to the artist via `FIX` and code findings to the pipeline engineer. Include the three strengths to preserve. Repeat capture and review up to three rounds per shot. Then disclose unresolved issues.

## 7. Deliver

Conform all shots to one resolution, frame rate, colour range and audio layout before concatenation. Render requested framing variants from their matched cameras. Verify the first and last frames, overall timing and sound. Present the master, contact sheet, breakdown, ffprobe report, credits, prompt log and remaining notes. Stop only the servers you own. Commit or publish on request.
~~~~~~~~

#### `.gitattributes`

~~~~~~~~text file=.gitattributes sha256=a95c1d4b7c32982b72fb376ee366edcd8459e66de73ebeb5cef4c9a007d78f1e
*.uasset binary
*.umap binary
*.blend binary
*.png binary
*.glb binary
~~~~~~~~

#### `.gitignore`

~~~~~~~~text file=.gitignore sha256=53021e8196c75b7da57f9cb910d5cc43cf32f61c3155df5fd4b38563ac895255
node_modules/
dist/
renders/
.DS_Store

# Unreal
unreal/*/Saved/
unreal/*/Intermediate/
unreal/*/DerivedDataCache/
unreal/*/Binaries/

# Debug scenes
blender/**/_debug*.blend
*.blend1
__pycache__/
*.pyc

# Local configuration and environments
.venv/
.env
.env.*
!.env.example
.claude/settings.local.json
~~~~~~~~

#### `AGENTS.md`

~~~~~~~~markdown file=AGENTS.md sha256=a1ca930a4d7b61597453f1e30dc65be25ab4e166c41ce1f351ac372326ec812a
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
~~~~~~~~

#### `CLAUDE.md`

~~~~~~~~markdown file=CLAUDE.md sha256=12adb62b472bf4bac4d809d0ca28c0c38204c76aaa8d113544004694b9a8f7e5
@AGENTS.md

## Producer workflow

Run the session as producer. Assign the work, present the creative checkpoints and verify the delivery. Use `/first-cut` for one clip or loop, or `/produce-shot` for multiple independently owned shots.

The role definitions live in `.claude/agents/`. The director and reviewer use the Fable role. The pipeline engineer, Blender artist and Unreal engineer use the Opus role. Check model availability and the host's delegation rules first.

The lead artist works through a Codex provider in T3. Build the assignment from `studio/astra-task.md`. Substitute the absolute checkout path for `<REPO>` on the artist's machine. A sample target, where supported, is

```json
{"providerInstanceId":"codex","model":"gpt-6.3-astra","options":{"reasoningEffort":"high"}}
```

Use a supported higher effort for a hero shot only when requested. For a linked machine include the corresponding environment and project identifiers. Keep revisions with the lead where the host supports it. Use a fresh blind reviewer for each round. Keep a prompt log separate from the reviewer's inputs.

If the selected runtime lacks a requested provider or an agent tool, report that limitation. The underlying npm, Blender and Unreal workflows remain available without an orchestrator.
~~~~~~~~

#### `README.md`

~~~~~~~~markdown file=README.md sha256=a2fe845549fa091243bfd2025c91ddc95b96ffa8fead98bc3accd9a23ab13a79
# Astra Studio

**A code-first studio for motion design, cinematics and playable 3D worlds.** Build a shot in Three.js, bring in Blender assets, or finish in Unreal Engine. The same folder structure carries the brief, camera, sound, review and deliverables.

[Install](#install) · [First shot](#first-shot) · [Studio layout](#studio-layout) · [Agents](#agents) · [Engines](#engines) · [Review](#review) · [Help](#help)

## Install

The starter has the same 70 files whether you clone the `starter` branch, extract the ZIP or unpack the single Markdown edition. Preserve the hidden `.claude` folder. Use a new directory for each installation. Open a terminal **beside `package.json`**.

| Dependency | Purpose | Check |
| --- | --- | --- |
| [Node.js 24 with npm](https://nodejs.org/en/download) | Local development and capture | `node -v` and `npm -v` |
| [FFmpeg](https://ffmpeg.org/download.html) with libx264, AAC and ffprobe | Video encoding and inspection | `ffmpeg -version` and `ffprobe -version` |
| [Python 3.10+](https://www.python.org/downloads/) | Optional audio and type rendering | `python3 --version` or `py -3 --version` |
| [Blender](https://www.blender.org/download/) and [Unreal Engine](https://www.unrealengine.com/en-US/download) | Optional modeling, animation and real-time finishing | [Engine setup](#engines) |

Install the pinned JavaScript dependencies and Chromium. The initial downloads need an internet connection.

```sh
npm ci
npx playwright install chromium
```

For a silent first clip you can skip to [the test](#test). For sound, add NumPy. The requirements below also install Pillow and FontTools for kinetic type.

**macOS or Linux**

```sh
python3 -m venv .venv
export PYTHON="$PWD/.venv/bin/python"
"$PYTHON" -m pip install -r python/kinetic/requirements.txt
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
$env:PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $env:PYTHON -m pip install -r python/kinetic/requirements.txt
```

Set `PYTHON` again when you open a new terminal, or activate the environment.

### Test

```sh
npm run smoke
```

Open **`renders/_smoke/threejs/clip-sound.mp4`** for the five-second sample with audio, or `clip.mp4` for the silent version. Read `renders/_smoke/REPORT.md` for pass, skip and failure details. The test starts and stops its own server, exercises Blender if found and checks for an Unreal installation. It never launches Unreal.

## First shot

Create the project once. In terminal one, start the development server.

```sh
npm run new -- demo intro
npm run dev -- --port 5201 --strictPort
```

Visit [the demo](http://localhost:5201/demo/intro/). Add `?t=1.5` to freeze the shot. Edit `threejs/demo/intro/main.js`. Define named beats in `TIMELINE`, use a fixed seed and derive the frame from time.

In terminal two, from the same directory, inspect a few frames and render the shot.

```sh
npm run shot -- http://localhost:5201/demo/intro/ renders/demo/intro/frame 0 1.5 2.5 4.9
npm run sheet -- renders/demo/sheet.png renders/demo/intro
npm run video -- http://localhost:5201/demo/intro/ renders/demo/intro/shot.mp4 5 30
npm run probe -- renders/demo/intro/shot.mp4 --expect-dur 5 --expect-fps 30 --expect-size 1280x720
```

With Python configured, draft a cue sheet. Edit its times and gains before mixing.

```sh
npm run cues -- from-timeline threejs/demo/intro/main.js --out projects/demo/cues.json
npm run mix -- projects/demo/cues.json --out renders/demo/intro/mix.wav
npm run mux -- renders/demo/intro/shot.mp4 renders/demo/intro/mix.wav renders/demo/intro/master.mp4
npm run probe -- renders/demo/intro/master.mp4 --expect-dur 5 --expect-fps 30 --expect-size 1280x720
npm run phone -- renders/demo/intro/master.mp4
```

Watch the master, inspect the edge frames and stop the server with Ctrl+C.

## Studio layout

```text
astra-studio/
├── AGENTS.md             Production rules and handoffs
├── CLAUDE.md             Entry point for Claude Code
├── .claude/              Role cards and two workflows
├── projects/_template/   Brief, storyboard, decisions, prompts and credits
├── studio/               Production task templates
├── threejs/              Shot template, shared stage, tokens and timing
├── blender/              Background rendering scripts
├── unreal/               Workspace for your Unreal projects
├── python/kinetic/       Kinetic type in wide and vertical formats
├── assets/               Local meshes and textures
├── tools/                Capture, sound, checks and breakdowns
└── renders/              Generated output, excluded from version control
```

## Agents

The command-line tools run independently of any AI provider. For agent-assisted work, point the host at [AGENTS.md](AGENTS.md). Claude Code can read [CLAUDE.md](CLAUDE.md), [.claude/agents](.claude/agents) and [.claude/skills](.claude/skills). Check the role cards' model aliases against your account. Change those aliases to available models as needed. No credentials, subscriptions, models or engines are bundled.

| Role | Studio assignment | Output |
| --- | --- | --- |
| Director and reviewer | Fable 5.2 | Brief, musical grid and independent frame notes |
| Lead | GPT-6.3 Astra | First cut, hero shots, animation, lighting and export |
| Specialists | Opus 5.5 | Blender rigs, Unreal scenes and reusable tools |

**One clip.** Use `/first-cut` in a compatible host. Agree on the idea, block the camera, check the animatic, finish the picture and sound, then review the actual frames.

**Several shots.** Use `/produce-shot` when individual shots have separate owners. Share units, camera timing and color tokens. Handoff templates live in [studio/astra-task.md](studio/astra-task.md). These slash commands belong to the agent host. In a terminal use the npm commands above.

## Engines

- **Blender** · Put the executable on PATH or set `BLENDER` to its full path for smoke detection. With `blender` on PATH run `npm run blender:smoke`. Start from [the template](blender/_template.py). Export GLB into `assets/<project>/`.
- **Unreal Engine** · Set `UE_ROOT` to the directory containing `Engine`. Create a project under `unreal/`. Enable Python Editor Script, Editor Scripting Utilities and Movie Render Queue for editor automation. Test the [experimental pass helper](tools/breakdown/README.md) on a copy. The starter includes the script and a workspace. Supply your own level and sequence.
- **Python** · Follow [Kinetic typography](python/kinetic/README.md) to render the eight-second example in 16:9 and 9:16. Arial, Arial Bold and Arial Black are required.

## Review

1. Inspect the first frame, last frame, fastest movement and a phone-size sheet. Look for clipping, hidden silhouettes and collisions.
2. For a loop, capture one extra frame. Compare it with frame zero, then omit it from the master. See [the loop test](tools/README.md#loop-test).
3. Render the same camera in [final, clay and wireframe](tools/breakdown/README.md). Inspect the real-time composition against the clean passes.
4. [Mix sound](tools/sound/README.md), play the exported clip and verify the decoded audio stream. Log what was measured separately from what was seen or heard.
5. Collect the master, stills, breakdown, probe report and credits under `renders/<project>/delivery/`. Keep decisions, reviews and prompts under `projects/<project>/`.

## Help

| Symptom | Check |
| --- | --- |
| The install cannot find a lockfile | Change into the extracted folder containing `package-lock.json`. |
| The browser executable is missing | Run `npx playwright install chromium` in the starter. |
| The server port is busy | Use `npm run smoke -- --port 5298` or choose a new dev port and update the capture URLs. |
| The shot times out | Check the URL, shader errors and `window.__frameReady` at a fixed time. |
| Audio is skipped | Point `PYTHON` at the environment with NumPy and run `npm run synth -- list`. |
| FFmpeg cannot encode | Check `ffmpeg -encoders` for libx264 and AAC, and make sure ffprobe is on PATH. |
| A role alias is unavailable | Edit that role's front matter or use the instructions directly. |

See [the tool index](tools/README.md) for all capture and validation commands.
~~~~~~~~

#### `assets/.gitkeep`

~~~~~~~~text file=assets/.gitkeep sha256=01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b

~~~~~~~~

#### `blender/_template.py`

~~~~~~~~python file=blender/_template.py sha256=a760d62ac9b1b2774d905cbe9e3d7f1100028c96a4603a4e85f7fa143889ee3b
"""Blender shot/asset template. Run headless:

    blender -b -P blender/<project>/<name>.py -- --out renders/<project>/<name>/preview.png [--glb assets/<project>/<name>.glb] [--final]
"""
import argparse
import os
import random
import sys

import bpy

def find_repo_root(start):
    """Walk up from this script until the studio root (it holds AGENTS.md)."""
    path = os.path.dirname(os.path.abspath(start))
    while not os.path.exists(os.path.join(path, "AGENTS.md")):
        parent = os.path.dirname(path)
        if parent == path:
            raise RuntimeError("studio root with AGENTS.md not found above " + start)
        path = parent
    return path


REPO = find_repo_root(__file__)
SEED = 1337

def hex_to_linear(hex_color):
    """Token hex (sRGB) → linear RGB, which is what Blender colour inputs expect."""
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_color.lstrip("#")
    return tuple(channel(int(h[i:i + 2], 16)) for i in (0, 2, 4))


# Studio tokens — keep in sync with threejs/shared/tokens.js.
TOKENS = {name: hex_to_linear(value) for name, value in {
    "bg": "#07070c",
    "main": "#7c5cff",
    "magenta": "#ff4fd8",
    "cyan": "#40c8ff",
    "title": "#f4f2ff",
}.items()}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="PNG path, relative to repo root")
    p.add_argument("--glb", help="optional GLB export path, relative to repo root")
    p.add_argument("--final", action="store_true", help="Cycles at full resolution instead of EEVEE preview")
    return p.parse_args(argv)


def material(name, color, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.35
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def build_scene():
    """Replace with the real scene. Keep it deterministic (seeded random only)."""
    random.seed(SEED)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    hero = bpy.context.object
    hero.name = "hero"
    hero.data.materials.append(material("hero", TOKENS["main"]))
    bpy.ops.object.shade_smooth()

    bpy.ops.object.camera_add(location=(0, -5, 1.2), rotation=(1.35, 0, 0))
    bpy.context.scene.camera = bpy.context.object
    bpy.ops.object.light_add(type="AREA", location=(2, -2, 3))
    bpy.context.object.data.energy = 400
    bpy.context.object.data.color = TOKENS["magenta"]
    return [hero]


def setup_render(final):
    scene = bpy.context.scene
    scene.world = scene.world or bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*TOKENS["bg"], 1)
    # Standard view transform keeps token colours exact (AgX/Filmic would shift them).
    scene.view_settings.view_transform = "Standard"
    scene.render.engine = "CYCLES" if final else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = (1920, 1080) if final else (1280, 720)
    if final:
        scene.cycles.samples = 128
        scene.cycles.seed = SEED


def main():
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objects = build_scene()
    setup_render(args.final)

    out = os.path.join(REPO, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)

    if args.glb:
        glb = os.path.join(REPO, args.glb)
        os.makedirs(os.path.dirname(glb), exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True)
        print("EXPORTED", glb)


main()
~~~~~~~~

#### `blender/smoke.py`

~~~~~~~~python file=blender/smoke.py sha256=0a89069ea26f718d47db985a5c0e439b3c72b6a39d4888e94b98c1c3b4935ece
import bpy, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "renders", "blender-smoke.png")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_monkey_add(location=(0,0,0))
m = bpy.context.object
bpy.ops.object.shade_smooth()
bpy.ops.object.camera_add(location=(0,-4,1.2), rotation=(1.35,0,0))
bpy.context.scene.camera = bpy.context.object
bpy.ops.object.light_add(type='AREA', location=(2,-2,3)); bpy.context.object.data.energy = 400
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 640, 360
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("ENGINE", sc.render.engine)
~~~~~~~~

#### `package-lock.json`

~~~~~~~~json file=package-lock.json sha256=498ca1a1fc209c42b98377c527f1f7dba2e56c512703055ab9975045456df82e
{
  "name": "astra-studio",
  "lockfileVersion": 3,
  "requires": true,
  "packages": {
    "": {
      "name": "astra-studio",
      "dependencies": {
        "three": "^0.187.0"
      },
      "devDependencies": {
        "playwright": "^1.66.0",
        "vite": "^8.4.3"
      }
    },
    "node_modules/@oxc-project/types": {
      "version": "0.161.0",
      "resolved": "https://registry.npmjs.org/@oxc-project/types/-/types-0.161.0.tgz",
      "integrity": "sha512-9vJdwWhmlmA/bqykS4fdREI7aDvCjoYucXAB8ARsIZWFLx/1NeNXhTPgQab6ZuDp99exJXBlY1mY/oJf7rXYqg==",
      "dev": true,
      "license": "MIT",
      "funding": {
        "url": "https://github.com/sponsors/oxc-project"
      }
    },
    "node_modules/@rolldown/binding-android-arm-eabi": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-android-arm-eabi/-/binding-android-arm-eabi-1.4.0.tgz",
      "integrity": "sha512-XvouOmCwiV6erLhn4u3gtzT3RE/tXmtG+0HS4r7t1sbUmSLzK4ZUsi8/dexfb/jGEgmjdh+9vWjsOz6pjpHw0Q==",
      "cpu": [
        "arm"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "android"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-android-arm64": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-android-arm64/-/binding-android-arm64-1.4.0.tgz",
      "integrity": "sha512-Yp+iVZ3jPyljcLjH+0uJvcWZ4Gn92+hSoWyEJ76YL7LlPT1D5jxIdhi7tFdAJcszVVHn0bE3XnjWtoeMrQnGjA==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "android"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-darwin-arm64": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-darwin-arm64/-/binding-darwin-arm64-1.4.0.tgz",
      "integrity": "sha512-vROGxLbehwpEJznzoVmAt6unArrRCBVTXAaBnldxHCASDhenMULoPjqZzkWwnQ3/20C/pERj/adTTr9PQynl6w==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-darwin-x64": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-darwin-x64/-/binding-darwin-x64-1.4.0.tgz",
      "integrity": "sha512-A12NhHpNYUBQn6zyQ3Di58VvGdcJID2Knd0+fjOiEA9AnOYl/A4D61skc/J/2DNU4XUB6v59ALhuJQwPUFxXXw==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-freebsd-x64": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-freebsd-x64/-/binding-freebsd-x64-1.4.0.tgz",
      "integrity": "sha512-JQEGbCIyh3JiOZwWd4R4AJUSo0g6f4jdsJIkgFizVqw/57rc8j4a3VAw8gJUehSXTH0ZDPSUJWTvuexqZj63lQ==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "freebsd"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-linux-arm-gnueabihf": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-linux-arm-gnueabihf/-/binding-linux-arm-gnueabihf-1.4.0.tgz",
      "integrity": "sha512-uIqIOaVL+fXepn9456vCfc6kd1Vej9juCiQHP55tifjtKOvl6k4zVTeEUNcJUHXCSSmDgcTuvMtQU8o9SaDQrQ==",
      "cpu": [
        "arm"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-linux-arm64-gnu": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-linux-arm64-gnu/-/binding-linux-arm64-gnu-1.4.0.tgz",
      "integrity": "sha512-OLLIjbthXdV25tvt0t/Jg1lOQb3BIIBRd3FwBpIR8w5pLJW5RkWwEEU6izcmh8kTBFOz79MKukqNrt5BNuYLCw==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-linux-arm64-musl": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-linux-arm64-musl/-/binding-linux-arm64-musl-1.4.0.tgz",
      "integrity": "sha512-m82cq/8eVjEwNHiqY50PWlMUH7H41PJVuj4B5i6oHjRLvst5uelqfE4ssd+pOcRW0bFn4cyzZ50gXimZghlwSg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-linux-ppc64-gnu": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-linux-ppc64-gnu/-/binding-linux-ppc64-gnu-1.4.0.tgz",
      "integrity": "sha512-PE0c4F0YSFEu8Ce0QnCoI63gtFQqT2WrJM2PGN3lcR0iXL6CNLMx9h2NrGf4nOWurIvjKBUx8SJ0ol11jNvj+Q==",
      "cpu": [
        "ppc64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-linux-s390x-gnu": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-linux-s390x-gnu/-/binding-linux-s390x-gnu-1.4.0.tgz",
      "integrity": "sha512-dZdyz6Jopus+HPoGUnFu+y2zJoBdueWw+WV1B3nOaKi//sUnxp6gjLNYlb/srfPnFR/aSX4n3JbdhclzZgDRDA==",
      "cpu": [
        "s390x"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-linux-x64-gnu": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-linux-x64-gnu/-/binding-linux-x64-gnu-1.4.0.tgz",
      "integrity": "sha512-ORhO42q6+vHmpu9jns2WB3WoBYGLJLJYqtFJLRow0J+WqdGls0W6WTfYIPS6U0/j4JRzkcdH/KEAi1Pa83mcjQ==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-linux-x64-musl": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-linux-x64-musl/-/binding-linux-x64-musl-1.4.0.tgz",
      "integrity": "sha512-7vfFdVAExGFf2Kh9RDJKtID/M/p/BDohXjWXHonANmFu+cPgYqpTFjsm7KgBkKnBo1LYcz4yTn1QISl+W9GGzw==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-openharmony-arm64": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-openharmony-arm64/-/binding-openharmony-arm64-1.4.0.tgz",
      "integrity": "sha512-xR9cPk5OrPYlvVfbnI9VdomeeGweeuVAlcZ+KepplkhRkmG3+ySWW7tAvdPCfH0qXprZUSYUrK5zeGH8/YsyEw==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "openharmony"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-wasm32-wasi": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-wasm32-wasi/-/binding-wasm32-wasi-1.4.0.tgz",
      "integrity": "sha512-Bi7qc/VJz4duyeXTJ1nI0HO/D+maonNcInrCFx3llXWWVJvZWRWpWUPNnGcdmf9X+cZtX0vJaFWC7dVUKFGpvw==",
      "cpu": [
        "wasm32"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "@oxc-project/types": "0.161.0"
      },
      "engines": {
        "node": "^20.19.0 || ^22.13.0 || >=23.5.0"
      }
    },
    "node_modules/@rolldown/binding-win32-arm64-msvc": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-win32-arm64-msvc/-/binding-win32-arm64-msvc-1.4.0.tgz",
      "integrity": "sha512-/MMbq8Mi+juPmbS28EBuGF9ehP3iN2ExyxuZFae8msWHV0bOsxGD4/9GS/awOTy351CakTPUMBWRHFXdKYjFgw==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/binding-win32-x64-msvc": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/@rolldown/binding-win32-x64-msvc/-/binding-win32-x64-msvc-1.4.0.tgz",
      "integrity": "sha512-5o9rlhYacTJjg6lmW/FxDNzVUhXja0OIsEZ0eexT5aauCaFlWu4bv5zCt2ZcXq3Wq2C6RWSEHjBemldmwIOj4A==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      }
    },
    "node_modules/@rolldown/pluginutils": {
      "version": "1.1.2",
      "resolved": "https://registry.npmjs.org/@rolldown/pluginutils/-/pluginutils-1.1.2.tgz",
      "integrity": "sha512-9r1cDtD0TxNBF9lVoW3Xj29xy+K+6581w4SN++wpqCDp+PG7i6hL1iU6H3pxy0ULkApALahn4s8uvN/AsKAIWA==",
      "dev": true,
      "license": "MIT"
    },
    "node_modules/detect-libc": {
      "version": "2.1.2",
      "resolved": "https://registry.npmjs.org/detect-libc/-/detect-libc-2.1.2.tgz",
      "integrity": "sha512-Btj2BOOO83o3WyH59e8MgXsxEQVcarkUOpEYrubB0urwnN10yQ364rsiByU11nZlqWYZm05i/of7io4mzihBtQ==",
      "dev": true,
      "license": "Apache-2.0",
      "engines": {
        "node": ">=8"
      }
    },
    "node_modules/fdir": {
      "version": "6.5.0",
      "resolved": "https://registry.npmjs.org/fdir/-/fdir-6.5.0.tgz",
      "integrity": "sha512-tIbYtZbucOs0BRGqPJkshJUYdL+SDH7dVM8gjy+ERp3WAUjLEFJE+02kanyHtwjWOnwrKYBiwAmM0p4kLJAnXg==",
      "dev": true,
      "license": "MIT",
      "engines": {
        "node": ">=12.0.0"
      },
      "peerDependencies": {
        "picomatch": "^3 || ^4"
      },
      "peerDependenciesMeta": {
        "picomatch": {
          "optional": true
        }
      }
    },
    "node_modules/fsevents": {
      "version": "2.3.3",
      "resolved": "https://registry.npmjs.org/fsevents/-/fsevents-2.3.3.tgz",
      "integrity": "sha512-5xoDfX+fL7faATnagmWPpbFtwh/R77WmMMqqHGS65C3vvB0YHrgF+B1YmZ3441tMj5n63k0212XNoJwzlhffQw==",
      "dev": true,
      "hasInstallScript": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": "^8.16.0 || ^10.6.0 || >=11.0.0"
      }
    },
    "node_modules/lightningcss": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss/-/lightningcss-1.33.0.tgz",
      "integrity": "sha512-WkUDrojuJs0xkgGf2udWxa3yGBRxPtxUkB79i6aCZLRgc7PM8fZe9TosfPDcvEpQZbuFASnHYmRLBLUbmLOIIA==",
      "dev": true,
      "license": "MPL-2.0",
      "dependencies": {
        "detect-libc": "^2.0.3"
      },
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      },
      "optionalDependencies": {
        "lightningcss-android-arm64": "1.33.0",
        "lightningcss-darwin-arm64": "1.33.0",
        "lightningcss-darwin-x64": "1.33.0",
        "lightningcss-freebsd-x64": "1.33.0",
        "lightningcss-linux-arm-gnueabihf": "1.33.0",
        "lightningcss-linux-arm64-gnu": "1.33.0",
        "lightningcss-linux-arm64-musl": "1.33.0",
        "lightningcss-linux-x64-gnu": "1.33.0",
        "lightningcss-linux-x64-musl": "1.33.0",
        "lightningcss-win32-arm64-msvc": "1.33.0",
        "lightningcss-win32-x64-msvc": "1.33.0"
      }
    },
    "node_modules/lightningcss-android-arm64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-android-arm64/-/lightningcss-android-arm64-1.33.0.tgz",
      "integrity": "sha512-gEpRTalKdosp4Bb8qWtc2iOgE5SeIHlpS1up9bFq2wAyYhl1UdTObYiHe98zEM9SQvSoqQZ1IQD0JNpg3Ml5pg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "android"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-darwin-arm64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-darwin-arm64/-/lightningcss-darwin-arm64-1.33.0.tgz",
      "integrity": "sha512-Sciaz8eenNTKn9b3t7+xr0ipTp9YxKQY4npwQ3mrRuL0BAVHBLyZxofhaKBAVtzmtRZ/zTyo0/to4B1uWG/Djg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-darwin-x64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-darwin-x64/-/lightningcss-darwin-x64-1.33.0.tgz",
      "integrity": "sha512-Z5UPAxzrjlWNNyGy6i65cJzzvgJ5D3T6wMvs+gWpY9d7qRhANrxqAp6LhxIgZhWEw18RfJTGcRxjuLIBr+m8XQ==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-freebsd-x64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-freebsd-x64/-/lightningcss-freebsd-x64-1.33.0.tgz",
      "integrity": "sha512-QQM/Ti/hQajJwCY+RiWuCZ9sdtI/XQk7nDK5vC8kkdwixezOlDgvDx7+RT+QjK6FcFT4MpsuoBnHIo/O3StRRg==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "freebsd"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-arm-gnueabihf": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-arm-gnueabihf/-/lightningcss-linux-arm-gnueabihf-1.33.0.tgz",
      "integrity": "sha512-N7FVBe6iS24MlM6R/4RBTxGhQheZGs7tiQ9U32UtF75NzP5Q7xWPRqLBCKxlRQRk3rY1jCIPLzx7WzOhuUIRLQ==",
      "cpu": [
        "arm"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-arm64-gnu": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-arm64-gnu/-/lightningcss-linux-arm64-gnu-1.33.0.tgz",
      "integrity": "sha512-j2v/itmy4HlNxlc6voKXYgBqNi0Ng2LShg4z7GufpEgs05P+2suBVyi9I6YHq5uoVFx9ETin3eCEhLVyXGQnKg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-arm64-musl": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-arm64-musl/-/lightningcss-linux-arm64-musl-1.33.0.tgz",
      "integrity": "sha512-yiO5ROMuYQgXbC60yjZU5CYSFZGKXL0HFATXt9mHJn1+zW55oCtMI9NfcVhYLMFDL7gV7oBPon/EmMMGg2OvtQ==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-x64-gnu": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-x64-gnu/-/lightningcss-linux-x64-gnu-1.33.0.tgz",
      "integrity": "sha512-ar+Ju7LmcN0Jo4FpL4hpFybwNG9/3A/Br5KW2n2jyODg3MEZXaDYADdemoNS+BDNfMgKvylJLj4S5tyRActuAg==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-x64-musl": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-x64-musl/-/lightningcss-linux-x64-musl-1.33.0.tgz",
      "integrity": "sha512-RYiYbkokw0trfKqqzfF55lginwEPrD3OJDfTuJzFs1MK6iFnDenaz1fqLLtX4ITG3OktJQXOeTaw1awrBAlZPw==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-win32-arm64-msvc": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-win32-arm64-msvc/-/lightningcss-win32-arm64-msvc-1.33.0.tgz",
      "integrity": "sha512-1K+MPfLSFVpphzpdbfkhlWk6wBrTObBzS2T6db10PNOZgR9GoVsAWzwNyuhUYYbTp23j+4RrncfujZ4uAzXvwA==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-win32-x64-msvc": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-win32-x64-msvc/-/lightningcss-win32-x64-msvc-1.33.0.tgz",
      "integrity": "sha512-OlEICDx/Xl0FqSp4bry8zFnCvGpig3Gl4gCquvYwHuqJKEC1+n9NgDniFvqHGmMv1ZkqDJrDqKKSykTDX+ehuA==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/nanoid": {
      "version": "3.3.20",
      "resolved": "https://registry.npmjs.org/nanoid/-/nanoid-3.3.20.tgz",
      "integrity": "sha512-uKdg2G3GNCKQn9byYOpxbGqrT2fGO5KRt5J/8b3pok8rT6qxGWF6hxMyJiEYtAf+FVyYuD9hRaDqX5uPFYJ4ZQ==",
      "dev": true,
      "funding": [
        {
          "type": "github",
          "url": "https://github.com/sponsors/ai"
        }
      ],
      "license": "MIT",
      "bin": {
        "nanoid": "bin/nanoid.cjs"
      },
      "engines": {
        "node": "^10 || ^12 || ^13.7 || ^14 || >=15.0.1"
      }
    },
    "node_modules/napi-windows-process-start-time": {
      "version": "0.1.0",
      "resolved": "https://registry.npmjs.org/napi-windows-process-start-time/-/napi-windows-process-start-time-0.1.0.tgz",
      "integrity": "sha512-zHxhzKsIFu3elch3eFw69WEUGc79DFhbc3nD/WEOzWL/pFFLZRW13EHnuO0c+0YjncE5uCaS9ICHxOBXkb6vPw==",
      "cpu": [
        "x64",
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">=20"
      }
    },
    "node_modules/picocolors": {
      "version": "1.1.1",
      "resolved": "https://registry.npmjs.org/picocolors/-/picocolors-1.1.1.tgz",
      "integrity": "sha512-xceH2snhtb5M9liqDsmEw56le376mTZkEX/jEb/RxNFyegNul7eNslCXP9FDj/Lcu0X8KEyMceP2ntpaHrDEVA==",
      "dev": true,
      "license": "ISC"
    },
    "node_modules/picomatch": {
      "version": "4.0.7",
      "resolved": "https://registry.npmjs.org/picomatch/-/picomatch-4.0.7.tgz",
      "integrity": "sha512-qcJu88Q2IWqJsDD529JKMdwGm/dvInW4HvQnRwiH9JtihJvzGOscDtHE3x1pBKeUOTysQ8kVmLnJ2kJu7yhcGA==",
      "dev": true,
      "license": "MIT",
      "engines": {
        "node": ">=12"
      },
      "funding": {
        "url": "https://github.com/sponsors/jonschlinkert"
      }
    },
    "node_modules/playwright": {
      "version": "1.66.0",
      "resolved": "https://registry.npmjs.org/playwright/-/playwright-1.66.0.tgz",
      "integrity": "sha512-GG19jftmeefQi14e+ovv4xQP+ZSZubqV7ZMcszvP27vE9Ke2SX/RlwmToHvq+IWCTZnidHuEWgdG3j8tqgwTfg==",
      "dev": true,
      "license": "Apache-2.0",
      "dependencies": {
        "playwright-core": "1.66.0"
      },
      "bin": {
        "playwright": "cli.js"
      },
      "engines": {
        "node": ">=20"
      }
    },
    "node_modules/playwright-core": {
      "version": "1.66.0",
      "resolved": "https://registry.npmjs.org/playwright-core/-/playwright-core-1.66.0.tgz",
      "integrity": "sha512-VjAtmvoI0E5oNYeas7l4sVNybr2Q0fW67YLQGdXQgYvG4YV2DivtSDRaKnVuJuRYhqE6lBs/Mbq7B0FELupSjA==",
      "dev": true,
      "license": "Apache-2.0",
      "bin": {
        "playwright-core": "cli.js"
      },
      "engines": {
        "node": ">=20"
      }
    },
    "node_modules/postcss": {
      "version": "8.5.35",
      "resolved": "https://registry.npmjs.org/postcss/-/postcss-8.5.35.tgz",
      "integrity": "sha512-BcO2AITrmcLMT9E6ePMePF2b8zIO3bDQrwcojnCZFncJ0V5cdITS09TOST7mj1wm/lCCMPmwkYUX3kY5zdLifA==",
      "dev": true,
      "funding": [
        {
          "type": "opencollective",
          "url": "https://opencollective.com/postcss/"
        },
        {
          "type": "tidelift",
          "url": "https://tidelift.com/funding/github/npm/postcss"
        },
        {
          "type": "github",
          "url": "https://github.com/sponsors/ai"
        }
      ],
      "license": "MIT",
      "dependencies": {
        "nanoid": "^3.3.20",
        "picocolors": "^1.1.1",
        "source-map-js": "^1.3.0"
      },
      "engines": {
        "node": "^10 || ^12 || >=14"
      }
    },
    "node_modules/rolldown": {
      "version": "1.4.0",
      "resolved": "https://registry.npmjs.org/rolldown/-/rolldown-1.4.0.tgz",
      "integrity": "sha512-Ta8smLdthVphb6Zmlyv4YisqDiIYDEbBq1YredOKKeZ2BiA20iQNdXH2Ox6k8y0g+sqH3JOu46rvnaU2MmO8nQ==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "@oxc-project/types": "=0.161.0",
        "@rolldown/pluginutils": "^1.0.0"
      },
      "bin": {
        "rolldown": "bin/cli.mjs"
      },
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      },
      "optionalDependencies": {
        "@rolldown/binding-android-arm-eabi": "1.4.0",
        "@rolldown/binding-android-arm64": "1.4.0",
        "@rolldown/binding-darwin-arm64": "1.4.0",
        "@rolldown/binding-darwin-x64": "1.4.0",
        "@rolldown/binding-freebsd-x64": "1.4.0",
        "@rolldown/binding-linux-arm-gnueabihf": "1.4.0",
        "@rolldown/binding-linux-arm64-gnu": "1.4.0",
        "@rolldown/binding-linux-arm64-musl": "1.4.0",
        "@rolldown/binding-linux-ppc64-gnu": "1.4.0",
        "@rolldown/binding-linux-s390x-gnu": "1.4.0",
        "@rolldown/binding-linux-x64-gnu": "1.4.0",
        "@rolldown/binding-linux-x64-musl": "1.4.0",
        "@rolldown/binding-openharmony-arm64": "1.4.0",
        "@rolldown/binding-wasm32-wasi": "1.4.0",
        "@rolldown/binding-win32-arm64-msvc": "1.4.0",
        "@rolldown/binding-win32-x64-msvc": "1.4.0"
      }
    },
    "node_modules/source-map-js": {
      "version": "1.3.0",
      "resolved": "https://registry.npmjs.org/source-map-js/-/source-map-js-1.3.0.tgz",
      "integrity": "sha512-pdUVfIWcK0kCgK831ibqkZDcL7I9zljjOu0TQFnA+fiQ6y1CYqYB7RkTOHHO45FGMg5P/Mvk/+4ToQ7gAYAL5Q==",
      "dev": true,
      "license": "BSD-3-Clause",
      "engines": {
        "node": ">=6.0.0"
      }
    },
    "node_modules/three": {
      "version": "0.187.0",
      "resolved": "https://registry.npmjs.org/three/-/three-0.187.0.tgz",
      "integrity": "sha512-Qiu7R+Cmh8CstZsY1uJOSWnVlfo7ZtNLV7mF8Jltk3LB3AtDu9cRZlcnRKkAk8Y4z6KKw35z7Y7Urd7jWY8etA==",
      "license": "MIT"
    },
    "node_modules/tinyglobby": {
      "version": "0.2.17",
      "resolved": "https://registry.npmjs.org/tinyglobby/-/tinyglobby-0.2.17.tgz",
      "integrity": "sha512-wXR/dYpcqKmfWpEdZjiKJOwCNFndD0DMnrW/cYjVGttEkBfVgcLFHoNrlj47mjOVic9yyNu65alsgF4NQyTa2g==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "fdir": "^6.5.0",
        "picomatch": "^4.0.4"
      },
      "engines": {
        "node": ">=12.0.0"
      },
      "funding": {
        "url": "https://github.com/sponsors/SuperchupuDev"
      }
    },
    "node_modules/vite": {
      "version": "8.4.3",
      "resolved": "https://registry.npmjs.org/vite/-/vite-8.4.3.tgz",
      "integrity": "sha512-mnTcDbQ162pSk9n/6RODI/jK0pz5CbqL23sIqwq6QUB3yseRLQZQX0lzrKP73vccwiE0aKCcI/WDQVX2dlp2Yg==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "lightningcss": "^1.33.0",
        "picomatch": "^4.0.7",
        "postcss": "^8.5.35",
        "rolldown": "~1.4.0",
        "tinyglobby": "^0.2.17"
      },
      "bin": {
        "vite": "bin/vite.js"
      },
      "engines": {
        "node": "^20.19.0 || >=22.12.0"
      },
      "funding": {
        "url": "https://github.com/vitejs/vite?sponsor=1"
      },
      "optionalDependencies": {
        "fsevents": "~2.3.3",
        "napi-windows-process-start-time": "^0.1.0"
      },
      "peerDependencies": {
        "@types/node": "^20.19.0 || >=22.12.0",
        "@vitejs/devtools": "^0.7.1 || ^0.8.0 || ^0.9.0",
        "esbuild": "^0.27.0 || ^0.28.0",
        "jiti": ">=1.21.0",
        "less": "^4.0.0",
        "sass": "^1.70.0",
        "sass-embedded": "^1.70.0",
        "stylus": ">=0.54.8",
        "sugarss": "^5.0.0",
        "terser": "^5.16.0",
        "tsx": "^4.8.1",
        "yaml": "^2.4.2"
      },
      "peerDependenciesMeta": {
        "@types/node": {
          "optional": true
        },
        "@vitejs/devtools": {
          "optional": true
        },
        "esbuild": {
          "optional": true
        },
        "jiti": {
          "optional": true
        },
        "less": {
          "optional": true
        },
        "sass": {
          "optional": true
        },
        "sass-embedded": {
          "optional": true
        },
        "stylus": {
          "optional": true
        },
        "sugarss": {
          "optional": true
        },
        "terser": {
          "optional": true
        },
        "tsx": {
          "optional": true
        },
        "yaml": {
          "optional": true
        }
      }
    }
  }
}
~~~~~~~~

#### `package.json`

~~~~~~~~json file=package.json sha256=fae3bc016e3dc7ae781ebfac3e9ef6268ef964f8197695be5ffaff03daac3e2a
{
  "name": "astra-studio",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite threejs --bypass-lock",
    "new": "node tools/new-shot.mjs",
    "shot": "node tools/screenshot.mjs",
    "sheet": "node tools/contact-sheet.mjs",
    "video": "node tools/render-video.mjs",
    "compare": "node tools/compare.mjs",
    "build": "vite build threejs --outDir ../dist --emptyOutDir",
    "blender:smoke": "blender -b -P blender/smoke.py",
    "synth": "node tools/py.mjs tools/sound/synth.py",
    "cues": "node tools/sound/cues.mjs",
    "mix": "node tools/py.mjs tools/sound/mix.py",
    "mux": "node tools/mux.mjs",
    "breakdown": "node tools/breakdown.mjs",
    "probe": "node tools/probe.mjs",
    "loopcheck": "node tools/loopcheck.mjs",
    "phone": "node tools/phone.mjs",
    "smoke": "node tools/smoke.mjs"
  },
  "dependencies": {
    "three": "^0.187.0"
  },
  "devDependencies": {
    "playwright": "^1.66.0",
    "vite": "^8.4.3"
  }
}
~~~~~~~~

#### `projects/_template/BRIEF.md`

~~~~~~~~markdown file=projects/_template/BRIEF.md sha256=ae4d7ff301aff800c6fe1f82202b52a7b73095d119345954f258732bbbdc1969
# Project brief · {{PROJECT}}

**In one sentence** · Describe what we see, what changes and what the audience should feel.

## 1. Subject and setting

Name the hero, the setting and the intended audience. List the visible objects and one specific sign of use on each. Mark the elements that must stay in frame.

## 2. Material contrast

Which surface absorbs light? Which reflects it? Describe the highlight or shadow that will make the contrast readable.

## 3. Light and atmosphere

- Time of day, key direction and sky gradient
- Practical lights, colour temperature in kelvin, bounce and haze
- Palette from `threejs/shared/tokens.js`. Explain extensions in `DECISIONS.md`.

## 4. Camera

- Eye height in metres, focal length in mm, focus target and camera path
- Exposure, lens distortion and grain
- Duration · frame rate · aspect ratio · working resolution
- Loop · yes or no · N = seconds × fps

## 5. Production and acceptance

- Engine and required formats
- Named views and references for comparison
- Layers, owners and shared dependencies
- What to avoid
- Deliver a master, stills, a final → clay → wire breakdown, probe report, credits and prompt log.

Build the actual scene. Use no placeholder art, pre-rendered backdrops or simulated gameplay. Measure and report performance.
~~~~~~~~

#### `projects/_template/CREDITS.md`

~~~~~~~~markdown file=projects/_template/CREDITS.md sha256=a2ddc4ed5619d9e0035bf783e31a9cfb351a0dc7914879c599ba408e3397f211
# Credits · {{PROJECT}}

## Tools

List the versions of Three.js, Blender, Unreal Engine and FFmpeg actually used.

## Sound

Describe each synthesized layer and its script under `tools/sound/`. For every CC0 recording, include the title, creator, source URL and licence.

## Assets

Record original assets in `assets/{{PROJECT}}/`. Include the author, URL and licence of any CC0 material.
~~~~~~~~

#### `projects/_template/DECISIONS.md`

~~~~~~~~markdown file=projects/_template/DECISIONS.md sha256=f47711759ba0d6bf6270cfde7ee50f202639b9846c27000cfecc6d327c2b8186
# Decisions · {{PROJECT}}

| Date | Decision | Reason and evidence | Owner |
| --- | --- | --- | --- |
~~~~~~~~

#### `projects/_template/PROMPTS.md`

~~~~~~~~markdown file=projects/_template/PROMPTS.md sha256=8963fe0680efadfd5ef2548a42a4b22763a21f3296bcc910ad17cf6a897f4a05
# Prompt log · {{PROJECT}}

The producer records exact assignments in chronological order. Keep this file out of blind review.

## 01 · Date · Mode · Recipient

```text
Paste the full assignment here.
```
~~~~~~~~

#### `projects/_template/STORYBOARD.md`

~~~~~~~~markdown file=projects/_template/STORYBOARD.md sha256=b10324d4a238dd1aff4c62959cd250ef7089bbd639093b85ba0199d6a9685dda
# Storyboard · {{PROJECT}}

## Timing

BPM · time signature · fps · frames per beat = fps × 60 / BPM

## Shot `{{SHOT}}`

- Duration · fps · frames 0…N−1
- Owner · astra / blender-artist / unreal-engineer

| Frame | What is visible | Key pose, camera and easing | Sound cue |
| --- | --- | --- | --- |
| 0 | | | |

**DONE WHEN** · List the frame numbers, camera angles and visible evidence. For loops, include the F+N versus F test.

**DO NOT** · List the constraints that must survive revisions.
~~~~~~~~

#### `python/kinetic/README.md`

~~~~~~~~markdown file=python/kinetic/README.md sha256=29a63242ade860f27309b95d8c0d15c9105982072b7f4a002b6a4f2c6abd8c40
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
~~~~~~~~

#### `python/kinetic/check.py`

~~~~~~~~python file=python/kinetic/check.py sha256=820106768e31eb729e67b276ad42bf063efbf65843cd0d9a3d071727630fa6d7
"""Validate the example cut and create small review JPEGs beside the masters."""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageDraw

from engine import SIZES, frame
from templates.launch import DEFAULT_CONFIG, build

FPS = 30
KEYS = (0, 16, 33, 46, 64, 85, 101, 129, 162, 179, 192, 239)


def check(folder, aspect):
    movie = folder / "launch.mp4"
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(movie)
    ])
    (folder / "probe.json").write_bytes(probe)
    streams = json.loads(probe)["streams"]
    video, = streams
    scene = build(aspect, json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8")))
    count = round(scene.duration * FPS)
    if ((video["width"], video["height"]) != scene.stage.size
            or video["codec_name"] != "h264" or video["pix_fmt"] != "yuv420p"
            or video["avg_frame_rate"] != f"{FPS}/1" or int(video["nb_frames"]) != count
            or float(video["duration"]) != scene.duration):
        raise ValueError(f"Unexpected stream in {movie}")
    if len(list(folder.glob("frame-*.png"))) != count:
        raise ValueError(f"Expected {count} PNGs in {folder}")

    # Resample in a different order, including an in-between and the wipe.
    for index in (129, 33, 64, 0, count - 1):
        sample = frame(scene, index / FPS, FPS)
        with Image.open(folder / f"frame-{index:04d}.png") as saved:
            if ImageChops.difference(sample, saved).getbbox():
                raise ValueError(f"Frame {index} differs in {aspect}")

    columns, width, height = (4, 180, 320) if scene.stage.tall else (3, 320, 180)
    sheet = Image.new("RGB", (width * columns, (height + 12) * (len(KEYS) // columns)))
    draw = ImageDraw.Draw(sheet)
    for tile, index in enumerate(KEYS):
        x, y = tile % columns * width, tile // columns * (height + 12)
        with Image.open(folder / f"frame-{index:04d}.png") as saved:
            sheet.paste(saved.resize((width, height), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 3, y + height), f"{index / FPS:.2f} s")
    sheet.save(folder / "sheet.jpg", quality=94, subsampling=0)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(movie),
        "-vf", f"select='eq(n,0)+eq(n,{count-1})',scale="
               + ("-2:960" if scene.stage.tall else "960:-2"),
        "-fps_mode", "vfr", "-q:v", "2", str(folder / "edge-%d.jpg")
    ], check=True)
    print(f"{aspect} {count} frames, {scene.duration}s, {FPS} fps, H.264 yuv420p, "
          "5/5 re-rendered frames identical")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path("renders/kinetic/astra-launch"))
    args = parser.parse_args()
    for aspect in SIZES:
        check(args.root / aspect, aspect)
~~~~~~~~

#### `python/kinetic/engine.py`

~~~~~~~~python file=python/kinetic/engine.py sha256=da8df019a61cb6cfa5f34d72899c1c85624509364497f6b37c490f3fcc3839ef
"""Stateless sampling, drawing primitives and aspect-aware stage."""
from dataclasses import dataclass
from functools import cached_property
from math import cos, pi

import numpy as np
from PIL import Image, ImageDraw


def smooth(x):
    return x * x * (3 - 2 * x)


def ease_out(x):
    return 1 - (1 - x) ** 4


def cosine(x):
    return (1 - cos(pi * x)) / 2


@dataclass(frozen=True)
class Beat:
    start: float
    end: float

    def __post_init__(self):
        if self.start >= self.end:
            raise ValueError("A beat needs a positive duration")

    def __call__(self, t, ease=smooth, delay=0):
        phase = (t - self.start - delay) / (self.end - self.start)
        return ease(max(0, min(phase, 1)))


def mix(a, b, amount):
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def polygon_mask(size, points):
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def wipe(before, after, amount, vertical=False, bias=.15):
    """Slanted travelling matte. Caller controls easing."""
    if amount <= 0:
        return before
    if amount >= 1:
        return after
    width, height = before.size
    if vertical:
        width, height = height, width
    tip = amount * (1 + bias) * width
    points = [(0, 0), (tip, 0), (tip - bias * width, height), (0, height)]
    if vertical:
        points = [(y, x) for x, y in points]
    return Image.composite(after, before, polygon_mask(before.size, points))


SIZES = {"16x9": (1920, 1080), "9x16": (1080, 1920)}


class Stage:
    def __init__(self, aspect, seed, grain=2):
        self.size = self.width, self.height = SIZES[aspect]
        self.tall = self.height > self.width
        # Leave extra head and foot room in the mobile cut.
        self.pad_x = round(self.width * (.075 if self.tall else .06))
        self.pad_y = round(self.height * (.09 if self.tall else .065))
        self.safe = (self.pad_x, self.pad_y,
                     self.width - self.pad_x, self.height - self.pad_y)
        self.seed = seed
        self.grain = grain

    @cached_property
    def texture(self):
        rng = np.random.default_rng(self.seed)
        return rng.integers(-self.grain, self.grain + 1,
                            size=(self.height, self.width), dtype=np.int16)

    def paper(self, color):
        """Static, seeded paper stock. Composite all titles *after* this pass."""
        rgb = np.empty((self.height, self.width, 3), dtype=np.uint8)
        for channel, value in enumerate(color):
            rgb[:, :, channel] = (value + self.texture).clip(0, 255)
        return Image.fromarray(rgb)


def frame(scene, t, fps, samples=4, shutter=.5):
    """Midpoint samples inside a centred shutter, averaged with one rounding."""
    if samples == 1:
        return scene.draw(t)
    total = np.zeros((scene.stage.height, scene.stage.width, 3), dtype=np.uint16)
    for index in range(samples):
        offset = ((index + .5) / samples - .5) * shutter / fps
        total += np.asarray(scene.draw(max(0, min(scene.duration, t + offset))))
    total += samples // 2
    total //= samples
    return Image.fromarray(total.astype(np.uint8))
~~~~~~~~

#### `python/kinetic/examples/astra-launch.json`

~~~~~~~~json file=python/kinetic/examples/astra-launch.json sha256=d6d02ca6dee6c46e03185fabe420c03057ef9a6a876341a1949931bb9906682c
{
  "seed": 167,
  "hook": "CODE",
  "product": ["ASTRA", "STUDIO"],
  "features": ["Motion", "Games", "Films"],
  "tagline": ["Motion, games and films", "built in code."],
  "colors": {
    "paper": "#F4F0E6",
    "ink": "#131316",
    "muted": "#807F81",
    "accent": "#FF4D20",
    "shadow": "#5A0C11",
    "light": "#FFBE75"
  }
}
~~~~~~~~

#### `python/kinetic/render.py`

~~~~~~~~python file=python/kinetic/render.py sha256=3f705df4700a6c56ea99ed75f4b4f7e8e0d609e4aa9b2c333acf2f60e24af6c4
"""Render an indexed sequence and encode only the frames of this run."""
import argparse
from importlib import import_module
import json
from pathlib import Path
import shutil
import subprocess
import time

from engine import SIZES, frame

TEMPLATES = Path(__file__).resolve().parent / "templates"


def encode(folder, fps, count, name):
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", str(fps), "-start_number", "0", "-i", str(folder / "frame-%04d.png"),
        "-frames:v", str(count), "-an", "-c:v", "libx264", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(folder / f"{name}.mp4")
    ], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    names = sorted(p.stem for p in TEMPLATES.glob("*.py") if not p.stem.startswith("_"))
    parser.add_argument("template", choices=names)
    parser.add_argument("--config", type=Path, help="override template JSON")
    parser.add_argument("--aspect", choices=SIZES, default="16x9")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--samples", type=int, default=4, help="shutter samples, 1 disables blur")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        parser.error("ffmpeg with libx264 must be on PATH")
    if args.fps <= 0 or not 1 <= args.samples <= 64:
        parser.error("fps must be positive and samples must be in [1, 64]")
    start = time.perf_counter()
    template = import_module(f"templates.{args.template}")
    config = json.loads((args.config or template.DEFAULT_CONFIG).read_text(encoding="utf-8"))
    scene = template.build(args.aspect, config)
    count = round(scene.duration * args.fps)
    args.out.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        image = frame(scene, index / args.fps, args.fps, args.samples)
        image.save(args.out / f"frame-{index:04d}.png", compress_level=1)
        if (index + 1) % args.fps == 0:
            print(f"{args.aspect} {index+1}/{count}", flush=True)
    rendered = time.perf_counter()
    encode(args.out, args.fps, count, args.template)
    finished = time.perf_counter()
    print(f"PNG {rendered-start:.3f}s ({(rendered-start)/count:.4f}s/frame), "
          f"encode {finished-rendered:.3f}s, total {finished-start:.3f}s "
          f"({(finished-start)/count:.4f}s/frame)")


if __name__ == "__main__":
    main()
~~~~~~~~

#### `python/kinetic/requirements.txt`

~~~~~~~~text file=python/kinetic/requirements.txt sha256=9bba8c97d076828392bfb2bd0960936c493a85f7fd130fca0743d7d8b2b39563
numpy>=1.23
Pillow>=9.2
fonttools>=4
~~~~~~~~

#### `python/kinetic/templates/__init__.py`

~~~~~~~~python file=python/kinetic/templates/__init__.py sha256=01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b

~~~~~~~~

#### `python/kinetic/templates/_sculpture.py`

~~~~~~~~python file=python/kinetic/templates/_sculpture.py sha256=c08af104c496656f094dab7d9514c1bc50c08cadf4f46fc8d7b27313e9fa16c8
"""An orbit of aluminium fins with a slowly twisting cross section."""
import numpy as np
from PIL import Image, ImageDraw

FIN_COUNT = 64
AA = 2
RADIUS = .69
HALF_WIDTH, HALF_DEPTH = .275, .265
BEVEL = .033
FOCAL_LENGTH = 4.5


def rounded_section():
    # Rounded rectangle in the radial/axial plane, corners in winding order.
    angles = np.arange(4)[:, None] * np.pi / 2 + np.linspace(0, np.pi / 2, 5)
    signs = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]])
    corners = signs * (np.array([HALF_WIDTH, HALF_DEPTH]) - BEVEL)
    arc = np.stack([np.cos(angles), np.sin(angles)], axis=-1)
    return (corners[:, None] + BEVEL * arc).reshape(-1, 2).T


SECTION = rounded_section()


def pigment(colors, intensity):
    # Copper shadows → vermilion coat → grazing highlights.
    stops = np.array([colors[k] for k in ("shadow", "accent", "light")])
    values = [np.interp(intensity, [0, .68, 1], channel) for channel in stops.T]
    return np.stack(values, axis=-1).round().astype(int)


def orbit(canvas, center, diameter, colors, spin, tilt, roll, twist):
    angle = np.arange(FIN_COUNT) * (2 * np.pi / FIN_COUNT) + spin
    phase = angle * 1.5 + twist
    # Local frame defined by the radial vector and the normal of the ring.
    radial, axial = SECTION
    radius = RADIUS + radial * np.cos(phase[:, None]) - axial * np.sin(phase[:, None])
    depth = radial * np.sin(phase[:, None]) + axial * np.cos(phase[:, None])
    x = radius * np.cos(angle[:, None])
    y = radius * np.sin(angle[:, None])
    y, z = y * np.cos(tilt) - depth * np.sin(tilt), y * np.sin(tilt) + depth * np.cos(tilt)
    x, y = x * np.cos(roll) - y * np.sin(roll), x * np.sin(roll) + y * np.cos(roll)
    side = round(diameter * 1.21) * AA
    perspective = (diameter * AA / 2) * FOCAL_LENGTH / (FOCAL_LENGTH - z)
    vertices = np.stack([x, y], axis=-1) * perspective[..., None] + side / 2

    # The key catches one edge of each fold. Back fins fall into red shadow.
    reflection = (.5 + .5 * np.cos(2 * angle + roll - .6)) ** 4
    key = .3 + .28 * np.sin(angle - .45) + .28 * reflection + .1 * np.cos(phase * 2)
    faces = pigment(colors, key)
    edges = pigment(colors, key + .24)
    lips = pigment(colors, key + .41)
    layer = Image.new("RGBA", (side, side))
    draw = ImageDraw.Draw(layer)
    for index in np.argsort(z.mean(axis=1)):
        path = list(map(tuple, vertices[index].tolist()))
        draw.polygon(path, tuple(faces[index].tolist()))
        draw.line(path + path[:1], tuple(edges[index].tolist()), width=max(1, round(side * .0024)))
        draw.line(path[-2:] + path[:7], tuple(lips[index].tolist()), width=max(1, round(side * .0012)))
    layer = layer.resize((side // AA,) * 2, Image.Resampling.BOX)
    left, top = (round(value - layer.width / 2) for value in center)
    canvas.paste(layer, (left, top), layer)
~~~~~~~~

#### `python/kinetic/templates/launch.py`

~~~~~~~~python file=python/kinetic/templates/launch.py sha256=ce566655bb96b7de5d0355be0efa87159fb4913739b51f73fd6253edc2fd306a
"""One launch cut, two compositions. All time is expressed in seconds."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

from engine import Beat, Stage, cosine, ease_out, mix, wipe
from typeface import Line, fit
from ._sculpture import orbit

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "examples/astra-launch.json"

TIMELINE = {
    "slam": Beat(.01, .27),
    "recoil": Beat(.21, .63),
    "open": Beat(.83, 1.29),
    "name": Beat(1.04, 1.65),
    "unfold": Beat(.86, 1.97),
    "clear": Beat(2.37, 2.77),
    "features": (Beat(2.82, 3.34), Beat(3.68, 4.20), Beat(4.61, 5.13)),
    "drift": Beat(1, 6.22),
    "close": Beat(5.69, 6.19),
    "lockup": Beat(6.04, 6.66),
    "signature": Beat(6.41, 6.96),
    "end": 8.,
    "letter_gap": .039,
    "line_gap": .145,
    "exit_gap": .066,
    "cascade": .35,
}

DISPLAY_TRACKING = -.052
FEATURE_TRACKING = -.054
RAYS = 12


def star(image, cx, cy, radius, angle, color):
    """A cut-paper burst with an open aperture."""
    aa = 3
    size = max(1, round(radius * 2.1))
    mask = Image.new("L", (size * aa,) * 2)
    draw = ImageDraw.Draw(mask)
    origin = mask.width / 2
    for ray in range(RAYS):
        theta = angle + 2 * pi * ray / RAYS
        points = [(origin + radius * aa * (x * cos(theta) - y * sin(theta)),
                   origin + radius * aa * (x * sin(theta) + y * cos(theta)))
                  for x, y in ((.18, -.105), (1, -.105), (1, .105), (.18, .105))]
        draw.polygon(points, fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    image.paste(color, (round(cx - size / 2), round(cy - size / 2)), mask)


def block(text, width, height, weight="black", tracking=DISPLAY_TRACKING):
    """Fit a stack using one point size, preserving the ragged right edge."""
    longest = max(text, key=lambda s: Line(s, 100, weight, tracking).width)
    size = 100
    reference = Line(longest, size, weight, tracking)
    size = int(size * min(width / reference.width, height / reference.height))
    while size > 0:
        lines = [Line(s, size, weight, tracking) for s in text]
        if all(line.width <= width and line.height <= height for line in lines):
            return lines
        size -= 1
    raise ValueError("Text too long to fit the stage")


def build(aspect, config):
    return Launch(aspect, config)


class Launch:
    duration = TIMELINE["end"]

    def __init__(self, aspect, config):
        if any(not isinstance(config[key], list) or len(config[key]) != n
               for key, n in (("product", 2), ("features", 3), ("tagline", 2))):
            raise ValueError("Launch requires two product lines and three features and a two-line tagline")
        self.stage = stage = Stage(aspect, config["seed"])
        self.color = {key: ImageColor.getrgb(value) for key, value in config["colors"].items()}
        self.backs = {key: stage.paper(self.color[key]) for key in ("ink", "paper", "accent")}
        width, height = stage.size
        left, _, right, _ = stage.safe
        usable = right - left
        self.hook = fit(config["hook"], usable * (1 if stage.tall else .75),
                        height * (.26 if stage.tall else .48), "black", DISPLAY_TRACKING)
        self.column = usable * (.94 if stage.tall else .48)
        self.name = block(config["product"], self.column, height * (.125 if stage.tall else .20))
        self.features = block(config["features"], self.column * .86, height * (.089 if stage.tall else .158),
                              "bold", FEATURE_TRACKING)
        self.indices = [Line(f"{index + 1:02}", 36, "bold", -.025) for index in range(3)]
        title = config["product"] if stage.tall else [" ".join(config["product"])]
        caption = config["tagline"] if stage.tall else [" ".join(config["tagline"])]
        self.title = block(title, usable * .91, height * (.098 if stage.tall else .18))
        self.caption = block(caption, usable * .94, height * (.039 if stage.tall else .052), "regular", -.025)
        self.art_center = (width * .5, height * .297) if stage.tall else (width * .731, height * .5)
        self.art_size = width * .686 if stage.tall else height * .77
        self.copy_x = (width - self.column) / 2 if stage.tall else left
        self.copy_y = height * (.696 if stage.tall else .5)

    def opening(self, t):
        stage, color = self.stage, self.color
        width, height = stage.size
        page = self.backs["paper"].copy()
        hit = TIMELINE["slam"](t, cosine)
        settle = TIMELINE["recoil"](t)
        scale = .48 + .52 * hit - .04 * settle
        line = self.hook
        if stage.tall:
            center = (width / 2, height * .71)
            emblem = (width / 2, height * .39)
            radius = width * .305
        else:
            radius = width * .087
            gap = width * .032
            extent = line.width * scale + gap + 2 * radius
            center = ((width - extent + line.width * scale) / 2, height / 2)
            emblem = ((width + extent) / 2 - radius, height / 2)
        line.draw(page, center[0] - line.width * scale / 2,
                  center[1] - line.height * scale / 2, color["ink"], scale=scale)
        star(page, *emblem, radius * (.72 + .28 * hit),
             (-1.3 + hit + .3 * settle), color["accent"])
        return page

    def body(self, t):
        page = self.backs["ink"].copy()
        color = self.color
        unfold = TIMELINE["unfold"](t, ease_out)
        drift = TIMELINE["drift"](t, cosine)
        turns = [beat(t, cosine) for beat in TIMELINE["features"]]
        first, second, third = turns
        spin = sum(turns)
        if unfold > 0:
            orbit(page, self.art_center, self.art_size * (.52 + .48 * unfold),
                  color, spin=.57 * drift + .32 * spin,
                  tilt=1.3 - .74 * unfold + .38 * first - .68 * second + .50 * third,
                  roll=-1.56 + .87 * unfold + .78 * drift + .84 * spin,
                  twist=-1 + unfold + 1.61 * drift + 1.5 * spin)

        pitch = max(line.height for line in self.name) * 1.09
        clear = TIMELINE["clear"]
        for row, line in enumerate(self.name):
            leave = clear(t, delay=row * TIMELINE["exit_gap"])
            if leave == 1:
                continue
            y = self.copy_y + (row - .5) * pitch - line.height / 2

            def slide(index):
                gap = min(TIMELINE["letter_gap"], TIMELINE["cascade"] / (line.glyphs[-1][0] + 1))
                delay = row * TIMELINE["line_gap"] + index * gap
                enter = TIMELINE["name"](t, ease_out, delay)
                return 0, line.height * (1 - enter - leave)

            line.draw(page, self.copy_x, y, color["paper"], offset=slide)

        pitch = self.stage.height * (.108 if self.stage.tall else .198)
        for row, (line, number, beat) in enumerate(zip(self.features, self.indices, TIMELINE["features"])):
            enter = beat(t, ease_out)
            if not enter:
                continue
            y = self.copy_y + (row - 1) * pitch - line.height / 2
            fade = turns[row + 1] if row + 1 < len(turns) else 0
            tone = mix(color["paper"], color["muted"], fade)
            number.draw(page, self.copy_x, y + line.height * .08,
                        mix(color["ink"], color["accent"], enter))
            line.draw(page, self.copy_x + self.column * .108, y, tone,
                      offset=lambda _: (0, line.height * (1 - enter)))
        return page

    def endcard(self, t):
        page = self.backs["accent"].copy()
        width, height = self.stage.size
        ink = self.color["ink"]
        tall = self.stage.tall
        lock = TIMELINE["lockup"](t, ease_out)
        radius = height * (.104 if tall else .115)
        star(page, width / 2, height * (.272 if tall else .296),
             radius * (.51 + .49 * lock), -1.8 * (1 - lock), ink)
        for group, top, pitch, beat in (
            (self.title, .445 if tall else .487, 1.1, "lockup"),
            (self.caption, .69 if tall else .704, 1.25, "signature"),
        ):
            step = max(line.height for line in group) * pitch
            for row, line in enumerate(group):
                progress = TIMELINE[beat](t, ease_out, row * TIMELINE["line_gap"])
                line.draw(page, (width - line.width) / 2, height * top + row * step,
                          ink, offset=lambda _: (0, line.height * (1 - progress)))
        return page

    def draw(self, t):
        enter, leave = TIMELINE["open"](t), TIMELINE["close"](t)
        if not enter:
            return self.opening(t)
        if leave == 1:
            return self.endcard(t)
        page = self.body(t)
        if enter < 1:
            page = wipe(self.opening(t), page, enter, self.stage.tall)
        if leave:
            page = wipe(page, self.endcard(t), leave, self.stage.tall)
        return page
~~~~~~~~

#### `python/kinetic/typeface.py`

~~~~~~~~python file=python/kinetic/typeface.py sha256=fc3577e4103015451fc1988d1ee9e2b509ec418961907df40f061a88ea2911d8
"""Baseline-aware, optically bounded lines for individually animated letters."""
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont


# Same family and weights on macOS and Windows. No downloaded fonts.
FONTS = {
    "black": ("Arial Black.ttf", "ariblk.ttf"),
    "bold": ("Arial Bold.ttf", "arialbd.ttf"),
    "regular": ("Arial.ttf", "arial.ttf"),
}


@lru_cache(None)
def face(weight):
    folders = (Path("/System/Library/Fonts/Supplemental"), Path("/Library/Fonts"),
               Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts")
    for folder in folders:
        for filename in FONTS[weight]:
            path = folder / filename
            if path.is_file():
                with TTFont(path) as font:
                    cmap = font.getBestCmap()
                    widths = font["hmtx"].metrics
                    pairs = {}
                    for table in font["kern"].kernTables:
                        if table.format == 0 and table.coverage & 1:
                            pairs.update(table.kernTable)
                    return str(path), font["head"].unitsPerEm, cmap, widths, pairs
    raise FileNotFoundError(f"Missing system font {FONTS[weight][0]}")


def clearance(previous, x, y, mask):
    """Smallest horizontal gap between ink on shared scanlines."""
    _, last_x, last_y, last_mask = previous
    top, bottom = max(last_y, y), min(last_y + last_mask.height, y + mask.height)
    if bottom <= top:
        return float("inf")
    left = np.asarray(last_mask)[top - last_y:bottom - last_y] > 96
    right = np.asarray(mask)[top - y:bottom - y] > 96
    shared = left.any(axis=1) & right.any(axis=1)
    margins = left[:, ::-1].argmax(axis=1) + right.argmax(axis=1)
    if not shared.any():
        return float("inf")
    return x - last_x - last_mask.width + int(margins[shared].min())


class Line:
    """Tracking is in em. Offsets are pixel pairs relative to the ink bounds."""

    def __init__(self, text, size, weight="bold", tracking=0):
        path, units, cmap, widths, kern = face(weight)
        font = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)
        glyphs = []
        pen, previous = 0., None
        for index, char in enumerate(text):
            name = cmap.get(ord(char))
            if name is None:
                raise ValueError(f"Missing glyph {char!r} in {path}")
            pen += kern.get((previous, name), 0) * size / units
            left, top, right, bottom = font.getbbox(char, anchor="ls")
            mask = Image.new("L", (right - left, bottom - top))
            ImageDraw.Draw(mask).text((-left, -top), char, fill=255, font=font, anchor="ls")
            bounds = mask.getbbox()
            if bounds:
                x, y = round(pen) + left + bounds[0], top + bounds[1]
                mask = mask.crop(bounds)
                if glyphs and tracking < 0:
                    # Preserve font kerning but guard tight display settings against collisions.
                    gap = clearance(glyphs[-1], x, y, mask)
                    shift = max(0, round(.032 * size) - gap)
                    x += shift
                    pen += shift
                glyphs.append((index, x, y, mask))
            pen += size * (widths[name][0] / units + tracking)
            previous = name

        if not glyphs:
            raise ValueError("A line must contain visible text")
        x0 = min(x for _, x, _, _ in glyphs)
        y0 = min(y for _, _, y, _ in glyphs)
        self.baseline = -y0
        self.width = max(x + mask.width for _, x, _, mask in glyphs) - x0
        self.height = max(y + mask.height for _, _, y, mask in glyphs) - y0
        self.glyphs = [(i, x - x0, y - y0, mask) for i, x, y, mask in glyphs]
        self.mask = self.animate(lambda i: (0, 0))

    def animate(self, offset):
        """Per-glyph transforms clipped to the final line, like a strip mask."""
        layer = Image.new("L", (self.width, self.height))
        for index, x, y, mask in self.glyphs:
            dx, dy = offset(index)
            layer.paste(255, (round(x + dx), round(y + dy)), mask)
        return layer

    def draw(self, canvas, x, y, color, offset=None, scale=1):
        mask = self.mask if offset is None else self.animate(offset)
        if scale != 1:
            mask = mask.resize((max(1, round(self.width * scale)),
                                max(1, round(self.height * scale))), Image.Resampling.LANCZOS)
        canvas.paste(color, (round(x), round(y)), mask)


def fit(text, width, height, weight="bold", tracking=0):
    """Use reference ink metrics, then account for rasterizer rounding."""
    reference = Line(text, 100, weight, tracking)
    size = max(1, int(100 * min(width / reference.width, height / reference.height)))
    while True:
        line = Line(text, size, weight, tracking)
        if line.width <= width and line.height <= height:
            return line
        size -= 1
        if size < 1:
            raise ValueError(f"Cannot fit {text!r} inside {width}×{height}")
~~~~~~~~

#### `renders/.gitkeep`

~~~~~~~~text file=renders/.gitkeep sha256=01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b

~~~~~~~~

#### `studio/astra-task.md`

~~~~~~~~markdown file=studio/astra-task.md sha256=1647fcf66ebcb4d17f6db2e85c512407b2a6585096b787b12f4e3a542d5126d9
# Lead artist assignment

Fill in the common section and exactly one production mode. Include the revision cycle and delivery requirements. Use the project path on the executing machine. For a remote target, set its project and environment through the host. Check that the intended provider and model are available.

## Common section

Work in `<REPO>`. Read `AGENTS.md`, `projects/{PROJECT}/BRIEF.md` and the `{SHOT}` section of `projects/{PROJECT}/STORYBOARD.md`. Follow its frame grid, **DONE WHEN** and **DO NOT** items. Use port `{PORT}` and leave other artists' files alone.

Own the framing, movement, materials, light, sound and export specified below. Build real geometry and animation. Use only the approved local assets. Compute all state from time, use seeded randomness and preserve deterministic capture. Define named beats in `TIMELINE`. Keep the camera, material response and silhouette convincing from every requested view.

## FIRST-CUT · Part A

Block the scene in physical units. Lock duration, aspect, lens, shot direction, focus changes, beat timing and the first and last frames. Supply a low-cost animatic, neutral-material stills from the hardest angles and a phone check. Verify camera clearance, ground contact, horizon, reflections and the loop seam where applicable. Give a short list of independent layers and their interfaces. Stop at the camera checkpoint when approval is outstanding.

## FIRST-CUT · Part B

Apply the owner's exact notes to the approved camera. Build and integrate the full scene. Add material variation and marks of use where the camera can see them. Anchor practical lights and atmospheric effects to actual geometry. Tie procedural or documented CC0 audio cues to motion. Render the movie and provide the review set.

## LAYER

Own `{LAYER}` in `{FOLDER}`. Respect the shared units, seed, camera, palette and frame grid. Specify the entry point, parameters, asset paths, bounds and any integration cost. Supply an isolated preview and one integrated test. Leave shared integration files to the lead.

## BUILD

Deliver shot `{SHOT}` using `{ENGINE}`. Match the signed-off visual direction. Verify the entry and exit poses against neighbouring shots. Capture each acceptance timestamp, then every half second, with extra samples around transitions.

## STYLE-FRAMES

Develop three visually distinct treatments of the same key moment. Hold framing, time and subject size constant. State how lighting, material response, atmosphere and colour affect legibility and cost. Return one comparable frame per direction.

## AAA-PASS

Reopen the existing scene with the human notes, review findings and three strengths to protect. Address every severity 1 and 2 issue. Replace rough surfaces and silhouettes, refine contact shadows and highlights, tighten motion, improve prop scale and bring audio events onto the action. Preserve approved timings, continuity and loop seams. Compare matched before/after frames at delivery size and phone size. Make a more ambitious change only if it supports the brief.

## FIX

Resolve the assigned findings without disturbing accepted work. State the evidence for each change. Capture the same angles and surrounding frames. For an image-preserving code change require SSIM ≥ 0.99 on every pair.

## Revision cycle and return

Render, inspect, revise and verify. Treat logs and frames as separate evidence. Use `?t=` and the shared studio tools for Three.js. Work in the background for long renders, check progress and keep previews within 1000 px. Coordinate with the producer before changing scope, spending money, deleting files, committing or publishing.

Return changed files, the master or requested layer, representative stills, contact sheet, breakdown, probe results and any unresolved issues. Include render time, fps or milliseconds per frame and separate **Measured** from **Visual review**. Record tools, licences and audio sources. Stop your development server.
~~~~~~~~

#### `threejs/_template/index.html`

~~~~~~~~html file=threejs/_template/index.html sha256=3e1950091c4876bb4f42c363dc3fca9dec3f6de545fae20e5036a71f1d946ace
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{{PROJECT}} · {{SHOT}}</title>
  <style>html, body { margin: 0; height: 100%; overflow: hidden; background: #07070c; }</style>
</head>
<body>
  <script type="module" src="./main.js"></script>
</body>
</html>
~~~~~~~~

#### `threejs/_template/main.js`

~~~~~~~~js file=threejs/_template/main.js sha256=34f133d5b1657cc31dacdc2a71360a50759fb3fb596bd447b883f21c4570eb7d
// Shot template: replace the placeholder content, keep the structure.
import * as THREE from 'three';
import { createStage, run } from '/shared/stage.js';
import { TOKENS } from '/shared/tokens.js';
import { defineTimeline } from '/shared/timeline.js';
import { mulberry32 } from '/shared/prng.js';
import { lerp } from '/shared/ease.js';
import { createTitle } from '/shared/title.js';

// ---------- timeline (seconds) ----------
const TIMELINE = defineTimeline({
  duration: 5,
  beats: {
    reveal: [0.0, 1.5],
    push: [1.0, 4.0],
    title: [3.5, 4.6],
  },
});

// ---------- constants ----------
const SEED = 0x5eed;
const CAMERA_START_Z = 7;
const CAMERA_END_Z = 4.5;

// ---------- stage ----------
const { renderer, scene, camera } = createStage({ fov: 40 });
const rand = mulberry32(SEED);

const hero = new THREE.Mesh(
  new THREE.IcosahedronGeometry(1, 2),
  new THREE.MeshStandardMaterial({ color: TOKENS.color.main, roughness: 0.35, metalness: 0.4, flatShading: true, transparent: true }),
);
hero.rotation.set(rand() * Math.PI, rand() * Math.PI, 0);
scene.add(hero);

scene.add(new THREE.AmbientLight(TOKENS.color.title, 0.15));
const keyLight = new THREE.PointLight(TOKENS.color.magenta, 40);
keyLight.position.set(3, 2, 3);
scene.add(keyLight);
const rimLight = new THREE.PointLight(TOKENS.color.cyan, 40);
rimLight.position.set(-3, -1, -2);
scene.add(rimLight);

const title = createTitle('ASTRA STUDIO', { worldHeight: 0.35 });
title.mesh.position.set(0, -1.6, 0);
scene.add(title.mesh);

// ---------- animation ----------
function update(t) {
  const reveal = TIMELINE.progress('reveal', t);
  hero.scale.setScalar(lerp(0.6, 1, reveal));
  hero.material.opacity = reveal;
  hero.rotation.y = 0.4 * t;

  camera.position.set(0, 0.3, lerp(CAMERA_START_Z, CAMERA_END_Z, TIMELINE.progress('push', t)));
  camera.lookAt(0, -0.3, 0);

  title.setOpacity(TIMELINE.progress('title', t));
}

run({ duration: TIMELINE.duration, update, render: () => renderer.render(scene, camera) });
~~~~~~~~

#### `threejs/index.html`

~~~~~~~~html file=threejs/index.html sha256=36debcd1b11165e0ef249b29d096a1cfebaf4ac42ad5d36a89001a3a287276ee
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=./_template/">
<title>Astra Studio</title>
<body><a href="./_template/">Open the example shot</a></body></html>
~~~~~~~~

#### `threejs/shared/ease.js`

~~~~~~~~js file=threejs/shared/ease.js sha256=e26d6e8c19c33829c717187226c3bbb6a6f3e5a54c946b400cfc19fb681d6c76
// Easing helpers shared by all shots.

export const clamp01 = x => Math.min(1, Math.max(0, x));
export const lerp = (a, b, k) => a + (b - a) * k;

export function smoothstep(a, b, x) {
  const k = clamp01((x - a) / (b - a));
  return k * k * (3 - 2 * k);
}

export function smootherstep(a, b, x) {
  const k = clamp01((x - a) / (b - a));
  return k * k * k * (k * (k * 6 - 15) + 10);
}

export const easeOutCubic = k => 1 - Math.pow(1 - k, 3);
export const easeOutQuart = k => 1 - Math.pow(1 - k, 4);
export const easeInOutCubic = k => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
export const easeOutExpo = k => (k >= 1 ? 1 : 1 - Math.pow(2, -10 * k));
~~~~~~~~

#### `threejs/shared/passes.js`

~~~~~~~~js file=threejs/shared/passes.js sha256=66a304bad1c4ade3dcaa428b375a58fede6ac1222308ce37827c10ed920334e8
// Breakdown passes for any shot built on stage.js:
//   ?pass=clay  every mesh gets a neutral matte gray material; the shot's lights stay.
//   ?pass=wire  the clay frame plus a wireframe overlay with hidden lines removed.
//   &light=neutral  (optional) swap the shot's lights for a neutral studio rig.
// Without ?pass nothing in this file runs, so normal renders are unchanged.
//
// A pass draws the stage scene straight to the canvas with the stage camera: the shot's own
// post-processing (composers, render targets, ink shaders) is part of the look and is skipped.
// A shot that renders through another camera passes it as run({ passCamera }).
//
// Per-object control (set on the object, not the material):
//   object.userData.pass = 'keep'   render with its own material (titles, UI)
//   object.userData.pass = 'hide'   invisible in passes (glows, FX cards)
//   object.userData.pass = <Material>   use this material as the object's clay
//     (e.g. a ShaderMaterial that keeps vertex displacement but outputs gray).
//
// Defaults: Points/Lines/Sprites keep their material, additive meshes are hidden,
// back-side meshes (sky domes) become a flat backdrop, everything else is clay.

import * as THREE from 'three';
import { TOKENS } from './tokens.js';

export const PASS_NAMES = Object.freeze(['clay', 'wire']);

const CLAY_ROUGHNESS = 0.85;
const OPACITY_EPSILON = 0.01;      // below this a transparent object counts as invisible
const DEPTH_OFFSET = 1;            // pushes the depth pre-pass back so wire lines win the depth test
const FALLBACK_SKY_INTENSITY = 1.6; // neutral rig: for &light=neutral and for shots without lights
const FALLBACK_KEY_INTENSITY = 1.4;

// The pass named by ?pass=, or null.
export function requestedPass() {
  const value = new URLSearchParams(location.search).get('pass');
  return PASS_NAMES.includes(value) ? value : null;
}

// A render() that draws the requested pass of the stage scene.
export function createPassRender({ pass, renderer, scene, camera }) {
  const neutralLight = new URLSearchParams(location.search).get('light') === 'neutral';
  const clayByMaterial = new WeakMap();
  const backdropMaterial = new THREE.MeshBasicMaterial({ color: TOKENS.pass.background, side: THREE.BackSide, fog: false });
  const depthMaterial = new THREE.MeshBasicMaterial({
    colorWrite: false, polygonOffset: true, polygonOffsetFactor: DEPTH_OFFSET, polygonOffsetUnits: DEPTH_OFFSET,
  });
  const wireMaterial = new THREE.MeshBasicMaterial({ color: TOKENS.pass.wire, wireframe: true, fog: false });
  const backgroundColor = new THREE.Color(TOKENS.pass.background);

  const fallbackLights = new THREE.Group();
  fallbackLights.add(new THREE.HemisphereLight(TOKENS.pass.lightSky, TOKENS.pass.lightGround, FALLBACK_SKY_INTENSITY));
  const fallbackKey = new THREE.DirectionalLight(TOKENS.pass.lightSky, FALLBACK_KEY_INTENSITY);
  fallbackKey.position.set(1, 2, 1.5);
  fallbackLights.add(fallbackKey);

  const roleOf = (object, material) => {
    const tag = object.userData.pass;
    if (tag === 'keep' || tag === 'hide') return tag;
    if (tag?.isMaterial) return 'custom';
    if (!object.isMesh || object.isSprite) return 'keep';
    if (material.blending === THREE.AdditiveBlending) return 'hide';
    if (material.side === THREE.BackSide) return 'backdrop';
    return 'clay';
  };

  const clayFor = source => {
    let clay = clayByMaterial.get(source);
    if (!clay) {
      clay = new THREE.MeshStandardMaterial({
        color: TOKENS.pass.clay, roughness: CLAY_ROUGHNESS, metalness: 0, flatShading: source.flatShading ?? false,
      });
      clayByMaterial.set(source, clay);
    }
    // Follow the source every frame: shots animate opacity and visibility.
    clay.side = source.side;
    clay.transparent = source.transparent;
    clay.opacity = source.opacity;
    clay.visible = source.visible;
    clay.alphaTest = source.alphaTest;
    return clay;
  };

  const invisible = material => !material.visible || (material.transparent && material.opacity < OPACITY_EPSILON);

  // stage: 'clay' (base frame) or 'depth' / 'wire' (overlay sub-passes).
  const materialFor = (object, material, stage) => {
    const role = roleOf(object, material);
    if (stage === 'clay') {
      if (role === 'keep') return material;
      if (role === 'hide') return null;
      if (role === 'custom') return object.userData.pass;
      if (role === 'backdrop') return backdropMaterial;
      return clayFor(material);
    }
    if (role !== 'clay' && role !== 'custom') return null;
    if (invisible(material)) return null;
    return stage === 'depth' ? depthMaterial : wireMaterial;
  };

  // Swap materials for one stage; returns a function that restores the scene.
  const swap = stage => {
    const saved = [];
    scene.traverse(object => {
      if (!object.material) return;
      const source = object.material;
      const list = Array.isArray(source) ? source : [source];
      const replaced = list.map(material => materialFor(object, material, stage));
      saved.push([object, source, object.visible]);
      if (replaced.every(material => material === null)) { object.visible = false; return; }
      const filled = replaced.map(material => material ?? depthMaterial);
      object.material = Array.isArray(source) ? filled : filled[0];
    });
    return () => saved.forEach(([object, material, visible]) => { object.material = material; object.visible = visible; });
  };

  // The shot's visible lights; with &light=neutral they are switched off for the pass.
  const shotLights = () => {
    const lights = [];
    scene.traverse(object => { if (object.isLight && object.visible) lights.push(object); });
    return lights;
  };

  const drawWireOverlay = () => {
    const autoClear = renderer.autoClear;
    renderer.autoClear = false;
    scene.background = null;
    renderer.clearDepth();
    let restore = swap('depth');
    renderer.render(scene, camera);
    restore();
    restore = swap('wire');
    renderer.render(scene, camera);
    restore();
    renderer.autoClear = autoClear;
  };

  return () => {
    const background = scene.background;
    const fog = scene.fog;
    const lights = shotLights();
    const useFallback = neutralLight || lights.length === 0;
    if (neutralLight) lights.forEach(light => { light.visible = false; });
    if (useFallback) scene.add(fallbackLights);
    scene.background = backgroundColor;
    scene.fog = null;

    renderer.setRenderTarget(null);
    const restore = swap('clay');
    renderer.render(scene, camera);
    restore();
    if (pass === 'wire') drawWireOverlay();

    if (useFallback) scene.remove(fallbackLights);
    if (neutralLight) lights.forEach(light => { light.visible = true; });
    scene.background = background;
    scene.fog = fog;
  };
}
~~~~~~~~

#### `threejs/shared/prng.js`

~~~~~~~~js file=threejs/shared/prng.js sha256=bda1dc6b40224af3628d72ee27288b5e923254d2d0ebfae6d913b0145a53af84
// Seeded PRNG. Shots must use this instead of Math.random() so every ?t= frame is reproducible.

export function mulberry32(seed) {
  let state = seed >>> 0;
  return function next() {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Convenience: random in [min, max) from a seeded generator.
export const range = (rand, min, max) => min + (max - min) * rand();
~~~~~~~~

#### `threejs/shared/stage.js`

~~~~~~~~js file=threejs/shared/stage.js sha256=b755e16c4e75b43c566272c4f36590b40b558ad9cb79dac40f0434a03789e23f
// Shot runtime contract: fixed 1280×720 canvas, ?t=<seconds> freezes a frame,
// window.__frameReady tells the screenshot/video tools that a frame is on screen.
// ?pass=clay|wire renders a breakdown pass (see passes.js); without it nothing changes.

import * as THREE from 'three';
import { TOKENS } from './tokens.js';
import { requestedPass, createPassRender } from './passes.js';

export const WIDTH = 1280;
export const HEIGHT = 720;

// The stage of this page, so run() can wrap the shot's render() for breakdown passes.
let activeStage = null;

export function createStage({ fov = 40, near = 0.1, far = 200, background = TOKENS.color.bg } = {}) {
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true, // required for screenshots
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(1);
  renderer.setSize(WIDTH, HEIGHT, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  Object.assign(renderer.domElement.style, {
    display: 'block', width: '100vw', height: '100vh', objectFit: 'contain', background,
  });
  document.body.style.margin = '0';
  document.body.style.background = background;
  document.body.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(background);
  const camera = new THREE.PerspectiveCamera(fov, WIDTH / HEIGHT, near, far);
  activeStage = { renderer, scene, camera };

  return { renderer, scene, camera, width: WIDTH, height: HEIGHT };
}

// Seconds requested via ?t=, or null for realtime playback.
export function frozenTime() {
  const value = new URLSearchParams(location.search).get('t');
  return value === null ? null : Number(value);
}

// Drives the shot. update(t) sets scene state for time t; render() draws it.
// Realtime: loops 0..duration. Frozen (?t=): renders exactly one frame.
// ?pass=clay|wire replaces render() with a breakdown pass of the stage scene (see passes.js);
// passCamera overrides the stage camera for shots that render through another camera.
export function run({ duration, update, render: renderShot, passCamera = null }) {
  const frozen = frozenTime();
  const pass = requestedPass();
  const render = pass && activeStage
    ? createPassRender({ pass, ...activeStage, camera: passCamera ?? activeStage.camera })
    : renderShot;
  let startMs = null;

  const frame = nowMs => {
    if (startMs === null) startMs = nowMs;
    const t = frozen ?? ((nowMs - startMs) / 1000) % duration;
    update(t);
    render();
    window.__frameReady = true;
    if (frozen === null) requestAnimationFrame(frame);
  };

  // Wait for system fonts so canvas-text titles are identical on every frame.
  document.fonts.ready.then(() => requestAnimationFrame(frame));
}
~~~~~~~~

#### `threejs/shared/timeline.js`

~~~~~~~~js file=threejs/shared/timeline.js sha256=1e462af2df4294f9766cee78cc4dca32f4bac46f6b6c4646a920d509f176fc86
// Beat helpers. A shot declares its TIMELINE once, e.g.
//   const TIMELINE = defineTimeline({ duration: 5, beats: { gather: [1.5, 3], flash: [3, 4] } });
// and reads eased progress with  TIMELINE.progress('gather', t)  →  0..1.

import { smootherstep } from './ease.js';

export function defineTimeline({ duration, beats }) {
  for (const [name, [start, end]] of Object.entries(beats)) {
    if (!(end > start)) throw new Error(`timeline beat "${name}" must have end > start`);
    if (start < 0 || end > duration) throw new Error(`timeline beat "${name}" is outside 0..${duration}`);
  }
  return Object.freeze({
    duration,
    beats: Object.freeze({ ...beats }),
    // Eased 0..1 progress through a beat (smootherstep by default).
    progress(name, t, ease = null) {
      const [start, end] = beats[name];
      if (ease) return ease(Math.min(1, Math.max(0, (t - start) / (end - start))));
      return smootherstep(start, end, t);
    },
    // True while t is inside the beat window.
    active(name, t) {
      const [start, end] = beats[name];
      return t >= start && t < end;
    },
  });
}
~~~~~~~~

#### `threejs/shared/title.js`

~~~~~~~~js file=threejs/shared/title.js sha256=bf07ce05817a483068e23e629fe1296294569802272dcf9cb453af562648e683
// Canvas-texture title on a plane that faces the camera. System font from tokens, no external assets.

import * as THREE from 'three';
import { TOKENS } from './tokens.js';

export function createTitle(text, {
  fontSize = 96,            // px on the canvas texture
  letterSpacing = 0.18,     // em
  color = TOKENS.color.title,
  weight = 300,
  worldHeight = 0.5,        // plane height in scene units
} = {}) {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const font = `${weight} ${fontSize}px ${TOKENS.font.display}`;
  ctx.font = font;
  const spacingPx = letterSpacing * fontSize;
  const glyphs = [...text];
  const textWidth = glyphs.reduce((w, ch) => w + ctx.measureText(ch).width + spacingPx, -spacingPx);
  const padding = fontSize * 0.5;

  canvas.width = Math.ceil(textWidth + padding * 2);
  canvas.height = Math.ceil(fontSize * 1.6);
  ctx.font = font; // resizing the canvas resets context state
  ctx.fillStyle = color;
  ctx.textBaseline = 'middle';
  let x = padding;
  for (const ch of glyphs) {
    ctx.fillText(ch, x, canvas.height / 2);
    x += ctx.measureText(ch).width + spacingPx;
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  const material = new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false });
  const aspect = canvas.width / canvas.height;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(worldHeight * aspect, worldHeight), material);
  mesh.userData.pass = 'keep'; // breakdown passes (shared/passes.js) keep titles readable
  return { mesh, material, setOpacity: k => { material.opacity = k; } };
}
~~~~~~~~

#### `threejs/shared/tokens.js`

~~~~~~~~js file=threejs/shared/tokens.js sha256=d37dc96d13236fe4333079160fca89a7a3172db245119e37584c5a86f29943ea
// Studio design tokens. Shots import colors from here — no hex literals in shot code.
// Adding a token? Record why in projects/<project>/DECISIONS.md.

export const TOKENS = Object.freeze({
  color: Object.freeze({
    bg: '#07070c',      // background, near-black with a violet cast
    main: '#7c5cff',    // primary violet
    magenta: '#ff4fd8', // accent 1
    cyan: '#40c8ff',    // accent 2
    title: '#f4f2ff',   // titles and UI text
    // Great Hall · D-07
    candle: '#ffb45e',
    ember: '#ff6a1f',
    gold: '#d9a441',
    night: '#0b1630',
    moon: '#9fc2ff',
    stone: '#6b5a4c',
    pine: '#1f3d2a',
    linen: '#e9dcc3',
  }),
  // Breakdown passes (?pass=clay|wire): neutral grays, never used in a final frame.
  pass: Object.freeze({
    clay: '#9b9ba1',       // matte clay surface
    background: '#26262c', // backdrop behind clay, replaces sky and scene background
    wire: '#16161b',       // wireframe lines over clay
    lightSky: '#ffffff',   // fallback lights, only for shots that have no lights
    lightGround: '#3a3a40',
  }),
  font: Object.freeze({
    // System stack only: shots must not load external fonts.
    display: '"Helvetica Neue", "Avenir Next", Arial, sans-serif',
    serif: '"Georgia", "Times New Roman", serif', // Great Hall · D-08
  }),
  // Title-safe area as a fraction of frame size, per side.
  safeArea: 0.05,
});
~~~~~~~~

#### `tools/README.md`

~~~~~~~~markdown file=tools/README.md sha256=10a60f735898e70292d4f5aca3fd15ce76f0220d287bb91de2c47c0561f4f572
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
~~~~~~~~

#### `tools/breakdown/README.md`

~~~~~~~~markdown file=tools/breakdown/README.md sha256=c4b2efaa91153eaf2eee96984bd74fedb6711988f4f3440772abc77791b60da6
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
~~~~~~~~

#### `tools/breakdown/blender_passes.py`

~~~~~~~~python file=tools/breakdown/blender_passes.py sha256=698373991573374a9da81575a2db10899f488408f26e46d1803dd3b4972d73d3
"""Breakdown passes from a Blender scene: Workbench clay and clay + wireframe overlay.

    blender -b scene.blend -P tools/breakdown/blender_passes.py -- --out renders/<p>/<shot>/passes
        [--pass clay|wire|both] [--camera CameraName] [--start F --end F] [--res 1280x720]
        [--wire-thickness 0.01] [--video] [--demo]

Writes <out>/clay/####.png and/or <out>/wire/####.png (and clay.mp4 / wire.mp4 with --video,
needs ffmpeg on PATH). The .blend is never saved: every change lives only in this process.

- clay: Workbench, studio light, cavity, every object one neutral gray (object color mode).
- wire: the same clay plus a dark wireframe. Each mesh gets a linked twin with a Wireframe
  modifier at the end of its stack, so deformation, armatures and animation follow.
  Freestyle is not used: in Blender 5.x Workbench does not draw Freestyle strokes.
- --demo builds a small animated test scene instead of loading a file (for tests and smoke).

Limits: geometry-nodes instances and particle hair are clay but get no wire twins; volumes and
grease pencil render as Workbench draws them. Colors match threejs/shared/tokens.js `pass`.
"""

import argparse
import math
import os
import shutil
import subprocess
import sys

import bpy

CLAY_HEX = '#9b9ba1'        # TOKENS.pass.clay
BACKGROUND_HEX = '#26262c'  # TOKENS.pass.background
WIRE_HEX = '#16161b'        # TOKENS.pass.wire
WIRE_FRACTION = 0.0012      # default wire thickness as a fraction of the scene's bounding diagonal
WIRE_TWIN_SUFFIX = '__breakdown_wire'


def srgb_to_linear(channel):
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def hex_rgb(value, linear=False):
    rgb = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [srgb_to_linear(c) for c in rgb] if linear else rgb


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(prog='blender_passes.py')
    parser.add_argument('--out', required=True, help='output folder (clay/ and wire/ go inside)')
    parser.add_argument('--pass', dest='passes', default='both', choices=('clay', 'wire', 'both'))
    parser.add_argument('--camera', help='camera object name (default: scene camera)')
    parser.add_argument('--start', type=int)
    parser.add_argument('--end', type=int)
    parser.add_argument('--res', help='WxH, default: scene resolution')
    parser.add_argument('--wire-thickness', type=float, help='world units (default: scene size × %.4f)' % WIRE_FRACTION)
    parser.add_argument('--video', action='store_true', help='also encode <pass>.mp4 with ffmpeg')
    parser.add_argument('--demo', action='store_true', help='build a test scene instead of using the loaded file')
    return parser.parse_args(argv)


def build_demo_scene():
    """A small animated scene: turning monkey, bouncing cube, ground. 5 s at 24 fps."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 120
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -1))
    bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 0.1))
    monkey = bpy.context.object
    bpy.ops.object.modifier_add(type='SUBSURF')
    monkey.modifiers[-1].levels = 1
    bpy.ops.object.shade_smooth()
    monkey.rotation_euler = (0, 0, 0)
    monkey.keyframe_insert('rotation_euler', frame=1)
    monkey.rotation_euler = (0, 0, math.tau)
    monkey.keyframe_insert('rotation_euler', frame=121)
    bpy.ops.mesh.primitive_cube_add(size=0.6, location=(1.8, 0.4, -0.7))
    cube = bpy.context.object
    for frame, height in ((1, -0.7), (30, 0.4), (60, -0.7), (90, 0.4), (120, -0.7)):
        cube.location.z = height
        cube.keyframe_insert('location', index=2, frame=frame)
    bpy.ops.object.camera_add(location=(0.9, -6.0, 1.2), rotation=(math.radians(80), 0, 0))
    scene.camera = bpy.context.object
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    return scene


def scene_diagonal(scene):
    from mathutils import Vector
    lo, hi = Vector((math.inf,) * 3), Vector((-math.inf,) * 3)
    for obj in scene.objects:
        if obj.type != 'MESH' or not obj.visible_get():
            continue
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            lo = Vector(map(min, lo, world))
            hi = Vector(map(max, hi, world))
    return (hi - lo).length if hi.x >= lo.x else 1.0


def setup_workbench(scene):
    scene.render.engine = 'BLENDER_WORKBENCH'
    shading = scene.display.shading
    shading.light = 'STUDIO'
    shading.color_type = 'OBJECT'
    shading.show_cavity = True
    shading.cavity_type = 'WORLD'
    shading.show_shadows = False
    shading.show_specular_highlight = False
    shading.show_object_outline = False
    shading.show_xray = False
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    if scene.world is None:
        scene.world = bpy.data.worlds.new('BreakdownWorld')
    scene.world.color = hex_rgb(BACKGROUND_HEX, linear=True)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'


def paint_clay(scene):
    clay = (*hex_rgb(CLAY_HEX, linear=True), 1.0)
    for obj in scene.objects:
        obj.color = clay


def add_wire_twins(scene, thickness):
    wire = (*hex_rgb(WIRE_HEX, linear=True), 1.0)
    twins = []
    for obj in list(scene.objects):
        if obj.type != 'MESH' or obj.hide_render or obj.name.endswith(WIRE_TWIN_SUFFIX):
            continue
        twin = obj.copy()  # shares mesh data, keeps modifiers, parent, constraints and animation
        twin.name = obj.name + WIRE_TWIN_SUFFIX
        for collection in obj.users_collection:
            collection.objects.link(twin)
        scale = sum(abs(s) for s in obj.matrix_world.to_scale()) / 3 or 1.0
        modifier = twin.modifiers.new('BreakdownWire', 'WIREFRAME')
        modifier.thickness = thickness / scale
        modifier.use_replace = True
        modifier.use_even_offset = True
        modifier.use_relative_offset = False
        modifier.offset = 0.0
        modifier.use_boundary = True
        twin.color = wire
        twins.append(twin)
    return twins


def render_pass(scene, folder):
    os.makedirs(folder, exist_ok=True)
    scene.render.filepath = os.path.join(folder, '')
    bpy.ops.render.render(animation=True)


def encode(folder, scene, name):
    if not shutil.which('ffmpeg'):
        print('ffmpeg not found: skipping', name)
        return
    out = os.path.join(os.path.dirname(folder), name)
    fps = scene.render.fps / scene.render.fps_base
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-start_number', str(scene.frame_start),
                    '-i', os.path.join(folder, '%04d.png'), '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', out], check=True)
    print('saved', out)


def main():
    args = parse_args()
    scene = build_demo_scene() if args.demo else bpy.context.scene
    if args.camera:
        scene.camera = bpy.data.objects[args.camera]
    if args.start is not None:
        scene.frame_start = args.start
    if args.end is not None:
        scene.frame_end = args.end
    if args.res:
        width, height = (int(v) for v in args.res.lower().split('x'))
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.resolution_percentage = 100
    out = os.path.abspath(args.out)
    setup_workbench(scene)
    paint_clay(scene)
    print(f'breakdown: {scene.name} frames {scene.frame_start}-{scene.frame_end} '
          f'{scene.render.resolution_x}x{scene.render.resolution_y} camera {scene.camera.name if scene.camera else None}')

    if args.passes in ('clay', 'both'):
        render_pass(scene, os.path.join(out, 'clay'))
        if args.video:
            encode(os.path.join(out, 'clay'), scene, 'clay.mp4')
    if args.passes in ('wire', 'both'):
        thickness = args.wire_thickness or scene_diagonal(scene) * WIRE_FRACTION
        twins = add_wire_twins(scene, thickness)
        print(f'breakdown: {len(twins)} wire twins, thickness {thickness:.4f}')
        render_pass(scene, os.path.join(out, 'wire'))
        if args.video:
            encode(os.path.join(out, 'wire'), scene, 'wire.mp4')


main()
~~~~~~~~

#### `tools/breakdown/overlay.mjs`

~~~~~~~~js file=tools/breakdown/overlay.mjs sha256=d278754c2b5fe2d9937944290fdd1e8fca8a7dcdfe3e44283699a4295a1b58c3
// Darken a clay render with a line mask: out = clay × (1 − strength × mask).
// For engines that render wireframe as a separate pass (UE: white lines on black, see README).
// Usage: node tools/breakdown/overlay.mjs <clay.mp4> <wire-mask.mp4> <out.mp4> [--strength 0.85]
import { ffmpeg, mediaInfo, fmt } from '../lib/media.mjs';

const args = process.argv.slice(2);
const at = args.indexOf('--strength');
const strength = at >= 0 ? Number(args.splice(at, 2)[1]) : 0.85;
const [clay, mask, out] = args;
if (!clay || !mask || !out) { console.error('usage: overlay.mjs <clay.mp4> <wire-mask.mp4> <out.mp4> [--strength 0.85]'); process.exit(2); }

try {
  const { width, height, fps } = mediaInfo(clay).video;
  // Luma of the mask scales the clay's luma down; chroma is neutralised where lines are.
  const graph = `[1:v]scale=${width}:${height},fps=${fps},format=yuv444p[m];[0:v]format=yuv444p[c];` +
    `[c][m]blend=c0_expr='A*(1-${strength}*B/255)':c1_expr='128+(A-128)*(1-${strength}*B/255)':c2_expr='128+(A-128)*(1-${strength}*B/255)':shortest=1,format=yuv420p`;
  ffmpeg(['-i', clay, '-i', mask, '-filter_complex', graph, '-an', '-c:v', 'libx264', '-crf', '16', '-movflags', '+faststart', out]);
  const result = mediaInfo(out).video;
  console.log(`saved ${out}  ${result.width}x${result.height} ${fmt(result.duration, 2)} s  (strength ${strength})`);
} catch (error) { console.error(`overlay: ${error.message}`); process.exit(1); }
~~~~~~~~

#### `tools/breakdown/ue_mrq_passes.py`

~~~~~~~~python file=tools/breakdown/ue_mrq_passes.py sha256=659ef4d0a935531d89051e8a9b2b7e78ac7b812fae0e3982229bdf201e519317
"""UE 5 breakdown passes with Movie Render Queue. UNTESTED: written while the editor was busy.

Runs inside the Unreal Editor (Python Editor Script Plugin + Movie Render Queue enabled):

  Editor Output Log (Python):
    py "<repo>/tools/breakdown/ue_mrq_passes.py" --map /Game/Meadow/L_Meadow --sequence /Game/Meadow/SEQ_Meadow --out <abs dir> --render
  Headless (builds assets, prints command lines; no rendering):
    UnrealEditor-Cmd <project>.uproject -run=pythonscript -script="<repo>/tools/breakdown/ue_mrq_passes.py --map ... --sequence ... --out ... --save-wire-level"

Passes (folders under --out, PNG frames):
  lit    MoviePipelineDeferredPassBase           the final look, for reference
  clay   MoviePipelineDeferredPass_LightingOnly  lighting on neutral albedo = clay with the shot's lights
  unlit  MoviePipelineDeferredPass_Unlit         base color without lighting
  wire   Unlit render of the level with every mesh overridden by M_Breakdown_Wire (white
         wireframe on black; sky, fog and clouds hidden). Composite over clay with
           node tools/breakdown/overlay.mjs clay.mp4 wire.mp4 clay-wire.mp4
         Mesh/landscape overrides are applied either in memory for an in-editor --render
         (restored when the queue finishes) or saved as /Game/Breakdown/<Level>_Wire with
         --save-wire-level for command-line rendering.

Options: --passes lit,clay,unlit,wire  --res 1280x720  --range START END (sequence frames)
         --clay material  (use M_Breakdown_Clay override instead of the LightingOnly pass)
Nothing in the source level is saved, except the separate *_Wire copy with --save-wire-level.
"""

import argparse
import os
import shlex
import sys

import unreal

BREAKDOWN_DIR = '/Game/Breakdown'
WIRE_MATERIAL = 'M_Breakdown_Wire'
CLAY_MATERIAL = 'M_Breakdown_Clay'
CLAY_LINEAR = (0.33, 0.33, 0.36)   # ≈ TOKENS.pass.clay (#9b9ba1) in linear
WIRE_LINEAR = (1.0, 1.0, 1.0)      # mask: white lines, composited dark over clay later
CLAY_ROUGHNESS = 0.85
HIDE_IN_WIRE = ('SkyAtmosphere', 'ExponentialHeightFog', 'VolumetricCloud', 'SkyLight')
PASS_CLASSES = {
    'lit': 'MoviePipelineDeferredPassBase',
    'clay': 'MoviePipelineDeferredPass_LightingOnly',
    'unlit': 'MoviePipelineDeferredPass_Unlit',
    'wire': 'MoviePipelineDeferredPass_Unlit',
}

ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
_keep_alive = {}  # executor + restore data must outlive this script for --render


def log(*parts):
    unreal.log('[breakdown] ' + ' '.join(str(p) for p in parts))


def parse_args():
    argv = sys.argv[1:]
    if len(argv) == 1 and ' ' in argv[0]:  # -script="file args" sometimes arrives as one string
        argv = shlex.split(argv[0])
    parser = argparse.ArgumentParser(prog='ue_mrq_passes.py')
    parser.add_argument('--map', required=True, help='/Game/... level asset')
    parser.add_argument('--sequence', required=True, help='/Game/... LevelSequence asset')
    parser.add_argument('--out', required=True, help='absolute output folder')
    parser.add_argument('--passes', default='lit,clay,wire')
    parser.add_argument('--res', default='1280x720')
    parser.add_argument('--range', nargs=2, type=int, metavar=('START', 'END'))
    parser.add_argument('--clay', choices=('lighting-only', 'material'), default='lighting-only')
    parser.add_argument('--render', action='store_true', help='render now in this editor session (PIE executor)')
    parser.add_argument('--save-wire-level', action='store_true', help='save /Game/Breakdown/<Level>_Wire for CLI renders')
    return parser.parse_args(argv)


def object_path(asset_path):
    name = asset_path.rsplit('/', 1)[-1]
    return f'{asset_path}.{name}'


def make_material(name, color, unlit, wireframe):
    path = f'{BREAKDOWN_DIR}/{name}'
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    material = ASSET_TOOLS.create_asset(name, BREAKDOWN_DIR, unreal.Material, unreal.MaterialFactoryNew())
    material.set_editor_property('shading_model',
                                 unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    material.set_editor_property('wireframe', wireframe)
    constant = MEL.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -400, 0)
    constant.set_editor_property('constant', unreal.LinearColor(*color, 1.0))
    MEL.connect_material_property(constant, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR if unlit
                                  else unreal.MaterialProperty.MP_BASE_COLOR)
    if not unlit:
        rough = MEL.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 200)
        rough.set_editor_property('r', CLAY_ROUGHNESS)
        MEL.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(material)
    EAL.save_loaded_asset(material)
    log('created', path)
    return material


def override_level(material, hide_atmosphere):
    """Point every mesh/landscape at `material`. Returns a restore() closure."""
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    saved_materials, saved_landscapes, saved_hidden = [], [], []
    for actor in actors:
        if hide_atmosphere and actor.get_class().get_name() in HIDE_IN_WIRE:
            saved_hidden.append((actor, actor.get_editor_property('hidden')))
            actor.set_actor_hidden_in_game(True)
            continue
        if isinstance(actor, unreal.LandscapeProxy):
            saved_landscapes.append((actor, actor.get_editor_property('landscape_material')))
            actor.set_editor_property('landscape_material', material)
        for component in actor.get_components_by_class(unreal.MeshComponent):
            for index in range(component.get_num_materials()):
                saved_materials.append((component, index, component.get_material(index)))
                component.set_material(index, material)
    log(f'override: {len(saved_materials)} material slots, {len(saved_landscapes)} landscapes, '
        f'{len(saved_hidden)} atmosphere actors hidden')

    def restore():
        for component, index, original in saved_materials:
            component.set_material(index, original)
        for actor, original in saved_landscapes:
            actor.set_editor_property('landscape_material', original)
        for actor, hidden in saved_hidden:
            actor.set_actor_hidden_in_game(hidden)
        log('override restored')
    return restore


def configure(config, pass_name, out_dir, size, frame_range):
    output = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    output.set_editor_property('output_directory', unreal.DirectoryPath(os.path.join(out_dir, pass_name)))
    output.set_editor_property('file_name_format', pass_name + '.{frame_number}')
    output.set_editor_property('output_resolution', unreal.IntPoint(*size))
    output.set_editor_property('zero_pad_frame_numbers', 4)
    output.set_editor_property('override_existing_output', True)
    if frame_range:
        output.set_editor_property('use_custom_playback_range', True)
        output.set_editor_property('custom_start_frame', frame_range[0])
        output.set_editor_property('custom_end_frame', frame_range[1])
    config.find_or_add_setting_by_class(getattr(unreal, PASS_CLASSES[pass_name]))
    config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    config.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
    if pass_name in ('clay', 'wire', 'unlit'):
        cvars = config.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
        for cvar, value in {'r.MotionBlurQuality': 0, 'r.DepthOfFieldQuality': 0, 'r.SceneColorFringeQuality': 0,
                            'r.BloomQuality': 0}.items():
            cvars.add_or_update_console_variable(cvar, float(value))


def save_config(name, pass_name, out_dir, size, frame_range):
    path = f'{BREAKDOWN_DIR}/{name}'
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    config = ASSET_TOOLS.create_asset(name, BREAKDOWN_DIR, unreal.MoviePipelinePrimaryConfig,
                                      unreal.MoviePipelinePrimaryConfigFactory())
    configure(config, pass_name, out_dir, size, frame_range)
    EAL.save_loaded_asset(config)
    return path


def save_wire_level(map_path, wire_material):
    level_name = map_path.rsplit('/', 1)[-1]
    copy_path = f'{BREAKDOWN_DIR}/{level_name}_Wire'
    if EAL.does_asset_exist(copy_path):
        EAL.delete_asset(copy_path)
    EAL.duplicate_asset(map_path, copy_path)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    levels.load_level(copy_path)
    override_level(wire_material, hide_atmosphere=True)  # kept: this copy exists only for the wire pass
    levels.save_current_level()
    levels.load_level(map_path)
    log('saved wire level', copy_path)
    return copy_path


def main():
    args = parse_args()
    passes = [p.strip() for p in args.passes.split(',') if p.strip()]
    unknown = set(passes) - set(PASS_CLASSES)
    if unknown:
        raise SystemExit(f'unknown passes {unknown}; use {list(PASS_CLASSES)}')
    size = tuple(int(v) for v in args.res.lower().split('x'))
    out_dir = os.path.abspath(args.out)
    wire_material = make_material(WIRE_MATERIAL, WIRE_LINEAR, unlit=True, wireframe=True)
    clay_material = make_material(CLAY_MATERIAL, CLAY_LINEAR, unlit=False, wireframe=False) if args.clay == 'material' else None

    if args.render:
        # One queue, one job per pass, rendered by the PIE executor in this session. A pass that
        # needs a material override gets it right before the queue starts; PIE copies the world,
        # so the override reaches the render, and it is restored when the queue finishes.
        subsystem = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
        queue = subsystem.get_queue()
        queue.delete_all_jobs()
        for pass_name in passes:
            job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
            job.set_editor_property('job_name', f'breakdown_{pass_name}')
            job.set_editor_property('sequence', unreal.SoftObjectPath(object_path(args.sequence)))
            job.set_editor_property('map', unreal.SoftObjectPath(object_path(args.map)))
            configure(job.get_configuration(), pass_name, out_dir, size, args.range)
        override = wire_material if 'wire' in passes else clay_material if 'clay' in passes else None
        if override and len(passes) > 1:
            raise SystemExit('--render: a material override reaches every job in the queue; '
                             'render it alone (--passes wire), then the rest (--passes lit,clay)')
        restore = override_level(override, hide_atmosphere=override is wire_material) if override else None
        executor = subsystem.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)

        def finished(executor_ref, success):
            if restore:
                restore()
            log('queue finished, success =', success, '->', out_dir)
        executor.on_executor_finished_delegate.add_callable_unique(finished)
        _keep_alive['executor'] = executor
        _keep_alive['finished'] = finished
        log('rendering', passes, '->', out_dir)
        return

    # No --render: save configs (+ wire level) and print command lines for a headless render.
    wire_map = save_wire_level(args.map, wire_material) if 'wire' in passes and args.save_wire_level else None
    project = unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path())
    log('command lines (run with the editor closed; UnrealEditor on Windows is UnrealEditor-Cmd.exe):')
    for pass_name in passes:
        config_path = save_config(f'MRQ_Breakdown_{pass_name.capitalize()}', pass_name, out_dir, size, args.range)
        level = wire_map if pass_name == 'wire' else args.map
        if pass_name == 'wire' and not wire_map:
            log('  wire: rerun with --save-wire-level to create the override level')
            continue
        print(f'"<UnrealEditor>" "{project}" {level} -game -LevelSequence={args.sequence} '
              f'-MoviePipelineConfig={config_path} -windowed -ResX={size[0] // 2} -ResY={size[1] // 2} '
              f'-log -unattended -nosplash -NoLoadingScreen')


main()
~~~~~~~~

#### `tools/breakdown.mjs`

~~~~~~~~js file=tools/breakdown.mjs sha256=0b32c81887852cb3b844929033f227bdefa8ec690b26e1573634ddd72b64c57a
// Breakdown reel: final → clay → wire (any number of passes) joined by wipe transitions,
// each segment labelled in a corner.
// Usage: node tools/breakdown.mjs <final.mp4> <clay.mp4> <wire.mp4> <out.mp4>
//        [--labels FINAL,CLAY,WIRE] [--xfade 0.6] [--transition wipeleft] [--seg S]
//        [--continuous] [--corner bl|br|tl|tr]
// Default: each pass plays in full, one after another (good for short loops).
// --seg S: each pass plays its first S seconds.
// --continuous: one pass of the shot's time, split between the passes — the picture keeps
//   moving through the wipes (good for long shots).
// Output takes size and fps from the first input; audio is not carried (mux the final later).
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { ffmpeg, mediaInfo, fmt } from './lib/media.mjs';
import { renderLabel } from './lib/bitmap-font.mjs';

const LABEL_MARGIN = 0.03;      // of frame width
const LABEL_SCALE_PER_720 = 3;  // bitmap font pixel size at 720p
const DEFAULT_LABELS = ['FINAL', 'CLAY', 'WIRE'];

const args = process.argv.slice(2);
const takeOption = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const takeSwitch = name => { const i = args.indexOf(name); if (i < 0) return false; args.splice(i, 1); return true; };
const labelsArg = takeOption('--labels', null);
const xfade = Number(takeOption('--xfade', 0.6));
const transition = takeOption('--transition', 'wipeleft');
const segArg = takeOption('--seg', null);
const corner = takeOption('--corner', 'bl');
const continuous = takeSwitch('--continuous');
const out = args.pop();
const inputs = args;
if (inputs.length < 2 || !out) {
  console.error('usage: breakdown.mjs <final.mp4> <clay.mp4> <wire.mp4> <out.mp4> [--labels A,B,C] [--xfade S] [--transition wipeleft] [--seg S] [--continuous] [--corner bl]');
  process.exit(2);
}
const labels = labelsArg ? labelsArg.split(',') : inputs.map((_, i) => DEFAULT_LABELS[i] ?? `PASS ${i + 1}`);

const tmp = mkdtempSync(join(tmpdir(), 'astra-breakdown-'));
try {
  const infos = inputs.map(file => {
    const info = mediaInfo(file);
    if (!info.video) throw new Error(`${file} has no video stream`);
    return info.video;
  });
  const { width: W, height: H, fps } = infos[0];

  // Source window [start, end] of each segment.
  let windows;
  if (continuous) {
    const total = Math.min(...infos.map(v => v.duration));
    const part = total / inputs.length;
    windows = inputs.map((_, i) => [Math.max(0, i * part - xfade / 2), Math.min(total, (i + 1) * part + xfade / 2)]);
  } else {
    windows = infos.map(v => [0, segArg ? Math.min(Number(segArg), v.duration) : v.duration]);
  }
  const lengths = windows.map(([a, b]) => b - a);
  if (lengths.some(len => len <= xfade)) throw new Error(`every segment must be longer than --xfade ${xfade}s`);

  const scale = Math.max(2, Math.round((H / 720) * LABEL_SCALE_PER_720));
  const margin = Math.round(W * LABEL_MARGIN);
  const labelInputs = labels.map((text, i) => {
    const label = renderLabel(text, { scale });
    const file = join(tmp, `label${i}.png`);
    ffmpeg(['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${label.width}x${label.height}`, '-i', '-', '-frames:v', '1', file], { input: label.rgba });
    return file;
  });
  const position = {
    bl: [`${margin}`, `H-h-${margin}`], br: [`W-w-${margin}`, `H-h-${margin}`],
    tl: [`${margin}`, `${margin}`], tr: [`W-w-${margin}`, `${margin}`],
  }[corner];
  if (!position) throw new Error(`--corner must be bl, br, tl or tr`);

  const n = inputs.length;
  const graph = [];
  inputs.forEach((_, i) => {
    const [start, end] = windows[i];
    graph.push(`[${i}:v]trim=start=${start}:end=${end},setpts=PTS-STARTPTS,` +
      `scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2,` +
      `fps=${fps},setsar=1,format=yuv420p[v${i}]`);
    graph.push(`[v${i}][${n + i}:v]overlay=${position[0]}:${position[1]}:format=auto,format=yuv420p[s${i}]`);
  });
  let previous = 's0';
  let offset = 0;
  for (let i = 1; i < n; i++) {
    offset += lengths[i - 1] - xfade;
    const label = i === n - 1 ? 'out' : `x${i}`;
    graph.push(`[${previous}][s${i}]xfade=transition=${transition}:duration=${xfade}:offset=${offset.toFixed(4)}[${label}]`);
    previous = label;
  }

  ffmpeg([...inputs.flatMap(f => ['-i', f]), ...labelInputs.flatMap(f => ['-i', f]),
    '-filter_complex', graph.join(';'), '-map', '[out]', '-an',
    '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', String(fps), '-movflags', '+faststart', out]);

  const result = mediaInfo(out).video;
  console.log(`saved ${out}  ${result.width}x${result.height} ${fmt(result.fps, 2)} fps ${fmt(result.duration, 2)} s`);
  let cursor = 0;
  windows.forEach(([a, b], i) => {
    console.log(`  ${labels[i].padEnd(8)} ${fmt(cursor, 2)}s  (source ${fmt(a, 2)}–${fmt(b, 2)} s of ${inputs[i]})`);
    cursor += lengths[i] - xfade;
  });
  console.log(`  transitions: ${transition}, ${xfade}s`);
} catch (error) {
  console.error(`breakdown: ${error.message}`);
  process.exitCode = 1;
} finally { rmSync(tmp, { recursive: true, force: true }); }
~~~~~~~~

#### `tools/compare.mjs`

~~~~~~~~js file=tools/compare.mjs sha256=e74c770b0cec376f6f810c7cfcc2132586f2312a332660953c1580602dd169f3
// Structural similarity between two frames. SSIM ≥ 0.99 counts as "the same picture".
// Usage: node tools/compare.mjs <a.png> <b.png> [threshold=0.99]
import { spawnSync } from 'node:child_process';

const [a, b, threshold = '0.99'] = process.argv.slice(2);
if (!a || !b) { console.error('usage: compare.mjs <a.png> <b.png> [threshold]'); process.exit(2); }

const run = spawnSync('ffmpeg', ['-hide_banner', '-i', a, '-i', b, '-lavfi', 'ssim', '-f', 'null', '-'], { encoding: 'utf8' });
const match = run.stderr.match(/All:([\d.]+)/);
if (!match) { console.error(run.stderr.trim().split('\n').slice(-5).join('\n')); process.exit(1); }

const ssim = Number(match[1]);
const pass = ssim >= Number(threshold);
console.log(`${pass ? 'PASS' : 'FAIL'}  SSIM=${ssim.toFixed(5)}  ${a}  vs  ${b}`);
process.exit(pass ? 0 : 1);
~~~~~~~~

#### `tools/contact-sheet.mjs`

~~~~~~~~js file=tools/contact-sheet.mjs sha256=624f5e05774b79f3fc8eeb50fb16750195f35808149128558ea3d3989e418a61
// Contact sheet: rows = frames sorted by t, columns = one directory each (for side-by-side review).
// Usage: node tools/contact-sheet.mjs <out.png> <framesDir> [framesDir...]
// Frames are files named like frame-t<seconds>.png.
import { readdirSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';

const [out, ...dirs] = process.argv.slice(2);
if (!out || dirs.length === 0) { console.error('usage: contact-sheet.mjs <out.png> <framesDir> [framesDir...]'); process.exit(2); }

const timeOf = f => Number(f.match(/-t([\d.]+)\.png$/)?.[1]);
const framesIn = d => readdirSync(d).filter(f => /-t[\d.]+\.png$/.test(f)).sort((a, b) => timeOf(a) - timeOf(b));

const times = framesIn(dirs[0]).map(timeOf);
if (times.length === 0) { console.error(`no frame-t*.png in ${dirs[0]}`); process.exit(1); }

const CELL_W = 640, CELL_H = 360, GAP = 6, GAP_COLOR = '0x2a2a3a';
const inputs = [];
let filter = '';
let index = 0;
const rows = [];
times.forEach((t, row) => {
  const cells = [];
  for (const d of dirs) {
    const file = framesIn(d).find(f => timeOf(f) === t);
    if (!file) { console.error(`missing t=${t} in ${d}`); process.exit(1); }
    inputs.push('-i', join(d, file));
    filter += `[${index}:v]scale=${CELL_W}:${CELL_H},pad=iw+${GAP}:ih+${GAP}:0:0:color=${GAP_COLOR}[c${index}];`;
    cells.push(`[c${index}]`);
    index++;
  }
  if (cells.length > 1) { filter += `${cells.join('')}hstack=inputs=${cells.length}[r${row}];`; }
  else { filter += `${cells[0]}null[r${row}];`; }
  rows.push(`[r${row}]`);
});
filter += rows.length > 1 ? `${rows.join('')}vstack=inputs=${rows.length}` : `${rows[0]}null`;

mkdirSync(dirname(out), { recursive: true });
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', filter, '-frames:v', '1', out]);
console.log(`saved ${out}  (rows t = ${times.join(', ')}; columns = ${dirs.join(' | ')})`);
~~~~~~~~

#### `tools/lib/bitmap-font.mjs`

~~~~~~~~js file=tools/lib/bitmap-font.mjs sha256=858e2549f17aab2050d0a9dba69abe33572d204c9138febdc687ceee3625cdb0
// Tiny 5×7 bitmap font → RGBA label images, so labels work with any ffmpeg build
// (drawtext needs libfreetype, which many builds, including Homebrew's, lack).
const GLYPHS = {
  A: ['01110', '10001', '10001', '11111', '10001', '10001', '10001'],
  B: ['11110', '10001', '10001', '11110', '10001', '10001', '11110'],
  C: ['01110', '10001', '10000', '10000', '10000', '10001', '01110'],
  D: ['11110', '10001', '10001', '10001', '10001', '10001', '11110'],
  E: ['11111', '10000', '10000', '11110', '10000', '10000', '11111'],
  F: ['11111', '10000', '10000', '11110', '10000', '10000', '10000'],
  G: ['01110', '10001', '10000', '10111', '10001', '10001', '01111'],
  H: ['10001', '10001', '10001', '11111', '10001', '10001', '10001'],
  I: ['01110', '00100', '00100', '00100', '00100', '00100', '01110'],
  J: ['00111', '00010', '00010', '00010', '00010', '10010', '01100'],
  K: ['10001', '10010', '10100', '11000', '10100', '10010', '10001'],
  L: ['10000', '10000', '10000', '10000', '10000', '10000', '11111'],
  M: ['10001', '11011', '10101', '10101', '10001', '10001', '10001'],
  N: ['10001', '10001', '11001', '10101', '10011', '10001', '10001'],
  O: ['01110', '10001', '10001', '10001', '10001', '10001', '01110'],
  P: ['11110', '10001', '10001', '11110', '10000', '10000', '10000'],
  Q: ['01110', '10001', '10001', '10001', '10101', '10010', '01101'],
  R: ['11110', '10001', '10001', '11110', '10100', '10010', '10001'],
  S: ['01111', '10000', '10000', '01110', '00001', '00001', '11110'],
  T: ['11111', '00100', '00100', '00100', '00100', '00100', '00100'],
  U: ['10001', '10001', '10001', '10001', '10001', '10001', '01110'],
  V: ['10001', '10001', '10001', '10001', '10001', '01010', '00100'],
  W: ['10001', '10001', '10001', '10101', '10101', '10101', '01010'],
  X: ['10001', '10001', '01010', '00100', '01010', '10001', '10001'],
  Y: ['10001', '10001', '01010', '00100', '00100', '00100', '00100'],
  Z: ['11111', '00001', '00010', '00100', '01000', '10000', '11111'],
  0: ['01110', '10001', '10011', '10101', '11001', '10001', '01110'],
  1: ['00100', '01100', '00100', '00100', '00100', '00100', '01110'],
  2: ['01110', '10001', '00001', '00010', '00100', '01000', '11111'],
  3: ['11111', '00010', '00100', '00010', '00001', '10001', '01110'],
  4: ['00010', '00110', '01010', '10010', '11111', '00010', '00010'],
  5: ['11111', '10000', '11110', '00001', '00001', '10001', '01110'],
  6: ['00110', '01000', '10000', '11110', '10001', '10001', '01110'],
  7: ['11111', '00001', '00010', '00100', '01000', '01000', '01000'],
  8: ['01110', '10001', '10001', '01110', '10001', '10001', '01110'],
  9: ['01110', '10001', '10001', '01111', '00001', '00010', '01100'],
  ' ': ['00000', '00000', '00000', '00000', '00000', '00000', '00000'],
  '-': ['00000', '00000', '00000', '11111', '00000', '00000', '00000'],
  '.': ['00000', '00000', '00000', '00000', '00000', '01100', '01100'],
  ':': ['00000', '01100', '01100', '00000', '01100', '01100', '00000'],
  '/': ['00001', '00001', '00010', '00100', '01000', '10000', '10000'],
  '+': ['00000', '00100', '00100', '11111', '00100', '00100', '00000'],
  '#': ['01010', '01010', '11111', '01010', '11111', '01010', '01010'],
};
const GLYPH_W = 5;
const GLYPH_H = 7;

// Returns { width, height, rgba } — text on a translucent dark box.
export function renderLabel(text, { scale = 3, padding = 2, spacing = 1, color = [240, 240, 245, 255], box = [10, 10, 14, 170] } = {}) {
  const chars = [...String(text).toUpperCase()].map(ch => GLYPHS[ch] ?? GLYPHS[' ']);
  const cell = (GLYPH_W + spacing) * scale;
  const width = chars.length * cell - spacing * scale + 2 * padding * scale;
  const height = GLYPH_H * scale + 2 * padding * scale;
  const rgba = Buffer.alloc(width * height * 4);
  for (let i = 0; i < width * height; i++) rgba.set(box, i * 4);
  chars.forEach((rows, index) => {
    const left = padding * scale + index * cell;
    rows.forEach((bits, row) => {
      for (let col = 0; col < GLYPH_W; col++) {
        if (bits[col] !== '1') continue;
        for (let dy = 0; dy < scale; dy++) {
          for (let dx = 0; dx < scale; dx++) {
            const x = left + col * scale + dx;
            const y = padding * scale + row * scale + dy;
            rgba.set(color, (y * width + x) * 4);
          }
        }
      }
    });
  });
  return { width, height, rgba };
}
~~~~~~~~

#### `tools/lib/media.mjs`

~~~~~~~~js file=tools/lib/media.mjs sha256=6845949e4dc4772be18a16e7eda6be849bb10a48e528d8b1c5a958bc67da381d
// Shared helpers for the media tools: run ffmpeg/ffprobe/python cross-platform, read stream info.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { basename, dirname, extname, join } from 'node:path';

// Run a command, fail loudly with its stderr tail. Returns stdout (string, or Buffer with { binary }).
export function run(command, args, { binary = false, input = undefined, maxBuffer = 1 << 30 } = {}) {
  const result = spawnSync(command, args, { encoding: binary ? 'buffer' : 'utf8', maxBuffer, input });
  if (result.error) throw new Error(`${command}: ${result.error.message}`);
  if (result.status !== 0) {
    const stderr = String(result.stderr ?? '').trim().split('\n').slice(-8).join('\n');
    throw new Error(`${command} exited ${result.status}\n${stderr}`);
  }
  return result.stdout;
}

export const ffmpeg = (args, opts) => run('ffmpeg', ['-hide_banner', '-y', '-loglevel', 'error', ...args], opts);

export function probe(file) {
  if (!existsSync(file)) throw new Error(`no such file: ${file}`);
  return JSON.parse(run('ffprobe', ['-v', 'error', '-show_format', '-show_streams', '-of', 'json', file]));
}

const ratio = value => {
  if (!value || value === '0/0') return null;
  const [num, den] = String(value).split('/').map(Number);
  return den ? num / den : num;
};

// Summary of the first video stream and first audio stream.
export function mediaInfo(file, { countFrames = true } = {}) {
  const data = probe(file);
  const video = data.streams.find(s => s.codec_type === 'video' && !s.disposition?.attached_pic);
  const audio = data.streams.find(s => s.codec_type === 'audio');
  const info = { file, format: data.format.format_name, duration: Number(data.format.duration ?? 0), size: Number(data.format.size ?? 0), video: null, audio: null };
  if (video) {
    let frames = Number(video.nb_frames ?? NaN);
    if (!Number.isFinite(frames) && countFrames) {
      const counted = JSON.parse(run('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-count_packets',
        '-show_entries', 'stream=nb_read_packets', '-of', 'json', file]));
      frames = Number(counted.streams?.[0]?.nb_read_packets ?? NaN);
    }
    info.video = {
      codec: video.codec_name, width: video.width, height: video.height, pixFmt: video.pix_fmt,
      fps: ratio(video.avg_frame_rate) ?? ratio(video.r_frame_rate), rFps: ratio(video.r_frame_rate),
      frames, duration: Number(video.duration ?? info.duration), bitrate: Number(video.bit_rate ?? 0),
    };
  }
  if (audio) {
    info.audio = {
      codec: audio.codec_name, sampleRate: Number(audio.sample_rate), channels: audio.channels,
      layout: audio.channel_layout, duration: Number(audio.duration ?? info.duration), bitrate: Number(audio.bit_rate ?? 0),
    };
  }
  return info;
}

// <dir>/<name>.<suffix> next to the input file.
export function sibling(file, suffix) {
  return join(dirname(file), `${basename(file, extname(file))}.${suffix}`);
}

// Scale filter that keeps aspect and caps the long side (even dimensions for encoders).
export const capLongSide = max =>
  `scale='if(gte(iw,ih),min(${max},iw),-2)':'if(gte(iw,ih),-2,min(${max},ih))'`;

// First Python that has numpy (env PYTHON wins). Windows usually has `py -3` or `python`.
export function findPython() {
  const candidates = [process.env.PYTHON && [process.env.PYTHON], ['python3'], ['python'], ['py', '-3']].filter(Boolean);
  let fallback = null;
  for (const [command, ...prefix] of candidates) {
    const probeRun = spawnSync(command, [...prefix, '-c', 'import sys, numpy; print(sys.version.split()[0], numpy.__version__)'], { encoding: 'utf8' });
    if (probeRun.status === 0) {
      const [version, numpy] = probeRun.stdout.trim().split(' ');
      return { command, prefix, version, numpy };
    }
    const bare = spawnSync(command, [...prefix, '--version'], { encoding: 'utf8' });
    if (!fallback && bare.status === 0) fallback = { command, prefix, version: (bare.stdout || bare.stderr).trim().split(' ')[1], numpy: null };
  }
  return fallback;
}

export const fmt = (value, digits = 3) => (Number.isFinite(value) ? Number(value).toFixed(digits) : 'n/a');
~~~~~~~~

#### `tools/loopcheck.mjs`

~~~~~~~~js file=tools/loopcheck.mjs sha256=d5e81390b0a955e65bde225bce9246411203e6c0e2f81002fc786cdbd83ce290
// Seamless-loop check (playbook: render F…F+N, export F…F+N−1, frame F+N must equal frame F).
// Usage: node tools/loopcheck.mjs <frames_dir | video> [--n N | --seconds S --fps R] [--f F]
//        [--ssim 0.99] [--velocity 2.0]
//
// Position: SSIM(frame F+N, frame F) ≥ --ssim. Needs frame F+N in the input (render one extra
//   frame). If the input ends at F+N−1 (an exported loop), the position check is skipped.
// Velocity: frame deltas d_i = x[i+1] − x[i] (gray, 320 px wide). Across the exported seam the
//   viewer sees x[F+N−1] → x[F]; its change of delta, mean|Δd| at the seam, is compared with the
//   median mean|Δd| inside the loop. Ratio ≤ --velocity passes.
// Step: the size of the seam step |x[F] − x[F+N−1]| against its neighbour steps. Much larger =
//   a jump, near zero while things move = a duplicated frame. The jump limit adapts to how much
//   neighbouring steps differ inside the loop (p95 of step-to-step ratios, at least 1.5).
// Default N: the whole input is one exported loop (N = frame count − F).
import { mkdtempSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { ffmpeg, mediaInfo, fmt } from './lib/media.mjs';

const ANALYSIS_WIDTH = 320;
const NOISE_FLOOR = 0.5; // gray levels: below this the inside motion counts as "static"
const HOLD_RATIO = 0.3;  // seam step this much smaller than its neighbours = duplicated frame
const JUMP_RATIO = 1.5;  // seam step this much larger than its neighbours = jump (or the inside p95, if larger)

const args = process.argv.slice(2);
const takeOption = (name, fallback = null) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
let n = takeOption('--n');
const seconds = takeOption('--seconds');
const fps = takeOption('--fps');
const start = Number(takeOption('--f', 0));
const ssimThreshold = Number(takeOption('--ssim', 0.99));
const velocityThreshold = Number(takeOption('--velocity', 2.0));
const [input] = args;
if (!input) { console.error('usage: loopcheck.mjs <frames_dir|video> [--n N | --seconds S --fps R] [--f F] [--ssim 0.99] [--velocity 2]'); process.exit(2); }
if (!n && seconds && fps) n = Math.round(Number(seconds) * Number(fps));

const IMAGE = /\.(png|jpe?g|webp|bmp|tiff?|exr)$/i;
const natural = (a, b) => a.localeCompare(b, undefined, { numeric: true });

function loadFrames(path) {
  const isDir = statSync(path).isDirectory();
  let source = path;
  let files = null;
  let concatArgs = [];
  const tmp = mkdtempSync(join(tmpdir(), 'astra-loop-'));
  if (isDir) {
    files = readdirSync(path).filter(f => IMAGE.test(f)).sort(natural).map(f => join(path, f));
    if (files.length < 3) throw new Error(`need at least 3 frames in ${path}`);
    const list = join(tmp, 'frames.txt');
    writeFileSync(list, files.map(f => `file '${resolve(f).replaceAll('\\', '/').replaceAll("'", "'\\''")}'\nduration 1`).join('\n') + '\n');
    concatArgs = ['-f', 'concat', '-safe', '0'];
    source = list;
  }
  const first = mediaInfo(isDir ? files[0] : path, { countFrames: false }).video;
  const width = ANALYSIS_WIDTH;
  const height = Math.max(2, Math.round((first.height * width) / first.width / 2) * 2);
  const raw = ffmpeg([...concatArgs, '-i', source, '-vf', `scale=${width}:${height}:flags=area,format=gray`,
    '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { binary: true });
  const size = width * height;
  const frames = [];
  for (let offset = 0; offset + size <= raw.length; offset += size) frames.push(raw.subarray(offset, offset + size));
  return { frames, files, isDir, tmp, width, height };
}

const meanAbs = (a, b) => { let sum = 0; for (let i = 0; i < a.length; i++) sum += Math.abs(a[i] - b[i]); return sum / a.length; };
// mean | (c − b) − (b′ − a) | for deltas (a→b) and (b′→c) — "change of velocity".
const deltaChange = (a, b, b2, c) => { let sum = 0; for (let i = 0; i < a.length; i++) sum += Math.abs((c[i] - b2[i]) - (b[i] - a[i])); return sum / a.length; };
const percentile = (values, q) => { const s = [...values].sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(q * s.length))] : NaN; };
const median = values => percentile(values, 0.5);

// SSIM of two frames at full resolution (ffmpeg prints it on stderr).
function ssimFiles(a, b) {
  const out = spawnSync('ffmpeg', ['-hide_banner', '-i', a, '-i', b, '-lavfi', 'ssim', '-f', 'null', '-'], { encoding: 'utf8' });
  const match = out.stderr.match(/All:([\d.]+)/);
  if (!match) throw new Error('ssim failed: ' + out.stderr.trim().split('\n').slice(-3).join(' '));
  return Number(match[1]);
}

function ssimOf(loaded, i, j) {
  if (loaded.isDir) return ssimFiles(loaded.files[i], loaded.files[j]);
  const a = join(loaded.tmp, 'a.png');
  const b = join(loaded.tmp, 'b.png');
  ffmpeg(['-i', input, '-vf', `select=eq(n\\,${i})`, '-fps_mode', 'passthrough', '-frames:v', '1', a]);
  ffmpeg(['-i', input, '-vf', `select=eq(n\\,${j})`, '-fps_mode', 'passthrough', '-frames:v', '1', b]);
  return ssimFiles(a, b);
}

let loaded;
try {
  loaded = loadFrames(input);
  const { frames } = loaded;
  const count = frames.length;
  const N = n ? Number(n) : count - start;
  const F = start;
  if (N < 4 || F + N - 1 >= count) throw new Error(`need frames ${F}…${F + N - 1}, input has ${count}`);
  const hasEnd = F + N < count;
  const x = i => frames[i];
  const last = F + N - 1;

  // Inside the loop: change of delta for every consecutive pair that does not touch the seam.
  const inside = [];
  for (let i = F; i + 2 <= last; i++) inside.push(deltaChange(x(i), x(i + 1), x(i + 1), x(i + 2)));
  const insideMedian = median(inside);
  // Across the seam the viewer sees …x[last−1] → x[last] → x[F] → x[F+1]…
  const seamIn = deltaChange(x(last - 1), x(last), x(last), x(F));
  const seamOut = deltaChange(x(last), x(F), x(F), x(F + 1));
  const seamVelocity = Math.max(seamIn, seamOut);
  const velocityRatio = seamVelocity / Math.max(insideMedian, NOISE_FLOOR);

  const seamStep = meanAbs(x(last), x(F));
  const neighbourSteps = [meanAbs(x(last - 1), x(last)), meanAbs(x(F), x(F + 1))];
  const neighbourStep = (neighbourSteps[0] + neighbourSteps[1]) / 2;
  const hold = neighbourStep > NOISE_FLOOR && seamStep < HOLD_RATIO * neighbourStep;
  const steps = [];
  for (let i = F; i < last; i++) steps.push(meanAbs(x(i), x(i + 1)));
  const stepRatios = [];
  for (let i = 0; i + 1 < steps.length; i++) {
    const [a, b] = [Math.max(steps[i], NOISE_FLOOR), Math.max(steps[i + 1], NOISE_FLOOR)];
    stepRatios.push(Math.max(a / b, b / a));
  }
  const jumpLimit = Math.max(JUMP_RATIO, percentile(stepRatios, 0.95));
  const stepRatio = seamStep / Math.max(neighbourStep, NOISE_FLOOR);
  const jump = stepRatio > jumpLimit;

  const ssim = hasEnd ? ssimOf(loaded, F + N, F) : null;
  const positionPass = ssim === null ? null : ssim >= ssimThreshold;
  const velocityPass = velocityRatio <= velocityThreshold;
  const stepPass = !hold && !jump;
  const pass = (positionPass ?? true) && velocityPass && stepPass;

  console.log(`# loopcheck ${input}`);
  console.log(`frames ${count}, loop F=${F} N=${N} (exported ${F}…${last}${hasEnd ? `, check frame ${F + N} present` : ', no frame F+N: exported-loop mode'})${n ? '' : '  [N defaulted to whole input]'}`);
  console.log(`position  ${ssim === null ? 'skipped (render one extra frame F+N to check it)' : `SSIM(F+N, F) = ${fmt(ssim, 5)}  threshold ≥ ${ssimThreshold}  ${positionPass ? 'PASS' : 'FAIL'}`}`);
  console.log(`velocity  seam Δd ${fmt(seamVelocity, 2)} vs inside median ${fmt(insideMedian, 2)} (p90 ${fmt(percentile(inside, 0.9), 2)}) → ratio ${fmt(velocityRatio, 2)}  threshold ≤ ${velocityThreshold}  ${velocityPass ? 'PASS' : 'FAIL'}`);
  console.log(`step      seam step ${fmt(seamStep, 2)} vs neighbours ${fmt(neighbourSteps[0], 2)} / ${fmt(neighbourSteps[1], 2)} gray levels → ratio ${fmt(stepRatio, 2)}  ` +
    `allowed ${HOLD_RATIO}…${fmt(jumpLimit, 2)}  ${stepPass ? 'PASS' : 'FAIL'}` +
    (hold ? '  ← duplicated frame at the seam (exported F+N too?)' : jump ? '  ← jump at the seam' : ''));
  console.log(pass ? 'PASS' : 'FAIL');
  process.exitCode = pass ? 0 : 1;
} catch (error) {
  console.error(`loopcheck: ${error.message}`);
  process.exitCode = 1;
} finally {
  if (loaded?.tmp) rmSync(loaded.tmp, { recursive: true, force: true });
}
~~~~~~~~

#### `tools/mux.mjs`

~~~~~~~~js file=tools/mux.mjs sha256=c433b5f33c9cd44f5880ea63c00aff6596e37abb07673da3cedf2a668ceae54e
// Put a WAV (or any audio) under an MP4: video stream copied untouched, audio → AAC 192k 48 kHz.
// Usage: node tools/mux.mjs <video.mp4> <audio.wav> <out.mp4> [--offset S]
// Output length is always the video length: longer audio is cut, shorter audio is padded with silence.
import { mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { ffmpeg, mediaInfo, fmt } from './lib/media.mjs';

const args = process.argv.slice(2);
const offsetAt = args.indexOf('--offset');
const offset = offsetAt >= 0 ? Number(args.splice(offsetAt, 2)[1]) : 0;
const [video, audio, out] = args;
if (!video || !audio || !out) { console.error('usage: mux.mjs <video.mp4> <audio.wav> <out.mp4> [--offset S]'); process.exit(2); }
if (resolve(out) === resolve(video)) { console.error('out must differ from the input video'); process.exit(2); }

try {
  const source = mediaInfo(video);
  const sound = mediaInfo(audio);
  if (!source.video) throw new Error(`${video} has no video stream`);
  if (!sound.audio) throw new Error(`${audio} has no audio stream`);
  const length = source.video.duration || source.duration;

  // adelay/atrim place the audio; apad + -t make it exactly as long as the picture.
  const filters = [];
  if (offset > 0) filters.push(`adelay=${Math.round(offset * 1000)}:all=1`);
  if (offset < 0) filters.push(`atrim=start=${-offset}`, 'asetpts=PTS-STARTPTS');
  filters.push('apad', `atrim=0:${length}`);

  mkdirSync(dirname(resolve(out)), { recursive: true });
  ffmpeg(['-i', video, '-i', audio, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
    '-af', filters.join(','), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
    '-t', String(length), '-movflags', '+faststart', out]);

  const result = mediaInfo(out);
  const drift = Math.abs((result.audio?.duration ?? 0) - result.video.duration);
  console.log(`saved ${out}`);
  console.log(`  video ${source.video.width}x${source.video.height} ${fmt(source.video.fps, 2)} fps ${fmt(length)} s (stream copy)`);
  console.log(`  audio ${fmt(sound.audio.duration)} s in → ${result.audio.codec} ${result.audio.sampleRate} Hz ${fmt(result.audio.duration)} s out` +
    (sound.audio.duration > length + 0.01 ? '  (cut to video)' : sound.audio.duration < length - 0.01 ? '  (padded with silence)' : ''));
  if (drift > 1 / (source.video.fps || 30)) console.warn(`  warning: audio/video length differ by ${fmt(drift)} s`);
} catch (error) { console.error(`mux: ${error.message}`); process.exit(1); }
~~~~~~~~

#### `tools/new-shot.mjs`

~~~~~~~~js file=tools/new-shot.mjs sha256=f9580fd0f6b6b96c0a908cded897ba9d0bd01ed375da24509159e176b2f2f97e
// Scaffold a project (docs) and a shot (code + renders dir) from templates.
// Usage: node tools/new-shot.mjs <project> <shot>
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [project, shot] = process.argv.slice(2);
const SLUG = /^[a-z0-9][a-z0-9-]*$/;
if (!project || !shot || !SLUG.test(project) || !SLUG.test(shot)) {
  console.error('usage: new-shot.mjs <project> <shot>   (lowercase, digits, dashes)');
  process.exit(2);
}

const fill = dir => {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    const text = readFileSync(p, 'utf8');
    writeFileSync(p, text.replaceAll('{{PROJECT}}', project).replaceAll('{{SHOT}}', shot));
  }
};

const docs = join('projects', project);
if (!existsSync(docs)) {
  cpSync(join('projects', '_template'), docs, { recursive: true });
  fill(docs);
  console.log(`created ${docs}/ (BRIEF, STORYBOARD, DECISIONS)`);
}

const code = join('threejs', project, shot);
if (existsSync(code)) { console.error(`${code} already exists`); process.exit(1); }
cpSync(join('threejs', '_template'), code, { recursive: true });
fill(code);
mkdirSync(join('renders', project, shot), { recursive: true });
console.log(`created ${code}/ and renders/${project}/${shot}/`);
console.log(`preview: npm run dev  →  http://localhost:5173/${project}/${shot}/`);
~~~~~~~~

#### `tools/phone.mjs`

~~~~~~~~js file=tools/phone.mjs sha256=ab7411ad4b2b8e643e0a84ad1160a07af47305ecfe25e271b047df0dd445cc05
// Phone-size check: how the video reads at 360 px wide, plus contact sheets for silhouettes.
// Usage: node tools/phone.mjs <video> [--width 360] [--tiles 12] [--cols 4]
// Writes next to the video:
//   <name>.phone.mp4        downscaled copy (audio kept)
//   <name>.phone-sheet.png  evenly spaced frames at phone size
//   <name>.phone-sil.png    the same frames as a mask: white = differs from the background
//                           (luma estimated from the first frame's corners), black = background.
//                           Does the silhouette still read with no color and no texture?
// --sil-threshold L: luma distance (0–255) that counts as "not background" (default 14).
import { ffmpeg, mediaInfo, sibling, fmt } from './lib/media.mjs';

const GAP = 4;
const CORNER = 16; // px square sampled in each corner of the first frame to estimate background luma

const args = process.argv.slice(2);
const takeOption = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const width = Number(takeOption('--width', 360));
const tiles = Number(takeOption('--tiles', 12));
const cols = Number(takeOption('--cols', 4));
const silThreshold = Number(takeOption('--sil-threshold', 14));
const [file] = args;
if (!file) { console.error('usage: phone.mjs <video> [--width 360] [--tiles 12] [--cols 4]'); process.exit(2); }

// Median luma of the four corner patches of frame 0.
function backgroundLuma(video, { width: w, height: h }) {
  const crops = [[0, 0], [w - CORNER, 0], [0, h - CORNER], [w - CORNER, h - CORNER]]
    .map(([x, y], k) => `[0:v]crop=${CORNER}:${CORNER}:${x}:${y}[c${k}]`).join(';');
  const raw = ffmpeg(['-i', video, '-filter_complex', `${crops};[c0][c1][c2][c3]hstack=4,format=gray`,
    '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { binary: true });
  const values = [...raw].sort((a, b) => a - b);
  return values[Math.floor(values.length / 2)];
}

try {
  const info = mediaInfo(file);
  if (!info.video) throw new Error(`${file} has no video stream`);
  const { frames, fps, duration } = info.video;
  const rows = Math.ceil(tiles / cols);
  const step = Math.max(1, Math.floor((frames - 1) / Math.max(1, tiles - 1))); // first … near-last frame
  const scale = `scale=${width}:-2:flags=area`;

  const phone = sibling(file, 'phone.mp4');
  ffmpeg(['-i', file, '-vf', scale, '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p',
    ...(info.audio ? ['-c:a', 'aac', '-b:a', '128k'] : ['-an']), '-movflags', '+faststart', phone]);

  // Every `step`-th frame, tiled; frame numbers kept in the log so a note can cite them.
  const pick = `select='not(mod(n\\,${step}))',${scale}`;
  const tile = `tile=${cols}x${rows}:padding=${GAP}:margin=${GAP}:color=0x202024`;
  const sheet = sibling(file, 'phone-sheet.png');
  const sil = sibling(file, 'phone-sil.png');
  ffmpeg(['-i', file, '-vf', `${pick},${tile}`, '-fps_mode', 'vfr', '-frames:v', '1', sheet]);
  const background = backgroundLuma(file, info.video);
  const mask = `format=gray,lut=y='if(gt(abs(val-${background})\\,${silThreshold})\\,255\\,0)'`;
  ffmpeg(['-i', file, '-vf', `${pick},${mask},${tile}`, '-fps_mode', 'vfr', '-frames:v', '1', sil]);

  const picked = Array.from({ length: Math.min(tiles, Math.ceil(frames / step)) }, (_, k) => k * step);
  console.log(`saved ${phone}  (${width} px wide)`);
  console.log(`saved ${sheet}`);
  console.log(`saved ${sil}  (background luma ${background}, threshold ±${silThreshold})`);
  console.log(`tiles ${cols}x${rows}, frames ${picked.join(', ')}  (t = ${picked.map(f => fmt(f / fps, 2)).join(', ')} s of ${fmt(duration, 2)})`);
  console.log('check: silhouette reads, horizon level, contacts with the floor, what glossy surfaces reflect');
} catch (error) { console.error(`phone: ${error.message}`); process.exit(1); }
~~~~~~~~

#### `tools/probe.mjs`

~~~~~~~~js file=tools/probe.mjs sha256=4526324fc6d491d070f4826737460cf3aded928a6f16170cbd2a01b1d22df48a
// ffprobe report + first/last frame check for a delivered video.
// Usage: node tools/probe.mjs <video> [--json] [--expect-fps N] [--expect-dur S] [--expect-size WxH]
// Writes <name>.first.jpg and <name>.last.jpg (long side ≤ 1000 px) next to the video.
// Exit code 1 when a check fails (missing video, odd size, VFR, frame count off, expectations).
import { ffmpeg, mediaInfo, sibling, capLongSide, fmt } from './lib/media.mjs';

const PREVIEW_MAX = 1000;
const args = process.argv.slice(2);
const takeSwitch = name => { const i = args.indexOf(name); if (i < 0) return false; args.splice(i, 1); return true; };
const takeOption = name => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, 2)[1]; };
const asJson = takeSwitch('--json');
const expectFps = takeOption('--expect-fps');
const expectDur = takeOption('--expect-dur');
const expectSize = takeOption('--expect-size');
const [file] = args;
if (!file) { console.error('usage: probe.mjs <video> [--json] [--expect-fps N] [--expect-dur S] [--expect-size WxH]'); process.exit(2); }

try {
  const info = mediaInfo(file);
  const checks = [];
  const check = (ok, text) => checks.push({ ok, text });
  const v = info.video;
  check(!!v, 'has a video stream');
  if (v) {
    const expected = Math.round(v.duration * v.fps);
    check(Math.abs(expected - v.frames) <= 1, `frame count ${v.frames} ≈ duration × fps (${expected})`);
    check(v.width % 2 === 0 && v.height % 2 === 0, `even dimensions ${v.width}x${v.height}`);
    check(!v.rFps || Math.abs(v.rFps - v.fps) < 0.01, `constant frame rate (r ${fmt(v.rFps, 3)} / avg ${fmt(v.fps, 3)})`);
    if (v.pixFmt !== 'yuv420p' && v.codec === 'h264') check(false, `pix_fmt ${v.pixFmt} (yuv420p plays everywhere)`);
    if (expectFps) check(Math.abs(v.fps - Number(expectFps)) < 0.01, `fps ${fmt(v.fps, 3)} = ${expectFps}`);
    if (expectDur) check(Math.abs(v.duration - Number(expectDur)) <= 1 / v.fps, `duration ${fmt(v.duration)} = ${expectDur} s`);
    if (expectSize) check(`${v.width}x${v.height}` === expectSize, `size ${v.width}x${v.height} = ${expectSize}`);
    if (info.audio) check(Math.abs(info.audio.duration - v.duration) <= 1 / v.fps + 0.03, `audio length ${fmt(info.audio.duration)} ≈ video ${fmt(v.duration)}`);

    // First and last decoded frames as small JPEGs for a visual check.
    const first = sibling(file, 'first.jpg');
    const last = sibling(file, 'last.jpg');
    ffmpeg(['-i', file, '-frames:v', '1', '-vf', capLongSide(PREVIEW_MAX), '-q:v', '3', first]);
    // -sseof seeks near the end; -update 1 keeps overwriting so the file ends as the very last frame.
    ffmpeg(['-sseof', String(-Math.min(1, v.duration)), '-i', file, '-vf', capLongSide(PREVIEW_MAX), '-q:v', '3', '-update', '1', last]);
    info.previews = { first, last };
  }
  info.checks = checks;
  info.pass = checks.every(c => c.ok);

  if (asJson) console.log(JSON.stringify(info, null, 2));
  else {
    console.log(`# probe ${file}`);
    console.log(`container  ${info.format}, ${fmt(info.duration)} s, ${(info.size / 1e6).toFixed(2)} MB`);
    if (v) console.log(`video      ${v.codec} ${v.width}x${v.height} ${v.pixFmt}, ${fmt(v.fps, 3)} fps, ${v.frames} frames, ${fmt(v.duration)} s, ${(v.bitrate / 1e6).toFixed(2)} Mb/s`);
    console.log(`audio      ${info.audio ? `yes: ${info.audio.codec} ${info.audio.sampleRate} Hz ${info.audio.channels} ch (${info.audio.layout ?? '?'}), ${fmt(info.audio.duration)} s, ${Math.round(info.audio.bitrate / 1000)} kb/s` : 'no'}`);
    if (info.previews) console.log(`frames     ${info.previews.first}\n           ${info.previews.last}`);
    for (const c of checks) console.log(`${c.ok ? 'ok  ' : 'FAIL'}  ${c.text}`);
    console.log(info.pass ? 'PASS' : 'FAIL');
  }
  process.exit(info.pass ? 0 : 1);
} catch (error) { console.error(`probe: ${error.message}`); process.exit(1); }
~~~~~~~~

#### `tools/py.mjs`

~~~~~~~~js file=tools/py.mjs sha256=62fa68109b4b7b34f26608d4cc9f718702a997f6b66dd76606cde91f8fd64891
// Cross-platform Python launcher for npm scripts: finds python3 / python / py -3 with numpy.
// Usage: node tools/py.mjs <script.py> [args...]      (set PYTHON=... to force an interpreter)
import { spawnSync } from 'node:child_process';
import { findPython } from './lib/media.mjs';

const python = findPython();
if (!python) { console.error('python not found: install Python 3.10+ and `pip install numpy`'); process.exit(1); }
if (!python.numpy) { console.error(`${python.command} ${python.version} has no numpy: run \`${python.command} -m pip install numpy\``); process.exit(1); }
const result = spawnSync(python.command, [...python.prefix, ...process.argv.slice(2)], { stdio: 'inherit' });
process.exit(result.status ?? 1);
~~~~~~~~

#### `tools/render-video.mjs`

~~~~~~~~js file=tools/render-video.mjs sha256=81af928d6e99cc6cdd73bf4e45cb3c3b126770b04175ee7639afcdd1516f3e73
// Render a deterministic ?t= scene to MP4, frame by frame.
// Usage: node tools/render-video.mjs <url> <out.mp4> [duration=5] [fps=30]
import { chromium } from 'playwright';
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';

const [url, out, duration = '5', fps = '30'] = process.argv.slice(2);
if (!url || !out) { console.error('usage: render-video.mjs <url> <out.mp4> [duration] [fps]'); process.exit(2); }
mkdirSync(dirname(out), { recursive: true });
const total = Math.round(Number(duration) * Number(fps));
const dir = mkdtempSync(join(tmpdir(), 'astra-frames-'));

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
const errors = [];
page.on('pageerror', e => errors.push(e.message));

for (let i = 0; i < total; i++) {
  const u = new URL(url); u.searchParams.set('t', (i / Number(fps)).toFixed(4));
  await page.goto(u.href);
  await page.waitForFunction(() => window.__frameReady === true, null, { timeout: 30000 });
  await page.screenshot({ path: join(dir, `f${String(i).padStart(4, '0')}.png`) });
  if (i % 15 === 0) console.log(`frame ${i}/${total}`);
}
await browser.close();
if (errors.length) { console.error('page errors:\n' + errors.join('\n')); process.exit(1); }

execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', fps, '-i', join(dir, 'f%04d.png'),
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-movflags', '+faststart', out]);
rmSync(dir, { recursive: true, force: true });
console.log('saved', out);
~~~~~~~~

#### `tools/screenshot.mjs`

~~~~~~~~js file=tools/screenshot.mjs sha256=1a9071b1a52ce7ff174fa01b2328eca56bd1ed744d84e738e6862435beab46e4
// Usage: npm run shot -- [url] [out.png] [times...]
// Captures a contact sheet of frames so a reviewer agent can check motion.
import { chromium } from 'playwright';
import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const [url = 'http://localhost:5173/', out = 'renders/threejs', ...times] = process.argv.slice(2);
const frames = times.length ? times.map(Number) : [0, 1, 2, 3];
mkdirSync(dirname(out), { recursive: true });

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
const errors = [];
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => m.type() === 'error' && errors.push(m.text()));

for (const t of frames) {
  const u = new URL(url); u.searchParams.set('t', String(t));
  await page.goto(u.href);
  await page.waitForFunction(() => window.__frameReady === true, null, { timeout: 15000 });
  const file = `${out}-t${t}.png`;
  await page.screenshot({ path: file });
  console.log('saved', file);
}
await browser.close();
if (errors.length) { console.error('page errors:\n' + errors.join('\n')); process.exit(1); }
~~~~~~~~

#### `tools/smoke.mjs`

~~~~~~~~js file=tools/smoke.mjs sha256=a3e9c22086dd57dcc70bee0e37753eecc600987b466202629e54508bd8843505
// Pipeline smoke test: which tools exist, and does a 5 s clip make it through every engine?
// Usage: node tools/smoke.mjs [--port 5299] [--fps 30] [--skip threejs,blender]
//
// Three.js (always): Vite → 5 s render of threejs/_template → clay-pass frame → synth sound → mux → probe.
// Blender (if found on PATH, $BLENDER or a known install path): Workbench clay of a demo scene,
//   5 s at 24 fps, 320×180 → MP4 → probe.
// Unreal (detect only): engine path and version, whether an editor is running. Never launched.
// Writes renders/_smoke/REPORT.md (+ the clips). Exit 1 if a test that could run failed.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { findPython, mediaInfo, fmt } from './lib/media.mjs';

const OUT = 'renders/_smoke';
const CLIP_SECONDS = 5;
const BLENDER_FPS = 24;
const args = process.argv.slice(2);
const takeOption = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const port = Number(takeOption('--port', 5299));
const fps = Number(takeOption('--fps', 30));
const skip = new Set(takeOption('--skip', '').split(',').filter(Boolean));
const isWindows = process.platform === 'win32';
const require = createRequire(import.meta.url);

// ---------- detection ----------
const firstLine = text => String(text ?? '').trim().split('\n')[0].trim();
function version(command, versionArgs = ['--version']) {
  const result = spawnSync(command, versionArgs, { encoding: 'utf8', shell: isWindows && !command.includes('\\') && !command.includes('/') });
  if (result.error || result.status !== 0) return null;
  return firstLine(result.stdout || result.stderr);
}

function globDirs(parent, pattern) {
  try { return readdirSync(parent).filter(name => pattern.test(name)).map(name => join(parent, name)); } catch { return []; }
}

function findBlender() {
  const candidates = [process.env.BLENDER, 'blender'];
  if (process.platform === 'darwin') candidates.push('/Applications/Blender.app/Contents/MacOS/Blender');
  if (isWindows) {
    for (const root of ['C:\\Program Files\\Blender Foundation', 'D:\\Program Files\\Blender Foundation', 'D:\\Blender Foundation']) {
      candidates.push(...globDirs(root, /^Blender/).sort().reverse().map(dir => join(dir, 'blender.exe')));
    }
    candidates.push(...globDirs('D:\\', /^Blender/i).map(dir => join(dir, 'blender.exe')));
  }
  for (const candidate of candidates.filter(Boolean)) {
    if (candidate !== 'blender' && !existsSync(candidate)) continue;
    const found = version(candidate);
    if (found) return { path: candidate, version: found };
  }
  return null;
}

function findUnreal() {
  const roots = [process.env.UE_ROOT].filter(Boolean);
  if (process.platform === 'darwin') roots.push(...globDirs('/Users/Shared/Epic Games', /^UE_/));
  if (isWindows) {
    for (const parent of ['C:\\Program Files\\Epic Games', 'D:\\Program Files\\Epic Games', 'D:\\Epic Games', 'D:\\']) roots.push(...globDirs(parent, /^UE_/));
  }
  const engines = [];
  for (const root of roots) {
    const editor = isWindows ? join(root, 'Engine', 'Binaries', 'Win64', 'UnrealEditor.exe')
      : join(root, 'Engine', 'Binaries', 'Mac', 'UnrealEditor.app', 'Contents', 'MacOS', 'UnrealEditor');
    if (!existsSync(editor)) continue;
    let build = '?';
    try {
      const data = JSON.parse(readFileSync(join(root, 'Engine', 'Build', 'Build.version'), 'utf8'));
      build = `${data.MajorVersion}.${data.MinorVersion}.${data.PatchVersion}`;
    } catch { /* version file missing */ }
    engines.push({ root, editor, version: build });
  }
  return engines;
}

function unrealRunning() {
  if (isWindows) {
    const list = spawnSync('tasklist', ['/FO', 'CSV', '/NH'], { encoding: 'utf8' }).stdout ?? '';
    return /UnrealEditor/i.test(list);
  }
  const list = spawnSync('ps', ['-axo', 'comm'], { encoding: 'utf8' }).stdout ?? '';
  return /UnrealEditor/.test(list);
}

// Read node_modules/<name>/package.json directly: some packages (three) do not export it.
function packageVersion(name) {
  try { return JSON.parse(readFileSync(join('node_modules', name, 'package.json'), 'utf8')).version; } catch { return null; }
}

function chromiumStatus() {
  try {
    const { chromium } = require('playwright');
    const path = chromium.executablePath();
    return existsSync(path) ? `ok (${path.split(/[\\/]/).slice(-4, -1).join('/')})` : 'missing: run `npx playwright install chromium`';
  } catch (error) { return `playwright not installed (${error.message.split('\n')[0]})`; }
}

// ---------- helpers ----------
function node(script, scriptArgs) {
  const started = Date.now();
  const result = spawnSync(process.execPath, [script, ...scriptArgs], { encoding: 'utf8', maxBuffer: 1 << 26 });
  const output = `${result.stdout ?? ''}${result.stderr ?? ''}`.trim();
  if (result.status !== 0) throw new Error(`${script} failed:\n${output.split('\n').slice(-6).join('\n')}`);
  return { seconds: (Date.now() - started) / 1000, output };
}

function probeLine(file) {
  const info = mediaInfo(file);
  const v = info.video;
  const a = info.audio ? `${info.audio.codec} ${info.audio.sampleRate} Hz ${info.audio.channels} ch` : 'no audio';
  return `${v.width}x${v.height}, ${fmt(v.fps, 2)} fps, ${v.frames} frames, ${fmt(v.duration, 2)} s, ${a}`;
}

async function waitForServer(url, child, timeoutMs = 20000) {
  const started = Date.now();
  while (Date.now() - started < timeoutMs) {
    if (child.exitCode !== null) throw new Error(`vite exited with code ${child.exitCode} (port ${port} busy?)`);
    try { const response = await fetch(url); if (response.ok) return; } catch { /* not up yet */ }
    await new Promise(r => setTimeout(r, 250));
  }
  throw new Error(`vite did not answer on ${url}`);
}

// ---------- tests ----------
async function testThree(python) {
  const dir = join(OUT, 'threejs');
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  const vite = spawn(process.execPath, [join('node_modules', 'vite', 'bin', 'vite.js'), 'threejs', '--port', String(port), '--strictPort', '--bypass-lock'],
    { stdio: ['ignore', 'pipe', 'pipe'] });
  const steps = [];
  try {
    const url = `http://localhost:${port}/_template/`;
    await waitForServer(url, vite);
    const video = join(dir, 'clip.mp4');
    const render = node('tools/render-video.mjs', [url, video, String(CLIP_SECONDS), String(fps)]);
    steps.push(`render ${CLIP_SECONDS} s @ ${fps} fps: ${fmt(render.seconds, 1)} s wall (${fmt((render.seconds * 1000) / (CLIP_SECONDS * fps), 0)} ms/frame)`);
    const pass = node('tools/screenshot.mjs', [`${url}?pass=clay`, join(dir, 'clay'), '2.5']);
    steps.push(`clay pass frame: ${fmt(pass.seconds, 1)} s → ${join(dir, 'clay-t2.5.png')}`);
    let final = video;
    if (python?.numpy) {
      const cues = join(dir, 'cues.json');
      writeFileSync(cues, JSON.stringify({ duration: CLIP_SECONDS, cues: [
        { t: 0, preset: 'drone', dur: CLIP_SECONDS, gain: -16, fade_in: 0.5, fade_out: 0.5 },
        { t: 1.5, preset: 'riser', dur: 1.5, align: 'end', gain: -8 },
        { t: 1.5, preset: 'hit', gain: -3 },
      ] }, null, 2));
      const wav = join(dir, 'mix.wav');
      const mix = spawnSync(python.command, [...python.prefix, 'tools/sound/mix.py', cues, '--out', wav], { encoding: 'utf8' });
      if (mix.status !== 0) throw new Error(`mix.py failed: ${mix.stderr.trim().split('\n').slice(-3).join(' ')}`);
      steps.push(`sound: ${firstLine(mix.stdout.split('\n').slice(-2).join('\n'))}`);
      final = join(dir, 'clip-sound.mp4');
      node('tools/mux.mjs', [video, wav, final]);
      steps.push(`mux → ${final}`);
    } else steps.push('sound: skipped (python with numpy not found)');
    const probe = node('tools/probe.mjs', [final, '--expect-dur', String(CLIP_SECONDS), '--expect-fps', String(fps)]);
    steps.push(`probe: ${probeLine(final)} — ${probe.output.trim().split('\n').pop()}`);
    return { status: 'PASS', steps, output: final };
  } finally {
    vite.kill();
  }
}

function testBlender(blender) {
  const dir = join(OUT, 'blender');
  rmSync(dir, { recursive: true, force: true });
  const started = Date.now();
  const frames = CLIP_SECONDS * BLENDER_FPS;
  const result = spawnSync(blender.path, ['-b', '--factory-startup', '-P', 'tools/breakdown/blender_passes.py', '--',
    '--demo', '--pass', 'clay', '--out', resolve(dir), '--res', '320x180', '--start', '1', '--end', String(frames), '--video'],
  { encoding: 'utf8', maxBuffer: 1 << 26 });
  const seconds = (Date.now() - started) / 1000;
  const video = join(dir, 'clay.mp4');
  if (result.status !== 0 || !existsSync(video)) {
    throw new Error(`blender failed (${result.status}): ${String(result.stderr || result.stdout).trim().split('\n').slice(-4).join(' ')}`);
  }
  const probe = node('tools/probe.mjs', [video, '--expect-dur', String(CLIP_SECONDS), '--expect-fps', String(BLENDER_FPS)]);
  return { status: 'PASS', output: video, steps: [
    `workbench clay, ${frames} frames 320×180: ${fmt(seconds, 1)} s wall incl. startup (${fmt((seconds * 1000) / frames, 0)} ms/frame)`,
    `probe: ${probeLine(video)} — ${probe.output.trim().split('\n').pop()}`,
  ] };
}

// ---------- run ----------
mkdirSync(OUT, { recursive: true });
const started = new Date();
const python = findPython();
const blender = findBlender();
const unreal = findUnreal();
const ueRunning = unreal.length ? unrealRunning() : false;
const tools = [
  ['node', process.version, process.execPath],
  ['npm', version('npm', ['-v']), ''],
  ['ffmpeg', version('ffmpeg', ['-hide_banner', '-version'])?.replace(/^ffmpeg version /, '').split(' ')[0], ''],
  ['ffprobe', version('ffprobe', ['-hide_banner', '-version'])?.replace(/^ffprobe version /, '').split(' ')[0], ''],
  ['python', python ? `${python.version}${python.numpy ? `, numpy ${python.numpy}` : ', **no numpy**'}` : null, python ? [python.command, ...python.prefix].join(' ') : ''],
  ['three', packageVersion('three'), ''],
  ['vite', packageVersion('vite'), ''],
  ['playwright', packageVersion('playwright'), chromiumStatus()],
  ['blender', blender?.version, blender?.path ?? ''],
  ...(unreal.length ? unreal.map(e => ['unreal', e.version, e.editor]) : [['unreal', null, '']]),
  ['git', version('git')?.replace('git version ', ''), ''],
];

const results = [];
async function attempt(name, available, fn, reason) {
  if (skip.has(name)) { results.push({ name, status: 'SKIP', steps: ['--skip'] }); return; }
  if (!available) { results.push({ name, status: 'N/A', steps: [reason] }); return; }
  const t0 = Date.now();
  try {
    const result = await fn();
    results.push({ name, ...result, seconds: (Date.now() - t0) / 1000 });
  } catch (error) {
    results.push({ name, status: 'FAIL', steps: [error.message], seconds: (Date.now() - t0) / 1000 });
  }
  const last = results.at(-1);
  console.log(`${name}: ${last.status}${last.seconds ? ` (${fmt(last.seconds, 1)} s)` : ''}`);
}

await attempt('threejs', true, () => testThree(python));
await attempt('blender', !!blender, () => testBlender(blender), 'blender not found (PATH, $BLENDER, known install paths)');
results.push({
  name: 'unreal', status: unreal.length ? 'DETECTED' : 'N/A',
  steps: unreal.length
    ? [`${unreal.map(e => `UE ${e.version} at ${e.root}`).join('; ')}`, ueRunning ? 'UnrealEditor is running: not touched' : 'editor not running; smoke never launches UE (render with the project scripts)']
    : ['no engine at $UE_ROOT or known install paths'],
});
console.log(`unreal: ${results.at(-1).status}${ueRunning ? ' (editor running)' : ''}`);

const lines = [
  '# Pipeline smoke report', '',
  `- date: ${started.toISOString()}`,
  `- host: ${process.platform} ${process.arch}, node ${process.version}`,
  `- command: \`npm run smoke${process.argv.length > 2 ? ' -- ' + process.argv.slice(2).join(' ') : ''}\``, '',
  '## Tools', '', '| tool | version | where / note |', '|---|---|---|',
  ...tools.map(([name, ver, where]) => `| ${name} | ${ver ?? '**not found**'} | ${where ?? ''} |`), '',
  '## Engines (5 s test each)', '', '| engine | status | time | output |', '|---|---|---|---|',
  ...results.map(r => `| ${r.name} | ${r.status} | ${r.seconds ? fmt(r.seconds, 1) + ' s' : ''} | ${r.output ?? ''} |`), '',
  ...results.flatMap(r => [`### ${r.name}`, '', ...r.steps.map(s => `- ${s.replaceAll('\n', ' ')}`), '']),
  '## Measured vs not', '',
  '- measured: wall time per test, ms/frame, ffprobe of every clip (duration, frames, fps, audio).',
  '- not checked here: picture quality (open the clips), UE rendering (detect only).', '',
];
writeFileSync(join(OUT, 'REPORT.md'), lines.join('\n'));
console.log(`saved ${join(OUT, 'REPORT.md')}`);
process.exit(results.some(r => r.status === 'FAIL') ? 1 : 0);
~~~~~~~~

#### `tools/sound/CREDITS-template.md`

~~~~~~~~markdown file=tools/sound/CREDITS-template.md sha256=ddf3a5e0bb516ad0b343db7acda3cf388957950339d090c20771d4ee564f1472
# Sound credits

List only the sources and cues used in the final cut. Replace the examples below.

## Studio synthesis

- Cue sheet in `projects/<project>/sound/cues.json`
- `npm run mix -- <cues.json> --out <mix.wav>` at 48 kHz, 24-bit stereo with a −1 dBFS ceiling
- `npm run mux -- <video.mp4> <mix.wav> <out.mp4>` with 192 kbps AAC

| Time (s) | Preset | Length (s) | Seed | Gain (dB) | Picture event |
| --- | --- | --- | --- | --- | --- |
| 0.00 | wind | 5.0 | 1 | −16 | Air above the field |
| 1.80 | impact | 1.5 | 3 | −4 | Touchdown at frame 54 |

## CC0 recordings

Record the title, author, source link, license and time range for each recording.

## Acceptance

- [ ] Each transient matches a visible action.
- [ ] The sequence reads with the speakers off.
- [ ] The mix log reports zero samples above the ceiling.
- [ ] The delivered track has been auditioned.
~~~~~~~~

#### `tools/sound/README.md`

~~~~~~~~markdown file=tools/sound/README.md sha256=cb1b475748faf0cded3a48a833ac33770667ddd0d89e767c319c6c4534b15a95
# Sound design

The studio synthesizes stereo sound from code. A cue sheet ties each accent to a named event in the shot. Run these commands from the project root after creating `demo/intro` and rendering its silent clip.

```sh
npm run cues -- from-timeline threejs/demo/intro/main.js --out projects/demo/cues.json
npm run mix -- projects/demo/cues.json --out renders/demo/intro/mix.wav
npm run mux -- renders/demo/intro/shot.mp4 renders/demo/intro/mix.wav renders/demo/intro/master.mp4
npm run probe -- renders/demo/intro/master.mp4
```

Review the JSON before mixing. The timeline reader evaluates a literal `TIMELINE` or `defineTimeline({...})` with simple numeric constants in an isolated context. Use it with trusted project files. The rules in `cues.mjs` infer a preset from the beat name. Override a mapping with `--map impact=hit` or choose a bed with `--bed drone`, `--bed wind` or `--bed none`.

## Palette

| Name | Character | Controls |
| --- | --- | --- |
| wind | Wide pink noise with a drifting band | low, high, gust_rate, gust_depth, whistle |
| creak | Stick-slip impulses through wood or rope | rate, rate_end, pitch, body, jitter |
| swell / riser | Climbing tone and filtered noise | f_start, f_end, curve, tone, noise |
| impact / hit | Low pitch drop and short transient | weight, drop, decay, punch, brightness |
| click / tick | Single click or a metered train | count, interval, freq, accent_every |
| drone / hum | Harmonics with slow stereo beating | root, harmonics, detune, air, brightness |
| whoosh | Panned sweep above and below a peak | f_low, f_high, peak, pan_from, pan_to |

```sh
npm run synth -- list
npm run synth -- impact --dur 1.5 --seed 3 --out hit.wav -p weight=48 -p brightness=0.3
npm run synth -- tick --dur 2 -p count=8 -p interval=0.25 -p accent_every=4 --out clock.wav
```

## Cue sheet

```json
{
  "duration": 5,
  "seed": 1,
  "master_gain": 0,
  "ceiling": -1,
  "cues": [
    {"t": 0, "preset": "wind", "dur": 5, "gain": -16, "fade_in": 0.5, "note": "field"},
    {"t": 1.8, "preset": "riser", "dur": 1.4, "gain": -9, "align": "end", "note": "arrival"},
    {"t": 1.8, "preset": "hit", "gain": -4, "seed": 3, "params": {"weight": 48}, "pan": 0.2, "note": "touchdown"}
  ]
}
```

`t` and fades are seconds. `align` positions the start, center or end of the sound at `t`. Pan ranges from −1 to 1. Set a cue seed explicitly if its sound must survive reordering. Otherwise its seed is the master seed plus the cue index. Keep action notes in `note`.

The mixer uses a 10 ms look-ahead on either side and a 5 ms smoothing radius. Check peak, RMS, gain reduction and the number of samples above the ceiling. A nonzero count fails the command. Listen to the decoded file as well. The WAV sample ceiling does not guarantee the same true peak after AAC encoding.

Use synthesized or documented CC0 audio. Copy the [credits template](CREDITS-template.md) into the production record.
~~~~~~~~

#### `tools/sound/cues.mjs`

~~~~~~~~js file=tools/sound/cues.mjs sha256=47fb8ed0803f715b98e31c2cff3a563c483b3059369ec25c5cee6cdfdcef7441
// Draft a sound cue list from a shot's TIMELINE or from sequence markers. Edit the JSON, then mix.
//
//   node tools/sound/cues.mjs from-timeline threejs/<project>/<shot>/main.js [--out cues.json] [opts]
//   node tools/sound/cues.mjs from-markers markers.json [--out cues.json] [opts]
//
// opts: --bed wind|drone|none (default drone)   --map beatName=preset (repeatable)   --seed N
//
// TIMELINE is read without running the shot: the object literal after `TIMELINE =` (plain or
// `defineTimeline({...})`) is cut out by brace matching and evaluated in a sandbox together with
// the file's simple numeric constants (e.g. `const BEAT = 0.5;`). Beats are [start, end] pairs
// or single times; `beats: {...}` is used when present.
//
// markers.json (export from UE with tools/sound/ue_export_markers.py, or write by hand):
//   { "fps": 30, "duration": 10, "markers": [ { "frame": 45, "label": "impact" },
//                                              { "time": 2.0, "label": "rise", "duration": 1.5 } ] }
//
// Preset per beat comes from keywords in its name (see RULES); --map overrides; everything else
// gets a soft whoosh. Every hit is tied to an action: cue notes name the beat they came from.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { pathToFileURL } from 'node:url';
import vm from 'node:vm';

const BED_GAIN_DB = -18;
const DEFAULT_SEED = 1;

// Keyword → how a beat sounds. First match wins. `at`: where in the beat the cue sits.
const RULES = [
  { preset: 'impact', gain: -4, at: 'start', words: ['hit', 'impact', 'flash', 'slam', 'land', 'boom', 'drop', 'burst', 'explode', 'strike', 'crash', 'bang', 'peak', 'snap'] },
  { preset: 'swell', gain: -9, at: 'span-end', words: ['build', 'rise', 'riser', 'gather', 'charge', 'swell', 'grow', 'tension', 'anticipation', 'converge', 'approach'] },
  { preset: 'click', gain: -10, at: 'start', words: ['title', 'text', 'type', 'tick', 'ui', 'click', 'logo', 'cut', 'blink', 'beat'] },
  { preset: 'creak', gain: -10, at: 'start', words: ['creak', 'door', 'wood', 'swing', 'rope', 'hinge', 'open', 'bend'] },
  { preset: 'wind', gain: -14, at: 'span', words: ['wind', 'air', 'breeze', 'gust', 'storm'] },
  { preset: 'drone', gain: -16, at: 'span', words: ['hum', 'drone', 'hold', 'calm', 'idle', 'linger', 'float'] },
  { preset: 'whoosh', gain: -9, at: 'center', words: ['push', 'whip', 'swipe', 'pass', 'fly', 'dash', 'zoom', 'orbit', 'pan', 'move', 'transition', 'wipe', 'spin', 'reveal', 'turn'] },
];
const FALLBACK = { preset: 'whoosh', gain: -14, at: 'center' };
const MIN_CUE_S = 0.25;   // a span shorter than this plays the preset's default length
const MAX_WHOOSH_S = 1.2; // longer whooshes stop reading as one movement

function parseArgs(argv) {
  const [mode, input, ...rest] = argv;
  const opts = { mode, input, out: null, bed: 'drone', map: {}, seed: DEFAULT_SEED };
  for (let i = 0; i < rest.length; i++) {
    const key = rest[i];
    const value = rest[++i];
    if (key === '--out') opts.out = value;
    else if (key === '--bed') opts.bed = value;
    else if (key === '--seed') opts.seed = Number(value);
    else if (key === '--map') { const [beat, preset] = value.split('='); opts.map[beat] = preset; }
    else throw new Error(`unknown option ${key}`);
  }
  return opts;
}

// Cut the balanced {...} starting at `open`, skipping strings and comments.
function cutObject(text, open) {
  let depth = 0;
  for (let i = open; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"' || ch === "'" || ch === '`') {
      for (i++; i < text.length && text[i] !== ch; i++) if (text[i] === '\\') i++;
    } else if (ch === '/' && text[i + 1] === '/') {
      i = text.indexOf('\n', i); if (i < 0) break;
    } else if (ch === '/' && text[i + 1] === '*') {
      i = text.indexOf('*/', i) + 1;
    } else if (ch === '{') depth++;
    else if (ch === '}' && --depth === 0) return text.slice(open, i + 1);
  }
  throw new Error('unbalanced braces after TIMELINE');
}

export function readTimeline(file) {
  const text = readFileSync(file, 'utf8');
  const head = text.match(/\bTIMELINE\s*=\s*(?:defineTimeline\s*\(\s*)?\{/);
  if (!head) throw new Error(`no "TIMELINE = {" or "TIMELINE = defineTimeline({" in ${file}`);
  const literal = cutObject(text, head.index + head[0].length - 1);

  // Simple numeric constants the literal may refer to, evaluated in file order.
  const context = vm.createContext({ Math });
  const constant = /^\s*(?:export\s+)?const\s+([A-Za-z_$][\w$]*)\s*=\s*([^;\n]+);?\s*(?:\/\/.*)?$/gm;
  for (const [, name, expression] of text.matchAll(constant)) {
    if (name === 'TIMELINE' || !/^[\w$\s.+\-*/()]+$/.test(expression)) continue;
    try {
      const value = vm.runInContext(`(${expression})`, context, { timeout: 50 });
      if (typeof value === 'number' && Number.isFinite(value)) context[name] = value;
    } catch { /* not a plain number: skip */ }
  }
  const timeline = vm.runInContext(`(${literal})`, context, { timeout: 100 });
  return normalizeTimeline(timeline);
}

function normalizeTimeline(timeline) {
  const duration = Number(timeline.duration);
  const source = timeline.beats && typeof timeline.beats === 'object' ? timeline.beats : timeline;
  const beats = [];
  for (const [name, value] of Object.entries(source)) {
    if (['duration', 'fps', 'beats', 'loop'].includes(name)) continue;
    if (typeof value === 'number') beats.push({ name, start: value, end: value });
    else if (Array.isArray(value) && value.length >= 2) beats.push({ name, start: Number(value[0]), end: Number(value[1]) });
    else if (value && typeof value === 'object' && 'start' in value) beats.push({ name, start: Number(value.start), end: Number(value.end ?? value.start) });
  }
  beats.sort((a, b) => a.start - b.start);
  return { duration: Number.isFinite(duration) ? duration : Math.max(0, ...beats.map(b => b.end)), beats };
}

export function readMarkers(file) {
  const data = JSON.parse(readFileSync(file, 'utf8'));
  const fps = Number(data.fps ?? 30);
  const beats = (data.markers ?? []).map((marker, index) => {
    const start = marker.time ?? marker.frame / fps;
    const length = marker.duration ?? (marker.frames ? marker.frames / fps : 0);
    return { name: marker.label || `marker${index}`, start: Number(start), end: Number(start) + Number(length) };
  }).sort((a, b) => a.start - b.start);
  const duration = Number(data.duration ?? Math.max(0, ...beats.map(b => b.end)) + 1);
  return { duration, beats };
}

function ruleFor(name, map) {
  if (map[name]) return { preset: map[name], gain: -8, at: map[name] === 'swell' || map[name] === 'riser' ? 'span-end' : 'start' };
  // camelCase and snake_case both split into words; long keywords also match inside a word.
  const words = name.replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z]+/).filter(Boolean);
  const lower = name.toLowerCase();
  const matches = word => words.includes(word) || (word.length >= 4 && lower.includes(word));
  return RULES.find(rule => rule.words.some(matches)) ?? FALLBACK;
}

export function draftCues({ duration, beats }, { bed = 'drone', map = {}, seed = DEFAULT_SEED } = {}) {
  const cues = [];
  if (bed !== 'none') cues.push({ t: 0, preset: bed, dur: duration, gain: BED_GAIN_DB, fade_in: 0.5, fade_out: 0.5, note: 'bed' });
  for (const beat of beats) {
    const rule = ruleFor(beat.name, map);
    const span = beat.end - beat.start;
    const note = `beat ${beat.name} [${beat.start}, ${beat.end}]`;
    const cue = { t: beat.start, preset: rule.preset, gain: rule.gain, note };
    if (rule.at === 'span-end' && span >= MIN_CUE_S) Object.assign(cue, { t: beat.end, dur: span, align: 'end' });
    else if (rule.at === 'span' && span >= MIN_CUE_S) Object.assign(cue, { dur: span, fade_in: 0.2, fade_out: 0.3 });
    else if (rule.at === 'center') {
      // A whoosh peaks in its middle, so the middle sits on the action.
      Object.assign(cue, { t: (beat.start + beat.end) / 2, align: 'center' });
      if (span >= MIN_CUE_S) cue.dur = Math.min(span, MAX_WHOOSH_S);
    }
    cues.push(cue);
  }
  return { duration, seed, master_gain: 0, ceiling: -1.0, cues };
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href;
if (isMain) {
  let opts;
  try { opts = parseArgs(process.argv.slice(2)); } catch (error) { console.error(error.message); process.exit(2); }
  if (!['from-timeline', 'from-markers'].includes(opts.mode) || !opts.input) {
    console.error('usage: cues.mjs from-timeline <main.js> | from-markers <markers.json>  [--out cues.json] [--bed wind|drone|none] [--map beat=preset] [--seed N]');
    process.exit(2);
  }
  let timeline;
  try {
    timeline = opts.mode === 'from-timeline' ? readTimeline(opts.input) : readMarkers(opts.input);
  } catch (error) { console.error(`cues: ${error.message}`); process.exit(1); }
  const spec = { source: opts.input, ...draftCues(timeline, opts) };
  const json = JSON.stringify(spec, null, 2);
  if (opts.out) {
    mkdirSync(dirname(opts.out), { recursive: true });
    writeFileSync(opts.out, json + '\n');
    console.log(`saved ${opts.out}: ${spec.cues.length} cues over ${spec.duration}s from ${timeline.beats.length} beats`);
    for (const cue of spec.cues) console.log(`  ${String(cue.t.toFixed(2)).padStart(6)}s  ${cue.preset.padEnd(7)} ${cue.note}`);
  } else console.log(json);
}
~~~~~~~~

#### `tools/sound/mix.py`

~~~~~~~~python file=tools/sound/mix.py sha256=8f50e782a82dd29c9979566de4640b36d47af713d21aa42a9fe091e87ab02d74
#!/usr/bin/env python3
"""Render a cue list to one stereo 48 kHz WAV, through a look-ahead limiter (no clipping).

    python3 tools/sound/mix.py <cues.json> --out mix.wav [--dur S]

cues.json (make a draft with `npm run cues -- from-timeline <main.js>`):
{
  "duration": 5.0,        // optional, default = end of the last cue
  "seed": 1,              // base seed; a cue without "seed" gets seed + its index
  "master_gain": 0,       // dB into the limiter
  "ceiling": -1.0,        // dBFS, limiter output ceiling
  "cues": [
    {"t": 0.0, "preset": "wind", "dur": 5, "gain": -16},
    {"t": 3.0, "preset": "riser", "dur": 1.5, "align": "end", "gain": -8},   // ends exactly at t
    {"t": 3.0, "preset": "hit", "gain": -3, "params": {"weight": 48}, "pan": 0.2}
  ]
}
Cue fields: t (s), preset, dur (s, preset default if omitted), gain (dB, default 0),
params {}, seed, pan (-1..1 balance), align start|center|end, fade_in / fade_out (s), note (ignored).
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth  # noqa: E402

LOOKAHEAD_S = 0.010   # limiter look-ahead = attack ramp length; also its release hold
DEFAULT_CEILING_DBFS = -1.0


def sliding_min(values, width):
    """min(values[i : i + width]) for every i, O(n) (van Herk / Gil-Werman)."""
    n = len(values)
    blocks = -(-(n + width) // width)
    padded = np.full(blocks * width, np.inf)
    padded[:n] = values
    grid = padded.reshape(blocks, width)
    prefix = np.minimum.accumulate(grid, axis=1).ravel()
    suffix = np.minimum.accumulate(grid[:, ::-1], axis=1)[:, ::-1].ravel()
    index = np.arange(n)
    return np.minimum(suffix[index], prefix[np.minimum(index + width - 1, len(prefix) - 1)])


def box_average(values, radius):
    padded = np.concatenate([np.full(radius, values[0]), values, np.full(radius, values[-1])])
    csum = np.concatenate([[0.0], np.cumsum(padded)])
    width = 2 * radius + 1
    return (csum[width:] - csum[:-width]) / width


def limit(audio, sr, ceiling_dbfs):
    """Look-ahead peak limiter. Returns (audio, max gain reduction dB).

    required gain g[n] = min(1, ceiling / peak[n]); held = min of g over ±R; output gain =
    box average of held over ±R/2. Every value in that average is ≤ g[n], so the output never
    exceeds the ceiling, and the gain moves in smooth ramps instead of clicks.
    """
    ceiling = synth.db_to_gain(ceiling_dbfs)
    peak = np.max(np.abs(audio), axis=0)
    required = np.minimum(1.0, ceiling / np.maximum(peak, 1e-12))
    radius = max(int(LOOKAHEAD_S * sr), 1)
    # padded[i : i + 2R + 1] is centred on original sample i, so the first n values are the ±R minimum.
    held = sliding_min(np.concatenate([np.ones(radius), required, np.ones(radius)]), 2 * radius + 1)[:len(required)]
    gain = box_average(held, radius // 2)
    limited = audio * gain
    reduction_db = max(0.0, -20 * np.log10(max(np.min(gain), 1e-9)))
    return limited, reduction_db


def place(mix, clip, start):
    """Add clip (2, m) into mix (2, n) at sample start, cropping both ends."""
    n = mix.shape[1]
    begin, end = max(start, 0), min(start + clip.shape[1], n)
    if end > begin:
        mix[:, begin:end] += clip[:, begin - start:end - start]


def render_cues(spec, duration=None, sr=synth.SAMPLE_RATE, verbose=True):
    cues = spec['cues'] if isinstance(spec, dict) else spec
    base_seed = int(spec.get('seed', 1)) if isinstance(spec, dict) else 1
    rendered = []
    for index, cue in enumerate(cues):
        clip = synth.render(cue['preset'], cue.get('dur'), cue.get('seed', base_seed + index), cue.get('params'), sr)
        clip = clip * synth.db_to_gain(float(cue.get('gain', 0.0)))
        if cue.get('pan'):
            left, right = synth.pan_gains(float(cue['pan']))
            clip = clip * np.array([[left * np.sqrt(2)], [right * np.sqrt(2)]]).clip(0, 1)
        for key, ramp_from in (('fade_in', 0), ('fade_out', 1)):
            k = min(int(float(cue.get(key, 0)) * sr), clip.shape[1])
            if k > 0:
                ramp = np.linspace(0, 1, k)
                if ramp_from == 0:
                    clip[:, :k] *= ramp
                else:
                    clip[:, -k:] *= ramp[::-1]
        length_s = clip.shape[1] / sr
        align = cue.get('align', 'start')
        start_s = float(cue['t']) - {'start': 0.0, 'center': length_s / 2, 'end': length_s}[align]
        rendered.append((start_s, clip, cue))
    if duration is None:
        duration = spec.get('duration') if isinstance(spec, dict) else None
    if duration is None:
        duration = max((s + c.shape[1] / sr for s, c, _ in rendered), default=1.0)
    mix = np.zeros((2, int(round(float(duration) * sr))))
    for start_s, clip, cue in rendered:
        place(mix, clip, int(round(start_s * sr)))
        if verbose:
            print(f"  {start_s:7.3f}s  {cue['preset']:<7} {clip.shape[1] / sr:5.2f}s  "
                  f"gain {float(cue.get('gain', 0)):+5.1f} dB  {cue.get('note', '')}")
    return mix


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('cues', help='cues .json')
    parser.add_argument('--out', required=True, help='output .wav')
    parser.add_argument('--dur', type=float, help='mix length in seconds (overrides "duration")')
    parser.add_argument('--bits', type=int, default=24, choices=(16, 24))
    args = parser.parse_args(argv)

    spec = json.loads(Path(args.cues).read_text(encoding='utf-8'))
    print(f"cues from {args.cues}:")
    mix = render_cues(spec, args.dur)
    master = synth.db_to_gain(float(spec.get('master_gain', 0.0)) if isinstance(spec, dict) else 0.0)
    ceiling = float(spec.get('ceiling', DEFAULT_CEILING_DBFS)) if isinstance(spec, dict) else DEFAULT_CEILING_DBFS
    limited, reduction = limit(mix * master, synth.SAMPLE_RATE, ceiling)
    over = int(np.sum(np.abs(limited) > synth.db_to_gain(ceiling) + 1e-9))
    synth.write_wav(args.out, limited, bits=args.bits)
    peak = 20 * np.log10(max(np.max(np.abs(limited)), 1e-9))
    rms = 20 * np.log10(max(np.sqrt(np.mean(limited ** 2)), 1e-9))
    print(f"saved {args.out}  {limited.shape[1] / synth.SAMPLE_RATE:.3f}s  peak {peak:.2f} dBFS  "
          f"rms {rms:.1f} dBFS  limiter max GR {reduction:.1f} dB  samples over ceiling: {over}")
    return 0 if over == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
~~~~~~~~

#### `tools/sound/synth.py`

~~~~~~~~python file=tools/sound/synth.py sha256=7d7bdb24d7d99db960224dddfce7a79188ae2190017dd92d8ed357593bcc7107
#!/usr/bin/env python3
"""Astra Studio sound synth: deterministic, seeded, synthesis only (no samples).

Writes 48 kHz stereo WAV (24-bit PCM). One seed + one set of params = the same file, byte for byte.

    python3 tools/sound/synth.py list
    python3 tools/sound/synth.py <preset> --dur S --seed N --out x.wav [-p key=value ...]

Presets (aliases in brackets): wind, creak, swell [riser], impact [hit], click [tick],
drone [hum], whoosh. `list` prints every preset with its parameters and defaults.
Every preset is peak-normalised to PEAK_DBFS, so a mixer gain in dB means the same for all.
"""

import argparse
import json
import sys
import wave

import numpy as np

SAMPLE_RATE = 48000
PEAK_DBFS = -1.0
FADE_S = 0.004          # declick fade at both ends of every render
STFT_SIZE = 2048        # time-varying filters work on overlapping FFT frames
STFT_HOP = STFT_SIZE // 4


# ---------------------------------------------------------------- helpers

def db_to_gain(db):
    return 10.0 ** (db / 20.0)


def time_axis(n, sr):
    return np.arange(n) / sr


def smooth_curve(rng, n, sr, rate_hz, lo=0.0, hi=1.0):
    """Random curve with control points every 1/rate_hz seconds, cosine-interpolated (seeded)."""
    duration = n / sr
    points = max(2, int(np.ceil(duration * rate_hz)) + 2)
    values = rng.uniform(lo, hi, points)
    position = time_axis(n, sr) * rate_hz
    index = np.floor(position).astype(int)
    frac = position - index
    blend = (1 - np.cos(np.pi * frac)) / 2
    return values[index] * (1 - blend) + values[index + 1] * blend


def envelope_ad(n, sr, attack, decay_tau):
    """Linear attack, exponential decay (decay_tau = 1/e time in seconds)."""
    t = time_axis(n, sr)
    attack = max(attack, 1.0 / sr)
    rise = np.clip(t / attack, 0, 1)
    fall = np.exp(-np.maximum(t - attack, 0) / max(decay_tau, 1e-4))
    return rise * fall


def fade_edges(x, sr, seconds=FADE_S):
    k = min(int(seconds * sr), x.shape[-1] // 2)
    if k > 0:
        ramp = np.linspace(0, 1, k)
        x[..., :k] *= ramp
        x[..., -k:] *= ramp[::-1]
    return x


def spectral_filter(x, sr, gain_of_freq):
    """Static FFT filter: gain_of_freq(freqs) -> gain per rfft bin."""
    spectrum = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    return np.fft.irfft(spectrum * gain_of_freq(freqs), n=len(x))


def bandpass_gain(freqs, center, width_octaves):
    """Gaussian band in log-frequency; center may be an array (one per frame)."""
    safe = np.maximum(freqs, 1.0)
    distance = np.log2(safe / np.maximum(center, 1.0)) / max(width_octaves, 1e-3)
    return np.exp(-0.5 * distance ** 2)


def stft_filter(x, sr, gain_for_frame):
    """Time-varying filter: gain_for_frame(freqs, frame_time_s) -> gain per bin, overlap-add."""
    n = len(x)
    pad = STFT_SIZE
    padded = np.concatenate([np.zeros(pad), x, np.zeros(pad)])
    window = np.sqrt(np.hanning(STFT_SIZE + 1)[:-1])  # sqrt-Hann analysis + synthesis
    freqs = np.fft.rfftfreq(STFT_SIZE, 1.0 / sr)
    out = np.zeros_like(padded)
    norm = np.zeros_like(padded)
    for start in range(0, len(padded) - STFT_SIZE + 1, STFT_HOP):
        frame = padded[start:start + STFT_SIZE] * window
        center_time = (start + STFT_SIZE / 2 - pad) / sr
        spectrum = np.fft.rfft(frame) * gain_for_frame(freqs, center_time)
        out[start:start + STFT_SIZE] += np.fft.irfft(spectrum, n=STFT_SIZE) * window
        norm[start:start + STFT_SIZE] += window ** 2
    out /= np.maximum(norm, 1e-6)
    return out[pad:pad + n]


def pink_noise(rng, n, sr):
    white = rng.standard_normal(n)
    return spectral_filter(white, sr, lambda f: 1.0 / np.sqrt(np.maximum(f, 20.0)))


def pan_gains(pan):
    """Equal-power pan, pan in -1..1 (scalar or array)."""
    angle = (np.asarray(pan) + 1) * np.pi / 4
    return np.cos(angle), np.sin(angle)


def to_stereo(mono, pan=0.0):
    left, right = pan_gains(pan)
    return np.stack([mono * left, mono * right])


def normalize(x, peak_dbfs=PEAK_DBFS):
    peak = np.max(np.abs(x))
    return x if peak == 0 else x * (db_to_gain(peak_dbfs) / peak)


# ---------------------------------------------------------------- presets
# Each preset: fn(n, sr, rng, **params) -> stereo float array shape (2, n).

def preset_wind(n, sr, rng, low=180.0, high=1400.0, gust_rate=0.35, gust_depth=0.7, width=0.6, whistle=0.15):
    """Air bed: pink noise through a wandering band; slow gusts; decorrelated stereo."""
    channels = []
    gusts = smooth_curve(rng, n, sr, gust_rate)
    for _ in range(2):
        noise = pink_noise(rng, n, sr)
        center_curve = smooth_curve(rng, n, sr, gust_rate * 0.7)
        def gain(freqs, t, center_curve=center_curve):
            i = int(np.clip(t * sr, 0, n - 1))
            center = low * (high / low) ** center_curve[i]
            body = bandpass_gain(freqs, center, 1.4)
            sing = bandpass_gain(freqs, center * 2.0, 0.12) * whistle * 4
            return body + sing
        band = stft_filter(noise, sr, gain)
        channels.append(band * (1 - gust_depth + gust_depth * gusts))
    mid = (channels[0] + channels[1]) / 2
    side = (channels[0] - channels[1]) / 2 * width
    return np.stack([mid + side, mid - side])


def preset_creak(n, sr, rng, rate=28.0, rate_end=14.0, jitter=0.25, body=1.0, pitch=1.0, pan=0.0):
    """Wood/rope creak: stick-slip pulse train (rate glides) exciting wooden body modes."""
    t = time_axis(n, sr)
    rate_curve = rate * (rate_end / rate) ** (t / max(t[-1], 1e-6))
    phase = np.cumsum(rate_curve / sr * (1 + jitter * (smooth_curve(rng, n, sr, 6.0) - 0.5)))
    pulses = np.zeros(n)
    hits = np.flatnonzero(np.diff(np.floor(phase)) > 0)
    pulses[hits] = rng.uniform(0.4, 1.0, len(hits))
    ir_len = int(0.06 * sr)
    ir_t = time_axis(ir_len, sr)
    modes = np.array([310.0, 740.0, 1290.0, 2350.0]) * pitch
    decays = np.array([0.030, 0.018, 0.010, 0.006]) * body
    amps = np.array([1.0, 0.7, 0.45, 0.25])
    ir = sum(a * np.sin(2 * np.pi * f * ir_t) * np.exp(-ir_t / d) for f, d, a in zip(modes, decays, amps))
    signal = np.convolve(pulses, ir)[:n]
    swell = np.sin(np.pi * np.clip(t / max(t[-1], 1e-6), 0, 1)) ** 0.5  # bends in and out
    return to_stereo(signal * swell, pan)


def preset_swell(n, sr, rng, f_start=120.0, f_end=1800.0, curve=2.5, tone=0.5, noise=0.6, tail=0.08):
    """Riser: noise band and a detuned tone sweep up; amplitude grows exponentially to the end."""
    t = time_axis(n, sr)
    u = t / max(t[-1], 1e-6)
    sweep = f_start * (f_end / f_start) ** (u ** (curve / 2))
    amp = u ** curve
    cut = max(int((1 - tail) * n), 1)
    amp[cut:] *= np.linspace(1, 0.0, n - cut) ** 0.5  # short release so the hit lands on silence
    out = []
    for detune in (0.996, 1.004):
        tone_wave = np.sin(2 * np.pi * np.cumsum(sweep * detune) / sr)
        tone_wave += 0.35 * np.sin(2 * np.pi * np.cumsum(sweep * detune * 2.01) / sr)
        noise_band = stft_filter(rng.standard_normal(n), sr,
                                 lambda freqs, ft: bandpass_gain(freqs, sweep[int(np.clip(ft * sr, 0, n - 1))] * 1.5, 0.8))
        out.append((tone * tone_wave + noise * 4 * noise_band) * amp)
    return np.stack(out)


def preset_impact(n, sr, rng, weight=55.0, drop=2.6, decay=0.35, punch=0.6, brightness=0.5, pan=0.0):
    """Hit: pitch-dropping sub thump + noise crack + short mid body."""
    t = time_axis(n, sr)
    freq = weight * (1 + (drop - 1) * np.exp(-t / 0.03))
    thump = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envelope_ad(n, sr, 0.002, decay)
    crack_noise = spectral_filter(rng.standard_normal(n), sr,
                                  lambda f: bandpass_gain(f, 1500 + 4000 * brightness, 1.6))
    crack = crack_noise * envelope_ad(n, sr, 0.0005, 0.018 + 0.03 * brightness)
    body = np.sin(2 * np.pi * weight * 3.1 * t) * envelope_ad(n, sr, 0.001, decay * 0.25)
    mono = thump + punch * 3 * crack + 0.4 * body
    mono = np.tanh(1.6 * mono) / np.tanh(1.6)  # gentle saturation, keeps the transient
    return to_stereo(mono, pan)


def preset_click(n, sr, rng, count=1, interval=0.5, freq=3200.0, decay=0.004, accent_every=0, pan=0.0):
    """Click/tick: a few ms of filtered noise + sine ping; count>1 makes a clock-like tick train."""
    out = np.zeros(n)
    tick_len = min(int(0.05 * sr), n)
    for k in range(int(count)):
        start = int(round(k * interval * sr))
        if start >= n:
            break
        length = min(tick_len, n - start)
        accent = 1.0 if accent_every and k % int(accent_every) == 0 else 0.7
        ping_freq = freq * (1.25 if accent == 1.0 and accent_every else 1.0)
        env = envelope_ad(length, sr, 0.0003, decay)
        tt = time_axis(length, sr)
        noise = spectral_filter(rng.standard_normal(length), sr, lambda f: bandpass_gain(f, ping_freq * 1.6, 1.0))
        out[start:start + length] += accent * env * (np.sin(2 * np.pi * ping_freq * tt) + 0.6 * noise)
    return to_stereo(out, pan)


def preset_drone(n, sr, rng, root=55.0, harmonics=6, detune=0.0035, beat_rate=0.12, air=0.15, brightness=0.5):
    """Hum/drone: harmonic stack with per-channel detune and slow beating, plus soft air."""
    t = time_axis(n, sr)
    channels = []
    for side in (-1, 1):
        mix = np.zeros(n)
        for h in range(1, int(harmonics) + 1):
            amp = (1.0 / h) * (brightness ** (0.5 * (h - 1)))
            wobble = 1 + side * detune * h ** 0.5 + 0.002 * (smooth_curve(rng, n, sr, beat_rate) - 0.5)
            phase = rng.uniform(0, 2 * np.pi)
            mix += amp * np.sin(2 * np.pi * np.cumsum(root * h * wobble) / sr + phase)
        breathing = 0.8 + 0.2 * smooth_curve(rng, n, sr, beat_rate)
        hiss = spectral_filter(rng.standard_normal(n), sr, lambda f: bandpass_gain(f, root * 24, 1.5))
        channels.append(mix * breathing + air * 3 * hiss)
    fade = np.clip(t / 0.6, 0, 1) * np.clip((t[-1] - t) / 0.6, 0, 1)
    return np.stack(channels) * fade


def preset_whoosh(n, sr, rng, f_low=250.0, f_high=2600.0, peak=0.55, width=1.1, pan_from=-0.7, pan_to=0.7):
    """Pass-by whoosh: noise band sweeps up to the peak and back down, bell envelope, pan sweep."""
    t = time_axis(n, sr)
    u = t / max(t[-1], 1e-6)
    shape = np.exp(-0.5 * ((u - peak) / 0.2) ** 2)
    center = f_low * (f_high / f_low) ** shape
    noise = pink_noise(rng, n, sr) + 0.3 * rng.standard_normal(n)
    band = stft_filter(noise, sr, lambda freqs, ft: bandpass_gain(freqs, center[int(np.clip(ft * sr, 0, n - 1))], width))
    mono = band * shape ** 1.5
    left, right = pan_gains(pan_from + (pan_to - pan_from) * u)
    return np.stack([mono * left, mono * right])


PRESETS = {
    'wind': preset_wind,
    'creak': preset_creak,
    'swell': preset_swell,
    'impact': preset_impact,
    'click': preset_click,
    'drone': preset_drone,
    'whoosh': preset_whoosh,
}
ALIASES = {'riser': 'swell', 'hit': 'impact', 'tick': 'click', 'hum': 'drone'}
DEFAULT_DURATION = {'wind': 5.0, 'creak': 1.2, 'swell': 2.0, 'impact': 1.5, 'click': 0.1,
                    'drone': 5.0, 'whoosh': 0.9}


def preset_defaults(name):
    import inspect
    fn = PRESETS[name]
    return {k: v.default for k, v in inspect.signature(fn).parameters.items()
            if v.default is not inspect.Parameter.empty}


def resolve(name):
    key = ALIASES.get(name, name)
    if key not in PRESETS:
        raise SystemExit(f"unknown preset '{name}'. Known: {', '.join(PRESETS)} (aliases: {ALIASES})")
    return key


def render(name, duration=None, seed=1, params=None, sr=SAMPLE_RATE):
    """Render one preset to a stereo float array (2, n), peak-normalised to PEAK_DBFS."""
    key = resolve(name)
    defaults = preset_defaults(key)
    params = dict(params or {})
    unknown = set(params) - set(defaults)
    if unknown:
        raise SystemExit(f"preset '{key}' has no params {sorted(unknown)}; known: {sorted(defaults)}")
    typed = {k: type(defaults[k])(v) if not isinstance(defaults[k], float) else float(v) for k, v in params.items()}
    duration = float(duration if duration is not None else DEFAULT_DURATION[key])
    n = max(int(round(duration * sr)), 1)
    rng = np.random.default_rng(int(seed))
    audio = PRESETS[key](n, sr, rng, **typed)
    return normalize(fade_edges(np.asarray(audio, dtype=np.float64), sr))


def write_wav(path, audio, sr=SAMPLE_RATE, bits=24):
    """audio: (channels, n) float in -1..1."""
    clipped = np.clip(audio, -1.0, 1.0)
    interleaved = clipped.T.reshape(-1)
    if bits == 16:
        data = (interleaved * 32767).round().astype('<i2').tobytes()
    elif bits == 24:
        ints = (interleaved * 8388607).round().astype('<i4')
        data = np.frombuffer(ints.tobytes(), dtype=np.uint8).reshape(-1, 4)[:, :3].tobytes()
    else:
        raise SystemExit('bits must be 16 or 24')
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(audio.shape[0])
        out.setsampwidth(bits // 8)
        out.setframerate(sr)
        out.writeframes(data)


def parse_params(pairs):
    params = {}
    for pair in pairs or []:
        if '=' not in pair:
            raise SystemExit(f"param '{pair}' must look like key=value")
        key, value = pair.split('=', 1)
        params[key.strip()] = value.strip()
    return params


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('preset', help="preset name, or 'list'")
    parser.add_argument('--dur', type=float, help='seconds (default depends on preset)')
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--out', help='output .wav')
    parser.add_argument('-p', '--param', action='append', metavar='KEY=VALUE', help='preset parameter, repeatable')
    parser.add_argument('--gain', type=float, default=0.0, help='dB after normalisation (default 0 = peak -1 dBFS)')
    parser.add_argument('--bits', type=int, default=24, choices=(16, 24))
    args = parser.parse_args(argv)

    if args.preset == 'list':
        for name in PRESETS:
            alias = [a for a, k in ALIASES.items() if k == name]
            print(f"{name}{' (' + ', '.join(alias) + ')' if alias else ''}  dur={DEFAULT_DURATION[name]}s")
            print(f"    {PRESETS[name].__doc__.strip()}")
            print(f"    params: {json.dumps(preset_defaults(name))}")
        return 0
    if not args.out:
        parser.error('--out is required')
    audio = render(args.preset, args.dur, args.seed, parse_params(args.param)) * db_to_gain(args.gain)
    write_wav(args.out, audio, bits=args.bits)
    peak = 20 * np.log10(max(np.max(np.abs(audio)), 1e-9))
    print(f"saved {args.out}  {resolve(args.preset)}  {audio.shape[1] / SAMPLE_RATE:.3f}s  seed={args.seed}  peak={peak:.1f} dBFS")
    return 0


if __name__ == '__main__':
    sys.exit(main())
~~~~~~~~

#### `tools/sound/ue_export_markers.py`

~~~~~~~~python file=tools/sound/ue_export_markers.py sha256=34867723e7435bbdf758a1928826df6d52ab24ee5c0c90971dd331d05aaeb119
"""Export a LevelSequence's marked frames as markers.json for `npm run cues -- from-markers`.
UNTESTED: written while the editor was busy.

Unreal Editor, Output Log (Python):
    py "<repo>/tools/sound/ue_export_markers.py" /Game/Meadow/SEQ_Meadow "<abs path>/markers.json"

Add markers in Sequencer (M key) and name them after the action: "impact", "door creak",
"rise" … The cue drafter picks a preset from the words in the label. A marker's duration can be
given in its label as "rise 1.5s"; otherwise it is a point.
Output: {"fps": 30, "duration": 10.0, "markers": [{"time": 1.5, "frame": 45, "label": "impact"}]}
Times are seconds from the start of the playback range.
"""

import json
import re
import sys

import unreal

DURATION_IN_LABEL = re.compile(r'\s+([\d.]+)\s*s$')


def main(sequence_path, out_path):
    sequence = unreal.load_asset(sequence_path)
    if not isinstance(sequence, unreal.LevelSequence):
        raise SystemExit(f'{sequence_path} is not a LevelSequence')
    tick = sequence.get_tick_resolution()
    display = sequence.get_display_rate()
    fps = display.numerator / display.denominator
    start_s = sequence.get_playback_start_seconds()
    end_s = sequence.get_playback_end_seconds()
    markers = []
    for marked in sequence.get_marked_frames():
        seconds = marked.frame_number.value * tick.denominator / tick.numerator - start_s
        label = str(marked.label)
        marker = {'time': round(seconds, 4), 'frame': round(seconds * fps), 'label': label}
        match = DURATION_IN_LABEL.search(label)
        if match:
            marker['label'] = label[:match.start()]
            marker['duration'] = float(match.group(1))
        markers.append(marker)
    markers.sort(key=lambda m: m['time'])
    data = {'source': sequence_path, 'fps': fps, 'duration': round(end_s - start_s, 4), 'markers': markers}
    with open(out_path, 'w', encoding='utf-8') as handle:
        json.dump(data, handle, indent=2)
    unreal.log(f'[markers] {len(markers)} markers from {sequence_path} -> {out_path}')


if len(sys.argv) < 3:
    raise SystemExit('usage: ue_export_markers.py /Game/Path/To/Sequence <out markers.json>')
main(sys.argv[1], sys.argv[2])
~~~~~~~~

#### `unreal/.gitkeep`

~~~~~~~~text file=unreal/.gitkeep sha256=01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b

~~~~~~~~

</details>
