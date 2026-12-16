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
