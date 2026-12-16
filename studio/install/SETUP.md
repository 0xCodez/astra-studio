# Get Astra Studio

Choose a single route. All three editions contain the same 70 starter files. Access to the repository requires a GitHub account with permission to read it. The ZIP and the Markdown edition work without a GitHub login once you have the file.

| Route | Best for | How to start |
| --- | --- | --- |
| [Git](https://github.com/0xCodez/astra-studio/tree/starter) | Pulling future kit updates | Run the clone command below. |
| [ZIP](Astra-Studio-Starter.zip?raw=true) | A clean, editable folder | Extract the archive, including its hidden files. |
| [Single Markdown file](Astra-Studio.md?raw=true) | Saving or handing off a complete source document | Follow the unpacking block at the top of that file. |

```sh
git clone --branch starter --single-branch https://github.com/0xCodez/astra-studio.git
cd astra-studio
```

Compare a downloaded file against [SHA256SUMS](SHA256SUMS). On macOS use `shasum -a 256 Astra-Studio-Starter.zip`. On Windows use `Get-FileHash .\Astra-Studio-Starter.zip -Algorithm SHA256`.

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
