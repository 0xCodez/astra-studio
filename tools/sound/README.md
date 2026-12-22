# tools/sound: звук кодом

Синтез на Python + NumPy, без сэмплов и без сети. Один seed и одни параметры всегда дают тот же
WAV, байт в байт. Формат: 48 кГц, стерео, PCM 24 бит (`--bits 16` по желанию).

Нужно: Python 3.10+ и `pip install numpy`. npm-скрипты сами ищут `python3` / `python` / `py -3`
(можно задать `PYTHON=...`), так что команды одинаковые на Mac и Windows.

## Быстрый путь: звук для шота

```bash
npm run cues -- from-timeline threejs/<project>/<shot>/main.js --out projects/<project>/sound/cues.json
# поправь cues.json руками: пресеты, gain, params, seed
npm run mix -- projects/<project>/sound/cues.json --out renders/<project>/<shot>/mix.wav
npm run mux -- renders/<project>/<shot>/shot.mp4 renders/<project>/<shot>/mix.wav renders/<project>/<shot>/shot-sound.mp4
npm run probe -- renders/<project>/<shot>/shot-sound.mp4
```

Для Unreal: поставь маркеры в Sequencer (клавиша M) и назови их по действию («impact», «door creak»,
«rise 1.5s»). Затем выгрузи их: в Output Log редактора выполни
`py "<repo>/tools/sound/ue_export_markers.py" /Game/<Path>/<Sequence> "<abs>/markers.json"`.
После этого: `npm run cues -- from-markers markers.json --out cues.json`. **Скрипт выгрузки не проверен:**
он написан, пока редактор был занят.

## Пресеты (`npm run synth -- list` печатает параметры и значения по умолчанию)

| пресет | алиас | что это | главные params |
|---|---|---|---|
| wind | | розовый шум в блуждающей полосе, порывы, широкое стерео | low, high, gust_rate, gust_depth, whistle |
| creak | | скрип дерева или верёвки: stick-slip импульсы возбуждают моды корпуса | rate → rate_end, pitch, body, jitter |
| swell | riser | нарастание: полоса шума и тон уходят вверх, амплитуда растёт к концу | f_start, f_end, curve, tone, noise |
| impact | hit | удар: суб с падением высоты, щелчок шума и короткое тело | weight (Гц), drop, decay, punch, brightness |
| click | tick | клик или тик: несколько мс шума и пинга; count>1 даёт серию | count, interval, freq, accent_every |
| drone | hum | гул: стопка гармоник, расстройка по каналам, медленные биения | root, harmonics, detune, air, brightness |
| whoosh | | пролёт: полоса шума вверх и вниз, колоколом, панорама слева направо | f_low, f_high, peak, pan_from, pan_to |

```bash
npm run synth -- impact --dur 1.5 --seed 3 --out hit.wav -p weight=48 -p brightness=0.3
npm run synth -- tick --dur 2 -p count=8 -p interval=0.25 -p accent_every=4 --out clock.wav
```

Каждый пресет нормализуется по пику к −1 dBFS, поэтому `gain` в cue-листе везде значит одно и то же.

## cues.json

```json
{
  "duration": 5.0,
  "seed": 1,
  "master_gain": 0,
  "ceiling": -1.0,
  "cues": [
    {"t": 0.0, "preset": "wind",  "dur": 5,   "gain": -16, "fade_in": 0.5, "note": "bed"},
    {"t": 1.8, "preset": "riser", "dur": 1.4, "gain": -9, "align": "end", "note": "beat charge"},
    {"t": 1.8, "preset": "hit",   "gain": -4, "params": {"weight": 48}, "pan": 0.2, "note": "beat impact"}
  ]
}
```

- `t` задаётся в секундах; `align` бывает `start` (по умолчанию), `center` (середина whoosh ложится на действие)
  или `end` (riser заканчивается ровно на ударе).
- `seed` у cue указывать не обязательно: без него берётся `seed + индекс`, и перестановка cue меняет звук.
  Если звук понравился, впиши seed явно.
- `pan` задаёт баланс от −1 до 1. `fade_in` и `fade_out` задаются в секундах. `note` микшер не читает;
  пиши в нём, к какому действию привязан звук.

`cues from-timeline` читает объект `TIMELINE` без запуска шота. Литерал после `TIMELINE =` или
`defineTimeline({...})` вычисляется в песочнице вместе с простыми числовыми константами файла.
Пресет выбирается по словам в имени бита: `impact`/`hit`/`flash` → impact, `build`/`charge`/`rise` →
swell до конца бита, `title`/`ui` → click, `push`/`orbit`/`reveal` → whoosh по центру и т. д.
Таблица `RULES` лежит в `cues.mjs`. Остальное получает тихий whoosh, а фон задаёт `--bed drone|wind|none`.
Своё сопоставление: `--map impact=hit`. Это **черновик**: проверь его и поправь.

## Микс и лимитер

`mix.py` суммирует cue и пропускает микс через look-ahead лимитер. Требуемое усиление
`min(1, ceiling/peak)` сначала берётся как минимум по окну ±10 мс, затем сглаживается скользящим
средним по ±5 мс. Каждое значение в среднем не больше требуемого, поэтому потолок не пробивается
никогда, а усиление меняется плавными рампами без щелчков. Лог печатает пик, RMS, максимальное GR
и число сэмплов над потолком (должно быть 0, иначе exit 1).

## mux

`npm run mux -- <video.mp4> <audio.wav> <out.mp4> [--offset S]`: видео копируется без
перекодирования, аудио кодируется в AAC 192k 48 кГц. Длина выхода всегда равна длине видео:
длинное аудио обрезается, короткое добивается тишиной. `--offset` сдвигает звук (±секунды).

## Правила студии

- Только синтез или CC0. Всё записывай в `projects/<project>/CREDITS.md`, шаблон лежит в `CREDITS-template.md`.
- Каждый удар привязан к действию в кадре. Ролик должен читаться и без звука.
