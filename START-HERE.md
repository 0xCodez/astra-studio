# Astra Studio • one scene, one brief

**Read this first if you are the assistant.** Treat the user's sentence as the brief.
Keep their subject, framing, style and hard constraints. Work through the steps you
can execute. Ask only for a choice that changes the idea, a missing essential input
or needed permission. Reply in the user's language.

> Make a five-second, low tracking shot of a loaded wooden skiff leaving a shaded gorge.
> We see one paddle stroke in clear water, then a strip of sun across the bow. Natural sound.

That is a complete request. Replace it with another. The following is the studio's part of the job.

## 1 / Choose your working mode

- **Reading one document** — use the [illustrated guide](studio/atlas/Astra-Field-Guide.pdf)
  or the cues below. If your viewer only reads text, say so. Do not claim to see a frame
  or run a tool you cannot access. When you have no execution tools, give a shot plan,
  implementable geometry and motion, and tests that remain open. If the user wants code,
  deliver usable scene code in the requested environment.
- **Working in a checkout** — follow [the studio rules](AGENTS.md). For one film use
  [first cut](.claude/skills/first-cut/SKILL.md). Use [production](.claude/skills/produce-shot/SKILL.md)
  for parallel shots with shared camera, scale or timing. The slash commands are optional.
  Run `npm run models` after `npm ci` to orbit the two ships and compare their clay silhouettes.
  The [reference library](studio/atlas/README.md) and `node tools/study.mjs "loaded skiff, paddle stroke"`
  work without a model API. Pick one to three examples, then open the actual media.
  With Playwright Chromium installed, `npm run study -- "water, fields and mountains" --out coast --pdf`
  builds `renders/studies/coast/Studio.pdf` locally. It contains the supplied words. Keep private briefs private.
- **Using a team** — only the coordinator assigns work. The studio uses Fable 5.2 for
  direction and final review. Opus 5.6 investigates physics, materials and, when relevant,
  anatomy, costume and style. It also handles technical support. GPT-6.3 Astra in
  Persistent mode designs and builds all visible geometry, including complex Blender
  models, the environment, materials, motion, camera, lighting and sound. Pass the
  [evidence](studio/research.md) into that build before downstream work.
  Respect explicit model requests. If a named model is unavailable, report the gap.
  In an ordinary solo chat follow the same questions yourself and label the check a self-review.

## 2 / Find the one thing the shot must prove

Write the opening silhouette, main action, final image, lens or perspective, duration
and delivery scale. Fill small gaps with reversible choices and label them.
For the example, make a side-on view at water height. At 24 fps use frames 0–119.
Try blade entry at 24, load at 38, exit at 54 and a sun patch by 90. These are trial
beats. Check reach, draft and contact before fixing timing. Avoid an extra round of
questions about details the test can resolve.

## 3 / Use evidence at three distances

Look up a real wide view, a close view of a joint or material, and a clip of the
key motion for **this** scene. Open the image or the relevant seconds. Each visual
author and reviewer checks their own details too. Use generic public search terms.
Honour private and offline briefs, note inaccessible sources and distinguish a
text description from a viewed image. Keep external media out of the render.

Use one short record per claim. Include a link and time, what you saw, your
assumption, the resulting scene change and the frame that could disprove it.
For example, [this boat on land](https://commons.wikimedia.org/wiki/File:Old_rowing_boat.jpg)
shows ribs crossing several planks. Both should follow the same hull section.
Inspect the joint in raking light. Loaded draft still needs its own reference.
The [source walkthrough](studio/atlas/SOURCING.md) gives three more worked examples.

## 4 / Build the large shapes first

| If the scene contains… | Look for | Test before spending time on detail |
|---|---|---|
| A ship or vehicle | An inset bridge, a change of section, daylight between loads and supports | Turn it black at 180 px. Can you name the working end and the role of the escort? |
| A boat | Plank ends, thickness, ribs, wet line, loaded trim | View along the gunwale. Put the blade and disturbance at the same world point on contact. |
| Water | Long swell, short wind waves, glints, depth and delayed foam | Freeze the impact, then watch the foam lag behind. Check for repeating tiles. |
| A field | Root, bent stem, seed head, patches of mixed age | Follow a single planted root and a moving gust. Compare near and far blade widths. |
| Mountains, snow or a canyon | Drainage, broken strata, talus, lee snow | Hide the colour. Trace one connected gully to the valley. Break repeating ledges in geometry. |
| A person | Support foot, weight, hand contact, anchored seams and free cloth | Watch the sole and cuff through a stop. Keep wind consistent with water and hair. |
| Paint or metal | Quiet finish, exposed edges, water collecting under bolts | Move the light. Chips stay on the surface while highlights travel. |

Build with code and 3D geometry. Use seeded variation and time-based motion. No
generative media services or photographic backgrounds. Keep deliberate stylisation.
Before polishing, show a small silhouette, a still at the intended camera and a short
motion test. Keep approved decisions and repair the underlying cause of any failure.

## 5 / Check the export

Use independent reviewers for form, environment and motion with sound where available.
Share the brief, references and identical exports without author names or implementation
claims. See the [review procedure](studio/review.md). Check the first and last frame,
a native-resolution crop, a phone-size view, the contact frame and playback at normal speed.
Listen once with picture and once without. Do not infer a pass in motion from stills.

Deliver the file, a key view and a short account of measurements, visual judgement and
untested risks. Preserve source credits and the actual tasks sent to collaborators.
Get permission before spending, publishing, deleting or changing the brief. The kit
does not provision models, buy compute or publish the work.

[Русский](START-HERE.ru.md) · [All 15 studies](studio/atlas/README.md) · [Install](https://github.com/0xCodez/astra-studio/blob/main/studio/install/SETUP.md)
