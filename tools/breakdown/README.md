# Breakdown: final → clay → wire

Разбор показывает, что картинка построена честно, а не нарисована поверх. Три прохода одной и той
же камеры склеиваются вайпом в один ролик:

```bash
npm run breakdown -- final.mp4 clay.mp4 wire.mp4 breakdown.mp4
#   [--labels FINAL,CLAY,WIRE] [--xfade 0.6] [--transition wipeleft] [--seg S] [--continuous] [--corner bl]
```

- По умолчанию проходы идут целиком, один за другим. Для лупов на 5–10 с это правильный вариант.
- С `--seg S` от каждого прохода берутся первые S секунд.
- С `--continuous` время шота идёт один раз и делится между проходами, так что картинка не останавливается
  на вайпах. Подходит для длинных шотов.
- Подпись в углу рисуется встроенным битмап-шрифтом (`tools/lib/bitmap-font.mjs`). Сборке ffmpeg
  не нужен `drawtext`/freetype: в Homebrew-ffmpeg его нет.
- Размер и fps выхода берутся с первого файла. Звука на выходе нет; если нужен, подмешай `npm run mux`.
- Переход можно сменить на любой из `xfade`: `wipeleft`, `slideleft`, `fade`, `circleopen`…

## Three.js: `?pass=clay|wire`

Работает в любом шоте на `threejs/shared/stage.js`, править шот не нужно:

```bash
npm run video -- "http://localhost:<PORT>/<project>/<shot>/" renders/<p>/<s>/final.mp4 5 30
npm run video -- "http://localhost:<PORT>/<project>/<shot>/?pass=clay" renders/<p>/<s>/clay.mp4 5 30
npm run video -- "http://localhost:<PORT>/<project>/<shot>/?pass=wire" renders/<p>/<s>/wire.mp4 5 30
```

- `clay`: каждый меш получает матовый серый `MeshStandardMaterial`, свет шота остаётся
  (цветные ключи красят глину, так и задумано). С `&light=neutral` свет шота заменяется нейтральным
  студийным: так глина получается чисто серой.
- `wire`: тот же clay плюс каркас со скрытыми линиями (depth pre-pass + wireframe).
- Проход рендерит сцену stage напрямую в canvas камерой stage. Свой пост шота (composer, render
  target, ink-шейдеры) относится к образу и пропускается. Если шот снимает другой камерой, передай
  `run({ ..., passCamera })`.
- По умолчанию: Points, Lines и Sprites остаются как есть, аддитивные меши (свечения) скрыты,
  `BackSide`-меши (купол неба) становятся ровным фоном. Титры из `shared/title.js` остаются читаемыми.
- Управление на объекте: `obj.userData.pass = 'keep' | 'hide' | <Material>`. Последний вариант задаёт
  свою глину, например ShaderMaterial, который сохраняет смещение вершин в вершинном шейдере
  (стандартная глина его не повторит).
- Без `?pass` код проходов не выполняется. Кадры `_template` и `meadow/lookdev` до и после
  изменения совпадают байт в байт (SSIM 1.00000).
- Цвета берутся из `TOKENS.pass` в `shared/tokens.js`.

## Blender: `blender_passes.py`

```bash
blender -b scene.blend -P tools/breakdown/blender_passes.py -- --out renders/<p>/<s>/passes \
  [--pass clay|wire|both] [--camera Cam] [--start 1 --end 120] [--res 1280x720] [--video]
```

- `clay`: Workbench со студийным светом и cavity, все объекты одного серого цвета (object color).
- `wire`: тот же clay плюс тёмный каркас. У каждого меша появляется связанный двойник с модификатором
  Wireframe в конце стека, поэтому арматуры, модификаторы и анимация сохраняются. Толщина по
  умолчанию равна 0.12% диагонали сцены, задаётся через `--wire-thickness`.
- Freestyle не используется: в Blender 5.3 Workbench не рисует штрихи Freestyle (проверено).
- .blend не сохраняется. `--demo` собирает тестовую сцену; её использует `npm run smoke`.
- На выходе получаются `<out>/clay/####.png` и `<out>/wire/####.png`, а с `--video` ещё `clay.mp4` и `wire.mp4`.
- Проверено на Blender 5.3.1: 120 кадров 640×360 на оба прохода за ~6 с.

## Unreal: рецепт MRQ (`ue_mrq_passes.py`, **НЕ ПРОВЕРЕН**)

Скрипт написан, пока редактор был занят другим агентом, и ни разу не запускался. Первый запуск
делай на копии проекта или на коротком диапазоне `--range`.

| проход | как получается |
|---|---|
| lit | `MoviePipelineDeferredPassBase`: финальный образ |
| clay | `MoviePipelineDeferredPass_LightingOnly`: свет шота на нейтральном альбедо. С `--clay material` вместо него переопределение `M_Breakdown_Clay` |
| unlit | `MoviePipelineDeferredPass_Unlit`: base color без света |
| wire | Unlit-рендер уровня, где все меши и ландшафт переопределены `M_Breakdown_Wire` (белый wireframe, unlit). Небо, туман, облака и SkyLight скрыты. Получается маска: белые линии на чёрном |

В редакторе (Output Log → Python). Override живёт только в памяти и откатывается после очереди:

```text
py "<repo>/tools/breakdown/ue_mrq_passes.py" --map /Game/Meadow/L_Meadow --sequence /Game/Meadow/SEQ_Meadow --out "<repo>/renders/meadow/passes" --passes lit,clay --render
py "<repo>/tools/breakdown/ue_mrq_passes.py" --map /Game/Meadow/L_Meadow --sequence /Game/Meadow/SEQ_Meadow --out "<repo>/renders/meadow/passes" --passes wire --render
```

wire (и clay через материал) рендерится отдельной очередью: override действует на все задания очереди.

Без редактора (headless) скрипт создаёт MRQ-конфиги `/Game/Breakdown/MRQ_Breakdown_*` и копию уровня
`/Game/Breakdown/<Level>_Wire`, а потом печатает командные строки (`-game -LevelSequence
-MoviePipelineConfig`, как в `unreal/MeadowScene/Scripts/render.sh`):

```text
UnrealEditor-Cmd <project>.uproject -run=pythonscript -script="<repo>/tools/breakdown/ue_mrq_passes.py --map ... --sequence ... --out ... --save-wire-level"
```

Сборка разбора:

```bash
ffmpeg -framerate 30 -i passes/lit/lit.%04d.png   -c:v libx264 -pix_fmt yuv420p final.mp4    # то же для clay и wire
node tools/breakdown/overlay.mjs clay.mp4 wire.mp4 clay-wire.mp4    # маска линий затемняет clay
npm run breakdown -- final.mp4 clay.mp4 clay-wire.mp4 breakdown.mp4
```

`overlay.mjs` считает `clay × (1 − 0.85 × mask)`. На Three.js-проходах проверено: clay плюс маска
(wire − clay) восстанавливают wire с SSIM 0.990.

Известные риски UE: обёртка `set_actor_hidden_in_game` на некоторых акторах, привязки
LevelSequence в дублированном уровне (possessables по пути актора), Nanite/WPO-меши с wireframe-материалом.
