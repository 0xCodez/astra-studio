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
