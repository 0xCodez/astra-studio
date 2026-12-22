# tools/

Для подбора примеров и проверки комплекта достаточно Node.js 24. Для видео нужны
`ffmpeg` и `ffprobe` в PATH, для звука ещё Python 3.10+ с NumPy.
[Быстрый старт](../START-HERE.ru.md) · [English](../START-HERE.md)

| команда | что делает |
|---|---|
| `npm run studio:check` | локальная проверка библиотеки, скриптов, ролей, моделей и ссылок на файлы |
| `npm run studio:check -- --media` | дополнительно декодировать все три клипа и проверить аудиодорожки через FFmpeg |
| `npm run models` | после `npm ci` создаёт автономный просмотрщик корпуса и лодки в `renders/studies/models.html` |
| `npm run study -- "вода, поля и горы"` | подобрать учебные примеры на русском или английском |
| `npm run study -- "волны среди скал" --out surf --pdf` | локальный PDF с текстом задания и кадрами. Нужны Playwright и Chromium |
| `npm run study -- --id skiff,stroke --out river --media` | собрать папку `renders/studies/river/` для передачи материалов по теме |
| `npm run observe -- demo pass PHY-wave-01 studio/atlas/clips/breaker.mp4 local 0 4` | создать лист из 12 фаз и незаполненную карточку проверки, см. [инструкцию](../studio/atlas/SOURCING.md) |
| `npm run new -- <project> <shot>` | новый шот из `threejs/_template` |
| `npm run shot -- <url> <out-prefix> <t...>` | стоп-кадры `?t=` |
| `npm run video -- <url> <out.mp4> [dur] [fps]` | покадровый рендер в MP4 (к url можно добавить `?pass=clay`/`wire`) |
| `npm run sheet -- <out.png> <dir...>` | контакт-лист кадров |
| `npm run compare -- <a.png> <b.png>` | SSIM; ≥ 0.99 = «та же картинка» |
| `npm run probe -- <video> [--expect-fps N --expect-dur S --expect-size WxH] [--json]` | ffprobe-отчёт: длительность, кадры, размер, fps, аудио. Плюс `<name>.first.jpg` / `.last.jpg` (≤1000 px) рядом |
| `npm run loopcheck -- <frames_dir\|video> [--n N] [--f F]` | луп: SSIM кадра F+N против F, скачок скорости и шага на шве, дубль кадра |
| `npm run phone -- <video>` | `<name>.phone.mp4` (360 px), `phone-sheet.png`, `phone-sil.png` (силуэт-маска) |
| `npm run smoke` | 5 с через Three.js и Blender, поиск UE; отчёт в `renders/_smoke/REPORT.md` |
| `npm run synth -- <preset> --dur S --seed N --out x.wav [-p k=v]` | синтез звука (`tools/sound/README.md`) |
| `npm run cues -- from-timeline <main.js> \| from-markers <markers.json> --out cues.json` | черновой cue-лист |
| `npm run mix -- <cues.json> --out mix.wav` | микс cue-листа с лимитером |
| `npm run mux -- <video.mp4> <audio.wav> <out.mp4>` | подмешать звук: видео копируется, AAC 192k, длина как у видео |
| `npm run breakdown -- <final> <clay> <wire> <out.mp4>` | разбор с вайпами и подписями (`tools/breakdown/README.md`) |

## Луп по плейбуку

N = секунды × fps. Рендерить нужно F…F+N, а сдавать F…F+N−1:

```bash
npm run video -- "<url>" renders/<p>/<s>/check.mp4 5.0334 30   # 151 кадр: 0…150
npm run loopcheck -- renders/<p>/<s>/check.mp4 --n 150          # кадр 150 должен совпасть с 0
npm run video -- "<url>" renders/<p>/<s>/loop.mp4 5 30          # мастер: 150 кадров
npm run loopcheck -- renders/<p>/<s>/loop.mp4                   # шов мастера: скачок или дубль?
```

Пороги печатаются в выводе: SSIM ≥ 0.99, рост Δd на шве ≤ 2× от медианы внутри лупа,
шаг на шве от 0.3× до 1.5× соседних (или до p95 разброса шагов внутри лупа). Exit 1 означает FAIL.
