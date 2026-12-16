// Breakdown reel: final → clay → wire (any number of passes) joined by wipe transitions,
// each segment labelled in a corner.
// Usage: node tools/breakdown.mjs <final.mp4> <clay.mp4> <wire.mp4> <out.mp4>
//        [--labels FINAL,CLAY,WIRE] [--xfade 0.6] [--transition wipeleft] [--seg S]
//        [--continuous] [--corner bl|br|tl|tr]
// Default: each pass plays in full, one after another (good for short loops).
// --seg S: each pass plays its first S seconds.
// --continuous: one pass of the shot's time, split between the passes — the picture keeps
//   moving through the wipes (good for long shots).
// Output takes size and fps from the first input; audio is not carried (mux the final later).
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { ffmpeg, mediaInfo, fmt } from './lib/media.mjs';
import { renderLabel } from './lib/bitmap-font.mjs';

const LABEL_MARGIN = 0.03;      // of frame width
const LABEL_SCALE_PER_720 = 3;  // bitmap font pixel size at 720p
const DEFAULT_LABELS = ['FINAL', 'CLAY', 'WIRE'];

const args = process.argv.slice(2);
const takeOption = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const takeSwitch = name => { const i = args.indexOf(name); if (i < 0) return false; args.splice(i, 1); return true; };
const labelsArg = takeOption('--labels', null);
const xfade = Number(takeOption('--xfade', 0.6));
const transition = takeOption('--transition', 'wipeleft');
const segArg = takeOption('--seg', null);
const corner = takeOption('--corner', 'bl');
const continuous = takeSwitch('--continuous');
const out = args.pop();
const inputs = args;
if (inputs.length < 2 || !out) {
  console.error('usage: breakdown.mjs <final.mp4> <clay.mp4> <wire.mp4> <out.mp4> [--labels A,B,C] [--xfade S] [--transition wipeleft] [--seg S] [--continuous] [--corner bl]');
  process.exit(2);
}
const labels = labelsArg ? labelsArg.split(',') : inputs.map((_, i) => DEFAULT_LABELS[i] ?? `PASS ${i + 1}`);

const tmp = mkdtempSync(join(tmpdir(), 'astra-breakdown-'));
try {
  const infos = inputs.map(file => {
    const info = mediaInfo(file);
    if (!info.video) throw new Error(`${file} has no video stream`);
    return info.video;
  });
  const { width: W, height: H, fps } = infos[0];

  // Source window [start, end] of each segment.
  let windows;
  if (continuous) {
    const total = Math.min(...infos.map(v => v.duration));
    const part = total / inputs.length;
    windows = inputs.map((_, i) => [Math.max(0, i * part - xfade / 2), Math.min(total, (i + 1) * part + xfade / 2)]);
  } else {
    windows = infos.map(v => [0, segArg ? Math.min(Number(segArg), v.duration) : v.duration]);
  }
  const lengths = windows.map(([a, b]) => b - a);
  if (lengths.some(len => len <= xfade)) throw new Error(`every segment must be longer than --xfade ${xfade}s`);

  const scale = Math.max(2, Math.round((H / 720) * LABEL_SCALE_PER_720));
  const margin = Math.round(W * LABEL_MARGIN);
  const labelInputs = labels.map((text, i) => {
    const label = renderLabel(text, { scale });
    const file = join(tmp, `label${i}.png`);
    ffmpeg(['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${label.width}x${label.height}`, '-i', '-', '-frames:v', '1', file], { input: label.rgba });
    return file;
  });
  const position = {
    bl: [`${margin}`, `H-h-${margin}`], br: [`W-w-${margin}`, `H-h-${margin}`],
    tl: [`${margin}`, `${margin}`], tr: [`W-w-${margin}`, `${margin}`],
  }[corner];
  if (!position) throw new Error(`--corner must be bl, br, tl or tr`);

  const n = inputs.length;
  const graph = [];
  inputs.forEach((_, i) => {
    const [start, end] = windows[i];
    graph.push(`[${i}:v]trim=start=${start}:end=${end},setpts=PTS-STARTPTS,` +
      `scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2,` +
      `fps=${fps},setsar=1,format=yuv420p[v${i}]`);
    graph.push(`[v${i}][${n + i}:v]overlay=${position[0]}:${position[1]}:format=auto,format=yuv420p[s${i}]`);
  });
  let previous = 's0';
  let offset = 0;
  for (let i = 1; i < n; i++) {
    offset += lengths[i - 1] - xfade;
    const label = i === n - 1 ? 'out' : `x${i}`;
    graph.push(`[${previous}][s${i}]xfade=transition=${transition}:duration=${xfade}:offset=${offset.toFixed(4)}[${label}]`);
    previous = label;
  }

  ffmpeg([...inputs.flatMap(f => ['-i', f]), ...labelInputs.flatMap(f => ['-i', f]),
    '-filter_complex', graph.join(';'), '-map', '[out]', '-an',
    '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', String(fps), '-movflags', '+faststart', out]);

  const result = mediaInfo(out).video;
  console.log(`saved ${out}  ${result.width}x${result.height} ${fmt(result.fps, 2)} fps ${fmt(result.duration, 2)} s`);
  let cursor = 0;
  windows.forEach(([a, b], i) => {
    console.log(`  ${labels[i].padEnd(8)} ${fmt(cursor, 2)}s  (source ${fmt(a, 2)}–${fmt(b, 2)} s of ${inputs[i]})`);
    cursor += lengths[i] - xfade;
  });
  console.log(`  transitions: ${transition}, ${xfade}s`);
} catch (error) {
  console.error(`breakdown: ${error.message}`);
  process.exitCode = 1;
} finally { rmSync(tmp, { recursive: true, force: true }); }
