// Draft a sound cue list from a shot's TIMELINE or from sequence markers. Edit the JSON, then mix.
//
//   node tools/sound/cues.mjs from-timeline threejs/<project>/<shot>/main.js [--out cues.json] [opts]
//   node tools/sound/cues.mjs from-markers markers.json [--out cues.json] [opts]
//
// opts: --bed wind|drone|none (default drone)   --map beatName=preset (repeatable)   --seed N
//
// TIMELINE is read without running the shot: the object literal after `TIMELINE =` (plain or
// `defineTimeline({...})`) is cut out by brace matching and evaluated in a sandbox together with
// the file's simple numeric constants (e.g. `const BEAT = 0.5;`). Beats are [start, end] pairs
// or single times; `beats: {...}` is used when present.
//
// markers.json (export from UE with tools/sound/ue_export_markers.py, or write by hand):
//   { "fps": 30, "duration": 10, "markers": [ { "frame": 45, "label": "impact" },
//                                              { "time": 2.0, "label": "rise", "duration": 1.5 } ] }
//
// Preset per beat comes from keywords in its name (see RULES); --map overrides; everything else
// gets a soft whoosh. Every hit is tied to an action: cue notes name the beat they came from.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { pathToFileURL } from 'node:url';
import vm from 'node:vm';

const BED_GAIN_DB = -18;
const DEFAULT_SEED = 1;

// Keyword → how a beat sounds. First match wins. `at`: where in the beat the cue sits.
const RULES = [
  { preset: 'impact', gain: -4, at: 'start', words: ['hit', 'impact', 'flash', 'slam', 'land', 'boom', 'drop', 'burst', 'explode', 'strike', 'crash', 'bang', 'peak', 'snap'] },
  { preset: 'swell', gain: -9, at: 'span-end', words: ['build', 'rise', 'riser', 'gather', 'charge', 'swell', 'grow', 'tension', 'anticipation', 'converge', 'approach'] },
  { preset: 'click', gain: -10, at: 'start', words: ['title', 'text', 'type', 'tick', 'ui', 'click', 'logo', 'cut', 'blink', 'beat'] },
  { preset: 'creak', gain: -10, at: 'start', words: ['creak', 'door', 'wood', 'swing', 'rope', 'hinge', 'open', 'bend'] },
  { preset: 'wind', gain: -14, at: 'span', words: ['wind', 'air', 'breeze', 'gust', 'storm'] },
  { preset: 'drone', gain: -16, at: 'span', words: ['hum', 'drone', 'hold', 'calm', 'idle', 'linger', 'float'] },
  { preset: 'whoosh', gain: -9, at: 'center', words: ['push', 'whip', 'swipe', 'pass', 'fly', 'dash', 'zoom', 'orbit', 'pan', 'move', 'transition', 'wipe', 'spin', 'reveal', 'turn'] },
];
const FALLBACK = { preset: 'whoosh', gain: -14, at: 'center' };
const MIN_CUE_S = 0.25;   // a span shorter than this plays the preset's default length
const MAX_WHOOSH_S = 1.2; // longer whooshes stop reading as one movement

function parseArgs(argv) {
  const [mode, input, ...rest] = argv;
  const opts = { mode, input, out: null, bed: 'drone', map: {}, seed: DEFAULT_SEED };
  for (let i = 0; i < rest.length; i++) {
    const key = rest[i];
    const value = rest[++i];
    if (key === '--out') opts.out = value;
    else if (key === '--bed') opts.bed = value;
    else if (key === '--seed') opts.seed = Number(value);
    else if (key === '--map') { const [beat, preset] = value.split('='); opts.map[beat] = preset; }
    else throw new Error(`unknown option ${key}`);
  }
  return opts;
}

// Cut the balanced {...} starting at `open`, skipping strings and comments.
function cutObject(text, open) {
  let depth = 0;
  for (let i = open; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"' || ch === "'" || ch === '`') {
      for (i++; i < text.length && text[i] !== ch; i++) if (text[i] === '\\') i++;
    } else if (ch === '/' && text[i + 1] === '/') {
      i = text.indexOf('\n', i); if (i < 0) break;
    } else if (ch === '/' && text[i + 1] === '*') {
      i = text.indexOf('*/', i) + 1;
    } else if (ch === '{') depth++;
    else if (ch === '}' && --depth === 0) return text.slice(open, i + 1);
  }
  throw new Error('unbalanced braces after TIMELINE');
}

export function readTimeline(file) {
  const text = readFileSync(file, 'utf8');
  const head = text.match(/\bTIMELINE\s*=\s*(?:defineTimeline\s*\(\s*)?\{/);
  if (!head) throw new Error(`no "TIMELINE = {" or "TIMELINE = defineTimeline({" in ${file}`);
  const literal = cutObject(text, head.index + head[0].length - 1);

  // Simple numeric constants the literal may refer to, evaluated in file order.
  const context = vm.createContext({ Math });
  const constant = /^\s*(?:export\s+)?const\s+([A-Za-z_$][\w$]*)\s*=\s*([^;\n]+);?\s*(?:\/\/.*)?$/gm;
  for (const [, name, expression] of text.matchAll(constant)) {
    if (name === 'TIMELINE' || !/^[\w$\s.+\-*/()]+$/.test(expression)) continue;
    try {
      const value = vm.runInContext(`(${expression})`, context, { timeout: 50 });
      if (typeof value === 'number' && Number.isFinite(value)) context[name] = value;
    } catch { /* not a plain number: skip */ }
  }
  const timeline = vm.runInContext(`(${literal})`, context, { timeout: 100 });
  return normalizeTimeline(timeline);
}

function normalizeTimeline(timeline) {
  const duration = Number(timeline.duration);
  const source = timeline.beats && typeof timeline.beats === 'object' ? timeline.beats : timeline;
  const beats = [];
  for (const [name, value] of Object.entries(source)) {
    if (['duration', 'fps', 'beats', 'loop'].includes(name)) continue;
    if (typeof value === 'number') beats.push({ name, start: value, end: value });
    else if (Array.isArray(value) && value.length >= 2) beats.push({ name, start: Number(value[0]), end: Number(value[1]) });
    else if (value && typeof value === 'object' && 'start' in value) beats.push({ name, start: Number(value.start), end: Number(value.end ?? value.start) });
  }
  beats.sort((a, b) => a.start - b.start);
  return { duration: Number.isFinite(duration) ? duration : Math.max(0, ...beats.map(b => b.end)), beats };
}

export function readMarkers(file) {
  const data = JSON.parse(readFileSync(file, 'utf8'));
  const fps = Number(data.fps ?? 30);
  const beats = (data.markers ?? []).map((marker, index) => {
    const start = marker.time ?? marker.frame / fps;
    const length = marker.duration ?? (marker.frames ? marker.frames / fps : 0);
    return { name: marker.label || `marker${index}`, start: Number(start), end: Number(start) + Number(length) };
  }).sort((a, b) => a.start - b.start);
  const duration = Number(data.duration ?? Math.max(0, ...beats.map(b => b.end)) + 1);
  return { duration, beats };
}

function ruleFor(name, map) {
  if (map[name]) return { preset: map[name], gain: -8, at: map[name] === 'swell' || map[name] === 'riser' ? 'span-end' : 'start' };
  // camelCase and snake_case both split into words; long keywords also match inside a word.
  const words = name.replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z]+/).filter(Boolean);
  const lower = name.toLowerCase();
  const matches = word => words.includes(word) || (word.length >= 4 && lower.includes(word));
  return RULES.find(rule => rule.words.some(matches)) ?? FALLBACK;
}

export function draftCues({ duration, beats }, { bed = 'drone', map = {}, seed = DEFAULT_SEED } = {}) {
  const cues = [];
  if (bed !== 'none') cues.push({ t: 0, preset: bed, dur: duration, gain: BED_GAIN_DB, fade_in: 0.5, fade_out: 0.5, note: 'bed' });
  for (const beat of beats) {
    const rule = ruleFor(beat.name, map);
    const span = beat.end - beat.start;
    const note = `beat ${beat.name} [${beat.start}, ${beat.end}]`;
    const cue = { t: beat.start, preset: rule.preset, gain: rule.gain, note };
    if (rule.at === 'span-end' && span >= MIN_CUE_S) Object.assign(cue, { t: beat.end, dur: span, align: 'end' });
    else if (rule.at === 'span' && span >= MIN_CUE_S) Object.assign(cue, { dur: span, fade_in: 0.2, fade_out: 0.3 });
    else if (rule.at === 'center') {
      // A whoosh peaks in its middle, so the middle sits on the action.
      Object.assign(cue, { t: (beat.start + beat.end) / 2, align: 'center' });
      if (span >= MIN_CUE_S) cue.dur = Math.min(span, MAX_WHOOSH_S);
    }
    cues.push(cue);
  }
  return { duration, seed, master_gain: 0, ceiling: -1.0, cues };
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href;
if (isMain) {
  let opts;
  try { opts = parseArgs(process.argv.slice(2)); } catch (error) { console.error(error.message); process.exit(2); }
  if (!['from-timeline', 'from-markers'].includes(opts.mode) || !opts.input) {
    console.error('usage: cues.mjs from-timeline <main.js> | from-markers <markers.json>  [--out cues.json] [--bed wind|drone|none] [--map beat=preset] [--seed N]');
    process.exit(2);
  }
  let timeline;
  try {
    timeline = opts.mode === 'from-timeline' ? readTimeline(opts.input) : readMarkers(opts.input);
  } catch (error) { console.error(`cues: ${error.message}`); process.exit(1); }
  const spec = { source: opts.input, ...draftCues(timeline, opts) };
  const json = JSON.stringify(spec, null, 2);
  if (opts.out) {
    mkdirSync(dirname(opts.out), { recursive: true });
    writeFileSync(opts.out, json + '\n');
    console.log(`saved ${opts.out}: ${spec.cues.length} cues over ${spec.duration}s from ${timeline.beats.length} beats`);
    for (const cue of spec.cues) console.log(`  ${String(cue.t.toFixed(2)).padStart(6)}s  ${cue.preset.padEnd(7)} ${cue.note}`);
  } else console.log(json);
}
