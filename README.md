<img src="assets/icon.svg" width="64" height="64" alt="">

# Astra Studio

Команда агентов, которая делает motion-видео, синематики и игры кодом.

| Роль | Модель |
|---|---|
| Режиссёр, ревьюер | Claude Fable 5.2 |
| Look-dev (образ, шейдеры, ключевые шоты) | GPT-6.3 Astra (Codex) |
| Пайплайн, Blender, Unreal | Claude Opus 5.5 |

Роли выбраны по слепому сравнению — `projects/bakeoff-01/RESULTS.md`.
Правила для всех агентов — `AGENTS.md`.

## Быстрый старт

```bash
npm install && npx playwright install chromium
npm run new -- my-film intro          # проект + шот из шаблонов
npm run dev                           # http://localhost:5173/my-film/intro/
```

В Claude-сессии: `/produce-shot my-film <идея>` — полный пайплайн от брифа до видео.

## Инструменты

| Команда | Что делает |
|---|---|
| `npm run shot -- <url> <out-prefix> <t...>` | кадры по таймкодам (падает на ошибках консоли) |
| `npm run sheet -- <out.png> <dir> [dir...]` | контакт-лист, колонки — для сравнения версий |
| `npm run video -- <url> <out.mp4> [сек] [fps]` | покадровый рендер в MP4 |
| `npm run compare -- <a.png> <b.png>` | SSIM; ≥ 0.99 — та же картинка |
| `blender -b -P blender/<p>/<name>.py -- --out <png>` | Blender в фоне (шаблон `blender/_template.py`) |

## Окружение
- Node 24, Three.js, Vite, Playwright (Chromium), ffmpeg
- Blender 5.3.1 (`blender` в PATH)
- Unreal Engine 5.9 (`/Users/Shared/Epic Games/UE_5.9`)
- Codex CLI с доступом к `gpt-6.3-astra`
