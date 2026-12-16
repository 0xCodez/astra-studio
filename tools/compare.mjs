// Structural similarity between two frames. SSIM ≥ 0.99 counts as "the same picture".
// Usage: node tools/compare.mjs <a.png> <b.png> [threshold=0.99]
import { spawnSync } from 'node:child_process';

const [a, b, threshold = '0.99'] = process.argv.slice(2);
if (!a || !b) { console.error('usage: compare.mjs <a.png> <b.png> [threshold]'); process.exit(2); }

const run = spawnSync('ffmpeg', ['-hide_banner', '-i', a, '-i', b, '-lavfi', 'ssim', '-f', 'null', '-'], { encoding: 'utf8' });
const match = run.stderr.match(/All:([\d.]+)/);
if (!match) { console.error(run.stderr.trim().split('\n').slice(-5).join('\n')); process.exit(1); }

const ssim = Number(match[1]);
const pass = ssim >= Number(threshold);
console.log(`${pass ? 'PASS' : 'FAIL'}  SSIM=${ssim.toFixed(5)}  ${a}  vs  ${b}`);
process.exit(pass ? 0 : 1);
