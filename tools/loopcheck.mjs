// Seamless-loop check (playbook: render F…F+N, export F…F+N−1, frame F+N must equal frame F).
// Usage: node tools/loopcheck.mjs <frames_dir | video> [--n N | --seconds S --fps R] [--f F]
//        [--ssim 0.99] [--velocity 2.0]
//
// Position: SSIM(frame F+N, frame F) ≥ --ssim. Needs frame F+N in the input (render one extra
//   frame). If the input ends at F+N−1 (an exported loop), the position check is skipped.
// Velocity: frame deltas d_i = x[i+1] − x[i] (gray, 320 px wide). Across the exported seam the
//   viewer sees x[F+N−1] → x[F]; its change of delta, mean|Δd| at the seam, is compared with the
//   median mean|Δd| inside the loop. Ratio ≤ --velocity passes.
// Step: the size of the seam step |x[F] − x[F+N−1]| against its neighbour steps. Much larger =
//   a jump, near zero while things move = a duplicated frame. The jump limit adapts to how much
//   neighbouring steps differ inside the loop (p95 of step-to-step ratios, at least 1.5).
// Default N: the whole input is one exported loop (N = frame count − F).
import { mkdtempSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { ffmpeg, mediaInfo, fmt } from './lib/media.mjs';

const ANALYSIS_WIDTH = 320;
const NOISE_FLOOR = 0.5; // gray levels: below this the inside motion counts as "static"
const HOLD_RATIO = 0.3;  // seam step this much smaller than its neighbours = duplicated frame
const JUMP_RATIO = 1.5;  // seam step this much larger than its neighbours = jump (or the inside p95, if larger)

const args = process.argv.slice(2);
const takeOption = (name, fallback = null) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
let n = takeOption('--n');
const seconds = takeOption('--seconds');
const fps = takeOption('--fps');
const start = Number(takeOption('--f', 0));
const ssimThreshold = Number(takeOption('--ssim', 0.99));
const velocityThreshold = Number(takeOption('--velocity', 2.0));
const [input] = args;
if (!input) { console.error('usage: loopcheck.mjs <frames_dir|video> [--n N | --seconds S --fps R] [--f F] [--ssim 0.99] [--velocity 2]'); process.exit(2); }
if (!n && seconds && fps) n = Math.round(Number(seconds) * Number(fps));

const IMAGE = /\.(png|jpe?g|webp|bmp|tiff?|exr)$/i;
const natural = (a, b) => a.localeCompare(b, undefined, { numeric: true });

function loadFrames(path) {
  const isDir = statSync(path).isDirectory();
  let source = path;
  let files = null;
  let concatArgs = [];
  const tmp = mkdtempSync(join(tmpdir(), 'astra-loop-'));
  if (isDir) {
    files = readdirSync(path).filter(f => IMAGE.test(f)).sort(natural).map(f => join(path, f));
    if (files.length < 3) throw new Error(`need at least 3 frames in ${path}`);
    const list = join(tmp, 'frames.txt');
    writeFileSync(list, files.map(f => `file '${resolve(f).replaceAll('\\', '/').replaceAll("'", "'\\''")}'\nduration 1`).join('\n') + '\n');
    concatArgs = ['-f', 'concat', '-safe', '0'];
    source = list;
  }
  const first = mediaInfo(isDir ? files[0] : path, { countFrames: false }).video;
  const width = ANALYSIS_WIDTH;
  const height = Math.max(2, Math.round((first.height * width) / first.width / 2) * 2);
  const raw = ffmpeg([...concatArgs, '-i', source, '-vf', `scale=${width}:${height}:flags=area,format=gray`,
    '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { binary: true });
  const size = width * height;
  const frames = [];
  for (let offset = 0; offset + size <= raw.length; offset += size) frames.push(raw.subarray(offset, offset + size));
  return { frames, files, isDir, tmp, width, height };
}

const meanAbs = (a, b) => { let sum = 0; for (let i = 0; i < a.length; i++) sum += Math.abs(a[i] - b[i]); return sum / a.length; };
// mean | (c − b) − (b′ − a) | for deltas (a→b) and (b′→c) — "change of velocity".
const deltaChange = (a, b, b2, c) => { let sum = 0; for (let i = 0; i < a.length; i++) sum += Math.abs((c[i] - b2[i]) - (b[i] - a[i])); return sum / a.length; };
const percentile = (values, q) => { const s = [...values].sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(q * s.length))] : NaN; };
const median = values => percentile(values, 0.5);

// SSIM of two frames at full resolution (ffmpeg prints it on stderr).
function ssimFiles(a, b) {
  const out = spawnSync('ffmpeg', ['-hide_banner', '-i', a, '-i', b, '-lavfi', 'ssim', '-f', 'null', '-'], { encoding: 'utf8' });
  const match = out.stderr.match(/All:([\d.]+)/);
  if (!match) throw new Error('ssim failed: ' + out.stderr.trim().split('\n').slice(-3).join(' '));
  return Number(match[1]);
}

function ssimOf(loaded, i, j) {
  if (loaded.isDir) return ssimFiles(loaded.files[i], loaded.files[j]);
  const a = join(loaded.tmp, 'a.png');
  const b = join(loaded.tmp, 'b.png');
  ffmpeg(['-i', input, '-vf', `select=eq(n\\,${i})`, '-fps_mode', 'passthrough', '-frames:v', '1', a]);
  ffmpeg(['-i', input, '-vf', `select=eq(n\\,${j})`, '-fps_mode', 'passthrough', '-frames:v', '1', b]);
  return ssimFiles(a, b);
}

let loaded;
try {
  loaded = loadFrames(input);
  const { frames } = loaded;
  const count = frames.length;
  const N = n ? Number(n) : count - start;
  const F = start;
  if (N < 4 || F + N - 1 >= count) throw new Error(`need frames ${F}…${F + N - 1}, input has ${count}`);
  const hasEnd = F + N < count;
  const x = i => frames[i];
  const last = F + N - 1;

  // Inside the loop: change of delta for every consecutive pair that does not touch the seam.
  const inside = [];
  for (let i = F; i + 2 <= last; i++) inside.push(deltaChange(x(i), x(i + 1), x(i + 1), x(i + 2)));
  const insideMedian = median(inside);
  // Across the seam the viewer sees …x[last−1] → x[last] → x[F] → x[F+1]…
  const seamIn = deltaChange(x(last - 1), x(last), x(last), x(F));
  const seamOut = deltaChange(x(last), x(F), x(F), x(F + 1));
  const seamVelocity = Math.max(seamIn, seamOut);
  const velocityRatio = seamVelocity / Math.max(insideMedian, NOISE_FLOOR);

  const seamStep = meanAbs(x(last), x(F));
  const neighbourSteps = [meanAbs(x(last - 1), x(last)), meanAbs(x(F), x(F + 1))];
  const neighbourStep = (neighbourSteps[0] + neighbourSteps[1]) / 2;
  const hold = neighbourStep > NOISE_FLOOR && seamStep < HOLD_RATIO * neighbourStep;
  const steps = [];
  for (let i = F; i < last; i++) steps.push(meanAbs(x(i), x(i + 1)));
  const stepRatios = [];
  for (let i = 0; i + 1 < steps.length; i++) {
    const [a, b] = [Math.max(steps[i], NOISE_FLOOR), Math.max(steps[i + 1], NOISE_FLOOR)];
    stepRatios.push(Math.max(a / b, b / a));
  }
  const jumpLimit = Math.max(JUMP_RATIO, percentile(stepRatios, 0.95));
  const stepRatio = seamStep / Math.max(neighbourStep, NOISE_FLOOR);
  const jump = stepRatio > jumpLimit;

  const ssim = hasEnd ? ssimOf(loaded, F + N, F) : null;
  const positionPass = ssim === null ? null : ssim >= ssimThreshold;
  const velocityPass = velocityRatio <= velocityThreshold;
  const stepPass = !hold && !jump;
  const pass = (positionPass ?? true) && velocityPass && stepPass;

  console.log(`# loopcheck ${input}`);
  console.log(`frames ${count}, loop F=${F} N=${N} (exported ${F}…${last}${hasEnd ? `, check frame ${F + N} present` : ', no frame F+N: exported-loop mode'})${n ? '' : '  [N defaulted to whole input]'}`);
  console.log(`position  ${ssim === null ? 'skipped (render one extra frame F+N to check it)' : `SSIM(F+N, F) = ${fmt(ssim, 5)}  threshold ≥ ${ssimThreshold}  ${positionPass ? 'PASS' : 'FAIL'}`}`);
  console.log(`velocity  seam Δd ${fmt(seamVelocity, 2)} vs inside median ${fmt(insideMedian, 2)} (p90 ${fmt(percentile(inside, 0.9), 2)}) → ratio ${fmt(velocityRatio, 2)}  threshold ≤ ${velocityThreshold}  ${velocityPass ? 'PASS' : 'FAIL'}`);
  console.log(`step      seam step ${fmt(seamStep, 2)} vs neighbours ${fmt(neighbourSteps[0], 2)} / ${fmt(neighbourSteps[1], 2)} gray levels → ratio ${fmt(stepRatio, 2)}  ` +
    `allowed ${HOLD_RATIO}…${fmt(jumpLimit, 2)}  ${stepPass ? 'PASS' : 'FAIL'}` +
    (hold ? '  ← duplicated frame at the seam (exported F+N too?)' : jump ? '  ← jump at the seam' : ''));
  console.log(pass ? 'PASS' : 'FAIL');
  process.exitCode = pass ? 0 : 1;
} catch (error) {
  console.error(`loopcheck: ${error.message}`);
  process.exitCode = 1;
} finally {
  if (loaded?.tmp) rmSync(loaded.tmp, { recursive: true, force: true });
}
