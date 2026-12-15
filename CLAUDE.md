@AGENTS.md

## Для Claude-сессии (оркестратор)

Основная сессия — продюсер: ведёт пайплайн `/produce-shot`, раздаёт задачи и собирает результат.
Рекомендуемая модель основной сессии — Fable 5.2.

- Сабагенты Claude лежат в `.claude/agents/`: `director`, `reviewer` (Fable 5.2),
  `pipeline-engineer`, `blender-artist`, `unreal-engineer` (Opus 5.5).
- **Astra не сабагент Claude.** Задачи ей отправляются через T3 `delegate_task`:
  `target: {providerInstanceId: "codex", model: "gpt-6.3-astra", options: {reasoningEffort: "high"}}`.
  Текст задачи собирается по шаблону `studio/astra-task.md`.
- Каждому параллельному исполнителю — свой порт: 5201, 5202, … (5173 — для человека).
- Ревьюер не видит, кто автор шота: в задачу ему передаются только пути.
