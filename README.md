<p align="center">
  <img src="studio/gallery/astra.png" width="100%" alt="Astra Studio">
</p>
<p align="center">
  A local toolkit for motion graphics, cinematic shots and playable 3D scenes.
</p>
<p align="center">
  <a href="studio/install/SETUP.md">Setup guide</a> ·
  <a href="https://github.com/0xCodez/astra-studio/tree/starter">Starter source</a> ·
  <a href="studio/install/Astra-Studio-Starter.zip?raw=true">Download ZIP</a> ·
  <a href="studio/install/Astra-Studio.md?raw=true">Single Markdown file</a>
</p>

---

## Quickstart

Install [Node.js 24](https://nodejs.org/en/download) and [FFmpeg](https://ffmpeg.org/download.html) with ffprobe. Clone the starter to get the tools and a demo without the production projects.

```sh
git clone --branch starter --single-branch https://github.com/0xCodez/astra-studio.git
cd astra-studio
npm ci
npx playwright install chromium
npm run smoke
```

Open `renders/_smoke/threejs/clip.mp4` to see your first five-second render. With Python and NumPy installed, you also get `clip-sound.mp4`.

Prefer to install without Git? Extract the [ZIP](studio/install/Astra-Studio-Starter.zip?raw=true) or follow the first section of the [single-file edition](studio/install/Astra-Studio.md?raw=true). Both contain the same starter. Open the extracted folder and start at `npm ci`.

## Create a shot

```sh
npm run new -- demo intro
npm run dev -- --port 5201 --strictPort
```

Open [the preview](http://localhost:5201/demo/intro/) and edit `threejs/demo/intro/main.js`. Append `?t=1.5` to freeze the animation, `?pass=clay` to check the lighting or `?pass=wire` to inspect the mesh.

## Work with agents

<p align="center">
  <a href="https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/first-cut/SKILL.md"><img src="studio/gallery/workflow.png" alt="First-cut workflow example in a light terminal" width="100%"></a>
</p>

In a compatible agent host, try the example below. [First cut](https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/first-cut/SKILL.md) takes a single shot from brief to master. [Produce shot](https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/produce-shot/SKILL.md) coordinates work across a larger production.

~~~text
/first-cut orrery Make a five-second clockwork loop.
~~~

## Documentation

- [Install on macOS or Windows](studio/install/SETUP.md) · Python, Blender, Unreal Engine and [checksums](studio/install/SHA256SUMS)
- [Agent workflows](https://github.com/0xCodez/astra-studio/blob/starter/AGENTS.md) · direction, first cuts, multi-shot production and review
- [Capture and review](https://github.com/0xCodez/astra-studio/tree/starter/tools) · frame grabs, loop checks and breakdowns
- [Sound](https://github.com/0xCodez/astra-studio/tree/starter/tools/sound) · cue sheets, synthesis and mixing
- [Kinetic type](https://github.com/0xCodez/astra-studio/tree/starter/python/kinetic) · wide and vertical layouts

## Examples

<a href="studio/gallery/meadow.gif"><img src="studio/gallery/meadow.jpg" width="32%" alt="Meadow, a landscape rendered in Unreal Engine"></a>
<a href="studio/gallery/orrery.gif"><img src="studio/gallery/orrery.jpg" width="32%" alt="Orrery, a five-second Three.js loop"></a>
<a href="studio/gallery/neon.gif"><img src="studio/gallery/neon.jpg" width="32%" alt="Neon Run, a character study in Unreal Engine"></a>

[Meadow](studio/gallery/meadow.gif) and [Neon Run](studio/gallery/neon.gif) use Unreal Engine. [Orrery](studio/gallery/orrery.gif) runs in Three.js. Select a still to play the animation.
