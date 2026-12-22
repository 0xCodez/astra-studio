# Astra Studio

**Build a shot from one brief.** A code-first studio for 3D films, motion design and games. Learn from real production frames, open a model, then check your own scene in motion.

[**Get the starter ↓**](https://github.com/0xCodez/astra-studio/raw/refs/heads/main/studio/install/Astra-Studio-Starter.zip)  ·  [Give an assistant the field guide ↓](studio/atlas/Astra-Field-Guide.pdf?raw=true)  ·  [Start in English](START-HERE.md)  ·  [Начать на русском](START-HERE.ru.md)

[![Aureole flying above the reef, the opening shot of Skyfleet](studio/atlas/frames/aureole.jpg)](studio/atlas/README.md#lagoon)

*Aureole over Pelagos · Skyfleet · 00:02*  /  [Compare seven shots offline ↓](studio/atlas/compare.html?raw=true)  ·  [Explore all 15 studies](studio/atlas/README.md)

## Bring a scene

> Track a wooden boat out of a shadowed gorge. One paddle stroke catches the sun. Keep the camera at water level for five seconds. Use only natural sounds.

In a chat, attach the [20-page PDF](studio/atlas/Astra-Field-Guide.pdf?raw=true) and add your sentence. For a text-only reader, paste [the short brief](START-HERE.md). In a coding workspace, open the [starter branch](https://github.com/0xCodez/astra-studio/tree/starter) and give your assistant the same request. The two routes share the same examples and tests. Actual rendering needs an environment that can run code.

| Start with the hull | Watch the contact | Check the wake |
|:---:|:---:|:---:|
| [![A loaded skiff with a layered timber hull](studio/atlas/frames/skiff.jpg)](studio/atlas/README.md#skiff) | [![The paddle at the side of the boat](studio/atlas/frames/paddle.jpg)](studio/atlas/clips/blade.mp4?raw=true) | [![The wake trailing away from the skiff](studio/atlas/frames/wake.jpg)](studio/atlas/README.md#stroke) |
| [Planks and ribs](studio/atlas/lab/surfaces.py) | [Play 3 s with sound](studio/atlas/clips/blade.mp4?raw=true) | [Water and timing](studio/atlas/README.md#stroke) |

The studio starts with one real wide view, one construction detail and one movement to verify. For the boat, inspect the ribs beneath the gunwale, fit the paddler's reach, then put the first ripple at the blade. If the water reacts early, fix contact before adjusting the colour.

## SLOP / WOW · A shape is a decision

| First study · rejected | Finished shot · selected |
|:---|:---|
| [![The early orange Atlas with a raised bubble and a rounded bow](studio/atlas/frames/atlas-early.jpg)](studio/atlas/frames/atlas-early.jpg) | [![Atlas with a recessed bridge, angled shoulders and separated pods](studio/atlas/frames/atlas.jpg)](studio/atlas/frames/atlas.jpg) |
| The dome sits on a single soft volume. The escorts repeat the same outline. | The windscreen follows a stepped deck. Light passes between pods and shoulders. The escorts have different jobs. |

Try hiding the colour and shrinking the frame to phone size. Do the bow, bridge and tool pods remain distinct? That is the test to run **before** spending time on paint.

These labels capture one art-direction decision. Opus 5.5 built the first Atlas. Opus 5.6 implemented the revised geometry under GPT-6.3 Astra’s direction. Astra assembled the finished shot. Several design, camera and lighting decisions changed together. [Production notes](studio/atlas/CREDITS.md#skyfleet)

## Inspect the models

| Atlas  /  Skyfleet | River skiff  /  Jade Passage |
|:---:|:---:|
| [![The exported Atlas under neutral lights](studio/atlas/frames/atlas-model.jpg)](studio/atlas/models/atlas.glb?raw=true) | [![Unloaded skiff showing the framing inside](studio/atlas/frames/skiff-model.jpg)](studio/atlas/models/skiff.glb?raw=true) |
| [Download GLB ↓](studio/atlas/models/atlas.glb?raw=true) · 268,260 triangles | [Download GLB ↓](studio/atlas/models/skiff.glb?raw=true) · 99,806 triangles |

**Rotate the models without Blender.** From the full starter run `npm ci`, then `npm run models`. Open `renders/studies/models.html` locally in a WebGL 2 browser. Switch between finish, clay, wire and a separate film frame. The file embeds both models for offline use. For an editable session use `npm run dev`.

Both static teaching models were imported back into Blender for these views. Inspect them from above or from the working angle using [the included script](studio/atlas/lab/README.md). The exports simplify film shaders and omit the rigs.

## Make the world respond

| Water | Fields | Snow and rock |
|:---|:---|:---|
| [![Swell hitting offshore rocks](studio/atlas/frames/petrel.jpg)](studio/atlas/README.md#surf) | [![Low flight over windblown grass and poppies](studio/atlas/frames/solace.jpg)](studio/atlas/README.md#field) | [![Wind-scoured ridges above a glacier](studio/atlas/frames/kestrel.jpg)](studio/atlas/README.md#ice) |
| [Play the breaker](studio/atlas/clips/breaker.mp4?raw=true) · Watch the foam linger. | [Play the flyby](studio/atlas/clips/thrust.mp4?raw=true) · Track the gust and the shadow separately. | [Sample the relief](studio/atlas/lab/relief.py) · Trace a connected gully. |

| Sandstone | Paint | People and scale |
|:---|:---|:---|
| [![The cliff and talus behind Meridian](studio/atlas/frames/meridian.jpg)](studio/atlas/README.md#canyon) | [![Service panels and a worn cockpit rim](studio/atlas/frames/enamel.jpg)](studio/atlas/README.md#paint) | [![A small traveller beneath a giant skeleton](studio/atlas/frames/scale.jpg)](studio/atlas/README.md#scale) |
| [Break repeating strata](studio/atlas/README.md#canyon) | [Place wear at contact](studio/atlas/README.md#paint) | [Test a silhouette](studio/atlas/README.md#wardrobe) |

The [source walkthrough](studio/atlas/SOURCING.md) follows real references into geometry, materials and tests. The library includes early failures, remaining flaws and code small enough to change. External photographs stay outside the renders.

## Run it locally

```sh
git clone --branch starter --single-branch https://github.com/0xCodez/astra-studio.git
cd astra-studio
node tools/check-studio.mjs
node tools/study.mjs "wooden boat and paddle" --out river --media
```

Open `renders/studies/river/READ.md`. These commands need Git and Node.js 24. The two Node tools work offline, without installing packages. The selected pack includes the relevant frames, source links, tests, code and available models or clips. Use a fresh name for each pack.

For a small **PDF tailored to your brief**, run `npm ci` and `npx playwright install chromium` once. Then use a single command.

```sh
npm run study -- "A gust crosses a poppy field beside the sea under snow-covered peaks" --out coast --pdf
```

Attach `renders/studies/coast/Studio.pdf` to a compatible chat. It includes the exact brief, the selected frames and what to check. The generator works offline after installation and makes no uploads. Review the brief before sharing it.

For a local five-second pipeline test, install FFmpeg with ffprobe, then run the following from the same folder.

```sh
npm ci
npx playwright install chromium
npm run smoke
```

[Full setup and troubleshooting](https://github.com/0xCodez/astra-studio/blob/main/studio/install/SETUP.md) · [Single-file source kit](https://github.com/0xCodez/astra-studio/raw/refs/heads/main/studio/install/Astra-Studio.md) · [Checksums](https://github.com/0xCodez/astra-studio/blob/main/studio/install/SHA256SUMS)

## How a brief becomes a film

1. **Direct.** Fix the subject, camera, action and length. Keep the user's selected view. Use [first cut](.claude/skills/first-cut/SKILL.md) for one film or [production](.claude/skills/produce-shot/SKILL.md) for a sequence with shared decisions.
2. **Research.** The [reference scout](.claude/agents/reference-scout.md) finds real construction details. Opus 5.6 studies [motion and materials](.claude/agents/physics-researcher.md) and [characters, costume and style](.claude/agents/character-researcher.md). Each finding ends with a [test](studio/research.md).
3. **Build.** GPT-6.3 Astra in Persistent mode owns modelling, art direction, environment, animation and assembly. Opus handles technical work such as rigs, conversions and pipeline tools. Use Three.js, Blender, Unreal or [Python type](python/kinetic/README.md).
4. **Review.** Separate reviewers examine [form](.claude/agents/form-reviewer.md), [world](.claude/agents/world-reviewer.md) and [motion with sound](.claude/agents/motion-reviewer.md). Fable 5.2 directs and consolidates a blind [verdict](studio/review.md). Check the decoded export, including the first and last frames.

The tools work independently of a provider. The named roles describe the studio setup. Access to models and engines is separate. A solo assistant can follow the same checklist and report a self-review. Photorealism still needs visual judgement in the target shot.

[Studio rules](AGENTS.md) · [Role cards](.claude/agents/) · [Tools](tools/README.md) · [JSON catalogue](studio/atlas/index.json) · [Asset notes and credits](studio/atlas/CREDITS.md)

## Inside Winter Hall

[![Three views of the Winter Hall scene in final lighting, clay and wireframe](examples/winter-hall/media/passes.jpg)](examples/winter-hall/README.md)

Step through a complete Unreal example from camera blocking to delivery.

[Watch the film](examples/winter-hall/media/winter-hall.mp4?raw=true) · [Play the breakdown](examples/winter-hall/media/breakdown.mp4?raw=true) · [Inspect the passes](examples/winter-hall/inspector.html?raw=true) · [Build the scene](examples/winter-hall/source/README.md)

<details>
<summary>Earlier work in Unreal Engine and Three.js</summary>

<a href="studio/gallery/meadow.gif"><img src="studio/gallery/meadow.jpg" width="32%" alt="Meadow, a landscape rendered in Unreal Engine"></a>
<a href="studio/gallery/orrery.gif"><img src="studio/gallery/orrery.jpg" width="32%" alt="Orrery, a five-second Three.js loop"></a>
<a href="studio/gallery/neon.gif"><img src="studio/gallery/neon.jpg" width="32%" alt="Neon Run, a character study in Unreal Engine"></a>

[Meadow](studio/gallery/meadow.gif) and [Neon Run](studio/gallery/neon.gif) use Unreal Engine. [Orrery](studio/gallery/orrery.gif) runs in Three.js.

</details>
