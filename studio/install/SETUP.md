# Get Astra Studio

The repository is public. You can study the [illustrated field guide](../atlas/Astra-Field-Guide.pdf?raw=true) or copy the [short brief](../../START-HERE.md) without installing anything. To run code, use one of the following routes. Use a fresh directory.

| Route | Best for | How to start |
| --- | --- | --- |
| [Git](https://github.com/0xCodez/astra-studio/tree/starter) | Pulling future kit updates | Run the clone command below. |
| [ZIP](Astra-Studio-Starter.zip?raw=true) | A clean, editable folder | Extract the archive, including its hidden files. |
| [Single Markdown file](Astra-Studio.md?raw=true) | An offline source handoff | Restore the text files locally. Use the optional verified media download for the full library. |

```sh
git clone --branch starter --single-branch https://github.com/0xCodez/astra-studio.git
cd astra-studio
```

Compare a downloaded file against [SHA256SUMS](SHA256SUMS). On macOS use `shasum -a 256 Astra-Studio-Starter.zip`. On Windows use `Get-FileHash .\Astra-Studio-Starter.zip -Algorithm SHA256`.

**A code-first studio for motion design, cinematics and playable 3D worlds.** Build a shot in Three.js, bring in Blender assets, or finish in Unreal Engine. The same folder structure carries the brief, camera, sound, review and deliverables.

[Install](#install) · [First shot](#first-shot) · [Studio layout](#studio-layout) · [Agents](#agents) · [Engines](#engines) · [Review](#review) · [Help](#help)

## Install

The `starter` branch and ZIP have the same files. The single-file edition defaults to source only. Keep the hidden `.claude` and `.codex` folders. Open a terminal beside `package.json`.

### Inspect the studies before installing packages

```sh
node tools/check-studio.mjs
node tools/study.mjs --list
node tools/study.mjs "skiff and paddle stroke" --out river --media
```

Open `renders/studies/river/READ.md` with its adjacent frames, code, clip and GLB. Use a new folder name for another pack. On the text-only installation use `node tools/check-studio.mjs --text` and `node tools/study.mjs --id stroke --json`. These commands work offline with Node.js 24. Any viewer can open the full kit’s `studio/atlas/compare.html` in a browser. Use `START-HERE.md` for the English route and `START-HERE.ru.md` for Russian.

### Add the tools for your engine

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

After the Chromium install, `npm run study -- "a wooden boat and one paddle stroke" --out crossing --pdf` creates a compact illustrated `renders/studies/crossing/Studio.pdf`. The PDF includes the supplied brief. Keep it local when the brief is private. Add `--media` for the adjacent full-size model and clip files. For a text-only handoff, pick the IDs directly with `node tools/study.mjs --id skiff,stroke --json`.

To inspect the models after `npm ci`, use `npm run models` from the full kit. Open
`renders/studies/models.html` directly on a WebGL 2 browser. It embeds the two
GLBs, a separate film still for each and the viewer code. Orbit, zoom, or switch to
clay and wire. Use a new name for another export, e.g. `npm run models -- second`.
The source-only kit can use the shot template directly at `/_template/` after starting Vite.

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
├── START-HERE*.md        Portable instructions in English and Russian
├── .claude/              Role cards, two workflows and Astra Detail
├── .codex/agents/        Native modelling, research and review roles
├── projects/_template/   Brief, references, storyboard, decisions, prompts and credits
├── studio/               Visual studies, handoffs and review templates
├── threejs/              Model viewer, shot template, shared stage and timing
├── blender/              Background rendering scripts
├── unreal/               Workspace for your Unreal projects
├── python/kinetic/       Kinetic type in wide and vertical formats
├── assets/               Local meshes and textures
├── tools/                Capture, sound, checks and breakdowns
└── renders/              Generated output, excluded from version control
```

## Agents

The command line works independently of any model provider. Read `AGENTS.md` and `CLAUDE.md` in a compatible host. Open `START-HERE.md` for an English production checklist. The detailed role cards and working templates are in Russian. No credentials, subscriptions, engines or model access are bundled.

| Assignment | Studio default | Work to hand off |
|---|---|---|
| Direction and acceptance | Fable 5.2 | A short brief and one blind decision per round |
| Reference scout | Host model | Real wide view, junctions, close materials, observations and gaps |
| Physics specialist | Opus 5.6 | All moving contacts, timing, material and environment responses |
| Character and costume specialist | Opus 5.6 | Body, fit, style, props, seams and free fabric |
| Modelling and film | GPT-6.3 Astra, Persistent | All visible forms, shading, motion, light, sound and assembly |
| Technical support | Opus 5.6 | Rigs, conversions, engine integration and reusable tools |
| Three fresh reviews | Separate contexts | Form, world, motion with sound, location and severity |

**One film.** In a compatible host start `/first-cut` with one sentence. Use `/produce-shot` for a sequence with separate shot owners. Elsewhere, give the assistant the matching `.claude/skills/` instructions. Use `studio/research.md` to route source cards to the lead before modelling. Claude role cards, Codex agent definitions and host-specific provider selection are different mechanisms. If you request a named model and it is unavailable, the assistant should tell you. A solo session can use the checklist without pretending to have independent reviewers.

**Source notes.** The studio requires a fresh search for the subject and relevant details when online research is permitted. Confirm what the actual picture or motion shows. See `studio/atlas/SOURCING.md`. To practise on a local excerpt, run the following after installing FFmpeg.

```sh
npm run observe -- demo pass PHY-wave-01 studio/atlas/clips/breaker.mp4 local 0 4
```

Open `renders/demo/ref/pass/PHY-wave-01/preview.jpg`. This is an unreviewed local contact sheet. Assign observations to the reference record only after inspection.

## Engines

- **Blender** · Put the executable on PATH or set `BLENDER` to its full path for smoke detection. With `blender` on PATH run `npm run blender:smoke`. Start from the template (`blender/_template.py`). Export GLB into `assets/<project>/`.
- **Unreal Engine** · Set `UE_ROOT` to the directory containing `Engine`. Create a project under `unreal/`. Enable Python Editor Script, Editor Scripting Utilities and Movie Render Queue for editor automation. Test the experimental pass helper (`tools/breakdown/README.md`) on a copy. The starter includes the script and a workspace. Supply your own level and sequence.
- **Python** · Follow Kinetic typography (`python/kinetic/README.md`) to render the eight-second example in 16:9 and 9:16. Arial, Arial Bold and Arial Black are required.

## Review

Use `studio/review.md` and `studio/review-template.md` for a blind round. Missing motion, audio or inspection evidence stays unverified. A solo report must identify itself as such.

1. Inspect the first frame, last frame, fastest movement and a phone-size sheet. Look for clipping, hidden silhouettes and collisions.
2. For a loop, capture one extra frame. Compare it with frame zero, then omit it from the master. See the loop test (`tools/README.md`).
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
| A role alias is unavailable | Check the requested provider and version. Report a gap before substituting another model. |

See the tool index (`tools/README.md`) for all capture and validation commands.
