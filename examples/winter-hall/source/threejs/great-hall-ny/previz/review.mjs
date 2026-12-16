// After capture and mux, produce the full-frame review set. No burn-ins.
import { execFileSync } from 'node:child_process';
import { readFileSync, readdirSync, mkdirSync, writeFileSync } from 'node:fs';
import { FPS, TIMELINE } from './main.js';

const out = 'renders/great-hall-ny/previz';
const preview = 'renders/great-hall-ny/review';
const selected = [
  0, 24, 48, 72, 120, 168, 192, 240,
  288, 312, 360, 408, 432, 480, 504, 552,
  576, 600, 624, 648, 672, 696, 768, 863,
];
const source = frame => out + '/capture/F' + frame + '.png';
const dest = label => preview + '/A4-' + label + '.jpg';
const ffmpeg = (args, options) => execFileSync('ffmpeg', ['-loglevel', 'error', '-y', ...args], options);
const jpeg = (input, label, size = 960) =>
  ffmpeg(['-i', input, '-vf', 'scale=' + size + ':-2:flags=lanczos', '-q:v', '2', dest(label)]);

function sheet(names, columns, rows, cell, file) {
  const input = Buffer.concat(names.map(name => readFileSync(name)));
  const filter = 'scale=' + cell + ':-2:flags=area,tile=' + columns + 'x' + rows + ':padding=3';
  ffmpeg(['-f', 'image2pipe', '-vcodec', 'png', '-i', '-', '-vf', filter, '-frames:v', '1', '-q:v', '2', file], { input });
}
mkdirSync(preview, { recursive: true });
for (const name of readdirSync(out + '/capture').filter(name => /^F\d+\.png$/.test(name))) {
  jpeg(out + '/capture/' + name, name.split('.')[0]);
}
const fullSheet = out + '/sheet.png';
sheet(selected.map(source), 4, 6, 640, fullSheet);
jpeg(fullSheet, 'contact');
for (let i = 0; i < 3; i++) {
  sheet(selected.slice(i * 8, i * 8 + 8).map(source), 2, 4, 432, dest('part' + (i + 1)));
}
sheet([0, 12, 24, 36, 48, 60, 72, 96].map(source), 2, 4, 432, dest('opening'));
sheet([72, 180, 240, 277, 305, 432, 504, 555].map(source), 2, 4, 432, dest('details'));
sheet([660, 675, 708, 741, 780, 800, 820, 863].map(source), 2, 4, 432, dest('midnight'));
const clay = [0, 48, 192, 432, 504, 576, 672, 863].map(f => out + '/A4/clay/frame-t' + f / FPS + '.png');
sheet(clay, 2, 4, 432, dest('clay'));
sheet([0, 192, 240, 432, 504, 576, 672, 863].map(source), 2, 4, 360, dest('phone'));
const wave = ffmpeg(['-i', out + '/animatic.mp4', '-vn', '-ar', '48000', '-ac', '2', '-f', 'f32le', '-'],
  { maxBuffer: 20 * 1024 * 1024 });
const audio = new Float32Array(wave.buffer, wave.byteOffset, wave.byteLength / 4);
const checks = {};
const [first, last] = TIMELINE.beats.bells408;
for (let t = first; t <= last; t += TIMELINE.beat) {
  const offset = 48000 * t * 2;
  let peak = 0, at = 0;
  for (let j = 0; j < 48000 * 0.2 * 2; j++) {
    const level = Math.abs(audio[offset + j]);
    if (level > peak) { peak = level; at = j; }
  }
  checks[t * FPS] = { delta_frames: Math.floor(at / 2) * FPS / 48000, db: 20 * Math.log10(peak) };
}
writeFileSync(out + '/audio-checks.json', JSON.stringify(checks, null, 2) + '\n');
console.log('AAC peaks, first 200 ms per strike', checks);
