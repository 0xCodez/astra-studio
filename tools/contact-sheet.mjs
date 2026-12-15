// Contact sheet: rows = frames sorted by t, columns = one directory each (for side-by-side review).
// Usage: node tools/contact-sheet.mjs <out.png> <framesDir> [framesDir...]
// Frames are files named like frame-t<seconds>.png.
import { readdirSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';

const [out, ...dirs] = process.argv.slice(2);
if (!out || dirs.length === 0) { console.error('usage: contact-sheet.mjs <out.png> <framesDir> [framesDir...]'); process.exit(2); }

const timeOf = f => Number(f.match(/-t([\d.]+)\.png$/)?.[1]);
const framesIn = d => readdirSync(d).filter(f => /-t[\d.]+\.png$/.test(f)).sort((a, b) => timeOf(a) - timeOf(b));

const times = framesIn(dirs[0]).map(timeOf);
if (times.length === 0) { console.error(`no frame-t*.png in ${dirs[0]}`); process.exit(1); }

const CELL_W = 640, CELL_H = 360, GAP = 6, GAP_COLOR = '0x2a2a3a';
const inputs = [];
let filter = '';
let index = 0;
const rows = [];
times.forEach((t, row) => {
  const cells = [];
  for (const d of dirs) {
    const file = framesIn(d).find(f => timeOf(f) === t);
    if (!file) { console.error(`missing t=${t} in ${d}`); process.exit(1); }
    inputs.push('-i', join(d, file));
    filter += `[${index}:v]scale=${CELL_W}:${CELL_H},pad=iw+${GAP}:ih+${GAP}:0:0:color=${GAP_COLOR}[c${index}];`;
    cells.push(`[c${index}]`);
    index++;
  }
  if (cells.length > 1) { filter += `${cells.join('')}hstack=inputs=${cells.length}[r${row}];`; }
  else { filter += `${cells[0]}null[r${row}];`; }
  rows.push(`[r${row}]`);
});
filter += rows.length > 1 ? `${rows.join('')}vstack=inputs=${rows.length}` : `${rows[0]}null`;

mkdirSync(dirname(out), { recursive: true });
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', filter, '-frames:v', '1', out]);
console.log(`saved ${out}  (rows t = ${times.join(', ')}; columns = ${dirs.join(' | ')})`);
