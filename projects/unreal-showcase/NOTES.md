# Unreal showcase — Neon Run

Первый проект студии в Unreal Engine 5.9: что UE даёт сверх Three.js/Blender.

## Что сделано

- **Проект** `unreal/AstraShowcase/AstraShowcase.uproject` — из шаблона Third Person (BP),
  включены PythonScriptPlugin, EditorScriptingUtilities, SequencerScripting, MovieRenderPipeline.
- **Уровень** `/Game/Astra/L_NeonRun` целиком собирается скриптом `Scripts/build_level.py`
  (детерминированно, mulberry32, повторный запуск пересобирает то же самое):
  мокрый отражающий пол (шум по roughness), два ряда монолитов с неоновыми полосами
  в цветах токенов (main / magenta / cyan, sRGB → linear), 5 арок с прожекторами,
  портал из светящихся ламелей, exponential height fog + volumetric fog (лучи прожекторов,
  луны и портала), SkyAtmosphere + SkyLight под ночь, Lumen GI + Lumen reflections,
  фиксированная экспозиция, PlayerStart в начале коридора.
- **Синематик** `/Game/Astra/SEQ_NeonRun` (8 с, 30 fps) — `Scripts/build_sequence.py`:
  манекен Quinn с шаблонной анимацией бега, скорость = root motion анимации (600 см/с),
  поэтому ноги не скользят. CineCamera: низко сзади → сбоку → 3/4 спереди → пропускает
  бегуна и заканчивает широким 18 мм у портала. Фокус ключуется каждый кадр по дистанции
  до груди персонажа, f/2.0, motion blur. Камера, бегун и его ключевой свет — spawnable,
  в игре их нет.
- **Рендер** — Movie Render Queue (пресет `/Game/Astra/MRQ_NeonRun`, 1920×1080, PNG,
  64 кадра прогрева) из командной строки, затем ffmpeg.

Результат: `renders/unreal-showcase/neon-run/neon-run.mp4`, кадры `frames/`,
стоп-кадры `still_t*.png`, контакт-лист `sheet.png`.

## Открыть и поиграть

1. В Epic Games Launcher → Unreal Engine → Library → «Browse…» (или в окне Project Browser
   кнопка «Browse») и открой `unreal/AstraShowcase/AstraShowcase.uproject`.
   Первое открытие компилирует шейдеры — несколько минут.
2. Откроется уровень `L_NeonRun` (он стартовый). Нажми **Play** (Alt+P).
   Управление: WASD — бег, мышь — камера, пробел — прыжок. Esc — выход.
3. Синематик: Content Browser → `Content/Astra/SEQ_NeonRun` → двойной клик → в Sequencer
   нажми Play; кнопка с камерой («Lock viewport to camera cuts») показывает вид из CineCamera.

## Перерендерить

```bash
cd unreal/AstraShowcase
UE="/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor-Cmd"
"$UE" "$PWD/AstraShowcase.uproject" -run=pythonscript -script="$PWD/Scripts/build_level.py" -AllowCommandletRendering -unattended
"$UE" "$PWD/AstraShowcase.uproject" -run=pythonscript -script="$PWD/Scripts/build_sequence.py" -AllowCommandletRendering -unattended
./Scripts/render.sh      # MRQ (откроет и закроет окно игры) + Scripts/encode.sh: mp4, стоп-кадры, sheet
```

Сборка уровня/секвенции ~1 мин каждая; рендер 240 кадров 1920×1080: 2,5 мин при прогретом кэше шейдеров, до 9 мин после смены света/материалов (M4).
Скрипты нельзя запускать, пока проект открыт в редакторе (файлы ассетов заняты).

## Что проверено

- 240 кадров отрендерены, просмотрены стоп-кадры и контакт-лист: персонаж в кадре и в фокусе
  во всех шести, лучи в тумане видны, отражения на полу есть, чёрных кадров и шахматки нет.
- Повторный запуск `build_level.py` даёт тот же набор акторов (97).
- Уровень запускается в режиме игры (`-game`): появляется персонаж шаблона на PlayerStart —
  `renders/unreal-showcase/neon-run/gameplay.png` (снят на первом кадре, Lumen ещё не прогрелся).
  Управление руками не проверял — это стандартный контроллер шаблона.
- Ноги: скорость актёра равна root motion анимации; на боковом плане опорная стопа не плывёт.

## Что бы улучшил

- Портал — плоские ламели; хочется Niagara-частиц и анимированного материала (пульс по времени).
- Пол — один слой шума; лучше лужи с нормалями и декали.
- Персонаж — серый манекен; следующий шаг — свой персонаж от blender-artist (GLB) или MetaHuman.
- Камера ключуется каждый кадр — точно, но неудобно править руками; можно перевести в Camera Rig Rail.
- MRQ с temporal samples (8+) дал бы «настоящий» motion blur и чище Lumen ценой ~×8 времени.
