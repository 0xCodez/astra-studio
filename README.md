<p align="center">
  <img src="studio/gallery/astra.png" width="100%" alt="Astra Studio · Motion design, film and games in code">
</p>

<p align="center">
  <a href="#get-started"><strong>Get started</strong></a> · <a href="studio/install/SETUP.md">Setup guide</a> · <a href="https://github.com/0xCodez/astra-studio/tree/starter">Starter source</a> · <a href="#inside-the-studio">Inside the studio</a>
</p>

**Astra Studio** turns a brief into a scene you can run, inspect and render again. Block a camera in Three.js, rig a character in Blender, light a level in Unreal Engine and score the result in Python. The first five-second film runs on a laptop with no paid model access.

<table>
<tr>
<td width="33%"><a href="studio/gallery/meadow.gif"><img src="studio/gallery/meadow.jpg" width="100%" alt="A sunlit tree in a meadow beneath a towering cloud"></a></td>
<td width="33%"><a href="studio/gallery/orrery.gif"><img src="studio/gallery/orrery.jpg" width="100%" alt="A candlelit brass orrery on a watchmaker's table"></a></td>
<td width="33%"><a href="studio/gallery/neon.gif"><img src="studio/gallery/neon.jpg" width="100%" alt="A runner in a violet corridor of light"></a></td>
</tr>
<tr>
<td><strong>Meadow</strong><br><sub>Unreal Engine · Environment</sub></td>
<td><strong>Orrery</strong><br><sub>Three.js · Five-second loop</sub></td>
<td><strong>Neon Run</strong><br><sub>Unreal Engine · Character</sub></td>
</tr>
</table>

<sub>Select a still to play its motion study. The gallery shows production work. The starter contains the reusable tools and a small demo.</sub>

## Get started

Choose one route to the same **70-file English starter**. The `main` branch holds the studio workspace and gallery. The `starter` branch keeps the toolkit separate from production projects.

| Edition | Choose it when you want to… | Get the files |
| --- | --- | --- |
| **Git** | Track updates in a clean checkout | [Browse source](https://github.com/0xCodez/astra-studio/tree/starter) |
| **ZIP** | Extract a ready-to-edit folder | [Download ZIP](studio/install/Astra-Studio-Starter.zip?raw=true) |
| **One Markdown file** | Carry the guide, verified extractor and source together | [Download Markdown](studio/install/Astra-Studio.md?raw=true) |

For Git, clone the starter. For ZIP or Markdown, restore the folder using the [installation guide](studio/install/SETUP.md) and open a terminal there.

```sh
git clone --branch starter --single-branch https://github.com/0xCodez/astra-studio.git
cd astra-studio
```

With **Node.js 24** and **FFmpeg** including ffprobe on your path, run

```sh
npm ci
npx playwright install chromium
npm run smoke
```

Look in `renders/_smoke/threejs/` for your first film. Python with NumPy adds synthesized audio. The [setup guide](studio/install/SETUP.md) covers macOS, Windows PowerShell, optional engines, troubleshooting and [checksums](studio/install/SHA256SUMS).

## Inside the studio

| Stage | What you make | Where to look |
| --- | --- | --- |
| **01 Direct** | A five-part brief, shot list and timed beats | [Project templates](https://github.com/0xCodez/astra-studio/tree/starter/projects/_template) |
| **02 Build** | A reproducible scene with a camera, materials and motion | [Three.js stage](https://github.com/0xCodez/astra-studio/tree/starter/threejs/shared) · [Blender](https://github.com/0xCodez/astra-studio/tree/starter/blender) |
| **03 Finish** | A score tied to action, kinetic type and an encoded master | [Sound](https://github.com/0xCodez/astra-studio/tree/starter/tools/sound) · [Type](https://github.com/0xCodez/astra-studio/tree/starter/python/kinetic) |
| **04 Review** | Edge frames, loop checks, phone silhouettes and a final → clay → wire edit | [Review tools](https://github.com/0xCodez/astra-studio/tree/starter/tools) · [Breakdowns](https://github.com/0xCodez/astra-studio/tree/starter/tools/breakdown) |

### Make your first shot

Run these commands inside the starter, then visit [the preview](http://localhost:5201/demo/intro/). Append `?t=1.5` to inspect an exact moment, `?pass=clay` to study the light, or `?pass=wire` to examine the geometry.

```sh
npm run new -- demo intro
npm run dev -- --port 5201 --strictPort
```

### Work with agents

The studio can run by hand or with an agent host. Our production roles pair **Fable 5.2** for direction and review, **GPT-6.3 Astra** for the first cut and **Opus 5.5** for pipeline, Blender and Unreal work. Model access is configured separately.

- [**First cut**](https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/first-cut/SKILL.md) gives one artist ownership of a short film from the brief through delivery.
- [**Produce shot**](https://github.com/0xCodez/astra-studio/blob/starter/.claude/skills/produce-shot/SKILL.md) divides a larger production into shots with shared timing, color and review rules.

[Production guide](https://github.com/0xCodez/astra-studio/blob/starter/AGENTS.md) · [Role cards](https://github.com/0xCodez/astra-studio/tree/starter/.claude/agents) · [Task templates](https://github.com/0xCodez/astra-studio/blob/starter/studio/astra-task.md)
