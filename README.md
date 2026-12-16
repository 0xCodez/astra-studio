<p align="center">
  <img src="studio/gallery/astra.png" width="100%" alt="Astra Studio">
</p>
<p align="center">
  A local toolkit for motion graphics, cinematic shots and playable 3D scenes.
</p>
<p align="center">
  <a href="#get-started">Quickstart</a> ·
  <a href="examples/winter-hall/README.md">Winter Hall</a> ·
  <a href="studio/install/SETUP.md">Setup guide</a> ·
  <a href="https://github.com/0xCodez/astra-studio/tree/starter">Starter source</a>
</p>

---

## Inside Winter Hall

[![A continuous view of the hall across the finished render, neutral clay and wireframe](examples/winter-hall/media/passes.jpg)](examples/winter-hall/README.md)

**36 seconds · 48 fps · One continuous take · Original stereo score**

The shot opens on the whole room, skims the banquet tables, passes a glass ornament and climbs through hundreds of candles. The last of twelve bells brings the camera back to the aisle. Follow the same shot from a Three.js preview through Blender props to a finished Unreal Engine render.

[Watch the film ↗](examples/winter-hall/media/winter-hall.mp4?raw=true) · [Watch the breakdown ↗](examples/winter-hall/media/breakdown.mp4?raw=true) · [Download the interactive comparison](examples/winter-hall/inspector.html?raw=true) · [Build the scene](examples/winter-hall/source/README.md)

| Chapter | Try it yourself |
| --- | --- |
| [01 Camera](examples/winter-hall/chapters/01-camera.md) | Compare two paths at the same instant and find the turn that caused a visible jolt. |
| [02 Geometry](examples/winter-hall/chapters/02-geometry.md) | Build a chased goblet in Blender and trace its surface detail into the hall. |
| [03 Lighting](examples/winter-hall/chapters/03-lighting.md) | Inspect the reflection in a glass ornament and separate firelight from moonlight. |
| [04 Sound](examples/winter-hall/chapters/04-sound.md) | Synthesize the score and align twelve strikes across two frame rates. |
| [05 Delivery](examples/winter-hall/chapters/05-delivery.md) | Check the camera clearance, render passes and decoded video. |

## Get started

Choose **one** way to get the same 70 starter files. The starter contains a demo and the shared tools. The [Winter Hall production example](examples/winter-hall/README.md#get-the-example) lives on `main` and has its own dependencies.

| Edition | Best for | Start here |
| --- | --- | --- |
| [Git](https://github.com/0xCodez/astra-studio/tree/starter) | Keeping a working copy up to date | Run the clone command below. |
| [ZIP archive](studio/install/Astra-Studio-Starter.zip?raw=true) | Opening a project without Git | Extract the archive and open the directory containing `package.json`. |
| [Single Markdown file](studio/install/Astra-Studio.md?raw=true) | Carrying the guide and the source in one file | Save the raw file and run the unpack command at the top. |

Install [Node.js 24](https://nodejs.org/en/download) and [FFmpeg with ffprobe](https://ffmpeg.org/download.html). For the Git edition, start here.

```sh
git clone --branch starter --single-branch https://github.com/0xCodez/astra-studio.git
cd astra-studio
```

Run these commands in the starter folder for all three editions.

```sh
npm ci
npx playwright install chromium
npm run smoke
```

Open `renders/_smoke/threejs/clip.mp4` for a five-second test. With Python and NumPy installed, the test also produces `clip-sound.mp4`. You can make your first shot with Three.js alone. Add Blender for modeling and animation, or Unreal Engine for a real-time level and Movie Render Queue.

[macOS and Windows setup](studio/install/SETUP.md#install) · [Engine setup](studio/install/SETUP.md#engines) · [Checksums](studio/install/SHA256SUMS) · [Troubleshooting](studio/install/SETUP.md#help)

## Make a five-second shot

**1. Create and preview.** In the starter directory, scaffold a shot and start its local server.

```sh
npm run new -- demo intro
npm run dev -- --port 5201 --strictPort
```

Edit `threejs/demo/intro/main.js`. Visit [the live shot](http://localhost:5201/demo/intro/), [freeze at 1.5 s](http://localhost:5201/demo/intro/?t=1.5) or check the same frame in [clay](http://localhost:5201/demo/intro/?t=1.5&pass=clay) and [wireframe](http://localhost:5201/demo/intro/?t=1.5&pass=wire). Scene time and a fixed seed let you revisit a pose after every edit.

**2. Capture and check.** Open a second terminal in the same directory.

```sh
npm run shot -- http://localhost:5201/demo/intro/ renders/demo/intro/frame 0 1.5 2.5 4.9
npm run video -- http://localhost:5201/demo/intro/ renders/demo/intro/shot.mp4 5 30
npm run probe -- renders/demo/intro/shot.mp4 --expect-dur 5 --expect-fps 30 --expect-size 1280x720
```

**3. Finish.** [Add sound](studio/install/SETUP.md#first-shot) from the timeline, check the composition at phone size and review the first and last frames. Stop the server with Ctrl+C when you finish.

<details>
<summary><strong>Where the files go</strong></summary>

| Location in the starter | What belongs here |
| --- | --- |
| [projects/](https://github.com/0xCodez/astra-studio/tree/starter/projects) | Brief, storyboard, decisions, review notes and credits |
| [threejs/](https://github.com/0xCodez/astra-studio/tree/starter/threejs) | Shot code, timeline, render stage, palette and seeded randomness |
| [blender/](https://github.com/0xCodez/astra-studio/tree/starter/blender) and `assets/` | Modeling scripts and their local exports |
| [python/kinetic/](https://github.com/0xCodez/astra-studio/tree/starter/python/kinetic) | Wide and vertical typography |
| [tools/](https://github.com/0xCodez/astra-studio/tree/starter/tools) | Captures, contact sheets, comparison, loop checks, breakdowns and audio |
| `renders/` | Local frames, sound mixes, MP4s and reports |

</details>

## Work with agents

<p align="center">
  <a href="https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/first-cut/SKILL.md"><img src="studio/gallery/workflow.png" alt="First-cut workflow example in a light terminal" width="100%"></a>
</p>

The tools run locally with or without an agent. In a compatible host, load [the studio rules](https://github.com/0xCodez/astra-studio/blob/starter/AGENTS.md) and choose a workflow. Model access and engine installations are separate.

- [First cut](https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/first-cut/SKILL.md) gives one lead the brief, blocking, lighting, sound and export for a single shot.
- [Produce shot](https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/produce-shot/SKILL.md) splits a sequence across specialists. Agree on timing, scale and camera before handing off geometry.

Try this in the agent host.

```text
/first-cut orrery Make a five-second clockwork loop. Keep the sun in focus,
pass a brass ring in front of the candle on beat three, and hide the seam.
Deliver the master, a contact sheet and a loop check.
```

[Role cards](https://github.com/0xCodez/astra-studio/tree/starter/.claude/agents) · [Review checklist](studio/install/SETUP.md#review) · [Sound tools](https://github.com/0xCodez/astra-studio/tree/starter/tools/sound)

## More from the studio

<a href="studio/gallery/meadow.gif"><img src="studio/gallery/meadow.jpg" width="32%" alt="Meadow, a landscape rendered in Unreal Engine"></a>
<a href="studio/gallery/orrery.gif"><img src="studio/gallery/orrery.jpg" width="32%" alt="Orrery, a five-second Three.js loop"></a>
<a href="studio/gallery/neon.gif"><img src="studio/gallery/neon.jpg" width="32%" alt="Neon Run, a character study in Unreal Engine"></a>

[Meadow](studio/gallery/meadow.gif) and [Neon Run](studio/gallery/neon.gif) use Unreal Engine. [Orrery](studio/gallery/orrery.gif) runs in Three.js. Select a still to play the animation.
