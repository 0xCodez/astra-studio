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
